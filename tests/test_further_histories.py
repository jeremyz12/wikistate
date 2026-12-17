# -*- coding: utf-8 -*-
"""Zero-cost tests of data/further_histories/: 84 further 104K histories in three files of 28.  The chains, the
announcing sessions and the question rows are those of the 14K volume, no history is in a long volume, every gold
can be recomputed, the evaluation copies are projections of the reference copies, no session is used twice within
a file, and the description of the folder states the counts that the files give.

    PYTHONDONTWRITEBYTECODE=1 python -m pytest tests/test_further_histories.py -q -p no:cacheprovider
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

FH = ROOT / "data" / "further_histories"
PARTS = (1, 2, 3)


def _json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def _jsonl(p: Path) -> list:
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def _ref(k: int) -> list:
    return _json(FH / "reference" / f"corpus_104K_further_p{k}.json")


def _eval(k: int) -> list:
    return _json(FH / "eval" / f"corpus_104K_further_p{k}.eval.json")


def _q(k: int) -> list:
    return _jsonl(FH / "reference" / f"questions_104K_further_p{k}.jsonl")


def _qe(k: int) -> list:
    return _jsonl(FH / "eval" / f"questions_104K_further_p{k}.eval.jsonl")


def _announcing(entry: dict) -> dict:
    return {s["chain_index"]: s for s in entry["sessions"] if s.get("chain_index") is not None}


def test_three_files_of_28_histories_that_are_in_no_long_volume():
    uids = []
    for k in PARTS:
        ref = _ref(k)
        assert len(ref) == 28 and len(_q(k)) == 112
        uids += [e["uid"] for e in ref]
    assert len(uids) == len(set(uids)) == 84
    assert not any(re.search(r"-Q\d", u) for u in uids)
    short = {e["uid"] for e in loader.load_corpus(volume="14K")}
    long_42, long_104 = ({e["uid"] for e in loader.load_corpus(volume=v)} for v in ("42K", "104K"))
    assert set(uids) <= short and long_42 == long_104 and not set(uids) & long_104
    assert Counter(loader.slot_of(u) for u in uids) == Counter(e["slot"] for k in PARTS for e in _ref(k))


def test_chains_and_question_rows_are_those_of_the_14K_volume():
    short = {e["uid"]: e for e in loader.load_corpus(volume="14K")}
    rows = {q["qid"]: q for q in loader.load_questions(volume="14K")}
    states = 0
    for k in PARTS:
        ref, qs = _ref(k), _q(k)
        assert all(e["chain"] == short[e["uid"]]["chain"] for e in ref)
        assert all(rows[q["qid"]] == q for q in qs)
        assert Counter(q["uid"] for q in qs) == {e["uid"]: 4 for e in ref}
        assert all(Counter(q["qtype"] for q in qs if q["uid"] == e["uid"]) == {"change_count": 1, "count_before": 1, "longest_tenure": 1, "first_vs_last": 1}
                   for e in ref)
        # the announcing sessions (date and turns) are those of the 14K volume
        for e in ref:
            assert _announcing(e) == _announcing(short[e["uid"]])
            states += len(_announcing(e))
    assert states == 311


def test_every_gold_is_recomputed_from_its_chain():
    for k in PARTS:
        res = loader.check_golds(_ref(k), _q(k))
        assert res["ok"] == res["total"] == 112 and res["mismatches"] == []


def test_evaluation_copies_are_projections_without_chain_and_gold():
    for k in PARTS:
        ref, ev, qs, qe = _ref(k), _eval(k), _q(k), _qe(k)
        assert [e["uid"] for e in ev] == [e["uid"] for e in ref]
        for r, e in zip(ref, ev):
            assert set(e) == {"uid", "type", "slot", "attribution", "sessions"} and "chain" not in e
            assert e == loader.eval_projection(r)
            assert all(set(s) == {"date", "turns"} for s in e["sessions"])
            assert "[QID withheld]" in e["attribution"] and not re.search(r"Q\d", e["attribution"])
        assert qe == [{key: q[key] for key in ("uid", "qid", "qtype", "question")} for q in qs]


def test_sessions_and_the_counts_of_the_description():
    sessions = turns = states = 0
    per_history = []
    for k in PARTS:
        used = Counter()
        for e in _ref(k):
            n = len(e["sessions"])
            per_history.append(n)
            sessions += n
            turns += sum(len(s["turns"]) for s in e["sessions"])
            states += len(e["chain"])
            assert all(len(s["turns"]) == 5 for s in e["sessions"])
            assert sum(s.get("chain_index") is not None for s in e["sessions"]) == len(e["chain"])
            assert sorted(s["chain_index"] for s in e["sessions"] if s.get("chain_index") is not None) == list(range(len(e["chain"])))
            used.update(json.dumps(s["turns"], ensure_ascii=False, sort_keys=True) for s in e["sessions"] if s.get("chain_index") is None)
        # within one file no session is used twice
        assert max(used.values()) == 1
    facts = _json(FH / "reference" / "facts.json")
    assert (facts["histories"], facts["questions"], facts["sessions"], facts["turns"], facts["states"]) == (84, 336, sessions, turns, states)
    assert facts["sessions_per_history"]["min"] == min(per_history) and facts["sessions_per_history"]["max"] == max(per_history)
    edited = set(facts["second_cleaning_step"]["histories_edited"])
    assert len(edited) == 17 and edited <= {e["uid"] for k in PARTS for e in _ref(k)}
    text = " ".join((FH / "README.md").read_text(encoding="utf-8").split())
    for needle in ("84", "336", f"{sessions:,}", f"{turns:,}", f"{states:,}", "not part of the three volumes", "no memory system was run"):
        assert needle in text, needle
    sheet = " ".join((ROOT / "docs" / "DATASHEET.md").read_text(encoding="utf-8").split())
    assert "### 3.6 Further histories at 104K" in sheet and f"{sessions:,} sessions" in sheet
