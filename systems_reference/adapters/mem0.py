# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""Mem0 (mem0ai 2.0.16, official package): memories that gpt-4o-mini (temperature 0.1) writes, OpenAI text-embedding-3-small,
local Qdrant store.

First run: ``search`` passed ``limit=10``, which Memory.search of mem0ai 2.0.16 does not take (it lands in **kwargs and
is ignored), so the reader got the library default of top_k = 20 items.  Rerun: ``search_top_k`` passes ``top_k=10``.
In the environment of the runs fastembed and spaCy were not installed, so the lexical and entity scores of mem0 were
off and the ranking is the semantic one; the ten items of the rerun are then the first ten of the first run's twenty
on the same store and query vector.
"""
from __future__ import annotations

import json
import time
from pathlib import Path


class Mem0System:
    name = "mem0"

    def __init__(self, store_root=None):
        from mem0 import Memory
        # mem0ai 2.0.16: the library default LLM (gpt-5-mini) refuses temperature < 1; gpt-4o-mini, the model of
        # mem0's documentation at the time of its paper, is set instead; the embedder stays at its default,
        # text-embedding-3-small (docs/SYSTEMS_REFERENCE.md, section 3.1).
        cfg = {"llm": {"provider": "openai",
            "config": {"model": "gpt-4o-mini", "temperature": 0.1}}}
        if store_root:
            # store location only: keep the Qdrant folder and history.db out of
            # the factory locations /tmp/qdrant and ~/.mem0. Field names as in
            # the configuration schema of mem0; LLM and
            # embedder (text-embedding-3-small, 1536 dims) unchanged.
            root = Path(store_root)
            root = root if root.is_absolute() else Path.cwd() / root
            root.mkdir(parents=True, exist_ok=True)
            cfg["vector_store"] = {"provider": "qdrant", "config": {
                "collection_name": "b35c_mem0", "embedding_model_dims": 1536,
                "path": str(root / "qdrant"), "on_disk": False}}
            cfg["history_db_path"] = str(root / "history.db")
        self.m = Memory.from_config(cfg)

    def ingest(self, uid, sessions):
        for s in sessions:
            text = "\n".join(str(t)[:400] for t in s.get("turns", [])[:6])
            msg = f"(session date: {s.get('date','undated')})\n{text}"
            for attempt in range(3):
                try:
                    self.m.add([{"role": "user", "content": msg}], user_id=uid)
                    break
                except Exception as e:  # noqa: BLE001
                    print(f"[{uid}] add retry {attempt}: {type(e).__name__}: "
                          f"{str(e)[:80]}", flush=True)
                    time.sleep(3)

    def search(self, uid, query):
        try:
            r = self.m.search(query, filters={"user_id": uid}, limit=10)
            hits = r.get("results", r) if isinstance(r, dict) else r
            return [f"- {json.dumps(h.get('memory', h), ensure_ascii=False)[:300]}"
                    for h in hits]
        except Exception as e:  # noqa: BLE001
            print(f"[{uid}] search fail: {type(e).__name__}", flush=True)
            return []

    def search_top_k(self, uid, query):
        try:
            r = self.m.search(query, filters={"user_id": uid}, top_k=10)
            hits = r.get("results", r) if isinstance(r, dict) else r
            return [f"- {json.dumps(h.get('memory', h), ensure_ascii=False)[:300]}"
                    for h in hits]
        except Exception as e:  # noqa: BLE001
            print(f"[{uid}] search fail: {type(e).__name__}", flush=True)
            return []
