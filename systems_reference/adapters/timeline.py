# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""Timeline in the style of TReMu (authors' re-implementation): one dated memo line per session (Claude Haiku 4.5,
max_tokens 200, temperature 0); search returns the whole timeline, each line cut to 300 characters."""
from __future__ import annotations

import time

from ..common import READER_MODEL, anthropic


class TimelineSystem:
    """Timeline in the style of TReMu (authors' re-implementation): one dated memo line per session that Claude Haiku 4.5 writes; no retrieval, the whole timeline goes to the reader (each line cut to 300 characters)."""
    name = "timeline"

    def __init__(self):
        self.client = anthropic.Anthropic()
        self.stores: dict = {}

    def ingest(self, uid, sessions):
        lines = []
        for s in sessions:
            text = "\n".join(str(t)[:400] for t in s.get("turns", [])[:6])
            for attempt in range(3):
                try:
                    r = self.client.messages.create(
                        model=READER_MODEL, max_tokens=200, temperature=0.0,
                        messages=[{"role": "user", "content":
                                   "Write ONE timeline memo line for this chat "
                                   "session: '[date] what happened / what "
                                   "changed for the user'. Use the session "
                                   f"date {s.get('date','?')} unless the text "
                                   "states another date.\n\n" + text}])
                    lines.append("".join(b.text for b in r.content
                                         if b.type == "text").strip())
                    break
                except Exception:  # noqa: BLE001
                    time.sleep(3)
        self.stores[uid] = lines

    def search(self, uid, query):
        return [f"- {ln[:300]}" for ln in self.stores.get(uid, [])]
