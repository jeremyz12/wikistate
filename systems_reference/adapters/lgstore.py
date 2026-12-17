# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""langgraph InMemoryStore with an OpenAI text-embedding-3-small index (dims 1536), one namespace per history.
``search`` cuts each item to 400 characters (as configured); ``search_uncut`` is the main reading."""
from __future__ import annotations

from ..common import sess_text_undated as sess_text


class LgStoreSystem:
    """langgraph InMemoryStore with an OpenAI text-embedding-3-small semantic index."""
    name = "lgstore"

    def __init__(self):
        from langgraph.store.memory import InMemoryStore
        from langchain_openai import OpenAIEmbeddings
        self.store = InMemoryStore(index={
            "embed": OpenAIEmbeddings(model="text-embedding-3-small"),
            "dims": 1536})

    def ingest(self, uid, sessions):
        for i, s in enumerate(sessions):
            self.store.put((uid, "sessions"), f"s{i}", {"text": sess_text(s)})

    def search(self, uid, query):
        hits = self.store.search((uid, "sessions"), query=query, limit=10)
        return [f"- {h.value['text'][:400]}" for h in hits]

    def search_uncut(self, uid, query):
        hits = self.store.search((uid, "sessions"), query=query, limit=10)
        return [f"- {h.value['text']}" for h in hits]
