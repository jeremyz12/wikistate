# -*- coding: utf-8 -*-
"""Zero-cost tests of the value-on-date questions (data/value_on_date/), the rows of their first runs
(outputs/value_on_date/rows/) and the rule of the deterministic scorer for them (wikistate/match.py).

The evaluation copies are projections of the reference copies, every gold is recomputed from the chains, the labels
and the counts of data/value_on_date/README.md hold, the rows answer the questions of the folder with the numbers of
correct answers that the documents give, and the agreement of the scorer with the archived judge is the one that
wikistate/README.md reports (on the evaluation half of tests/test_match_scorer.py, on which the rule was not written).

    PYTHONDONTWRITEBYTECODE=1 python -m pytest tests/test_value_on_date.py -q -p no:cacheprovider
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from wikistate import eval_wikistate as ev  # noqa: E402
from wikistate import loader  # noqa: E402
from wikistate import match  # noqa: E402

VOD = ROOT / "data" / "value_on_date"
ROWS = ROOT / "outputs" / "value_on_date" / "rows"
SETS = {"core": ("questions_104K_value_on_date", "data/reference/corpus_104K.json", 120),
        "held_out": ("questions_104K_held_out_value_on_date", "data/held_out_histories/reference/corpus_104K_held_out.json", 150)}
TEMPLATE = ("(Today is {today}.) What {slot} did I have on {date}? (A change takes effect on the day it happened, which is the "
            "date of the conversation in which it is mentioned unless that conversation says otherwise, and lasts until a later "
            "change to a different value. If this is not stated, answer \"not stated\".)")
FACTS = {"core": {"pos": {"MID_FIRST": 30, "MID_INNER": 60, "POST": 30}, "slot": {"employer": 29, "position": 60, "team": 27, "residence": 4},
                  "later": 90, "risk": 9},
         "held_out": {"pos": {"MID_FIRST": 30, "MID_INNER": 90, "POST": 30}, "slot": {"employer": 30, "position": 65, "team": 52, "residence": 3},
                      "later": 120, "risk": 13}}
# row file -> (questions, set field, judged text, correct answers by the archived judge)
FILES = {"qvf_104K_value_on_date_run1.jsonl": ("core", "104K", "answer_line", 109),
         "haiku_full_history_104K_value_on_date.jsonl": ("core", "104K", "full_response", 17),
         "question_blind_rule3_104K_value_on_date.jsonl": ("core", "104K", "full_response", 59),
         "haiku_full_history_42K_value_on_date.jsonl": ("core", "42K", "full_response", 36),
         "haiku_full_history_14K_value_on_date.jsonl": ("core", "14K", "full_response", 63),
         "qvf_104K_held_out_value_on_date_run1.jsonl": ("held_out", "104K_held_out", "answer_line", 140),
         "haiku_full_history_104K_held_out_value_on_date.jsonl": ("held_out", "104K_held_out", "full_response", 26)}
DROPPED = {"arm", "line", "stage", "version", "started", "ended", "input_chars", "judged_text", "data_file", "reader_call"}
# (rows, agreements, false accepts, false rejects) of wikistate/README.md
AGREEMENT = {"evaluation_half": (447, 445, 1, 1), "written_on": (453, 448, 0, 5), "all": (900, 893, 1, 6)}


def _jsonl(p: Path) -> list:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def _questions(key: str) -> dict:
    return {q["qid"]: q for q in _jsonl(VOD / "reference" / (SETS[key][0] + ".jsonl"))}


def _chains() -> dict:
    out = {}
    for _, corpus, _ in SETS.values():
        out.update({e["uid"]: e for e in loader.load_corpus(ROOT / corpus)})
    return out


def _evaluation_half() -> set:
    spec = importlib.util.spec_from_file_location("_test_match_scorer_for_vod", ROOT / "tests" / "test_match_scorer.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return set(m.EVALUATION_HALF)


def _correct(r: dict) -> bool:
    return r["judge_correct"] is True and not r.get("judge_fallback") and not r.get("reader_error")


def test_evaluation_copies_are_projections():
    for key, (stem, _, n) in SETS.items():
        ref = _jsonl(VOD / "reference" / (stem + ".jsonl"))
        evq = _jsonl(VOD / "eval" / (stem + ".eval.jsonl"))
        assert len(ref) == len(evq) == n == len({q["qid"] for q in ref})
        assert [{k: q[k] for k in ("uid", "qid", "qtype", "question")} for q in ref] == evq
        assert all(set(q) == {"uid", "qid", "qtype", "question"} for q in evq)


def test_golds_labels_and_counts():
    chains = _chains()
    for key, (stem, corpus, n) in SETS.items():
        qs = list(_questions(key).values())
        uids = {e["uid"] for e in loader.load_corpus(ROOT / corpus)}
        assert {q["uid"] for q in qs} == uids and len(uids) == 30
        for q in qs:
            e = chains[q["uid"]]
            ch = e["chain"]
            i = q["state_index"]
            assert q["qtype"] == "value_on_date" and q["qid"] == f"{q['uid']}_vod_s{i}"
            assert q["n_states"] == len(ch) and q["slot"] == e["slot"]
            starts = [c["date"] for c in ch]
            last = max(k for k, d in enumerate(starts) if d <= q["reference_date"])
            assert last == i and q["gold"] == ch[i]["value"] != "not stated"
            assert q["later_state_exists"] == (i + 1 < len(ch))
            pos = "MID_FIRST" if i == 0 else ("POST" if i == len(ch) - 1 else "MID_INNER")
            assert q["pos"] == pos
            assert q["today"] >= max(s["date"] for s in e["sessions"]) and q["today"] >= q["reference_date"]
            assert q["question"] == TEMPLATE.format(today=q["today"], slot=q["slot"], date=q["reference_date"])
            assert q["exclude"] == []
        # one question per chain state
        assert sorted((q["uid"], q["state_index"]) for q in qs) == sorted((u, i) for u in uids for i in range(len(chains[u]["chain"])))
        f = FACTS[key]
        assert Counter(q["pos"] for q in qs) == f["pos"] and Counter(q["slot"] for q in qs) == f["slot"]
        assert sum(q["later_state_exists"] for q in qs) == f["later"] and sum(q["synthetic_day_risk"] for q in qs) == f["risk"]


def test_synthetic_day_risk_follows_the_date_precision_files():
    """True when the asked date falls in the year (or month) of the start of the asked state or of the next state, and
    Wikidata gives that start only to the year (or month): the day of that start is synthetic, so the gold depends on it."""
    prec = {"core": {(u, x["chain_index"]): x["precision_in_wikidata"]
                     for u, xs in json.loads((ROOT / "data/reference/chain_date_precision.json").read_text(encoding="utf-8"))["entries"].items()
                     for x in xs},
            "held_out": {(u, x["chain_index"]): x["precision_in_wikidata"]
                         for u, xs in json.loads((ROOT / "data/held_out_histories/reference/facts.json").read_text(encoding="utf-8"))
                         ["chain_start_dates_with_a_synthetic_day"]["entries"].items() for x in xs}}
    chains = _chains()
    for key in SETS:
        for q in _questions(key).values():
            ch = chains[q["uid"]]["chain"]
            risk = False
            for k in (q["state_index"], q["state_index"] + 1):
                p = prec[key].get((q["uid"], k)) if k < len(ch) else None
                if p in ("year", "month"):
                    n = 4 if p == "year" else 7
                    risk |= q["reference_date"][:n] == ch[k]["date"][:n]
                else:
                    assert p is None, p
            assert q["synthetic_day_risk"] == risk, q["qid"]


def test_core_questions_come_from_evidence_only_items():
    items = {x["id"]: x for x in _jsonl(ROOT / "data/evidence_only/reference/items.jsonl")}
    for q in _questions("core").values():
        m = re.match(r"evidence-only item (ge-\d+) \(block A_base_P1, qtype VA\), two mechanical replacements$", q["source"])
        assert m, q["qid"]
        it = items[m.group(1)]
        assert (it["uid"], it["block"], it["qtype"], it["pos"], it["reference_date"], it["today"], it["gold"]) == \
               (q["uid"], "A_base_P1", "VA", q["pos"], q["reference_date"], q["today"], q["gold"])
        assert it["question"].replace("the note's date unless the note says otherwise",
                                      "the date of the conversation in which it is mentioned unless that conversation says otherwise"
                                      ).replace("If the notes do not say", "If this is not stated") == q["question"]


def test_rows_answer_the_questions_of_the_folder():
    on_disk = sorted(p.name for p in ROWS.glob("*.jsonl"))
    assert on_disk == sorted(FILES)
    for name, (key, set_name, kind, correct) in FILES.items():
        qs = _questions(key)
        rows = _jsonl(ROWS / name)
        assert len(rows) == len(qs) and {r["question_id"] for r in rows} == set(qs), name
        for r in rows:
            q = qs[r["question_id"]]
            assert (r["uid"], r["question"], r["gold_answer"], r["question_type"]) == (q["uid"], q["question"], q["gold"], q["qtype"])
            assert r["set"] == set_name and r["stub"] is False and r["judged_text_kind"] == kind and r["run"] == 1
            assert r["reader_model"] == "claude-haiku-4-5" and r["reader_max_tokens"] == 800 and r["judge_model"] == "claude-opus-5"
            assert isinstance(r["answer"], str) and isinstance(r["judge_correct"], bool) and not (DROPPED & set(r)), name
            assert r["pos"] == q["pos"] and r["slot"] == q["slot"]
        assert not any(r.get("judge_fallback") or r.get("reader_error") for r in rows), name
        assert sum(_correct(r) for r in rows) == correct, name
        judged = ev.judge_rows(ev.load_preds(ROWS / name), qs, "archived")
        assert sum(x["judge_correct"] is True for x in judged.values()) == correct, name


def test_scorer_rule_on_invented_answers():
    chain = ["member of the 49th Parliament of the United Kingdom", "member of the 50th Parliament of the United Kingdom",
             "member of the House of Lords"]
    gold = chain[1]

    def s(answer):
        return match.score("value_on_date", gold, answer, chain)[0]

    assert "value_on_date" in match.SCORED_TYPES and "value_on_date" not in match.QTYPES
    assert s("member of the 50th Parliament of the United Kingdom")
    assert s("You were first a member of the 49th Parliament of the United Kingdom, and on that date you were a "
             "**member of the 50th Parliament of the United Kingdom**.")                       # last bold value
    assert not s("On that date: **member of the 49th Parliament of the United Kingdom** (later the 50th).")
    assert s("You joined the 49th Parliament in 1983 ... so on that date you were a member of the 50th Parliament of the "
             "United Kingdom.")                                                                  # last value named
    assert not s("not stated")
    assert not s("I cannot determine this; you mentioned the member of the 50th Parliament of the United Kingdom.")
    assert not s("Member of Parliament (50th)")                                                  # other wording: not named
    assert not s("**not stated**")
    assert s("**Answer:** member of the 50th Parliament of the United Kingdom")


def test_agreement_with_the_archived_judge_as_documented():
    half = _evaluation_half()
    chains = {u: [c["value"] for c in e["chain"]] for u, e in _chains().items()}
    mech = loader.import_script("mech_consistency_check").mech_extract
    got = {k: [0, 0, 0, 0] for k in AGREEMENT}
    for name in FILES:
        for r in _jsonl(ROWS / name):
            v = match.score(r["question_type"], r["gold_answer"], r.get("answer") or "", chains[r["uid"]], mech)[0]
            j = _correct(r)
            for k in ("all", "evaluation_half" if r["uid"] in half else "written_on"):
                g = got[k]
                g[0] += 1
                g[1] += v == j
                g[2] += v and not j
                g[3] += j and not v
    assert {k: tuple(v) for k, v in got.items()} == AGREEMENT


def test_harness_scores_the_type_with_the_corpus(capsys):
    rc = ev.main(["--questions", str(VOD / "reference" / "questions_104K_value_on_date.jsonl"), "--corpus",
                  str(ROOT / "data/reference/corpus_104K.json"), "--pred", str(ROWS / "qvf_104K_value_on_date_run1.jsonl"),
                  "--judge", "match"])
    out = capsys.readouterr().out
    assert rc == 0 and "| all | 120 | 90.0 |" in out and "unjudged rows: 0" in out


def test_documents_state_the_numbers():
    readme = " ".join((VOD / "README.md").read_text(encoding="utf-8").split())
    for needle in ("109 of 120 (90.8%)", "17 of 120 (14.2%)", "59 of 120 (49.2%)", "36 of 120 (30.0%)", "63 of 120 (52.5%)",
                   "140 of 150 (93.3%)", "26 of 150 (17.3%)", "+76.7 points", "+76.0"):
        assert needle in readme, needle
    ws = " ".join((ROOT / "wikistate" / "README.md").read_text(encoding="utf-8").split())
    rows, agree, fa, fr = AGREEMENT["evaluation_half"]
    assert f"scored once on the {rows} rows of the evaluation half: {agree} agreements" in ws
    results = (ROOT / "RESULTS.md").read_text(encoding="utf-8")
    assert "## Value-on-date questions" in results
    for name in FILES:
        assert f"`outputs/value_on_date/rows/{name}`" in results, name
