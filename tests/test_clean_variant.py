# -*- coding: utf-8 -*-
"""Zero-cost tests of the clean variant of the core set at 104K (data/clean_variant/, version 2) and of its reference
rows (outputs/clean_variant/rows/): the variant differs from data/reference/corpus_104K.json only by the listed removed
statements and the listed new assistant replies; its questions are those of the core set; the eval copies carry no
gold and no chain; the counts that data/clean_variant/README.md and docs/DATASHEET.md state are recomputed here."""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from wikistate import loader  # noqa: E402

CV = ROOT / "data" / "clean_variant"
REF_CORPUS = CV / "reference" / "corpus_104K_clean_variant.json"
EVAL_CORPUS = CV / "eval" / "corpus_104K_clean_variant.eval.json"
REF_Q = CV / "reference" / "questions_104K_clean_variant.jsonl"
EVAL_Q = CV / "eval" / "questions_104K_clean_variant.eval.jsonl"
TURNS = CV / "assistant_turns.jsonl"
REMOVED = CV / "removed_statements.jsonl"
ROWS = {   # file -> (correct by the archived judge, rows read in the trial, abstentions)
    "qvf_104K_clean_variant_run1.jsonl": (101, None, None),
    "qvf_104K_clean_variant_run2.jsonl": (101, None, None),
    "haiku_full_history_104K_clean_variant.jsonl": (11, None, None),
    "question_blind_rule3_104K_clean_variant.jsonl": (41, 20, 0),
    "bm25_104K_clean_variant.jsonl": (6, 20, 24),
}


def _jsonl(p: Path) -> list:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def _sha1(s: str) -> str:
    return hashlib.sha1(s.encode("utf-8")).hexdigest()


@pytest.fixture(scope="module")
def core():
    return {e["uid"]: e for e in loader.load_corpus(ROOT / "data" / "reference" / "corpus_104K.json")}


@pytest.fixture(scope="module")
def var():
    return {e["uid"]: e for e in loader.load_corpus(REF_CORPUS)}


def _turns(session: dict) -> list:
    return [loader.decode_turn(t)[:2] for t in session["turns"]]


def test_files_are_listed_in_the_manifest():
    m = loader.manifest()["files"]
    for p in (REF_CORPUS, EVAL_CORPUS, REF_Q, EVAL_Q, TURNS, REMOVED, CV / "README.md"):
        rel = p.relative_to(ROOT).as_posix()
        assert rel in m and m[rel]["sha256"] == loader.sha256_file(p), rel
    for name in ROWS:
        rel = f"outputs/clean_variant/rows/{name}"
        assert rel in m and m[rel]["sha256"] == loader.sha256_file(ROOT / rel), rel


def test_questions_are_those_of_the_core_set():
    assert REF_Q.read_bytes() == (ROOT / "data" / "reference" / "questions_104K.jsonl").read_bytes()
    assert EVAL_Q.read_bytes() == (ROOT / "data" / "eval" / "questions_104K.eval.jsonl").read_bytes()
    assert all("gold" not in q for q in _jsonl(EVAL_Q))


def test_eval_copy_is_the_projection_of_the_reference_copy(var):
    ev = json.loads(EVAL_CORPUS.read_text(encoding="utf-8"))
    assert [e["uid"] for e in ev] == list(var)
    for e in ev:
        assert "chain" not in e and "probing_queries" not in e
        assert all("chain_index" not in s for s in e["sessions"])
        r = var[e["uid"]]
        assert [s["date"] for s in e["sessions"]] == [s["date"] for s in r["sessions"]]
        assert [s["turns"] for s in e["sessions"]] == [s["turns"] for s in r["sessions"]]


def _diff(core: dict, var: dict) -> tuple:
    c = Counter()
    changed, appended = {}, {}
    assert list(core) == list(var)
    for u in core:
        a, b = core[u], var[u]
        assert {k: v for k, v in a.items() if k != "sessions"} == {k: v for k, v in b.items() if k != "sessions"}
        assert len(a["sessions"]) == len(b["sessions"])
        for si, (sa, sb) in enumerate(zip(a["sessions"], b["sessions"])):
            assert {k: v for k, v in sa.items() if k != "turns"} == {k: v for k, v in sb.items() if k != "turns"}
            ta, tb = _turns(sa), _turns(sb)
            if len(tb) == len(ta) + 1:
                assert tb[-1][0] == "assistant"
                appended[(u, si, len(ta))] = tb[-1][1]
            else:
                assert len(ta) == len(tb)
            for ti, (x, y) in enumerate(zip(ta, tb)):
                assert x[0] == y[0]
                c["compared"] += 1
                if x == y:
                    c["same"] += 1
                else:
                    c[x[0]] += 1
                    changed[(u, si, ti)] = (x[1], y[1])
    return c, changed, appended


def test_what_changed_against_the_core_set(core, var):
    c, changed, appended = _diff(core, var)
    assert (c["compared"], c["same"], c["user"], c["assistant"], len(appended)) == (51140, 50286, 778, 76, 41)


