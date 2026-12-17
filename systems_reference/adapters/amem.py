# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""A-MEM (public repository agiresearch/A-mem at commit ceffb860): gpt-4o-mini note construction and link evolution, local
all-MiniLM-L6-v2 embeddings, in-memory ChromaDB.  The note content is the session text; evolution changes only the tags
and context of neighbouring notes.

The A-MEM source folder is read from the environment variable AMEM_REPO (required; it is put on sys.path).
``search`` cuts each item to 400 characters (as configured); ``search_uncut`` is the main reading.
"""
from __future__ import annotations

import os
import sys
import time

from ..common import sess_text_undated as sess_text


class AmemSystem:
    """A-MEM (public repository agiresearch/A-mem): evolving Zettelkasten notes; llm_backend=openai with gpt-4o-mini,
    local all-MiniLM-L6-v2 embeddings.  Every add_note triggers LLM note construction and link evolution."""
    name = "amem"

    def __init__(self):
        # the A-MEM source folder is given by the environment variable AMEM_REPO (required here)
        repo = os.environ["AMEM_REPO"]
        sys.path.insert(0, repo)
        from agentic_memory.memory_system import AgenticMemorySystem
        self._cls = AgenticMemorySystem
        self.stores: dict = {}
        try:
            import subprocess
            commit = subprocess.check_output(
                ["git", "-C", repo, "rev-parse", "HEAD"], text=True).strip()
        except Exception:  # noqa: BLE001
            commit = "unknown"
        self.row_extra = {"amem_repo": repo, "amem_commit": commit}
        self.store_extra: dict = {}  # uid -> gpt-4o-mini usage during ingestion (counting only)

    def ingest(self, uid, sessions):
        m = self._cls(model_name="all-MiniLM-L6-v2",
                      llm_backend="openai", llm_model="gpt-4o-mini")
        usage = {"amem_ingest_llm_in": 0, "amem_ingest_llm_out": 0,
                 "amem_ingest_llm_calls": 0}
        try:  # counting wrapper: passes every argument through and only reads response.usage; A-MEM's calls are unchanged
            _cc = m.llm_controller.llm.client.chat.completions
            _orig = _cc.create

            def _counted(*args, **kw):
                r = _orig(*args, **kw)
                u = getattr(r, "usage", None)
                usage["amem_ingest_llm_calls"] += 1
                usage["amem_ingest_llm_in"] += getattr(u, "prompt_tokens", 0) or 0
                usage["amem_ingest_llm_out"] += getattr(u, "completion_tokens", 0) or 0
                return r
            _cc.create = _counted
        except Exception:  # noqa: BLE001
            pass
        self.store_extra[uid] = usage
        for s in sessions:
            for attempt in range(3):
                try:
                    m.add_note(sess_text(s), time=s.get("date", ""))
                    break
                except TypeError:
                    try:
                        m.add_note(sess_text(s))
                        break
                    except Exception:  # noqa: BLE001
                        time.sleep(3)
                except Exception as e:  # noqa: BLE001
                    print(f"[{uid}] add retry {attempt}: "
                          f"{type(e).__name__}: {str(e)[:80]}", flush=True)
                    time.sleep(3)
        self.stores[uid] = m

    def search(self, uid, query):
        m = self.stores.get(uid)
        if m is None:
            return []
        try:
            hits = m.search_agentic(query, k=10)
            out = []
            for h in hits:
                txt = h.get("content", h) if isinstance(h, dict) else str(h)
                out.append(f"- {str(txt)[:400]}")
            return out
        except Exception as e:  # noqa: BLE001
            print(f"[{uid}] search fail: {type(e).__name__}", flush=True)
            return []

    def search_uncut(self, uid, query):
        m = self.stores.get(uid)
        if m is None:
            return []
        try:
            hits = m.search_agentic(query, k=10)
            out = []
            for h in hits:
                txt = h.get("content", h) if isinstance(h, dict) else str(h)
                out.append(f"- {str(txt)}")
            return out
        except Exception as e:  # noqa: BLE001
            print(f"[{uid}] search fail: {type(e).__name__}", flush=True)
            return []
