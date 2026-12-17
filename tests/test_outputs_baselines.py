# -*- coding: utf-8 -*-
"""Zero-cost tests of the per-question rows in outputs/readers/ and outputs/systems/: every file holds the 120
questions of its volume, the numbers of correct answers equal outputs/index.json, the evaluation harness reads
the rows, and the tables of docs/DATASHEET.md (sections 7.1 to 7.3) give the numbers that the rows give.

    PYTHONDONTWRITEBYTECODE=1 python -m pytest tests/test_outputs_baselines.py -q -p no:cacheprovider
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

from wikistate import eval_wikistate as ev  # noqa: E402
from wikistate import loader  # noqa: E402

OUT = ROOT / "outputs"
SESSION_SYSTEMS = {"hipporag2", "amem", "bm25", "lgstore", "txtai", "memorybank_style", "convmemory_v3"}   # return whole sessions
FIXED = {"mem0", "engram_bt", "atma_style", "bm25", "memorybank_style", "convmemory_v3", "letta_fs"}       # rerun with a fixed adapter
READERS = {"outputs/readers/haiku_full_history_14K.jsonl": 54, "outputs/readers/haiku_full_history_42K.jsonl": 20,
           "outputs/readers/haiku_full_history_104K.jsonl": 9, "outputs/readers/question_blind_rule1_104K.jsonl": 50,
           "outputs/readers/question_blind_rule2_104K.jsonl": 50, "outputs/readers/question_blind_rule3_104K.jsonl": 53}


def _jsonl(p: Path) -> list:
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def _index() -> list:
    return json.loads((OUT / "index.json").read_text(encoding="utf-8"))["files"]


def _correct(rows: list) -> int:
    """As in the reported scores: a judge fallback row and a reader error count as wrong."""
    return sum(r["judge_correct"] is True and not r.get("judge_fallback") and not r.get("reader_error") for r in rows)


def _pct(k: int, n: int = 120) -> str:
    return f"{100 * k / n:.1f}"


def _by(index: list) -> dict:
    return {(x["system"], x["run"], x["reading"]): x for x in index if x["kind"] == "system"}


def test_index_lists_every_row_file():
    index = _index()
    listed = [x["path"] for x in index]
    on_disk = sorted(p.relative_to(ROOT).as_posix() for d in ("readers", "systems/first_run", "systems/rerun")
                     for p in (OUT / d).rglob("*.jsonl"))
    assert sorted(listed) == on_disk and len(listed) == len(set(listed)) == 54
    assert {x["path"]: x["correct"] for x in index if x["kind"] == "reader"} == READERS
    systems = [x for x in index if x["kind"] == "system"]
    assert len({x["system"] for x in systems}) == 13
    assert Counter((x["run"], x["reading"]) for x in systems) == {
        ("first_run", "as_configured"): 13, ("first_run", "uncut"): 7, ("first_run", "neutral_prompt"): 11,
        ("rerun", "as_configured"): 7, ("rerun", "uncut"): 3, ("rerun", "neutral_prompt"): 6, ("rerun", "unfixed_ranking"): 1}
    for x in systems:
        assert x["path"] == f"outputs/systems/{x['run']}/{x['system']}_{x['reading']}.jsonl"
        assert x["main_reading_of_the_system"] == (x["reading"] == ("uncut" if x["system"] in SESSION_SYSTEMS else "as_configured"))
        assert (x["run"] == "rerun") <= (x["system"] in FIXED)
        assert (x["reading"] == "uncut") <= (x["system"] in SESSION_SYSTEMS)
    # the rerun has the main reading of each of the seven systems with a fixed adapter
    assert {x["system"] for x in systems if x["run"] == "rerun" and x["main_reading_of_the_system"]} == FIXED


def test_rows_are_the_questions_of_the_release():
    questions = {v: {q["qid"]: q for q in loader.load_questions(volume=v)} for v in loader.VOLUMES}
    long_uids = {e["uid"] for e in loader.load_eval_corpus("104K")}
    for x in _index():
        rows = _jsonl(ROOT / x["path"])
        qs = {qid: q for qid, q in questions[x["volume"]].items() if q["uid"] in long_uids}     # the 120 questions of the 30 histories
        assert len(qs) == 120
        assert len(rows) == x["rows"] == 120 and {r["question_id"] for r in rows} == set(qs), x["path"]
        for r in rows:
            q = qs[r["question_id"]]
            assert r["uid"] == q["uid"] and r["uid"] in long_uids and r["question"] == q["question"], r["question_id"]
            assert r["gold_answer"] == q["gold"] and r["question_type"] == q["qtype"], r["question_id"]
            assert r["stub"] is False and isinstance(r["answer"], str) and isinstance(r["judge_correct"], bool)
        if x["kind"] == "system":
            assert x["volume"] == "104K"
            assert all((r["system"], r["run"], r["reading"]) == (x["system"], x["run"], x["reading"]) for r in rows), x["path"]
            pilot = [r for r in rows if r["pilot"]]
            assert len(pilot) == 20 and len({r["uid"] for r in pilot}) == 5, x["path"]
            # no retrieved context, no prompt text, no clock time
            assert not ({"memtext", "memories", "context", "prompt", "label", "started", "ended"} & set().union(*rows)), x["path"]
            # a neutral-prompt file says which retrieved items its reader read; no other file carries the field
            if x["reading"] == "neutral_prompt":
                assert x["items_of_reading"] in ("uncut", "as_configured"), x["path"]
                assert all(r["items_of_reading"] == x["items_of_reading"] for r in rows), x["path"]
            else:
                assert "items_of_reading" not in x and not any("items_of_reading" in r for r in rows), x["path"]
        else:
            assert all(r["set"] == x["volume"] and r["run"] == 1 and r["judged_text_kind"] == "full_response" for r in rows)


def test_correct_answers_equal_the_index_and_the_harness_reads_the_rows():
    questions = {v: {q["qid"]: q for q in loader.load_questions(volume=v)} for v in loader.VOLUMES}
    for x in _index():
        rows = _jsonl(ROOT / x["path"])
        k = _correct(rows)
        assert k == x["correct"] and x["accuracy_percent"] == round(100 * k / 120, 1), x["path"]
        # no reported row is a judge fallback or a reader error, so the archived verdicts give the same count
        assert not any(r.get("judge_fallback") or r.get("reader_error") for r in rows), x["path"]
        judged = ev.judge_rows(ev.load_preds(ROOT / x["path"]), questions[x["volume"]], "archived")
        assert len(judged) == 120 and sum(r["judge_correct"] is True for r in judged.values()) == k, x["path"]


def _table(section_start: str, section_end: str) -> list:
    ds = (ROOT / "docs" / "DATASHEET.md").read_text(encoding="utf-8")
    part = ds[ds.index(section_start):ds.index(section_end)]
    rows = [[c.strip() for c in line.strip().strip("|").split("|")] for line in part.splitlines() if line.startswith("|")]
    return [r for r in rows if not set("".join(r)) <= set("-: ")][1:]              # drop the header and the rule line


def test_table_of_section_7_1_follows_the_rows():
    table = {r[0]: r[1:] for r in _table("### 7.1 The reference design and plain readers", "### 7.2")}
    qvf = {(v, k): _correct(_jsonl(OUT / "qvf" / "rows" / f"qvf_{v}_run{k}.jsonl")) for v in loader.VOLUMES for k in (1, 2)}
    first = next(cells for name, cells in table.items() if name.startswith("Reference design of the paper"))
    second = next(cells for name, cells in table.items() if "second read of the same ledger" in name)
    haiku = next(cells for name, cells in table.items() if name.startswith("Claude Haiku 4.5 reads the full history"))
    rules = next(cells for name, cells in table.items() if name.startswith("Best question-blind rule"))
    for i, v in enumerate(("14K", "42K", "104K")):
        assert first[i].startswith(_pct(qvf[(v, 1)]) + " ["), v
        assert second[i] == _pct(qvf[(v, 2)]), v
        assert haiku[i].startswith(_pct(READERS[f"outputs/readers/haiku_full_history_{v}.jsonl"]) + " ["), v
    k = [READERS[f"outputs/readers/question_blind_rule{i}_104K.jsonl"] for i in (1, 2, 3)]
    assert rules[2] == f"{_pct(max(k))} ({_pct(k[0])} / {_pct(k[1])} / {_pct(k[2])})"


def test_table_of_section_7_2_follows_the_rows():
    by = _by(_index())
    names = {x["name"]: x["system"] for x in _index() if x["kind"] == "system"}
    table = _table("### 7.2 Thirteen memory systems and retrieval baselines", "### 7.3")
    assert len(table) == 13 and {r[0] for r in table} == set(names)
    reference_first_read = _correct(_jsonl(OUT / "qvf" / "rows" / "qvf_104K_run1.jsonl"))
    for name, rows_of, main, configured, neutral, minus in table:
        s = names[name]
        run = "rerun" if s in FIXED else "first_run"
        assert rows_of == ("rerun, fixed adapter" if s in FIXED else "first run"), name
        main_reading = "uncut" if s in SESSION_SYSTEMS else "as_configured"
        k = by[(s, run, main_reading)]["correct"]
        assert by[(s, run, main_reading)]["in_the_table_of_section_7_2"]
        assert main == f"{_pct(k)} ({k})", name
        assert configured == (_pct(by[(s, run, "as_configured")]["correct"]) if s in SESSION_SYSTEMS else ""), name
        assert neutral == (_pct(by[(s, run, "neutral_prompt")]["correct"]) if (s, run, "neutral_prompt") in by else "not re-read"), name
        assert minus.startswith(f"+{100 * (reference_first_read - k) / 120:.1f} ("), name


def test_table_of_section_7_3_follows_the_rows():
    by = _by(_index())
    names = {x["name"]: x["system"] for x in _index() if x["kind"] == "system"}
    ds = (ROOT / "docs" / "DATASHEET.md").read_text(encoding="utf-8")
    table = _table("### 7.3 Seven adapter defects", "* **No accuracy changed distinguishably**")
    assert len(table) == 7
    seen = set()
    for row in table:
        s = next(key for full, key in names.items() if full == row[0] or full.startswith(row[0] + " "))
        seen.add(s)
        main_reading = "uncut" if s in SESSION_SYSTEMS else "as_configured"
        k1, k2 = by[(s, "first_run", main_reading)]["correct"], by[(s, "rerun", main_reading)]["correct"]
        assert row[3] == f"{_pct(k1)} ({k1})" and row[4] == f"{_pct(k2)} ({k2})", row[0]
        a = {r["question_id"]: r["judge_correct"] for r in _jsonl(OUT / "systems" / "first_run" / f"{s}_{main_reading}.jsonl")}
        b = {r["question_id"]: r["judge_correct"] for r in _jsonl(OUT / "systems" / "rerun" / f"{s}_{main_reading}.jsonl")}
        wins, losses = sum(b[q] and not a[q] for q in a), sum(a[q] and not b[q] for q in a)
        diff = 100 * (k2 - k1) / 120
        assert row[5].startswith(f"{diff:+.1f}; {wins} / {losses};"), row[0]
    assert seen == FIXED
    # the unfixed ranking of the A-TMA-style system on the rewritten store has the accuracy of the first run
    assert by[("atma_style", "rerun", "unfixed_ranking")]["correct"] == by[("atma_style", "first_run", "as_configured")]["correct"] == 37
    assert "(30.8; 9 wins, 9 losses)" in " ".join(ds.split())
