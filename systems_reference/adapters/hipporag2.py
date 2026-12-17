# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""HippoRAG 2 (official package hipporag 2.0.0a3, in its own environment): OpenIE by gpt-4o-mini, OpenAI
text-embedding-3-small, one fresh save folder per history; retrieve(num_to_retrieve=10) returns whole passages.

The harness imported hipporag at module level after two import-time shims; here they are the statements of
``install_import_shims()`` (call it once before ``build_config`` / ``build_store``):
  * a stand-in module for vllm, which hipporag imports at top level for its offline OpenIE path (the online path ran);
  * multiprocessing.Manager swapped for a local stand-in while hipporag is imported (a class body of hipporag calls
    Manager() for an unused cache; on the platform of the runs that spawn hung);
  * the OpenIE thread pool of hipporag capped at 4 workers (extraction is per passage, the result does not depend on it).
As configured (first run, 'as_configured' reading) every passage was cut to 400 characters before the reader
(``retrieve_items(..., no_truncate=False)``); the main reading is uncut (``no_truncate=True``), replayed from the same
retrieval.
"""
from __future__ import annotations

import functools
import sys
import types
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import multiprocessing as _mp

HippoRAG = None        # set by install_import_shims()
BaseConfig = None      # set by install_import_shims()


class _LocalManager:
    def dict(self, *a, **k):
        return dict(*a, **k)

    def list(self, *a, **k):
        return list(*a, **k)


def install_import_shims():
    """Imports hipporag behind the shims of the harness (same statements, in the same order); returns (HippoRAG, BaseConfig)."""
    global _vllm_stub, _mp_manager_orig, _openie_mod, HippoRAG, BaseConfig
    _vllm_stub = types.ModuleType("vllm")
    _vllm_stub.SamplingParams = object
    _vllm_stub.LLM = object
    sys.modules.setdefault("vllm", _vllm_stub)
    _mp_manager_orig = _mp.Manager
    _mp.Manager = lambda *a, **k: _LocalManager()
    import hipporag.information_extraction.openie_openai as _openie_mod  # noqa: E402
    from hipporag import HippoRAG  # noqa: E402
    from hipporag.utils.config_utils import BaseConfig  # noqa: E402
    _mp.Manager = _mp_manager_orig  # the shim is active only while hipporag is imported
    # thread cap of the OpenIE pool: concurrency only, extraction is per passage
    _openie_mod.ThreadPoolExecutor = functools.partial(ThreadPoolExecutor, max_workers=4)
    return HippoRAG, BaseConfig


LLM_NAME = "gpt-4o-mini"
EMBED_NAME = "text-embedding-3-small"
TOP_K = 10


def sess_text(s):
    """Session text (as in the harness of A-MEM, BM25, lgstore and txtai)."""
    turns = s.get("turns", [])[:6]
    return f"(session date: {s.get('date','undated')})\n" + \
        "\n".join(str(t)[:400] for t in turns)


def build_config(save_dir: Path) -> BaseConfig:
    cfg = BaseConfig()
    cfg.save_dir = str(save_dir)
    cfg.llm_name = LLM_NAME
    cfg.embedding_model_name = EMBED_NAME
    cfg.openie_mode = "online"          # README default (offline OpenIE needs vllm)
    cfg.retrieval_top_k = TOP_K
    cfg.force_index_from_scratch = True  # per-item fresh index
    cfg.force_openie_from_scratch = True
    cfg.save_openie = True
    return cfg


def build_store(save_dir: Path, sessions: list):
    """Index one history (sessions in date order) into a fresh save folder; returns the HippoRAG object."""
    docs = [sess_text(s) for s in sessions]
    cfg = build_config(save_dir)
    hr = HippoRAG(global_config=cfg)
    hr.index(docs)
    return hr


def retrieve_items(hr, q: dict, no_truncate: bool) -> list:
    """Items for the reader for one question (q needs 'qid' and 'question'): '- ' + passage, cut to 400 characters
    unless no_truncate."""
    try:
        sol = hr.retrieve(queries=[q["question"]], num_to_retrieve=TOP_K)[0]
        passages = list(sol.docs)
    except Exception as e:  # noqa: BLE001
        print(f"[{q['qid']}] retrieve fail: {type(e).__name__}: {e}",
              flush=True)
        passages = []
    mems = [f"- {p if no_truncate else p[:400]}" for p in passages]
    return mems
