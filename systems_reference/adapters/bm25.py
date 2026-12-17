# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""BM25 (rank-bm25 0.2.2, BM25Okapi with default parameters) over the session texts of a history.

First run: ``ingest`` / ``search`` tokenize with str.lower().split(), so punctuation sticks to words ('employer?').
Rerun: ``ingest_alnum`` / ``search_alnum`` tokenize with ``tok_alnum`` (every character that is not a lower-case letter or a
digit separates tokens; dates split into year, month and day).  ``search`` / ``search_alnum`` cut each item to 400
characters (as configured); ``search_uncut`` / ``search_alnum_uncut`` are the main readings.  No model, no network:
this module can be rerun exactly.
"""
from __future__ import annotations

import re

from ..common import sess_text_undated as sess_text

TOK_RX = r"[^a-z0-9]+"


def tok_alnum(t) -> list:
    """Tokenizer of the fixed adapter: every character that is not a lower-case letter or digit separates tokens."""
    return re.sub(TOK_RX, " ", str(t).lower()).split()


class Bm25System:
    """Lexical retrieval with rank_bm25 (BM25Okapi, default parameters); no LLM at ingestion."""
    name = "bm25"

    def __init__(self):
        from rank_bm25 import BM25Okapi
        self._cls = BM25Okapi
        self.stores: dict = {}

    def ingest(self, uid, sessions):
        docs = [sess_text(s) for s in sessions]
        toks = [d.lower().split() for d in docs]
        self.stores[uid] = (self._cls(toks), docs)

    def search(self, uid, query):
        st = self.stores.get(uid)
        if st is None:
            return []
        bm, docs = st
        import numpy as np
        scores = bm.get_scores(query.lower().split())
        idx = np.argsort(scores)[::-1][:10]
        return [f"- {docs[i][:400]}" for i in idx]

    def search_uncut(self, uid, query):
        st = self.stores.get(uid)
        if st is None:
            return []
        bm, docs = st
        import numpy as np
        scores = bm.get_scores(query.lower().split())
        idx = np.argsort(scores)[::-1][:10]
        return [f"- {docs[i]}" for i in idx]

    def ingest_alnum(self, uid, sessions):
        docs = [sess_text(s) for s in sessions]
        toks = [tok_alnum(d) for d in docs]
        self.stores[uid] = (self._cls(toks), docs)

    def search_alnum(self, uid, query):
        st = self.stores.get(uid)
        if st is None:
            return []
        bm, docs = st
        import numpy as np
        scores = bm.get_scores(tok_alnum(query))
        idx = np.argsort(scores)[::-1][:10]
        return [f"- {docs[i][:400]}" for i in idx]

    def search_alnum_uncut(self, uid, query):
        st = self.stores.get(uid)
        if st is None:
            return []
        bm, docs = st
        import numpy as np
        scores = bm.get_scores(tok_alnum(query))
        idx = np.argsort(scores)[::-1][:10]
        return [f"- {docs[i]}" for i in idx]
