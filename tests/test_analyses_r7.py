# -*- coding: utf-8 -*-
"""Zero-cost tests of two analyses added after the reported runs: the comparison of hard negatives against length
(outputs/analyses/hard_negatives/) and the model-assisted check of the store audit
(outputs/systems/audit/model_assisted_check_240.jsonl).

The rows answer the questions of the core set at 104K with the numbers of the documents, every removed line stands
where the list says in the 104K reference corpus, and every row of the check belongs to a wrong answer of the shipped
audit and read the shipped reader input of that answer.

    PYTHONDONTWRITEBYTECODE=1 python -m pytest tests/test_analyses_r7.py -q -p no:cacheprovider
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from wikistate import eval_wikistate as ev  # noqa: E402
from wikistate import loader  # noqa: E402

HN = ROOT / "outputs" / "analyses" / "hard_negatives"
# row file -> (condition, correct by the archived judge, rows whose verdict came from the judge's cache of the trial)
HN_FILES = {"haiku_full_history_104K_unchanged.jsonl": ("unchanged", 11, 20),
            "haiku_full_history_104K_no_hard_negatives.jsonl": ("all_hard_negatives_removed", 19, 20),
            "haiku_full_history_104K_hard_negatives_at_14K_count.jsonl": ("hard_negatives_cut_to_the_14K_count", 19, 19)}
DROPPED = {"arm", "arm_text", "line", "stage", "version", "started", "ended", "input_chars", "data_file", "data_sha256", "reader_call"}
CHECK = ROOT / "outputs" / "systems" / "audit" / "model_assisted_check_240.jsonl"


def _jsonl(p: Path) -> list:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def _correct(r: dict) -> bool:
    return r["judge_correct"] is True and not r.get("judge_fallback") and not r.get("reader_error")


def test_hard_negative_rows():
    qs = {q["qid"]: q for q in loader.load_questions(volume="104K")}
    assert sorted(p.name for p in (HN / "rows").glob("*.jsonl")) == sorted(HN_FILES)
    for name, (cond, correct, cached) in HN_FILES.items():
        rows = _jsonl(HN / "rows" / name)
        assert len(rows) == 120 and {r["question_id"] for r in rows} == set(qs), name
        for r in rows:
            q = qs[r["question_id"]]
            assert (r["uid"], r["question"], r["gold_answer"], r["question_type"]) == (q["uid"], q["question"], q["gold"], q["qtype"])
            assert r["condition"] == cond and r["stub"] is False and not (DROPPED & set(r))
            assert r["reader_model"] == "claude-haiku-4-5" and r["reader_max_tokens"] == 800 and r["tail_guard"] == 400000
        assert not any(r.get("judge_fallback") or r.get("reader_error") for r in rows), name
        assert sum(_correct(r) for r in rows) == correct, name
        assert sum("judge_api_calls" not in r for r in rows) == cached, name
        judged = ev.judge_rows(ev.load_preds(HN / "rows" / name), qs, "archived")
        assert sum(x["judge_correct"] is True for x in judged.values()) == correct, name
    plain14 = _jsonl(ROOT / "outputs/readers/haiku_full_history_14K.jsonl")
    assert sum(_correct(r) for r in plain14) == 54


def test_removed_lines_stand_where_the_list_says():
    corpus = {e["uid"]: e for e in loader.load_corpus(volume="104K")}
    rows = _jsonl(HN / "removed_lines.jsonl")
    assert Counter(r["condition"] for r in rows) == {"all_hard_negatives_removed": 2403, "hard_negatives_cut_to_the_14K_count": 1803}
    for r in rows:
        content = loader.decode_turn(corpus[r["uid"]]["sessions"][r["session_index"]]["turns"][r["turn_index"]])[1]
        line = content[r["char_start"]:r["char_start"] + r["chars"]]
        assert len(line) == r["chars"] and hashlib.sha1(line.encode("utf-8")).hexdigest() == r["line_sha1"]
    key = lambda r: (r["uid"], r["session_index"], r["turn_index"], r["char_start"])  # noqa: E731
    every = {key(r): r for r in rows if r["condition"] == "all_hard_negatives_removed"}
    density = [r for r in rows if r["condition"] == "hard_negatives_cut_to_the_14K_count"]
    assert all(key(r) in every and r["added_for_density"] for r in density)
    assert {k for k, r in every.items() if r["added_for_density"]} == {key(r) for r in density}
    left = Counter(r["uid"] for r in every.values() if not r["added_for_density"])
    assert len(set(r["uid"] for r in rows)) == 30 and sum(left.values()) == 600       # 20 per history, the 14K count
    assert Counter(r["type"] for r in rows) == {"state_1p": 1908, "state_3p": 1938, "companion": 360}


def test_hard_negative_readme_states_the_numbers():
    t = " ".join((HN / "README.md").read_text(encoding="utf-8").split())
    for needle in ("11 of 120 (9.2%)", "19 of 120 (15.8%)", "54 of 120 (45.0%)", "4,206 rows: 2,403", "1,803", "81.4%",
                   "In 59 rows (20, 20 and 19)"):
        assert needle in t, needle


def test_model_assisted_check_rows():
    rows = _jsonl(CHECK)
    assert len(rows) == 240 == len({r["item_id"] for r in rows})
    assert not {"request_id", "ts", "stage"} & set().union(*rows)
    assert {r["model"] for r in rows} == {"claude-opus-5"} and not any(r["stub"] for r in rows)
    assert Counter(r["decision"] for r in rows) == {"stands": 237, "overturned": 3}
    assert {(r["system"], r["step"]) for r in rows if r["decision"] != "stands"} == {("timeline", "writing")}
    assert Counter(r["step"] for r in rows) == {"retrieval": 158, "writing": 47, "not_separable": 35}
    steps = {(x["system"], x["question_id"]): x for x in _jsonl(ROOT / "outputs/systems/audit/steps_main.jsonl")}
    inputs = {}
    for r in rows:
        s = steps[(r["system"], r["qid"])]                       # a wrong answer of the shipped audit (main readings)
        assert s["step"] == r["step"] and r["item_id"] == f"{r['system']}|{r['qid']}"
        rel = s["rows_file"].replace("outputs/systems/", "outputs/systems/inputs/", 1)
        if rel not in inputs:
            inputs[rel] = {x["question_id"]: x for x in _jsonl(ROOT / rel)}
        memtext = inputs[rel][r["qid"]]["memtext"]
        assert hashlib.sha256(memtext.encode("utf-8")).hexdigest() == r["memtext_sha256"]   # it read the shipped reader input


def test_documents_call_the_check_model_assisted():
    ds = " ".join((ROOT / "docs" / "DATASHEET.md").read_text(encoding="utf-8").split())
    assert "This is a model-assisted check, not a human check." in ds
    assert "the verdict stood in 237 of 240" in ds
    readme = " ".join((ROOT / "README.md").read_text(encoding="utf-8").split())
    assert "this is a model-assisted check, not a human check" in readme
