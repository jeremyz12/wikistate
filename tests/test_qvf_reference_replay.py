# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""Zero-API replay of the registered QVF runs through the code steps of the reference design.

    PYTHONDONTWRITEBYTECODE=1 python -m pytest tests/test_qvf_reference_replay.py -q -p no:cacheprovider

Inputs, all shipped: the histories and questions of ``data/eval/``, the ledgers of the registered
runs (cards of Step 2 with the audit labels of Step 4) and the registered per-question rows
(two runs on each of the three volumes, 120 questions each).  For every row the test rebuilds the
reader input with this package and compares its sha1 with the one the run stored.  The reader
input text itself was not stored by the runs; ``input_sha1`` covers the whole request.
Standard library only.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from qvf_reference import paths, read, verify, write  # noqa: E402
from qvf_reference.__main__ import main  # noqa: E402

# registered numbers: extracted cards, kept cards, correct answers of run 1 and run 2 (of 120)
EXPECTED = {"14K": (1615, 1318, 115, 113), "42K": (4946, 4226, 99, 98), "104K": (14657, 12292, 81, 81)}
UNKNOWN_TURN_CARDS = {"14K": 0, "42K": 3, "104K": 7}


@pytest.fixture(scope="module")
def report():
    have = verify.available()
    assert all(have[v]["ledgers"] == 30 and have[v]["row_files"] == [1, 2] for v in paths.VOLUMES), have
    return verify.verify_all()


def test_every_registered_row_is_replayed(report):
    assert report["rows"] == 720 and report["mismatches"] == [] and report["all_equal"] is True
    assert sorted(report["volumes"]) == sorted(paths.VOLUMES)


@pytest.mark.parametrize("volume", paths.VOLUMES)
def test_replay_counts(report, volume):
    cards, kept, right1, right2 = EXPECTED[volume]
    for run, right in (("run1", right1), ("run2", right2)):
        c = report["volumes"][volume][run]
        assert (c["histories"], c["rows"]) == (30, 120)
        assert c["step1_batches_equal"] == 30                               # Step 1: number of batches of every history
        assert c["cards"] == c["step3_equal"] == cards                      # Step 3: keys and value of every card
        assert c["audit_scope_equal"] == cards and c["error_labels"] == 0   # Step 4: which cards were audited
        assert c["kept"] == kept                                            # Step 4: filter by assertion type
        assert c["question_text_equal"] == 120
        assert c["step5_context_sha1_equal"] == 120                         # Step 5: ledger text
        assert c["step6_input_sha1_equal"] == 120                           # Step 6: the whole reader request
        assert c["step6_answer_line_equal"] == 120                          # Step 6: answer line of the stored trace
        assert c["correct_archived"] == right


def test_ledger_files_and_rows_agree_with_the_release_files():
    for v in paths.VOLUMES:
        hist = paths.load_histories(v)
        qids = {q["qid"]: q for q in paths.load_questions(v)}
        files = sorted(paths.ledger_dir(v).glob("*.json"))
        assert len(files) == 30
        unknown = 0
        for f in files:
            j = paths.load_ledger(f)
            assert j["uid"] == f.stem and j["uid"] in hist
            assert (j["schema"], j["valnorm"], j["failed_batches"], j["entail_model"]) == ("lean", True, 0, "claude-haiku-4-5")
            turns = set(read._mem_dates(hist[j["uid"]]))
            cited = [c["source_memory_id"] for c in j["records"]]
            assert all(m.startswith(j["uid"] + "/") for m in cited)
            unknown += sum(m not in turns for m in cited)
            assert all(set(verify.CARD_FIELDS) | set(verify.AUDIT_FIELDS) <= set(c) for c in j["records"])
        assert unknown == UNKNOWN_TURN_CARDS[v]                              # cards whose model-written turn id does not exist
        for k in paths.RUNS:
            rows = paths.read_jsonl(paths.rows_path(v, k))
            assert len(rows) == len({r["question_id"] for r in rows}) == 120
            assert all(r["question_id"] in qids and qids[r["question_id"]]["uid"] == r["uid"] and r["set"] == v and r["run"] == k for r in rows)
            assert all(r["reader_model"] == read.READER_MODEL and r["reader_max_tokens"] == read.READER_MAXTOK and r["stub"] is False for r in rows)
            assert {r["uid"] for r in rows} == {f.stem for f in files}


def test_a_changed_ledger_or_question_is_detected():
    v = "14K"
    rows = paths.read_jsonl(paths.rows_path(v, 1))
    uid = rows[0]["uid"]
    mine = [r for r in rows if r["uid"] == uid]
    entry = paths.load_history(v, uid)
    ledger = paths.load_ledger(paths.ledger_dir(v) / f"{uid}.json")
    questions = {q["qid"]: q["question"] for q in paths.load_questions(v, uid)}
    assert verify.replay_history(entry, ledger, mine, questions)["mismatches"] == []
    kept = [c for c in ledger["records"] if c["assertion_type"] in write.KEEP]
    changed = dict(ledger, records=[c for c in ledger["records"] if c is not kept[0]])
    assert len(verify.replay_history(entry, changed, mine, questions)["mismatches"]) == len(mine)
    q2 = {k: x + " " for k, x in questions.items()}
    res = verify.replay_history(entry, ledger, mine, q2)
    assert len(res["mismatches"]) == len(mine) and all(m["context_sha1_equal"] and not m["input_sha1_equal"] for m in res["mismatches"])


def test_verify_command(capsys):
    assert main(["verify"]) == 0
    out = capsys.readouterr().out
    assert "720 rows replayed; all equal" in out and "104K run1" in out