def test_removed_statements_rebuild_the_user_turns(core, var):
    rows = _jsonl(REMOVED)
    assert len(rows) == 830
    assert Counter(r["session_kind"] for r in rows) == {"filler": 809, "announcing": 9, "companion": 12}
    by_turn = {}
    for r in rows:
        content = _turns(core[r["uid"]]["sessions"][r["session_index"]])[r["turn_index"]]
        assert content[0] == "user"
        assert _sha1(content[1][r["deletion_start"]:r["deletion_end"]]) == r["deleted_text_sha1"]
        by_turn.setdefault((r["uid"], r["session_index"], r["turn_index"]), set()).add((r["deletion_start"], r["deletion_end"]))
    assert len(by_turn) == 778 and sum(len(v) for v in by_turn.values()) == 788
    empty = 0
    for (u, si, ti), ranges in by_turn.items():
        text = _turns(core[u]["sessions"][si])[ti][1]
        for a, b in sorted(ranges, reverse=True):
            text = text[:a] + text[b:]
        assert _turns(var[u]["sessions"][si])[ti] == ("user", text), (u, si, ti)
        empty += text == ""
    assert empty == 160


def test_new_replies_are_the_listed_ones(core, var):
    rows = _jsonl(TURNS)
    assert len(rows) == 120
    assert Counter(r["outcome"] for r in rows) == {"replaced": 76, "appended": 41, "no_reply_added": 3}
    assert Counter(r["kind"] for r in rows) == {"replace": 76, "append": 44}
    assert sum(r["drafts_first_pass"] for r in rows) == 141 and sum(r["drafts_drawn_again"] for r in rows) == 34
    assert sum(1 for r in rows if r["drafts_drawn_again"]) == 5
    _, changed, appended = _diff(core, var)
    assistant_changed = {k for k, (old, new) in changed.items() if _turns(core[k[0]]["sessions"][k[1]])[k[2]][0] == "assistant"}
    seen_replaced, seen_appended = set(), set()
    for r in rows:
        u, si, ti = r["uid"], r["session_index"], r["turn_index"]
        s_core, s_var = core[u]["sessions"][si], var[u]["sessions"][si]
        assert _turns(s_core)[r["announcing_turn_index"]][0] == "user"
        state = core[u]["chain"][s_core["chain_index"]]
        if r["outcome"] == "no_reply_added":
            assert r["kind"] == "append" and r["model"] is None and r["text_sha1"] is None
            assert len(s_var["turns"]) == len(s_core["turns"]) == ti
            continue
        assert r["model"] == "claude-opus-5"
        role, text = _turns(s_var)[ti]
        assert role == "assistant" and _sha1(text) == r["text_sha1"]
        assert state["value"].lower() in text.lower(), (u, si)
        if r["outcome"] == "replaced":
            assert r["kind"] == "replace" and ti == r["announcing_turn_index"] + 1
            seen_replaced.add((u, si, ti))
        else:
            assert r["kind"] == "append" and ti == len(s_core["turns"])
            seen_appended.add((u, si, ti))
    assert seen_replaced == assistant_changed and seen_appended == set(appended)


@pytest.mark.parametrize("name", sorted(ROWS))
def test_reference_rows(name):
    rows = _jsonl(ROOT / "outputs" / "clean_variant" / "rows" / name)
    qs = {q["qid"]: q for q in _jsonl(REF_Q)}
    assert len(rows) == 120 and {r["question_id"] for r in rows} == set(qs)
    for r in rows:
        q = qs[r["question_id"]]
        assert (r["uid"], r["question"], r["gold_answer"], r["question_type"]) == (q["uid"], q["question"], q["gold"], q["qtype"])
        assert r["set"] == "104K_clean_variant" and r["stub"] is False
        assert r["judge_model"] == "claude-opus-5" and r["reader_model"] == "claude-haiku-4-5"
    correct, trial, abst = ROWS[name]
    assert sum(r["judge_correct"] is True and not r.get("judge_fallback") and not r.get("reader_error") for r in rows) == correct
    if trial is not None:
        assert sum(r["read_in_the_trial"] for r in rows) == trial
        assert sum(r["abstention"] for r in rows) == abst
        assert all(r["correct_main"] == (r["judge_correct"] is True and not r["abstention"]) for r in rows)
        assert sum(r["correct_main"] for r in rows) == correct


def test_two_reads_of_the_reference_design_give_the_same_answers():
    a = {r["question_id"]: r["answer"] for r in _jsonl(ROOT / "outputs/clean_variant/rows/qvf_104K_clean_variant_run1.jsonl")}
    b = {r["question_id"]: r["answer"] for r in _jsonl(ROOT / "outputs/clean_variant/rows/qvf_104K_clean_variant_run2.jsonl")}
    assert a == b


def test_rows_are_listed_for_results_md():
    ix = json.loads((ROOT / "outputs" / "index_additions.json").read_text(encoding="utf-8"))
    mine = [f for f in ix["files"] if f["path"].startswith("outputs/clean_variant/")]
    assert sorted(f["path"].rsplit("/", 1)[1] for f in mine) == sorted(ROWS)
    for f in mine:
        assert f["set"] == "clean variant of the core set, 104K"
        assert f["questions"] == "data/clean_variant/reference/questions_104K_clean_variant.jsonl"
        assert f["corpus"] == "data/clean_variant/reference/corpus_104K_clean_variant.json"
    text = (ROOT / "RESULTS.md").read_text(encoding="utf-8")
    assert "## Clean variant of the core set (104K)" in text
    for f in mine:
        assert f"| `{f['path']}` |" in text


def test_documents_state_what_the_variant_is():
    flat = " ".join((CV / "README.md").read_text(encoding="utf-8").split())
    for s in ("It is a variant, not the primary set", "830 statements", "117 of the 120 announcing turns with a reply",
              "The new replies were not read by raters", "**refuted**", "rule 3, 69.2%", "(a deviation)"):
        assert s in flat, s
    ds = " ".join((ROOT / "docs" / "DATASHEET.md").read_text(encoding="utf-8").split())
    assert "### 3.10 Clean variant of the core set" in ds
