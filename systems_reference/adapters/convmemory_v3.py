# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""ConvMemory v3 (pip convmemory 0.7.0, its own environment): reranker Purdy0228/ConvMemory-LoCoMo-MPNet with the validity
module Purdy0228/ConvMemory-v3-Validity-Context, local CPU, no API.  The candidate pool is every session text of the
history (about 340 on the 104K volume, wider than the top-k pool of its paper).

First run: ``search`` / ``search_uncut`` read the validity note as attributes of a dict, so every note reached the reader
empty (' [validity: ]').  Rerun: ``search_valid_notes`` / ``search_valid_notes_uncut`` read it through ``vget`` (dict keys).
``search`` / ``search_valid_notes`` cut each item to 400 characters (as configured); the uncut methods are the main readings.
"""
from __future__ import annotations

import re
from pathlib import Path

from ..common import K, sess_text

NOTE_RX = re.compile(r" \[validity: ([^;\]]*)(?:; (.*))?\]$", re.S)
EMPTY_NOTE = " [validity: ]"


def vget(v, k):
    """Reads a validity field from a dict (convmemory 0.7.0) or, for other objects, as an attribute."""
    return v.get(k, "") if isinstance(v, dict) else getattr(v, k, "")


def split_note(item: str) -> dict:
    m = NOTE_RX.search(str(item))
    return {"status": (m.group(1) if m else None), "note": (m.group(2) if m else None), "has_note": bool(m)}


def strip_note(item: str) -> str:
    m = NOTE_RX.search(str(item))
    return str(item)[:m.start()] if m else str(item)


class ConvMemoryV3System:
    """ConvMemory v3 (arXiv 2606.26753; pip convmemory 0.7.0): a learned reranker with the v3 validity-context layer; local CPU, no API.
    The candidate pool is every session text of the history; the text of rerank(top_k=10, validity_mode='context') and its validity note go to the reader."""
    name = "convmemory_v3"

    def __init__(self, store_root: Path):
        self.store_root = store_root
        self.model = None
        self.stores = {}
        self.store_extra = {}

    def ingest(self, uid, sessions):
        if self.model is None:
            from convmemory import ConvMemory
            self.model = ConvMemory.from_pretrained("Purdy0228/ConvMemory-LoCoMo-MPNet", device="cpu")
            try:
                self.model.load_validity_module("Purdy0228/ConvMemory-v3-Validity-Context", device="cpu")
                self._validity = "context"
            except Exception as e:  # noqa: BLE001
                print(f"validity module unavailable: {type(e).__name__}: {str(e)[:120]}", flush=True)
                self._validity = None
        self.stores[uid] = [{"id": f"s{i}", "text": sess_text(s)} for i, s in enumerate(sessions)]
        self.store_extra[uid] = {"convmemory_validity": self._validity or "off"}

    def search(self, uid, query):
        mems = self.stores.get(uid, [])
        if not mems:
            return []
        try:
            kw = {"validity_mode": self._validity} if self._validity else {}
            res = self.model.rerank(query, mems, top_k=K, **kw)
        except Exception as e:  # noqa: BLE001
            print(f"[{uid}] rerank fail: {type(e).__name__}: {str(e)[:120]}", flush=True)
            res = self.model.rerank(query, mems, top_k=K)
        out = []
        for r in res[:K]:
            txt = str(getattr(r, "text", "") or "")[:400]
            v = getattr(r, "validity", None)
            note = ""
            if v is not None:
                st = getattr(v, "status", ""); cn = getattr(v, "context_note", "")
                note = f" [validity: {st}{('; ' + str(cn)[:200]) if cn else ''}]"
            out.append(f"- {txt}{note}")
        return out

    def search_uncut(self, uid, query):
        mems = self.stores.get(uid, [])
        if not mems:
            return []
        try:
            kw = {"validity_mode": self._validity} if self._validity else {}
            res = self.model.rerank(query, mems, top_k=K, **kw)
        except Exception as e:  # noqa: BLE001
            print(f"[{uid}] rerank fail: {type(e).__name__}: {str(e)[:120]}", flush=True)
            res = self.model.rerank(query, mems, top_k=K)
        out = []
        for r in res[:K]:
            txt = str(getattr(r, "text", "") or "")
            v = getattr(r, "validity", None)
            note = ""
            if v is not None:
                st = getattr(v, "status", ""); cn = getattr(v, "context_note", "")
                note = f" [validity: {st}{('; ' + str(cn)[:200]) if cn else ''}]"
            out.append(f"- {txt}{note}")
        return out

    def search_valid_notes(self, uid, query):
        mems = self.stores.get(uid, [])
        if not mems:
            return []
        try:
            kw = {"validity_mode": self._validity} if self._validity else {}
            res = self.model.rerank(query, mems, top_k=K, **kw)
        except Exception as e:  # noqa: BLE001
            print(f"[{uid}] rerank fail: {type(e).__name__}: {str(e)[:120]}", flush=True)
            res = self.model.rerank(query, mems, top_k=K)
        out = []
        for r in res[:K]:
            txt = str(getattr(r, "text", "") or "")[:400]
            v = getattr(r, "validity", None)
            note = ""
            if v is not None:
                st = vget(v, "status"); cn = vget(v, "context_note")
                note = f" [validity: {st}{('; ' + str(cn)[:200]) if cn else ''}]"
            out.append(f"- {txt}{note}")
        return out

    def search_valid_notes_uncut(self, uid, query):
        mems = self.stores.get(uid, [])
        if not mems:
            return []
        try:
            kw = {"validity_mode": self._validity} if self._validity else {}
            res = self.model.rerank(query, mems, top_k=K, **kw)
        except Exception as e:  # noqa: BLE001
            print(f"[{uid}] rerank fail: {type(e).__name__}: {str(e)[:120]}", flush=True)
            res = self.model.rerank(query, mems, top_k=K)
        out = []
        for r in res[:K]:
            txt = str(getattr(r, "text", "") or "")
            v = getattr(r, "validity", None)
            note = ""
            if v is not None:
                st = vget(v, "status"); cn = vget(v, "context_note")
                note = f" [validity: {st}{('; ' + str(cn)[:200]) if cn else ''}]"
            out.append(f"- {txt}{note}")
        return out
