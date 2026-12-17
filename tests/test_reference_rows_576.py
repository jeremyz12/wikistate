# -*- coding: utf-8 -*-
"""Zero-cost tests of the reference rows on the long extension (outputs/further_histories/, 336 rows per file) and of
the further rows on the held-out set (outputs/held_out_additions/, 120 rows per file), and of the table of all 576
questions at 104K in RESULTS.md.

The rows answer the questions of their set, their fields are those that docs/DATASHEET.md, section 3.8, describes
(including the two documented differences), the numbers of correct answers are those of the documents, and
outputs/index_additions.json lists every file.

    PYTHONDONTWRITEBYTECODE=1 python -m pytest tests/test_reference_rows_576.py -q -p no:cacheprovider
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
from wikistate import results_table as rt  # noqa: E402

FUR = "outputs/further_histories/"
HELD = "outputs/held_out_additions/"
# path -> (set, correct by the archived judge, correct under the pre-specified reading of 2026-12-17 or None)
FILES = {
    FUR + "qvf/rows/qvf_104K_further_run1.jsonl": ("104K_further", 247, None),
    FUR + "qvf/rows/qvf_104K_further_run2.jsonl": ("104K_further", 246, None),
    FUR + "readers/haiku_full_history_104K_further.jsonl": ("104K_further", 20, None),
    FUR + "readers/question_blind_rule3_104K_further.jsonl": ("104K_further", 143, None),
    FUR + "readers/gpt5mini_full_history_104K_further.jsonl": ("104K_further", 209, None),
    FUR + "systems/bm25_104K_further.jsonl": ("104K_further", 20, 16),
    FUR + "systems/txtai_104K_further.jsonl": ("104K_further", 12, 10),
    HELD + "readers/question_blind_rule3_104K_held_out.jsonl": ("104K_held_out", 32, 32),
    HELD + "systems/bm25_104K_held_out.jsonl": ("104K_held_out", 4, 3),
    HELD + "systems/txtai_104K_held_out.jsonl": ("104K_held_out", 3, 2),
    HELD + "readers/gpt5mini_full_history_104K_held_out.jsonl": ("104K_held_out", 59, None),
}
DROPPED = {"arm", "qset", "line", "data_file", "questions_file", "version", "started", "ended", "input_chars", "context_note",
           "reader_call", "context_kind", "stage", "runner_sha256", "judge_cache_src", "job", "batch", "release_arm"}
JUDGE_CALL_FIELDS = {"judge_api_calls", "judge_cache_read_tokens", "judge_cache_write_tokens"}
GPT_OWN = {"model_returned", "reader_params", "truncation", "answer_empty", "usage_cached_tokens", "usage_reasoning_tokens"}
GPT_LACKS = {"reader_max_tokens", "sessions_kept", "sessions_total", "spans_in_context", "spans_total", "tail_guard",
             "truncated_by_tail_guard", "usage_cache_read_tokens", "usage_cache_write_tokens"}
# judge-correct answers on all 576 questions (core + long extension + held-out) of the lines of RESULTS.md
TOTALS_576 = {"reference design of the paper (QVF), first read": 425, "reference design of the paper (QVF), second read": 423,
              "Claude Haiku 4.5 on the full history, plain prompt": 40, "question-blind rule 3 + Claude Haiku 4.5": 228,
              "BM25 (uncut reading on the core set)": 29, "txtai (uncut reading on the core set)": 22,
              "GPT-5-mini on the complete history": 345}


def _jsonl(rel: str) -> list:
    return [json.loads(x) for x in (ROOT / rel).read_text(encoding="utf-8").splitlines() if x.strip()]


def _questions(set_name: str) -> dict:
    files = ([f"data/further_histories/reference/questions_104K_further_p{k}.jsonl" for k in (1, 2, 3)]
             if set_name == "104K_further" else ["data/held_out_histories/reference/questions_104K_held_out.jsonl"])
    return {q["qid"]: q for f in files for q in _jsonl(f)}


def _correct(r: dict) -> bool:
    return r["judge_correct"] is True and not r.get("judge_fallback") and not r.get("reader_error")


def test_files_on_disk():
    on_disk = sorted(p.relative_to(ROOT).as_posix() for d in (FUR, HELD) for p in (ROOT / d).rglob("*") if p.is_file())
    assert on_disk == sorted(FILES)


def test_rows_answer_the_questions_of_their_set():
    for rel, (set_name, correct, main) in FILES.items():
        qs = _questions(set_name)
        rows = _jsonl(rel)
        assert len(rows) == len(qs) == (336 if set_name == "104K_further" else 120) and {r["question_id"] for r in rows} == set(qs), rel
        for r in rows:
            q = qs[r["question_id"]]
            assert (r["uid"], r["question"], r["gold_answer"], r["question_type"]) == (q["uid"], q["question"], q["gold"], q["qtype"])
            assert r["set"] == set_name and r["stub"] is False and r["judge_model"] == "claude-opus-5"
            assert isinstance(r["answer"], str) and isinstance(r["judge_correct"], bool) and not (DROPPED & set(r)), rel
        assert not any(r.get("judge_fallback") or r.get("reader_error") for r in rows), rel
        assert sum(_correct(r) for r in rows) == correct, rel
        judged = ev.judge_rows(ev.load_preds(ROOT / rel), qs, "archived")
        assert sum(x["judge_correct"] is True for x in judged.values()) == correct, rel
        if main is not None:
            assert sum(r["correct_main"] is True for r in rows) == main, rel
            assert all(r["correct_main"] == (r["judge_correct"] and not r["abstention"]) for r in rows), rel
            assert sum(r["read_in_the_trial"] for r in rows) == 20, rel


def test_fields_and_their_documented_differences():
    held_qvf = set(_jsonl("outputs/held_out/qvf/rows/qvf_104K_held_out_run1.jsonl")[0])
    reader = set(_jsonl("outputs/held_out/readers/haiku_full_history_104K_held_out.jsonl")[0])
    for k, n33 in ((1, 113), (2, 114)):
        rows = _jsonl(FUR + f"qvf/rows/qvf_104K_further_run{k}.jsonl")
        assert set().union(*rows) == held_qvf and len(held_qvf) == 33
        assert sum(set(r) == held_qvf for r in rows) == n33
        assert all(set(r) == held_qvf - JUDGE_CALL_FIELDS for r in rows if set(r) != held_qvf)
    for name in ("haiku_full_history_104K_further", "question_blind_rule3_104K_further"):
        assert all(set(r) == reader for r in _jsonl(FUR + f"readers/{name}.jsonl")), name
    gpt = _jsonl(FUR + "readers/gpt5mini_full_history_104K_further.jsonl")
    assert all(set(r) - reader == GPT_OWN and reader - set(r) == GPT_LACKS for r in gpt)
    assert {r["reader_params"]["max_completion_tokens"] for r in gpt} == {8000}
    for rel in FILES:
        if "/systems/" in rel:
            rows = _jsonl(rel)
            assert {r["system"] for r in rows} == {rel.rsplit("/", 1)[1].split("_")[0]}
            assert {(r["prompt"], r["reader_max_tokens"], r["memories_n"]) for r in rows} == {("chat", 300, 10)}
    rule = _jsonl(HELD + "readers/question_blind_rule3_104K_held_out.jsonl")
    assert {(r["prompt"], r["reader_max_tokens"]) for r in rule} == {("neutral", 800)}


def test_index_additions_lists_the_files():
    ix = json.loads((ROOT / "outputs" / "index_additions.json").read_text(encoding="utf-8"))
    listed = {f["path"]: f for f in ix["files"]}
    for rel, (set_name, _, _) in FILES.items():
        assert rel in listed, rel
        assert listed[rel]["set"] == ("long extension, 104K" if set_name == "104K_further" else "held-out set, 104K")
    files = loader.manifest()["files"]
    assert all(rel in files for rel in FILES) and "outputs/index_additions.json" in files


def test_table_of_all_576_questions():
    scored = {}
    chains = rt.chain_values(ROOT)
    mech = loader.import_script("mech_consistency_check").mech_extract
    for line in rt.LINES_576:
        for rel in line[1:]:
            scored[rel] = rt.score_file(ROOT, rel, chains, mech)
    got = {label: (a["rows"], a["histories"], a["judge"]) for label, a, _, _, _ in rt.summary_576(ROOT, scored)}
    assert got == {label: (576, 144, n) for label, n in TOTALS_576.items()}
    text = (ROOT / "RESULTS.md").read_text(encoding="utf-8")
    assert "## All 576 questions at 104K" in text
    for label, n in TOTALS_576.items():
        assert f"| {rt.shown(label)} | 576 | {n} ({100 * n / 576:.1f}%) [" in text, label
