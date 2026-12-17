# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""Engram (public repository ly-wang19/engram at commit baa789f3, engram_memory 0.1.0), in-memory store.

First run: ``search`` prints a date before 1970 as negative seconds (datetime.fromtimestamp raises for negative values on
the platform of the runs, and the except branch prints the number).  Rerun: ``search_iso_dates`` prints every value as
1970-01-01 plus that many seconds.  The store lived only in the memory of the first-run process, so the rerun inputs were
produced by ``fix_text`` from the recorded first-run inputs: the same items with the negative-seconds dates rewritten.
``search_iso_dates`` was not called in the rerun; before it, it was checked equal to ``fix_text`` on five synthetic facts.
"""
from __future__ import annotations

import re
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from ..common import K, READER_MODEL, parse_turn, to_dt

NEG_RX = re.compile(r"\((valid_at|invalid_at): (-\d+(?:\.\d+)?)\)")


def iso(x) -> str:
    """Seconds since 1970-01-01 (negative before 1970) -> YYYY-MM-DD."""
    return (datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=float(x))).date().isoformat()


def fix_text(memtext: str) -> tuple:
    """-> (text with every negative-seconds date written as a day, number of replacements)."""
    n = [0]

    def rep(m):
        n[0] += 1
        return f"({m.group(1)}: {iso(m.group(2))})"
    return NEG_RX.sub(rep, str(memtext)), n[0]


class EngramBTSystem:
    """Engram (arXiv 2606.09900; bitemporal fact engine, public repository ly-wang19/engram): System 1 appends episodes with event_time,
    System 2 consolidate() extracts (s, p, o) facts and invalidates old values in valid_at order.
    Extraction LLM = Claude Haiku 4.5 (through litellm), embeddings = OpenAI text-embedding-3-small; the facts of search(top_k=10) go to the reader."""
    name = "engram_bt"

    def __init__(self, store_root: Path):
        self.store_root = store_root
        self.mem = None
        self.store_extra = {}

    def ingest(self, uid, sessions):
        from engram import Memory, Config
        from engram.llm.providers import make_llm, make_embedder
        cfg = Config(storage="memory", top_k=K)
        self.mem = Memory(config=cfg, llm=make_llm(f"anthropic/{READER_MODEL}"),
                          embedder=make_embedder("openai:text-embedding-3-small"))
        n = 0
        for i, s in enumerate(sessions):
            et = to_dt(s.get("date")).timestamp()
            for t in s.get("turns", [])[:6]:
                role, content = parse_turn(t)
                try:
                    self.mem.add(content[:400], user_id=uid, session_id=f"s{i}",
                                 speaker="assistant" if role == "assistant" else "user", event_time=et)
                    n += 1
                except Exception as e:  # noqa: BLE001
                    print(f"[{uid}] add fail: {type(e).__name__}: {str(e)[:100]}", flush=True)
        stats = {}
        for attempt in range(3):
            try:
                stats = self.mem.consolidate() or {}
                break
            except Exception as e:  # noqa: BLE001
                print(f"[{uid}] consolidate retry {attempt}: {type(e).__name__}: {str(e)[:120]}", flush=True)
                time.sleep(3)
        self.store_extra[uid] = {"engram_episodes": n, "engram_consolidate": {k: int(v) for k, v in stats.items()}}

    def search(self, uid, query):
        try:
            r = self.mem.search(query, user_id=uid, top_k=K)
        except Exception as e:  # noqa: BLE001
            print(f"[{uid}] search fail: {type(e).__name__}: {str(e)[:120]}", flush=True)
            return []
        out = []
        for f in (getattr(r, "facts", None) or [])[:K]:
            txt = getattr(f, "text", None) or " ".join(str(getattr(f, k, "") or "") for k in ("subject", "predicate", "object"))
            va, ia = getattr(f, "valid_at", None), getattr(f, "invalid_at", None)

            def _d(x):
                try:
                    return datetime.fromtimestamp(float(x), tz=timezone.utc).date().isoformat()
                except Exception:  # noqa: BLE001
                    return str(x)
            tail = "".join([f" (valid_at: {_d(va)})" if va else "", f" (invalid_at: {_d(ia)})" if ia else ""])
            out.append(f"- {str(txt)[:400]}{tail}")
        return out

    def search_iso_dates(self, uid, query):
        try:
            r = self.mem.search(query, user_id=uid, top_k=K)
        except Exception as e:  # noqa: BLE001
            print(f"[{uid}] search fail: {type(e).__name__}: {str(e)[:120]}", flush=True)
            return []
        out = []
        for f in (getattr(r, "facts", None) or [])[:K]:
            txt = getattr(f, "text", None) or " ".join(str(getattr(f, k, "") or "") for k in ("subject", "predicate", "object"))
            va, ia = getattr(f, "valid_at", None), getattr(f, "invalid_at", None)

            def _d(x):
                try:
                    return iso(x)
                except Exception:  # noqa: BLE001
                    return str(x)
            tail = "".join([f" (valid_at: {_d(va)})" if va else "", f" (invalid_at: {_d(ia)})" if ia else ""])
            out.append(f"- {str(txt)[:400]}{tail}")
        return out
