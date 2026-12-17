# -*- coding: utf-8 -*-
"""Zero-cost tests of the reference lines on the value-on-date questions (outputs/value_on_date/reference_lines/):
BM25 on the core set and the held-out set, and question-blind rule 3 on the held-out set, run on 2026-12-17.

The rows answer the questions of data/value_on_date/, carry the settings that the documents describe, and give the
numbers of correct answers, abstentions and trial rows that docs/DATASHEET.md (section 3.8) and RESULTS.md give; the
deterministic scorer gives the same verdict as the archived judge on every row.

    PYTHONDONTWRITEBYTECODE=1 python -m pytest tests/test_value_on_date_reference_lines.py -q -p no:cacheprovider
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from wikistate import eval_wikistate as ev  # noqa: E402
from wikistate import loader  # noqa: E402
from wikistate import match  # noqa: E402

VOD = ROOT / "data" / "value_on_date"
LINES = ROOT / "outputs" / "value_on_date" / "reference_lines"
SETS = {"core": ("questions_104K_value_on_date", "data/reference/corpus_104K.json", "104K"),
        "held_out": ("questions_104K_held_out_value_on_date", "data/held_out_histories/reference/corpus_104K_held_out.json",
                     "104K_held_out")}
# row file -> (questions, system field, prompt, output cap, judged correct, abstentions, rows read in the trial)
FILES = {"bm25_104K_value_on_date.jsonl": ("core", "bm25", "chat", 300, 0, 110, 16),
         "bm25_104K_held_out_value_on_date.jsonl": ("held_out", "bm25", "chat", 300, 0, 113, 29),
         "question_blind_rule3_104K_held_out_value_on_date.jsonl": ("held_out", None, "neutral", 800, 69, 13, 29)}
DROPPED = {"arm", "line", "qset", "stage", "version", "started", "ended", "runner_sha256"}


def _jsonl(p: Path) -> list:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def _questions(key: str) -> dict:
    return {q["qid"]: q for q in _jsonl(VOD / "reference" / (SETS[key][0] + ".jsonl"))}


def test_rows_answer_the_questions_with_the_documented_settings():
    assert sorted(p.name for p in LINES.glob("*.jsonl")) == sorted(FILES)
    for name, (key, system, prompt, cap, correct, abst, trial) in FILES.items():
        qs = _questions(key)
        rows = _jsonl(LINES / name)
        assert len(rows) == len(qs) and {r["question_id"] for r in rows} == set(qs), name
        for r in rows:
            q = qs[r["question_id"]]
            assert (r["uid"], r["question"], r["gold_answer"], r["question_type"]) == (q["uid"], q["question"], q["gold"], q["qtype"])
            assert r["set"] == SETS[key][2] and r["stub"] is False and r.get("system") == system
            assert r["pos"] == q["pos"] and r["slot"] == q["slot"]
            assert r["reader_model"] == "claude-haiku-4-5" and r["reader_temperature"] == 0.0
            assert r["prompt"] == prompt and r["reader_max_tokens"] == cap and r["judge_model"] == "claude-opus-5"
            assert r["judged_text_kind"] == "full_response" and isinstance(r["answer"], str) and r["answer"].strip()
            assert not (DROPPED & set(r)) and not r.get("judge_fallback") and not r.get("reader_error"), name
            # the pre-specified main reading: judged correct and not an abstention
            assert r["correct_main"] == (r["judge_correct"] is True and not r["abstention"])
            if system == "bm25":
                assert r["memories_n"] == 10
        assert sum(r["judge_correct"] is True for r in rows) == correct, name
        assert sum(r["correct_main"] is True for r in rows) == correct, name
        assert sum(r["abstention"] is True for r in rows) == abst, name
        assert sum(r["read_in_the_trial"] is True for r in rows) == trial, name
        judged = ev.judge_rows(ev.load_preds(LINES / name), qs, "archived")
        assert sum(x["judge_correct"] is True for x in judged.values()) == correct, name


def test_scorer_agrees_with_the_archived_judge_on_every_row():
    chains = {}
    for _, corpus, _ in SETS.values():
        chains.update({e["uid"]: [c["value"] for c in e["chain"]] for e in loader.load_corpus(ROOT / corpus)})
    mech = loader.import_script("mech_consistency_check").mech_extract
    for name in FILES:
        for r in _jsonl(LINES / name):
            v = bool(match.score(r["question_type"], r["gold_answer"], r.get("answer") or "", chains[r["uid"]], mech)[0])
            assert v == (r["judge_correct"] is True), (name, r["question_id"])


def test_documents_state_the_numbers():
    ds = " ".join((ROOT / "docs" / "DATASHEET.md").read_text(encoding="utf-8").split())
    for needle in ("0 of 120 (0.0%)", "0 of 150 (0.0%)", "69 of 150 (46.0%)", "outputs/value_on_date/reference_lines/"):
        assert needle in ds, needle
    results = (ROOT / "RESULTS.md").read_text(encoding="utf-8")
    for name in FILES:
        assert f"`outputs/value_on_date/reference_lines/{name}`" in results, name
