# -*- coding: utf-8 -*-
"""Zero-cost tests of the recent-dates subset (data/reference/recent_subset_104K.json): the subset, its counts and the
counts of the other cut-offs are recomputed from the session dates of the three 104K reference sets, and the
statements of README.md and docs/DATASHEET.md hold.

    PYTHONDONTWRITEBYTECODE=1 python -m pytest tests/test_recent_subset.py -q -p no:cacheprovider
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from wikistate import loader  # noqa: E402

SUBSET = ROOT / "data" / "reference" / "recent_subset_104K.json"
SETS = {"core": ["data/reference/corpus_104K.json"],
        "long_extension": [f"data/further_histories/reference/corpus_104K_further_p{k}.json" for k in (1, 2, 3)],
        "held_out": ["data/held_out_histories/reference/corpus_104K_held_out.json"]}
QUESTIONS = {"core": ["data/reference/questions_104K.jsonl"],
             "long_extension": [f"data/further_histories/reference/questions_104K_further_p{k}.jsonl" for k in (1, 2, 3)],
             "held_out": ["data/held_out_histories/reference/questions_104K_held_out.jsonl"]}


def _entries() -> dict:
    return {k: [e for rel in v for e in loader.load_corpus(ROOT / rel)] for k, v in SETS.items()}


def _subset(entries: dict, cut: str) -> dict:
    return {k: sorted(e["uid"] for e in es if min(s["date"] for s in e["sessions"]) >= cut) for k, es in entries.items()}


def test_subset_is_recomputed_from_the_session_dates():
    d = json.loads(SUBSET.read_text(encoding="utf-8"))
    assert d["cut_off"] == "1990-01-01" and d["sources"] == SETS
    entries = _entries()
    assert {k: len(v) for k, v in entries.items()} == {"core": 30, "long_extension": 84, "held_out": 30}
    assert all(re.fullmatch(r"\d{4}-\d\d-\d\d", s["date"]) for es in entries.values() for e in es for s in e["sessions"])
    sub = _subset(entries, d["cut_off"])
    assert {k: sorted(v) for k, v in d["uids"].items()} == sub
    assert {k: len(v) for k, v in sub.items()} == {"core": 12, "long_extension": 44, "held_out": 8}
    c = d["counts"]
    assert c["histories"] == {"core": 12, "long_extension": 44, "held_out": 8, "all": 64}
    for cut, want in (("1970-01-01", d["other_cut_offs_histories"]["1970"]), ("2000-01-01", d["other_cut_offs_histories"]["2000"])):
        got = {k: len(v) for k, v in _subset(entries, cut).items()}
        got["all"] = sum(got.values())
        assert got == want, cut
    assert d["other_cut_offs_histories"]["1970"]["all"] == 92 and d["other_cut_offs_histories"]["2000"]["all"] == 48


def test_questions_slots_and_old_sessions():
    d = json.loads(SUBSET.read_text(encoding="utf-8"))
    recent = {u for v in d["uids"].values() for u in v}
    qs = [q for v in QUESTIONS.values() for rel in v for q in loader.load_questions(ROOT / rel)]
    mine = [q for q in qs if q["uid"] in recent]
    assert len(qs) == 576 and len(mine) == 256 == d["counts"]["questions"]["all"]
    assert Counter(q["qtype"] for q in mine) == {t: 64 for t in loader.QTYPES} == d["counts"]["questions_by_type"]
    entries = [e for es in _entries().values() for e in es]
    slots_in = Counter(e["slot"] for e in entries if e["uid"] in recent)
    slots_out = Counter(e["slot"] for e in entries if e["uid"] not in recent)
    assert slots_in == {"employer": 34, "team": 25, "position": 4, "residence": 1} == d["counts"]["histories_by_slot"]
    assert slots_out == {"employer": 18, "team": 10, "position": 41, "residence": 11}
    dates = [(e["uid"], s["date"]) for e in entries for s in e["sessions"]]
    old = [(u, x) for u, x in dates if x < "1900-01-01"]
    assert (len(dates), len(old), len({u for u, _ in old})) == (49219, 11700, 35)
    assert not any(u in recent for u, _ in old)
    others = sum(1 for u, _ in dates if u not in recent)
    assert others == 27337 and f"{100 * len(old) / others:.1f}" == "42.8" and f"{100 * len(old) / len(dates):.1f}" == "23.8"


def test_documents_state_the_subset():
    readme = " ".join((ROOT / "README.md").read_text(encoding="utf-8").split())
    for needle in ("**Recent-dates subset.** `data/reference/recent_subset_104K.json` lists the 64 of the 144 histories",
                   "(42.8% of their sessions)", "34 employer, 25 team, 4 position and 1 residence history, against 18, 10, 41 and 11"):
        assert needle in readme, needle
    ds = " ".join((ROOT / "docs" / "DATASHEET.md").read_text(encoding="utf-8").split())
    assert "Nearly a quarter of the sessions at 104K (11,700 of 49,219, 23.8%) are dated before 1900" in ds
    results = (ROOT / "RESULTS.md").read_text(encoding="utf-8")
    assert "## Recent-dates subset (104K)" in results
    assert "The 64 histories of `data/reference/recent_subset_104K.json`" in " ".join(results.split())
