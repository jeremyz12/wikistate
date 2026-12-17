# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""A-TMA in the style of its paper (authors' re-implementation; the extraction prompt is the authors'): one Claude Haiku 4.5
state extraction per session, records of a slot marked active / superseded by date, OpenAI text-embedding-3-small vectors.

First run: ``search`` gives a keyword bonus when the slot name or any part of it is a SUBSTRING of the question ('time'
in 'times', 'day' in 'today').  Rerun: ``search_whole_word`` requires whole words (``slot_kw``).  The rerun rebuilt the store
with the original ``ingest`` and read it with both methods: ``search_whole_word`` is the main reading, ``search`` on the
same new store gave the shipped 'unfixed ranking' rows.
"""
from __future__ import annotations

import re

from ..common import K, _cos, _DenseBase, _embed, _haiku_json, norm_date, sess_text

_STATE_EXTRACT = (
    "Extract the user's OWN standing states declared in this chat session as a JSON array of "
    "{\"slot\": ..., \"value\": ..., \"date\": \"YYYY-MM-DD or YYYY-MM or YYYY\"}. "
    "slot is a short normalized attribute name (employer, position, team, residence, diet, ...); "
    "value is the value only; date is the date the state was stated or started (use the session date "
    "if the text gives no other date). Skip plans, hypotheticals, other people's states and mere "
    "re-mentions. Output ONLY the JSON array.\n\n")


def whole_word(s: str, ql: str) -> bool:
    """True when s occurs in ql as a whole word (no letter or digit before or after it)."""
    return bool(s) and re.search(r"(?<![a-z0-9])" + re.escape(s) + r"(?![a-z0-9])", ql) is not None


def slot_kw(slot: str, ql: str) -> bool:
    """Fixed keyword rule: the slot name, or one of its underscore-separated parts, occurs in the lower-cased question as a whole word."""
    slot = str(slot)
    return whole_word(slot, ql) or any(whole_word(w, ql) for w in slot.split("_"))


class ATMAStyle(_DenseBase):
    """A-TMA in its paper's style (arXiv 2607.01935, section 4.3; authors' re-implementation with the authors' prompt): at writing, every record of a slot is
    marked active or superseded by date and linked to its successor; at reading, records are ranked by a slot-keyword bonus plus
    cosine similarity, and each goes to the reader with a current / historical label."""
    name = "atma_style"

    def ingest(self, uid, sessions):
        recs = []
        for i, s in enumerate(sessions):
            units = _haiku_json(self.client, _STATE_EXTRACT + sess_text(s))
            for u in units:
                if isinstance(u, dict) and u.get("slot") and u.get("value"):
                    recs.append({"id": f"r{len(recs) + 1}", "slot": str(u["slot"]).strip().lower(),
                                 "value": str(u["value"]).strip(),
                                 "date": norm_date(str(u.get("date") or s.get("date") or ""))})
        by_slot = {}
        for r in recs:
            by_slot.setdefault(r["slot"], []).append(r)
        for slot, rs in by_slot.items():
            rs.sort(key=lambda r: r["date"])
            for j, r in enumerate(rs):
                r["status"] = "active" if j == len(rs) - 1 else "superseded"
                r["superseded_by"] = rs[j + 1]["id"] if j + 1 < len(rs) else ""
        self.stores[uid] = {"recs": recs, "embs": _embed([f"{r['slot']}: {r['value']}" for r in recs]) if recs else []}
        self.store_extra[uid] = {"atma_records": len(recs)}

    def search(self, uid, query):
        st = self.stores[uid]
        if not st["recs"]:
            return []
        qe = _embed([query])[0]
        ql = query.lower()
        scored = []
        for r, e in zip(st["recs"], st["embs"]):
            kw = 1.0 if r["slot"] in ql or any(w in ql for w in r["slot"].split("_")) else 0.0
            scored.append((kw + _cos(qe, e), r))
        scored.sort(key=lambda x: -x[0])
        picked = sorted((r for _, r in scored[:K]), key=lambda r: r["date"])
        out = []
        for r in picked:
            lab = "current" if r["status"] == "active" else "historical"
            link = f", superseded by {r['superseded_by']}" if r["superseded_by"] else ""
            out.append(f"- [{lab}] {r['date']} | {r['slot']}: {r['value']} ({r['id']}{link})")
        return out

    def search_whole_word(self, uid, query):
        st = self.stores[uid]
        if not st["recs"]:
            return []
        qe = _embed([query])[0]
        ql = query.lower()
        scored = []
        for r, e in zip(st["recs"], st["embs"]):
            kw = 1.0 if slot_kw(r["slot"], ql) else 0.0
            scored.append((kw + _cos(qe, e), r))
        scored.sort(key=lambda x: -x[0])
        picked = sorted((r for _, r in scored[:K]), key=lambda r: r["date"])
        out = []
        for r in picked:
            lab = "current" if r["status"] == "active" else "historical"
            link = f", superseded by {r['superseded_by']}" if r["superseded_by"] else ""
            out.append(f"- [{lab}] {r['date']} | {r['slot']}: {r['value']} ({r['id']}{link})")
        return out
