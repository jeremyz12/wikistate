# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""MemoryBank in the style of its paper (authors' re-implementation): retention R = exp(-dt / 365 days) times the cosine
similarity of OpenAI text-embedding-3-small vectors; a negative dt counts as 0.

First run: ``search`` / ``search_uncut`` take the first date in the question as the query date, which for 'before
YYYY-MM-DD' questions is the cut-off date.  Rerun: ``search_today`` / ``search_today_uncut`` take only '(Today is
YYYY-MM-DD.)' and otherwise the date of the last session (the rule the class describes).  ``search`` / ``search_today``
cut each item to 400 characters (as configured); the uncut methods are the main readings.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone

from ..common import K, _cos, _DenseBase, _embed, _q_date, to_dt

TODAY_RX = re.compile(r"Today is (\d{4})-(\d{2})-(\d{2})")


def today(question):
    """The date of '(Today is YYYY-MM-DD.)' in a question, or None."""
    m = TODAY_RX.search(str(question))
    return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)), tzinfo=timezone.utc) if m else None


class MemoryBankStyle(_DenseBase):
    """MemoryBank in its paper's style (AAAI 2024, arXiv 2305.10250; authors' re-implementation): Ebbinghaus forgetting, retention R = exp(-dt / S) with S fixed at
    365 days, dt = days from the session date to the query date; score = cosine similarity x R."""
    name = "memorybank_style"
    S_DAYS = 365.0

    def ingest(self, uid, sessions):
        self._index(uid, sessions)
        self.store_extra[uid] = {"memorybank_S_days": self.S_DAYS}

    def search(self, uid, query):
        import math
        st = self.stores[uid]
        qd = _q_date(query) or to_dt(st["sessions"][-1].get("date"))
        qe = _embed([query])[0]
        scored = []
        for i, (s, e) in enumerate(zip(st["sessions"], st["embs"])):
            dt = max(0.0, (qd - to_dt(s.get("date"))).total_seconds() / 86400.0)
            R = math.exp(-dt / self.S_DAYS)
            scored.append((_cos(qe, e) * R, i))
        scored.sort(reverse=True)
        return [f"- {st['paras'][i][:400]}" for _, i in scored[:K]]

    def search_uncut(self, uid, query):
        import math
        st = self.stores[uid]
        qd = _q_date(query) or to_dt(st["sessions"][-1].get("date"))
        qe = _embed([query])[0]
        scored = []
        for i, (s, e) in enumerate(zip(st["sessions"], st["embs"])):
            dt = max(0.0, (qd - to_dt(s.get("date"))).total_seconds() / 86400.0)
            R = math.exp(-dt / self.S_DAYS)
            scored.append((_cos(qe, e) * R, i))
        scored.sort(reverse=True)
        return [f"- {st['paras'][i]}" for _, i in scored[:K]]

    def search_today(self, uid, query):
        import math
        st = self.stores[uid]
        qd = today(query) or to_dt(st["sessions"][-1].get("date"))
        qe = _embed([query])[0]
        scored = []
        for i, (s, e) in enumerate(zip(st["sessions"], st["embs"])):
            dt = max(0.0, (qd - to_dt(s.get("date"))).total_seconds() / 86400.0)
            R = math.exp(-dt / self.S_DAYS)
            scored.append((_cos(qe, e) * R, i))
        scored.sort(reverse=True)
        return [f"- {st['paras'][i][:400]}" for _, i in scored[:K]]

    def search_today_uncut(self, uid, query):
        import math
        st = self.stores[uid]
        qd = today(query) or to_dt(st["sessions"][-1].get("date"))
        qe = _embed([query])[0]
        scored = []
        for i, (s, e) in enumerate(zip(st["sessions"], st["embs"])):
            dt = max(0.0, (qd - to_dt(s.get("date"))).total_seconds() / 86400.0)
            R = math.exp(-dt / self.S_DAYS)
            scored.append((_cos(qe, e) * R, i))
        scored.sort(reverse=True)
        return [f"- {st['paras'][i]}" for _, i in scored[:K]]
