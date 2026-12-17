# -*- coding: utf-8 -*-
"""Zero-cost tests of data/held_out_histories/ and outputs/held_out/: 30 held-out 104K histories in one file, with
the ledgers of the reference design and the per-question rows of its two reads and of Claude Haiku 4.5 on them.

The chains are in no volume and not among the further histories, every gold can be recomputed, the evaluation
copies are projections of the reference copies, no session stands twice in a history, the rows are the 120
questions of the folder, the reader input of every row of the reference design can be rebuilt from its ledger,
and the documents state the counts that the files give.

Unlike the three volumes and the further histories, a session can stand in two of these histories: by the text of
its five turns, 14 sessions that announce no state do (the builder's record of the filler pool counts 464 pool
sessions; one pool session can carry other inserted lines from one use to the next).  The count is asserted here.

    PYTHONDONTWRITEBYTECODE=1 python -m pytest tests/test_held_out_histories.py -q -p no:cacheprovider
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from qvf_reference import paths, read, verify  # noqa: E402
from wikistate import eval_wikistate as ev  # noqa: E402
from wikistate import loader  # noqa: E402

HO = ROOT / "data" / "held_out_histories"
OUT = ROOT / "outputs" / "held_out"
REF = HO / "reference" / "corpus_104K_held_out.json"
EVAL = HO / "eval" / "corpus_104K_held_out.eval.json"
Q_REF = HO / "reference" / "questions_104K_held_out.jsonl"
Q_EVAL = HO / "eval" / "questions_104K_held_out.eval.jsonl"
LEDGERS = OUT / "qvf" / "ledgers"
ROWS = {1: OUT / "qvf" / "rows" / "qvf_104K_held_out_run1.jsonl", 2: OUT / "qvf" / "rows" / "qvf_104K_held_out_run2.jsonl"}
PLAIN = OUT / "readers" / "haiku_full_history_104K_held_out.jsonl"
SET = "104K_held_out"
UID_RE = re.compile(r"^wikiP(?:108|39|54|551)\d+$")
MIX = {"employer": 8, "position": 13, "team": 8, "residence": 1}
STATES_PER_CHAIN = {3: 6, 4: 11, 5: 2, 6: 4, 7: 2, 8: 5}
CARDS, KEPT = 14685, 12457                                  # extracted cards, cards shown to the reader
CORRECT = {1: 97, 2: 96, "plain": 11}                       # correct answers of 120
KEPT_TYPES = ("start", "unclear", "unjudged", "ended")
DROPPED = {"arm", "qset", "line", "data_file", "questions_file", "version", "started", "ended", "input_chars", "context_note",
           "reader_call", "context_kind"}
_HAN_RANGES = ((0x2E80, 0x2FDF), (0x3000, 0x303F), (0x3040, 0x30FF), (0x3400, 0x4DBF), (0x4E00, 0x9FFF), (0xF900, 0xFAFF), (0xFF00, 0xFFEF))
HAN_RE = re.compile("[" + "".join(chr(a) + "-" + chr(b) for a, b in _HAN_RANGES) + "]")


def _json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def _jsonl(p: Path) -> list:
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def _flat(rel: str) -> str:
    return " ".join((ROOT / rel).read_text(encoding="utf-8").split())


def _correct(rows: list) -> int:
    return sum(r["judge_correct"] is True and not r.get("judge_fallback") and not r.get("reader_error") for r in rows)


def test_30_histories_whose_chains_are_in_no_other_part_of_the_package():
    ref, qs = _json(REF), _jsonl(Q_REF)
    uids = [e["uid"] for e in ref]
    assert len(ref) == 30 and len(qs) == 120 and len(set(uids)) == 30
    assert all(UID_RE.match(u) for u in uids) and not any(re.search(r"-Q\d", u) for u in uids)
    short = loader.load_corpus(volume="14K")
    taken = {e["uid"] for e in short}
    for v in ("42K", "104K"):
        taken |= {e["uid"] for e in loader.load_corpus(volume=v)}
    for k in (1, 2, 3):
        taken |= {e["uid"] for e in _json(ROOT / "data" / "further_histories" / "reference" / f"corpus_104K_further_p{k}.json")}
    assert not set(uids) & taken
    # no chain of this folder is a chain of the 144 (same attribute, same values in the same order)
    known = {(e["slot"], tuple(c["value"] for c in e["chain"])) for e in short}
    assert not any((e["slot"], tuple(c["value"] for c in e["chain"])) in known for e in ref)
    assert Counter(e["slot"] for e in ref) == MIX
    assert all(e["type"] == "WIKISTATE" and loader.slot_of(e["uid"]) == e["slot"] for e in ref)
    assert Counter(len(e["chain"]) for e in ref) == STATES_PER_CHAIN


def test_chains_questions_and_golds():
    ref, qs = _json(REF), _jsonl(Q_REF)
    for e in ref:
        chain = e["chain"]
        assert 3 <= len(chain) <= 8 and all(set(c) == {"value", "date", "state_span"} for c in chain)
        days = [date.fromisoformat(c["date"]) for c in chain]
        assert days == sorted(days) and len(set(days)) == len(days)             # every date is a day, in order
        assert len({c["value"] for c in chain}) == len(chain)                   # no chain returns to an earlier value
        inside, total = loader.anchors_in_own_session(e)                        # the announcing sentence is in its own session
        assert inside == total == len(chain)
    assert Counter(q["uid"] for q in qs) == {e["uid"]: 4 for e in ref}
    assert len({q["qid"] for q in qs}) == 120
    for q in qs:
        assert set(q) == {"uid", "qid", "qtype", "question", "gold"}
        assert q["qid"].startswith(q["uid"] + "_v30b") and loader.qtype_of(q["qid"]) == q["qtype"]
    assert all(Counter(q["qtype"] for q in qs if q["uid"] == e["uid"]) == {t: 1 for t in loader.QTYPES} for e in ref)
    res = loader.check_golds(ref, qs)
    assert res["ok"] == res["total"] == 120 and res["mismatches"] == []


def test_evaluation_copies_are_projections_without_chain_and_gold():
    ref, evc, qs, qe = _json(REF), _json(EVAL), _jsonl(Q_REF), _jsonl(Q_EVAL)
    assert [e["uid"] for e in evc] == [e["uid"] for e in ref]
    for r, e in zip(ref, evc):
        assert set(r) == {"uid", "type", "slot", "chain", "sessions", "attribution", "v30_build"} and "probing_queries" not in r
        assert set(e) == {"uid", "type", "slot", "attribution", "sessions"} and "chain" not in e
        assert e == loader.eval_projection(r)
        assert all(set(s) == {"date", "turns"} for s in e["sessions"])
        assert all(set(s) == {"date", "turns", "chain_index"} for s in r["sessions"])
        assert "[QID withheld]" in e["attribution"] and not re.search(r"Q\d", e["attribution"])
        assert f" {loader.property_of(e['uid'])} " in e["attribution"]
    assert qe == [{key: q[key] for key in ("uid", "qid", "qtype", "question")} for q in qs]
    assert all(set(q) == loader.EVAL_QUESTION_KEYS for q in qe)


def test_sessions_and_the_counts_of_the_description():
    ref = _json(REF)
    sessions = turns = states = 0
    per_history, in_histories = [], Counter()
    for e in ref:
        n = len(e["sessions"])
        per_history.append(n)
        sessions += n
        turns += sum(len(s["turns"]) for s in e["sessions"])
        states += len(e["chain"])
        assert all(len(s["turns"]) == 5 for s in e["sessions"])
        assert [s["date"] for s in e["sessions"]] == sorted(s["date"] for s in e["sessions"])
        assert sorted(s["chain_index"] for s in e["sessions"] if s.get("chain_index") is not None) == list(range(len(e["chain"])))
        for i, c in enumerate(e["chain"]):                                      # the announcing session carries the date of its state
            assert [s["date"] for s in e["sessions"] if s.get("chain_index") == i] == [c["date"]]
        every = [json.dumps(s["turns"], ensure_ascii=False, sort_keys=True) for s in e["sessions"]]
        assert len(set(every)) == len(every)                                    # no session twice within a history
        in_histories.update({json.dumps(s["turns"], ensure_ascii=False, sort_keys=True) for s in e["sessions"] if s.get("chain_index") is None})
    assert (sessions, turns, states) == (10213, 51065, 150)
    # across histories a session can stand twice: 14 of the 10,049 distinct sessions that announce no state, none in three
    assert Counter(in_histories.values()) == {1: 10035, 2: 14}
    facts = _json(HO / "reference" / "facts.json")
    assert (facts["histories"], facts["questions"], facts["sessions"], facts["turns"], facts["states"]) == (30, 120, sessions, turns, states)
    assert facts["sessions_per_history"]["min"] == min(per_history) and facts["sessions_per_history"]["max"] == max(per_history)
    assert facts["uids"] == [e["uid"] for e in ref]
    assert facts["sessions_by_the_text_of_their_turns"]["in_two_histories"] == 14
    text = _flat("data/held_out_histories/README.md")
    for needle in ("120", f"{sessions:,}", f"{turns:,}", f"{states:,}", "not part of the three volumes", "no memory system was run",
                   "464 of the 9,149", "| Reference design, first read | 97 | 80.8% |", "| Claude Haiku 4.5 on the full history, one read | 11 | 9.2% |"):
        assert needle in text, needle
    sheet = _flat("docs/DATASHEET.md")
    assert "### 3.7 Held-out histories at 104K" in sheet and f"| Sessions | {sessions:,} | 10,228 |" in sheet
    readme = _flat("README.md")
    assert "## Held-out histories at 104K" in readme and "`data/held_out_histories/`" in readme and "`outputs/held_out/`" in readme


def test_two_ideographs_in_one_announcing_line():
    """The package holds no character of the Han, kana or full-width ranges except two ideographs in one announcing
    line of this folder (written by the rendering model, outside the announcing sentence); the rule of
    tests/test_wikistate_v30c_r2_additions.py excepts the two corpus files, and this test pins what they hold."""
    for path in (REF, EVAL):
        hits = []
        for e in _json(path):
            for i, s in enumerate(e["sessions"]):
                for j, t in enumerate(s["turns"]):
                    hits += [(e["uid"], i, j)] * len(HAN_RE.findall(t))
        assert hits == [("wikiP39910", 94, 0)] * 2, path.name
    entry = next(e for e in _json(REF) if e["uid"] == "wikiP39910")
    session = entry["sessions"][94]
    assert session["chain_index"] == 2 and loader.decode_turn(session["turns"][0])[0] == "user"
    assert not any(HAN_RE.search(c["value"]) or HAN_RE.search(c["state_span"]) for e in _json(REF) for c in e["chain"])
    for p in sorted((_p for _p in ROOT.rglob("*") if ".git" not in _p.relative_to(ROOT).parts)):                                           # nowhere else in the package
        if p.is_file() and p not in (REF, EVAL) and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts and p.suffix != ".pyc":
            assert not HAN_RE.search(p.read_text(encoding="utf-8", errors="ignore")), p.relative_to(ROOT).as_posix()


def test_ledgers_of_the_held_out_histories():
    hist = {e["uid"]: e for e in _json(EVAL)}
    files = sorted(LEDGERS.glob("*.json"))
    assert [f.stem for f in files] == sorted(hist)
    cards = kept = 0
    for f in files:
        led = _json(f)
        assert led["uid"] == f.stem and UID_RE.match(led["uid"])
        assert "derived_from" not in led and "src_sha256" not in led
        assert (led["schema"], led["valnorm"], led["failed_batches"], led["entail_model"]) == ("lean", True, 0, "claude-haiku-4-5")
        for r in led["records"]:
            assert r["source_memory_id"].startswith(led["uid"] + "/s"), (f.name, r["record_id"])
            assert set(verify.CARD_FIELDS) | set(verify.AUDIT_FIELDS) <= set(r)
            cards += 1
            kept += r["assertion_type"] in KEPT_TYPES
    assert (cards, kept) == (CARDS, KEPT)


def test_rows_are_the_120_questions_of_the_folder():
    questions = {q["qid"]: q for q in _jsonl(Q_REF)}
    files = {1: (ROWS[1], "answer_line"), 2: (ROWS[2], "answer_line"), "plain": (PLAIN, "full_response")}
    for key, (path, kind) in files.items():
        rows = _jsonl(path)
        assert len(rows) == 120 and {r["question_id"] for r in rows} == set(questions), path.name
        for r in rows:
            q = questions[r["question_id"]]
            assert r["uid"] == q["uid"] and r["question"] == q["question"] and r["gold_answer"] == q["gold"] and r["question_type"] == q["qtype"]
            assert r["set"] == SET and r["run"] == (key if key != "plain" else 1) and r["stub"] is False and r["judged_text_kind"] == kind
            assert r["reader_model"] == read.READER_MODEL and r["reader_max_tokens"] == read.READER_MAXTOK and r["judge_model"] == "claude-opus-5"
            assert isinstance(r["answer"], str) and isinstance(r["judge_correct"], bool) and not (DROPPED & set(r)), r["question_id"]
        assert not any(r.get("judge_fallback") or r.get("reader_error") for r in rows), path.name
        assert _correct(rows) == CORRECT[key], path.name
        judged = ev.judge_rows(ev.load_preds(path), questions, "archived")      # the harness reads the rows
        assert len(judged) == 120 and sum(r["judge_correct"] is True for r in judged.values()) == CORRECT[key], path.name
    first = {r["question_id"]: r["judge_correct"] for r in _jsonl(ROWS[1])}
    plain = {r["question_id"]: r["judge_correct"] for r in _jsonl(PLAIN)}
    assert (sum(first[q] and not plain[q] for q in first), sum(plain[q] and not first[q] for q in first)) == (88, 2)
    assert [sum(r["protocol_deviation"] is True for r in _jsonl(ROWS[k])) for k in (1, 2)] == [6, 4]


def test_reader_input_of_every_row_is_rebuilt_from_the_ledgers():
    """The replay of tests/test_qvf_reference_replay.py, on the held-out histories (`python -m qvf_reference verify`
    covers the three volumes only)."""
    hist = paths.load_histories("104K", EVAL)
    questions = {q["qid"]: q["question"] for q in paths.read_jsonl(Q_EVAL)}
    ledgers = {f.stem: paths.load_ledger(f) for f in sorted(LEDGERS.glob("*.json"))}
    for k in (1, 2):
        by_uid = {}
        for r in paths.read_jsonl(ROWS[k]):
            by_uid.setdefault(r["uid"], []).append(r)
        assert sorted(by_uid) == sorted(hist)
        c, mismatches = Counter(), []
        for uid, rows in by_uid.items():
            res = verify.replay_history(hist[uid], ledgers[uid], rows, questions)
            c.update(res["counts"])
            mismatches += res["mismatches"]
        assert mismatches == []
        assert (c["histories"], c["rows"]) == (30, 120)
        assert c["histories_with_n_batches"] == c["step1_batches_equal"] == 30   # Step 1: number of batches of every history
        assert c["cards"] == c["step3_equal"] == CARDS                           # Step 3: keys and value of every card
        assert c["audit_scope_equal"] == CARDS and c["error_labels"] == 0        # Step 4: which cards were audited
        assert c["kept"] == KEPT                                                 # Step 4: filter by assertion type
        assert c["question_text_equal"] == 120
        assert c["step5_context_sha1_equal"] == 120                              # Step 5: ledger text
        assert c["step6_input_sha1_equal"] == 120                                # Step 6: the whole reader request
        assert c["step6_answer_line_equal"] == 120                               # Step 6: answer line of the stored trace
    # a changed ledger is detected
    uid = sorted(hist)[0]
    mine = [r for r in paths.read_jsonl(ROWS[1]) if r["uid"] == uid]
    kept = [x for x in ledgers[uid]["records"] if x["assertion_type"] in KEPT_TYPES]
    changed = dict(ledgers[uid], records=[x for x in ledgers[uid]["records"] if x is not kept[0]])
    assert len(verify.replay_history(hist[uid], changed, mine, questions)["mismatches"]) == len(mine) == 4


def test_index_and_manifest_list_the_files():
    block = _json(ROOT / "outputs" / "index.json")["held_out_histories"]
    listed = {x["path"]: x for x in block["files"]}
    on_disk = sorted(p.relative_to(ROOT).as_posix() for p in OUT.rglob("*.jsonl"))
    assert sorted(listed) == on_disk and len(on_disk) == 3
    for path, x in listed.items():
        rows = _jsonl(ROOT / path)
        assert x["rows"] == len(rows) == 120 and x["correct"] == _correct(rows) and x["accuracy_percent"] == round(100 * x["correct"] / 120, 1)
        assert x["set"] == SET
    assert sorted(x["correct"] for x in listed.values()) == sorted(CORRECT.values())
    assert block["ledgers"] == {"folder": "outputs/held_out/qvf/ledgers", "files": 30, "cards": CARDS, "kept": KEPT}
    assert block["questions"] == "data/held_out_histories/reference/questions_104K_held_out.jsonl"
    files = loader.manifest()["files"]
    mine = sorted(rel for rel in files if rel.startswith(("data/held_out_histories/", "outputs/held_out/")))
    assert len(mine) == 6 + 33 and "tests/test_held_out_histories.py" in files
    assert sorted(p.relative_to(ROOT).as_posix() for d in (HO, OUT) for p in d.rglob("*") if p.is_file()) == mine
