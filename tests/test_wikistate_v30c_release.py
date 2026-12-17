# -*- coding: utf-8 -*-
"""Zero-API tests for the WikiState v3.0c release package.

    PYTHONDONTWRITEBYTECODE=1 python -m pytest tests/test_wikistate_v30c_release.py -q -p no:cacheprovider
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from wikistate import loader  # noqa: E402
from wikistate import eval_wikistate as ev  # noqa: E402

VOLS = tuple(loader.VOLUMES)
QID_LIKE = re.compile(r"Q\d+")
UID_RE = re.compile(r"^wikiP(?:108|39|54|551)\d+$")


@pytest.fixture(scope="module")
def ref():
    return {v: loader.load_corpus(volume=v) for v in VOLS}


@pytest.fixture(scope="module")
def evc():
    return {v: loader.load_eval_corpus(v) for v in VOLS}


@pytest.fixture(scope="module")
def qs():
    return {v: loader.load_questions(volume=v) for v in VOLS}


@pytest.fixture(scope="module")
def eqs():
    return {v: loader.load_eval_questions(v) for v in VOLS}


# ----------------------------------------------------------------------------- counts / manifest
def test_counts(ref, qs):
    for v in VOLS:
        c = ref[v]
        got = {"entries": len(c), "sessions": sum(len(e["sessions"]) for e in c),
               "anchors": sum(len(e["chain"]) for e in c),
               "turns": sum(len(s["turns"]) for e in c for s in e["sessions"]), "questions": len(qs[v])}
        assert got == loader.EXPECTED[v], v
        n = len(c)
        assert Counter(q["qtype"] for q in qs[v]) == {t: n for t in loader.QTYPES}, v
        assert len({q["qid"] for q in qs[v]}) == len(qs[v])
        assert {q["uid"] for q in qs[v]} == {e["uid"] for e in c}


def test_manifest_sha256():
    m = loader.manifest()
    assert m.get("version") == loader.VERSION
    files = m["files"]
    listed = set(files)
    on_disk = {p.relative_to(ROOT).as_posix() for p in (_p for _p in ROOT.rglob("*") if ".git" not in _p.relative_to(ROOT).parts) if p.is_file()
               and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts and p.suffix != ".pyc"}
    assert on_disk - {"RELEASE_MANIFEST.json"} == listed
    for rel, meta in files.items():
        assert loader.sha256_file(ROOT / rel) == meta["sha256"], rel


# ----------------------------------------------------------------------------- anonymisation
def test_identifiers_carry_no_wikidata_id(ref, evc, qs, eqs):
    for v in VOLS:
        for e in ref[v] + evc[v]:
            assert UID_RE.match(e["uid"]), e["uid"]
            assert not QID_LIKE.search(e["attribution"])
            assert "[QID withheld]" in e["attribution"]
            p = loader.property_of(e["uid"])
            assert f" {p} " in e["attribution"]                      # property id corrected
            assert loader.PROP_SLOT[p] == e["slot"]
        for q in qs[v] + eqs[v]:
            assert UID_RE.match(q["uid"]) and q["qid"].startswith(q["uid"] + "_v30b")
            assert loader.qtype_of(q["qid"]) == q["qtype"]
        assert len({e["uid"] for e in ref[v]}) == len(ref[v])


def test_no_legacy_probes_or_name_fields(ref, evc):
    for v in VOLS:
        for e in ref[v] + evc[v]:
            assert "probing_queries" not in e


def test_no_wikidata_id_outside_turn_text():
    """Every ``Q<digits>`` token left in the package sits inside session turn text
    (borrowed chat text: product model names, a quarter label); none is in an identifier,
    an attribution string, a metadata field, code or documentation. The reader inputs and store
    texts of the thirteen systems repeat or restate borrowed turns: a token there must also stand
    in the turn text of a volume."""
    in_turns = {x for v in VOLS for e in loader.load_corpus(volume=v) for s in e["sessions"]
                for t in s["turns"] for x in QID_LIKE.findall(str(t))}
    for p in (_p for _p in ROOT.rglob("*") if ".git" not in _p.relative_to(ROOT).parts):
        if not p.is_file() or p.suffix in (".pyc",) or "__pycache__" in p.parts:
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        assert not re.search(r"wikiP\d+-Q\d+", text), p
        rel = p.relative_to(ROOT).as_posix()
        if rel.startswith("data/") and rel.endswith(".json") and "/corpus_" in rel:
            data = json.loads(text)
            for e in data:
                stripped = {k: v for k, v in e.items() if k != "sessions"}
                assert not QID_LIKE.search(json.dumps(stripped, ensure_ascii=False)), (rel, e["uid"])
                for s in e["sessions"]:
                    assert not QID_LIKE.search(s["date"])
        elif rel in ("data/reference/wikidata_links.jsonl", "data/reference/wikistate_chains.jsonld"):
            continue                    # items of values only; checked by tests/test_wikidata_links.py
        elif rel.startswith(("outputs/systems/inputs/", "outputs/systems/stores/")):
            assert set(QID_LIKE.findall(text)) <= in_turns, rel
        else:
            assert not QID_LIKE.search(text), rel


def test_no_email_or_local_path():
    email = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}\b")
    local = re.compile(r"(?:\b[A-Za-z]:[\\/]+Users\b|/home/\w|/Users/\w|AppData[\\/]+Local)", re.I)
    for p in (_p for _p in ROOT.rglob("*") if ".git" not in _p.relative_to(ROOT).parts):
        if not p.is_file() or p.suffix == ".pyc" or "__pycache__" in p.parts:
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        assert not email.search(text), p
        assert not local.search(text), p


# ----------------------------------------------------------------------------- eval files
def test_eval_files_have_no_gold_or_position_field(evc, eqs):
    for v in VOLS:
        for e in evc[v]:
            assert set(e) <= loader.EVAL_ENTRY_KEYS
            assert "chain" not in e
            for s in e["sessions"]:
                assert set(s) == loader.EVAL_SESSION_KEYS
        for q in eqs[v]:
            assert set(q) == loader.EVAL_QUESTION_KEYS


def test_eval_equals_reference_projection(ref, evc, qs, eqs):
    for v in VOLS:
        assert [loader.eval_projection(e) for e in ref[v]] == evc[v]
        assert [{k: q[k] for k in ("uid", "qid", "qtype", "question")} for q in qs[v]] == eqs[v]
        # strip_gold gives the same projection
        assert loader.load_corpus(volume=v, strip_gold=True) == evc[v]


# ----------------------------------------------------------------------------- corpus structure
def test_turns_are_uniform(ref):
    """v3.0c: every turn is a closed dict literal, every session has 5 turns and an
    assistant turn (the storage-form and role-composition channels of v2.6 are gone)."""
    for v in VOLS:
        for e in ref[v]:
            for s in e["sessions"]:
                ts = list(loader.iter_turns(s))
                assert len(ts) == 5
                assert {t.shape for t in ts} == {"strdict"} and not any(t.truncated for t in ts)
                assert any(t.role == "assistant" for t in ts) and all(t.role in ("user", "assistant") for t in ts)


def test_decode_and_unwrap_explicit():
    assert loader.decode_turn("{'role': 'user', 'content': \"I'm here\"}") == ("user", "I'm here", "strdict", False)
    assert loader.decode_turn("{'role': 'assistant', 'content': 'a\\nb'}") == ("assistant", "a\nb", "strdict", False)
    assert loader.unwrap_turn("{'role': 'assistant', 'content': \"cut here") == ("assistant", "cut here", "strdict", True)
    assert loader.decode_turn("bare user text") == ("user", "bare user text", "bare", False)
    assert loader.decode_turn({"role": "assistant", "content": "x"}) == ("assistant", "x", "dict", False)


def test_anchor_sentences_in_own_session(ref):
    for v in VOLS:
        n = ok = 0
        for e in ref[v]:
            a, f = loader.anchors_in_own_session(e)
            n += a
            ok += f
        assert n == ok == loader.EXPECTED[v]["anchors"], v
        for e in ref[v]:
            ci = Counter(s["chain_index"] for s in e["sessions"] if s["chain_index"] is not None)
            assert sorted(ci) == list(range(len(e["chain"]))) and set(ci.values()) == {1}
            dates = {s["chain_index"]: s["date"] for s in e["sessions"] if s["chain_index"] is not None}
            assert all(dates[i] == c["date"] for i, c in enumerate(e["chain"]))


def test_dates_are_day_precise_and_sorted(ref):
    iso = re.compile(r"^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$")
    for v in VOLS:
        for e in ref[v]:
            ds = [s["date"] for s in e["sessions"]]
            assert all(iso.match(d) for d in ds) and ds == sorted(ds)
            assert all(iso.match(c["date"]) for c in e["chain"])
            assert [c["date"] for c in e["chain"]] == sorted(c["date"] for c in e["chain"])


def test_long_volumes_share_chains_and_questions_with_14k(ref, qs):
    main = {e["uid"]: e for e in ref["14K"]}
    mq = {(q["uid"], q["qtype"]): q for q in qs["14K"]}
    for v in ("42K", "104K"):
        for e in ref[v]:
            assert e["chain"] == main[e["uid"]]["chain"]
        assert all(mq[(q["uid"], q["qtype"])] == q for q in qs[v])
    key = lambda q: q["qid"]  # noqa: E731  (same 120 questions; the two files list the entries in different orders)
    assert sorted(qs["42K"], key=key) == sorted(qs["104K"], key=key)


# ----------------------------------------------------------------------------- golds by code
def _indep_gold(qtype, chain, ref_day):
    """Independent implementation (does not call scripts/gen_wsc_v2.py)."""
    starts = [date.fromisoformat(c["date"]) for c in chain]
    vals = [c["value"] for c in chain]
    if qtype == "change_count":
        return sum(1 for s in starts if s <= ref_day) - 1
    if qtype == "count_before":
        return len({v for v, s in zip(vals, starts) if s < ref_day})
    if qtype == "longest_tenure":
        held = defaultdict(int)
        for i, (v, s) in enumerate(zip(vals, starts)):
            if s > ref_day:
                break
            end = min(starts[i + 1] if i + 1 < len(starts) else ref_day, ref_day)
            held[v] += max(0, (end - s).days)
        top = sorted(held.items(), key=lambda kv: -kv[1])
        return None if len(top) > 1 and top[0][1] == top[1][1] else top[0][0]
    return f"first: {vals[0]}; most recent: {vals[-1]}"


def test_golds_recomputed_two_ways(ref, qs):
    gen = loader.gen_wsc()
    hand = [{"value": "A", "date": "2000-01-01"}, {"value": "B", "date": "2000-02-01"},
            {"value": "A", "date": "2000-03-01"}]
    assert gen.tenure_gold(hand, date(2000, 3, 15)) == ("A", True)
    assert gen.tenure_gold(hand[:2], date(2000, 3, 3))[1] is False
    for v in VOLS:
        rep = loader.check_golds(ref[v], qs[v])
        assert rep["mismatches"] == [] and rep["ok"] == rep["total"] == loader.EXPECTED[v]["questions"]
        chains = {e["uid"]: e["chain"] for e in ref[v]}
        for q in qs[v]:
            assert _indep_gold(q["qtype"], chains[q["uid"]], loader.today_of(q["question"])) == q["gold"], q["qid"]


def test_verify_report():
    rep = loader.verify()
    assert rep["ok"], rep["problems"]
    for v, r in rep["volumes"].items():
        assert all(r["sha256_matches_manifest"].values())
        assert r["eval_corpus_equals_reference_projection"] and r["eval_corpus_extra_keys"] == []


# ----------------------------------------------------------------------------- evaluation harness
def test_eval_cli_gold_answers(tmp_path, qs):
    for v in VOLS:
        pred = tmp_path / f"gold_{v}.jsonl"
        pred.write_text("".join(json.dumps({"qid": q["qid"], "answer": str(q["gold"])}) + "\n" for q in qs[v]),
                        encoding="utf-8")
        out = tmp_path / f"judged_{v}.jsonl"
        assert ev.main(["--volume", v, "--pred", str(pred), "--judge", "none", "--out", str(out)]) == 0
        rows = [json.loads(l) for l in out.read_text(encoding="utf-8").splitlines() if l.strip()]
        assert len(rows) == len(qs[v]) and all(r["judge_correct"] for r in rows)
        with pytest.raises(SystemExit):
            ev.main(["--volume", v, "--pred", str(pred), "--judge", "none", "--out", str(out)])   # refuses overwrite
        mech = ev.judge_rows(ev.load_preds(pred), {q["qid"]: q for q in qs[v]}, "mech")
        cnt = [r for r in mech.values() if r["qtype"] in ("change_count", "count_before")]
        assert len(cnt) == 2 * len(qs[v]) // 4 and all(r["judge_correct"] is True for r in cnt)
        assert all(r["judge_correct"] is None for r in mech.values() if r["qtype"] not in ("change_count", "count_before"))


def test_judge_none_and_mcnemar():
    assert ev.judge_none(2, "I changed it twice.") and ev.judge_none(2, "Answer: 2") and not ev.judge_none(2, "three")
    assert ev.judge_none("first: CERN; most recent: MIT", "The first was cern, the most recent MIT.")
    a = {f"q{i}": {"judge_correct": i < 4} for i in range(5)}
    b = {f"q{i}": {"judge_correct": i < 1} for i in range(5)}
    assert ev.mcnemar(a, b) == (3, 0, 0.25, 5)
    assert ev.mcnemar({}, {}) == (0, 0, 1.0, 0)


def test_stratified_sample(qs):
    q = {x["qid"]: x for x in qs["14K"]}
    rows = {qid: {"qid": qid, "answer": ""} for qid in q}
    s1 = ev.stratified_sample(rows, q, 20, 71)
    assert len(s1) == 20 and s1 == ev.stratified_sample(rows, q, 20, 71)
    assert s1 != ev.stratified_sample(rows, q, 20, 72)
    cells = Counter((q[x]["qtype"], loader.property_of(q[x]["uid"])) for x in s1)
    assert len(cells) == 16 and max(cells.values()) - min(cells.values()) <= 1


def test_claude_runner_fallback_and_budget():
    """FALLBACK verdicts are unjudged; the cap is checked with the last call's cost."""
    class _Res:
        def __init__(self, correct, reason, tin, tout):
            self.correct, self.reason = correct, reason
            self.usage_input_tokens, self.usage_output_tokens = tin, tout

    class _Stub:
        model = "claude-opus-5"
        total_usage = {}
        script = [_Res(True, "ok", 200_000, 0),
                  _Res(True, "FALLBACK containment heuristic after judge failure: x", None, None),
                  _Res(False, "ok", 200_000, 0)]

        def judge(self, *a, **k):
            return self.script.pop(0)

    r = ev.ClaudeJudgeRunner.__new__(ev.ClaudeJudgeRunner)
    r.j, r.model, r.budget, r.spent, r.calls, r.fallbacks, r.last_cost, r.stopped = _Stub(), "claude-opus-5", 2.5, 0.0, 0, 0, 0.0, False
    assert r("q", 1, "a", "change_count") == (True, "ok") and abs(r.spent - 1.0) < 1e-9
    assert r("q", 1, "a", "change_count")[0] is None and r.fallbacks == 1
    assert r("q", 1, "a", "change_count") == (False, "ok") and abs(r.spent - 2.0) < 1e-9
    assert r("q", 1, "a", "change_count") == (None, "BUDGET_STOP") and r.stopped and r.calls == 3


def test_judge_module_shipped():
    src = (ROOT / "qvf" / "judge.py").read_text(encoding="utf-8")
    assert "JUDGE_SYSTEM_PROMPT" in src and "_judge_user_prompt" in src
    doc = (ROOT / "docs" / "judge_prompt.md").read_text(encoding="utf-8")
    assert "## System prompt" in doc and "## User message" in doc
