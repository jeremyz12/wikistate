# -*- coding: utf-8 -*-
"""Zero-cost tests of the rows of runs reported in the paper that release wikistate_v30c_r9 added: GPT-5-mini on the
complete history (core set at 14K, 42K and 104K; held-out set), the seven memory systems of the paper's runs at 14K
and 42K in their main readings, the variant of the reference design whose ledger keeps only the newest value per
slot, and Claude Sonnet 5 on the complete history (core set at 14K, 42K and 104K; a field list of its own, docs/DATASHEET.md
section 3.8) (outputs/core_additions/, outputs/held_out_additions/readers/gpt5mini_full_history_104K_held_out.jsonl).

Every file holds one row per question of its set, in the row format of the files it stands beside, with the
identifiers of the package only; its number of correct answers (archived judge) is the number of the paper and the
number that RESULTS.md shows; outputs/index_additions.json and the manifest list it.

    PYTHONDONTWRITEBYTECODE=1 python -m pytest tests/test_core_additions_rows.py -q -p no:cacheprovider
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from wikistate import eval_wikistate as ev  # noqa: E402
from wikistate import loader  # noqa: E402

CORE = "outputs/core_additions/"
GPT_HELD = "outputs/held_out_additions/readers/gpt5mini_full_history_104K_held_out.jsonl"
GPT = "GPT-5-mini on the complete history"
SONNET = "Claude Sonnet 5 on the complete history, plain prompt"
# the fields of the Claude Sonnet 5 rows (docs/DATASHEET.md, section 3.8)
SONNET_FIELDS = ["question_id", "uid", "question_type", "question", "gold_answer", "set", "run", "reader_model", "model_returned",
                 "reader_params", "reader_max_tokens", "judge_model", "stub", "context_sha1", "context_chars", "truncation",
                 "answer", "answer_empty", "refusal", "protocol_deviation", "stop_reason", "response_block_types",
                 "usage_input_tokens", "usage_output_tokens", "usage_cache_write_tokens", "usage_cache_read_tokens",
                 "reader_attempts", "reader_error", "reader_paid_usd", "latency_s", "judge_correct", "judge_correct_strict",
                 "judge_reason", "judge_fallback", "judge_input_tokens", "judge_output_tokens", "judge_cache_write_tokens",
                 "judge_cache_read_tokens", "judge_api_calls", "judge_paid_usd", "judge_latency_s"]
# DATASHEET section 7.1 and the paper: 75.8, 65.0 and 45.0 percent; answers that stopped at the output limit of 800
SONNET_CORRECT = {"14K": 91, "42K": 78, "104K": 54}
SONNET_CAPPED = {"14K": 1, "42K": 15, "104K": 23}
NAMES = {"timeline": "Timeline in the style of TReMu (authors' re-implementation)",
         "letta_fs": "Letta-FS-style file agent (authors' re-implementation)",
         "atma_style": "A-TMA-style (authors' re-implementation)", "hipporag2": "HippoRAG 2", "amem": "A-MEM",
         "mem0": "Mem0 (open-source release 2.0.16)", "bm25": "BM25"}
# the seven systems at 14K and 42K: system -> (run, main reading)
SEVEN = {"timeline": ("first_run", "as_configured"), "letta_fs": ("rerun", "as_configured"),
         "atma_style": ("rerun", "as_configured"), "mem0": ("rerun", "as_configured"), "hipporag2": ("first_run", "uncut"),
         "bm25": ("rerun", "uncut"), "amem": ("first_run", "uncut")}
SEVEN_CORRECT = {"14K": {"timeline": 61, "letta_fs": 51, "atma_style": 49, "mem0": 15, "hipporag2": 23, "bm25": 18, "amem": 18},
                 "42K": {"timeline": 55, "letta_fs": 44, "atma_style": 48, "mem0": 6, "hipporag2": 10, "bm25": 8, "amem": 10}}
# path -> (field 'set' of the rows, set of RESULTS.md, name in RESULTS.md, correct by the archived judge)
FILES = {CORE + f"readers/gpt5mini_full_history_{v}.jsonl": (v, f"core set, {v}", GPT, k)
         for v, k in (("14K", 105), ("42K", 95), ("104K", 77))}
FILES[GPT_HELD] = ("104K_held_out", "held-out set, 104K", GPT, 59)
for _v, _c in SONNET_CORRECT.items():
    FILES[CORE + f"readers/sonnet5_full_history_{_v}.jsonl"] = (_v, f"core set, {_v}", SONNET, _c)
for _v, _c in SEVEN_CORRECT.items():
    for _x, (_run, _rd) in SEVEN.items():
        FILES[CORE + f"systems/{_run}/{_x}_{_rd}_{_v}.jsonl"] = (
            None, f"core set, {_v}", f"{NAMES[_x]}; {'first run' if _run == 'first_run' else 'rerun with the fixed adapters'}; "
                                     f"reading {_rd.replace('_', ' ')}", _c[_x])
for _k, _c in ((1, 10), (2, 6)):
    FILES[CORE + f"qvf/newest_value_only_104K_round{_k}.jsonl"] = (
        "104K", "core set, 104K", f"QVF with a ledger that keeps only the newest value per slot (Table 4), round {_k}", _c)
INTERNAL_UID = re.compile(r"wikiP\d+-Q\d+")
ITEM_ID = re.compile(r"(?<![A-Za-z0-9])Q\d+")


def _jsonl(rel: str) -> list:
    return [json.loads(x) for x in (ROOT / rel).read_text(encoding="utf-8").splitlines() if x.strip()]


def _correct(r: dict) -> bool:
    return r["judge_correct"] is True and not r.get("judge_fallback") and not r.get("reader_error")


def _questions(rel: str) -> dict:
    """The questions a file answers: the 120 of the core set at its volume, or the 120 of the held-out set."""
    if rel == GPT_HELD:
        return {q["qid"]: q for q in _jsonl("data/held_out_histories/reference/questions_104K_held_out.jsonl")}
    v = re.search(r"_(14K|42K|104K)(?:_round\d)?\.jsonl$", rel).group(1)
    core = {q["uid"] for q in _jsonl("data/reference/questions_104K.jsonl")}
    return {q["qid"]: q for q in _jsonl(f"data/reference/questions_{v}.jsonl") if q["uid"] in core}


def test_files_on_disk():
    on_disk = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / CORE).rglob("*") if p.is_file())
    assert on_disk == sorted(rel for rel in FILES if rel.startswith(CORE)) and len(on_disk) == 22
    assert (ROOT / GPT_HELD).is_file()


def test_rows_answer_the_questions_of_their_set():
    for rel, (set_field, _, _, correct) in FILES.items():
        qs = _questions(rel)
        rows = _jsonl(rel)
        assert len(rows) == len(qs) == 120 and {r["question_id"] for r in rows} == set(qs), rel
        for r in rows:
            q = qs[r["question_id"]]
            assert (r["uid"], r["question"], r["gold_answer"], r["question_type"]) == (q["uid"], q["question"], q["gold"], q["qtype"])
            assert r["judge_model"] == "claude-opus-5" and isinstance(r["answer"], str) and isinstance(r["judge_correct"], bool)
            if set_field is not None:
                assert r["set"] == set_field, rel
        assert not any(r.get("judge_fallback") or r.get("reader_error") for r in rows), rel
        assert sum(_correct(r) for r in rows) == correct, rel
        judged = ev.judge_rows(ev.load_preds(ROOT / rel), qs, "archived")
        assert sum(x["judge_correct"] is True for x in judged.values()) == correct, rel


def test_fields_are_those_of_the_files_beside_them():
    gpt = set(_jsonl("outputs/further_histories/readers/gpt5mini_full_history_104K_further.jsonl")[0])
    qvf = set(_jsonl("outputs/qvf/rows/qvf_104K_run1.jsonl")[0])
    for rel in FILES:
        rows = _jsonl(rel)
        if "/readers/gpt5mini_" in rel:
            assert all(set(r) == gpt for r in rows), rel
            assert {(r["reader_model"], r["run"], r["truncation"], r["reader_params"]["max_completion_tokens"]) for r in rows} \
                == {("gpt-5-mini", 1, "none", 8000)}, rel
        elif "/readers/sonnet5_" in rel:
            v = re.search(r"_(14K|42K|104K)\.jsonl$", rel).group(1)
            assert all(list(r) == SONNET_FIELDS for r in rows), rel
            assert {(r["reader_model"], r["model_returned"], r["run"], r["truncation"], r["reader_max_tokens"],
                     json.dumps(r["reader_params"], sort_keys=True)) for r in rows} \
                == {("claude-sonnet-5", "claude-sonnet-5", 1, "none", 800, '{"temperature": null, "thinking": {"type": "disabled"}}')}, rel
            assert sum(r["stop_reason"] == "max_tokens" for r in rows) == SONNET_CAPPED[v], rel
            assert all(r["judge_correct_strict"] == (r["judge_correct"] and not r["refusal"]) for r in rows), rel
            # the history read is the one that the GPT-5-mini rows of the same question read (whole, uncut)
            gpt = {r["question_id"]: r for r in _jsonl(CORE + f"readers/gpt5mini_full_history_{v}.jsonl")}
            assert all((r["context_sha1"], r["context_chars"]) == (gpt[r["question_id"]]["context_sha1"],
                                                                   gpt[r["question_id"]]["context_chars"]) for r in rows), rel
        elif "/systems/" in rel:
            x = next(x for x in SEVEN if f"/{SEVEN[x][0]}/{x}_{SEVEN[x][1]}_" in rel)
            run, reading = SEVEN[x]
            beside = _jsonl(f"outputs/systems/{run}/{x}_{reading}.jsonl")          # the same line at 104K
            assert set().union(*rows) == set().union(*beside), rel
            assert {(r["system"], r["run"], r["reading"]) for r in rows} == {(x, run, reading)}, rel
            assert sum(r["pilot"] for r in rows) == 20 and len({r["uid"] for r in rows if r["pilot"]}) == 5, rel
        else:
            # the rows of the reference design without 'stub'; a verdict from the judge's cache has no call counts
            assert all(set(r) <= qvf and qvf - set(r) in ({"stub"}, {"stub", "judge_api_calls", "judge_cache_read_tokens",
                                                                  "judge_cache_write_tokens"}) for r in rows), rel
            k = int(re.search(r"_round(\d)\.jsonl$", rel).group(1))
            assert {(r["reader_model"], r["run"]) for r in rows} == {("claude-haiku-4-5", k)}, rel


def test_no_internal_identifier():
    for rel in FILES:
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert not INTERNAL_UID.search(text) and not ITEM_ID.search(text), rel
        assert "\r" not in text, rel


def test_sonnet5_counts_of_the_paper():
    for v, k in SONNET_CORRECT.items():
        rows = _jsonl(CORE + f"readers/sonnet5_full_history_{v}.jsonl")
        assert sum(_correct(r) for r in rows) == k
    assert [f"{100 * k / 120:.1f}" for k in SONNET_CORRECT.values()] == ["75.8", "65.0", "45.0"]


def test_band_of_the_seven_systems():
    for v, k in SEVEN_CORRECT.items():
        got = {x: sum(_correct(r) for r in _jsonl(CORE + f"systems/{SEVEN[x][0]}/{x}_{SEVEN[x][1]}_{v}.jsonl")) for x in SEVEN}
        assert got == k
    assert (min(SEVEN_CORRECT["14K"].values()), max(SEVEN_CORRECT["14K"].values())) == (15, 61)      # 12.5% and 50.8%
    assert (min(SEVEN_CORRECT["42K"].values()), max(SEVEN_CORRECT["42K"].values())) == (6, 55)       # 5.0% and 45.8%


def test_listed_and_shown_in_results_md():
    ix = json.loads((ROOT / "outputs" / "index_additions.json").read_text(encoding="utf-8"))
    listed = {f["path"]: f for f in ix["files"]}
    files = loader.manifest()["files"]
    text = (ROOT / "RESULTS.md").read_text(encoding="utf-8")
    for rel, (_, st, name, correct) in FILES.items():
        assert listed[rel]["set"] == st and listed[rel]["name"] == name, rel
        assert rel in files, rel
        assert f"| {st} | {name} | `{rel}` | 120 | {correct} ({100 * correct / 120:.1f}%) [" in text, rel
