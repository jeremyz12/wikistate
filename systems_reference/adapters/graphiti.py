# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT AND Apache-2.0  (see LICENSE in the package root; _execute_query_keep_none is Apache-2.0)
"""Zep / Graphiti (graphiti-core 0.29.3) on the embedded graph engine importable as ``kuzu`` in the environment of the runs
(a compatibility layer installed by cognee 1.5.3 over ladybug 0.19.0; ``pip install kuzu`` gives a different engine).

``_open`` carries three shims for graphiti-core 0.29.3 with this engine (a missing ``_database`` name, None-valued query
parameters kept as NULL, the FTS extension loaded and the full-text indices created).  ``skip_install_statements()``
was applied in every unit before the harness ran: it makes ``INSTALL`` statements no-ops (the FTS extension was in the
local cache).  The runs set SEMAPHORE_LIMIT=8 in the environment (graphiti-core's own concurrency limit).
"""
from __future__ import annotations

import time
from pathlib import Path

from ..common import K, READER_MODEL, sess_text, to_dt


class GraphitiKuzuSystem:
    """Zep / Graphiti (graphiti-core 0.29.3), a bitemporal knowledge graph on the embedded 'kuzu' engine.
    Extraction LLM = Claude Haiku 4.5, embeddings = OpenAI text-embedding-3-small; search returns edges (fact + valid_at / invalid_at)."""
    name = "graphiti_kuzu"

    def __init__(self, store_root: Path):
        import asyncio
        self._loop = asyncio.new_event_loop()
        self.store_root = store_root
        self.g = None
        self.store_extra = {}

    def _open(self, uid):
        from graphiti_core import Graphiti
        from graphiti_core.driver.kuzu_driver import KuzuDriver
        from graphiti_core.llm_client.anthropic_client import AnthropicClient
        from graphiti_core.llm_client.config import LLMConfig
        from graphiti_core.embedder.openai import OpenAIEmbedder, OpenAIEmbedderConfig
        d = self.store_root / uid
        d.mkdir(parents=True, exist_ok=True)
        driver = KuzuDriver(db=str(d / "kuzu.db"))
        # graphiti-core 0.29.3: KuzuDriver never sets _database, which its base class declares and add_episode reads
        # (AttributeError).  A name is set; Kuzu has no notion of several databases, the value enters no query.
        if not hasattr(driver, "_database"):
            driver._database = "kuzu"
        # 0.29.3: KuzuDriver.execute_query drops every parameter whose value is None, while the statements that write edges
        # still use nullable parameters such as $expired_at (Kuzu: 'Parameter expired_at not found').  Replaced by the same
        # code that keeps None (passed as NULL).  Adapted from KuzuDriver.execute_query of graphiti-core 0.29.3,
        # Copyright 2024, Zep Software, Inc., Apache License 2.0 (LICENSE-Apache-2.0.txt).
        import re as _re

        async def _execute_query_keep_none(cypher_query_, **kwargs):
            params = {k: v for k, v in kwargs.items() if k not in ("database_", "routing_")}
            for p in _re.findall(r"\$(\w+)", cypher_query_):
                params.setdefault(p, None)
            results = await driver.client.execute(cypher_query_, parameters=params)
            if not results:
                return [], None, None
            if isinstance(results, list):
                dict_results = [list(r.rows_as_dict()) for r in results]
            else:
                dict_results = list(results.rows_as_dict())
            return dict_results, None, None
        driver.execute_query = _execute_query_keep_none
        # 0.29.3: full-text search of the Kuzu backend uses QUERY_FTS_INDEX, but the driver never loads the FTS extension;
        # it is loaded here on the same Database (in the runs INSTALL was a no-op, see skip_install_statements).
        try:
            import kuzu
            conn = kuzu.Connection(driver.db)
            conn.execute("INSTALL FTS;")          # downloads the extension once, then the local cache is used
            conn.execute("LOAD EXTENSION FTS;")
            # LOAD acts per connection: the driver's own AsyncConnection loads it too (loading on a side connection alone had no effect).
            # 0.29.3: build_indices_and_constraints is a no-op for Kuzu and setup_schema creates no full-text index,
            # but search uses the index names of graph_queries (edge_name_and_fact and others): they are created with its own statements.
            from graphiti_core.driver.driver import GraphProvider
            from graphiti_core.graph_queries import get_fulltext_indices
            stmts = ["LOAD EXTENSION FTS;"] + list(get_fulltext_indices(GraphProvider.KUZU))
            for stmt in stmts:
                try:
                    self._loop.run_until_complete(driver.execute_query(stmt))
                except Exception as e:  # noqa: BLE001
                    msg = str(e)
                    if "already" not in msg.lower():
                        print(f"[{uid}] driver FTS setup: {type(e).__name__}: {msg[:120]}", flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"[{uid}] kuzu FTS load: {type(e).__name__}: {str(e)[:120]}", flush=True)
        g = Graphiti(graph_driver=driver,
                     llm_client=AnthropicClient(config=LLMConfig(
                         model=READER_MODEL, small_model=READER_MODEL, temperature=0)),
                     embedder=OpenAIEmbedder(config=OpenAIEmbedderConfig(
                         embedding_model="text-embedding-3-small")),
                     max_coroutines=1)
        self._loop.run_until_complete(g.build_indices_and_constraints())
        return g

    def ingest(self, uid, sessions):
        from graphiti_core.nodes import EpisodeType
        self.g = self._open(uid)

        async def go():
            fails = 0
            for i, s in enumerate(sessions):
                ok = False
                for attempt in range(3):
                    try:
                        await self.g.add_episode(
                            name=f"{uid}-s{i}", episode_body=sess_text(s),
                            source_description="chat session",
                            reference_time=to_dt(s.get("date")),
                            source=EpisodeType.message, group_id=uid)
                        ok = True
                        break
                    except Exception as e:  # noqa: BLE001
                        print(f"[{uid}] ep{i} retry {attempt}: {type(e).__name__}: {str(e)[:100]}", flush=True)
                        time.sleep(3)
                fails += (not ok)
            return fails
        fails = self._loop.run_until_complete(go())
        self.store_extra[uid] = {"episode_failures": fails}

    def search(self, uid, query):
        async def go():
            return await self.g.search(query, group_ids=[uid], num_results=K)
        try:
            edges = self._loop.run_until_complete(go())
        except Exception as e:  # noqa: BLE001
            print(f"[{uid}] search fail: {type(e).__name__}: {str(e)[:100]}", flush=True)
            return []
        out = []
        for e in edges[:K]:
            fact = getattr(e, "fact", None) or str(e)
            va, ia = getattr(e, "valid_at", None), getattr(e, "invalid_at", None)
            tail = "".join([f" (valid_at: {va.date()})" if va else "",
                            f" (invalid_at: {ia.date()})" if ia else ""])
            out.append(f"- {str(fact)[:400]}{tail}")
        return out


def skip_install_statements():
    """Turns 'INSTALL ...' statements of kuzu.Connection.execute into no-ops, so that _open only LOADs the FTS extension from the local cache (no download)."""
    import kuzu
    _orig = kuzu.Connection.execute

    def _exec(self_, query, *a, **k):
        if isinstance(query, str) and query.strip().upper().startswith("INSTALL"):
            return None
        return _orig(self_, query, *a, **k)
    kuzu.Connection.execute = _exec
