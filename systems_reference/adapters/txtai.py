# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""txtai Embeddings (content=True, default local model all-MiniLM-L6-v2), one index per history.
``search`` cuts each item to 400 characters (as configured); ``search_uncut`` is the main reading."""
from __future__ import annotations

from ..common import sess_text_undated as sess_text


class TxtaiSystem:
    """txtai Embeddings (local all-MiniLM-L6-v2): flat retrieval over session texts, no LLM at ingestion."""
    name = "txtai"

    def __init__(self):
        from txtai import Embeddings
        self._E = Embeddings
        self.stores: dict = {}

    def ingest(self, uid, sessions):
        emb = self._E(content=True)
        emb.index([(i, sess_text(s), None) for i, s in enumerate(sessions)])
        self.stores[uid] = emb

    def search(self, uid, query):
        emb = self.stores.get(uid)
        if emb is None:
            return []
        return [f"- {r['text'][:400]}" for r in emb.search(query, limit=10)]

    def search_uncut(self, uid, query):
        emb = self.stores.get(uid)
        if emb is None:
            return []
        return [f"- {r['text']}" for r in emb.search(query, limit=10)]
