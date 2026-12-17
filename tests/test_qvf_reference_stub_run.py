# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""Zero-API end-to-end test of the QVF reference design: the six steps on release histories
with the deterministic stub client (no model, no network, no key).

    PYTHONDONTWRITEBYTECODE=1 python -m pytest tests/test_qvf_reference_stub_run.py -q -p no:cacheprovider

The outputs of the stub are not results; the test checks the plumbing only.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("pydantic")

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from qvf_reference import paths, read, verify, write  # noqa: E402
from qvf_reference.__main__ import main  # noqa: E402

UID = "wikiP108018"          # one of the 30 histories that are in all three volumes


def _jsonl(p: Path) -> list:
    return [json.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]


def _run(volume: str, out: Path, *extra) -> int:
    return main(["run", "--volume", volume, "--uid", UID, "--out", str(out), *extra])


def test_stub_run_six_steps_on_one_history(tmp_path, capsys):
    out = tmp_path / "a"
    assert _run("14K", out) == 0
    printed = capsys.readouterr().out
    assert "STUB: no model is called" in printed and '"stub": true' in printed and '"usd": 0.0' in printed
    assert sorted(p.name for p in out.iterdir()) == ["answers.stub.jsonl", "rows.stub.jsonl", f"{UID}.cards.stub.json",
                                                     f"{UID}.cards_before_audit.stub.json", f"{UID}.ledger.stub.txt"]
    entry = paths.load_history("14K", UID)
    before = json.loads((out / f"{UID}.cards_before_audit.stub.json").read_text(encoding="utf-8"))
    store = json.loads((out / f"{UID}.cards.stub.json").read_text(encoding="utf-8"))
    # Steps 1-3
    assert before["n_batches"] == len(write.split_into_batches(write.history_payload(entry))) == 1
    assert (store["uid"], store["schema"], store["valnorm"], store["failed_batches"], store["stub"]) == (UID, "lean", True, 0, True)
    assert len(store["records"]) == len(before["records"]) >= 1
    for card, raw in zip(store["records"], before["records"]):
        assert list(raw)[:10] == list(verify.CARD_FIELDS)
        assert verify.stored_card(card) == raw
        assert card["slot_class"] == write.classify_slot(card["slot"])[0] and card["owner"] == "user"
        assert card["source_memory_id"].startswith(UID + "/s")
    assert verify.replay_step3(store["records"])["step3_equal"] == len(store["records"])
    # Step 4
    assert store["entail_model"] == write.MODEL
    for card in store["records"]:
        in_chain = card["slot_class"].split(":")[0] in write.CHAIN
        assert (card["assertion_type"] == "unjudged") == (not in_chain)
        assert "stub" in card["entail_reason"] or not in_chain
    kept = write.keep_by_type(store["records"])
    # Step 5
    ledger = (out / f"{UID}.ledger.stub.txt").read_text(encoding="utf-8")
    assert ledger == read.render_card_ledger(entry, kept) and ledger.count("\n") + 1 == len(kept)
    # Step 6
    rows = _jsonl(out / "rows.stub.jsonl")
    questions = paths.load_questions("14K", UID)
    assert [r["qid"] for r in rows] == [q["qid"] for q in questions] and len(rows) == 4
    for r, q in zip(rows, questions):
        assert r["stub"] is True and r["reader_paid_usd"] == 0.0 and r["protocol_deviation"] is False
        assert r["context_sha1"] == read.sha1(ledger)
        assert r["input_sha1"] == read.request_sha1(read.build_request(q["question"], ledger))
        assert r["answer"] == f"STUB-NO-MODEL ({len(kept)} ledger entries)" and read.parse_answer(r["raw_trace"])[0] == r["answer"]
        assert (r["reader_model"], r["reader_max_tokens"], r["volume"]) == ("claude-haiku-4-5", 800, "14K")
    assert _jsonl(out / "answers.stub.jsonl") == [{"qid": r["qid"], "answer": r["answer"]} for r in rows]


def test_stub_run_is_deterministic_and_never_overwrites(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    assert _run("42K", a) == 0 and _run("42K", b) == 0
    names = sorted(p.name for p in a.iterdir())
    assert names == sorted(p.name for p in b.iterdir())
    for n in names:
        if n == "rows.stub.jsonl":            # rows carry the wall-clock seconds of the stub call
            ra, rb = _jsonl(a / n), _jsonl(b / n)
            assert [{k: v for k, v in r.items() if k != "latency_s"} for r in ra] == [{k: v for k, v in r.items() if k != "latency_s"} for r in rb]
        else:
            assert (a / n).read_bytes() == (b / n).read_bytes(), n
    with pytest.raises(SystemExit, match="refusing to overwrite"):
        _run("42K", a)


def test_stub_run_on_a_long_history_uses_two_batches(tmp_path, capsys):
    out = tmp_path / "long"
    assert _run("104K", out) == 0
    before = json.loads((out / f"{UID}.cards_before_audit.stub.json").read_text(encoding="utf-8"))
    assert before["n_batches"] == 2 and "Steps 1-3  2 batch(es), 2 extraction call(s)" in capsys.readouterr().out
    assert [c["record_id"] for c in before["records"]].count("r1") == 2     # record ids restart in every call


def test_read_and_ledger_commands_on_a_card_file(tmp_path, capsys):
    out = tmp_path / "a"
    assert _run("14K", out) == 0
    cards = out / f"{UID}.cards.stub.json"
    capsys.readouterr()
    assert main(["ledger", "--volume", "14K", "--uid", UID, "--ledger", str(cards)]) == 0
    assert capsys.readouterr().out == (out / f"{UID}.ledger.stub.txt").read_text(encoding="utf-8") + "\n"
    assert main(["read", "--volume", "14K", "--uid", UID, "--ledger", str(cards), "--out", str(tmp_path / "r")]) == 0
    strip = lambda rows: [{k: v for k, v in r.items() if k != "latency_s"} for r in rows]  # noqa: E731
    assert strip(_jsonl(tmp_path / "r" / "rows.stub.jsonl")) == strip(_jsonl(out / "rows.stub.jsonl"))


def test_stub_run_without_key_sdk_or_network(tmp_path):
    """A fresh interpreter without any key variable and with dead proxy / API addresses: the stub run
    must pass, and must not import the SDK, an HTTP client, a key-file loader or the judge module."""
    code = ("import sys\n"
            "from qvf_reference.__main__ import main\n"
            f"rc = main(['run', '--volume', '14K', '--uid', '{UID}', '--out', sys.argv[1]])\n"
            "bad = [m for m in ('anthropic', 'httpx', 'requests', 'urllib3', 'dotenv', 'qvf', 'openai') if m in sys.modules]\n"
            "print('BAD', bad)\n"
            "sys.exit(rc or (1 if bad else 0))\n")
    env = {k: v for k, v in os.environ.items() if not any(x in k.upper() for x in ("API_KEY", "TOKEN", "SECRET"))}
    env.update({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": str(ROOT), "PYTHONUTF8": "1", "ANTHROPIC_BASE_URL": "http://127.0.0.1:9",
                "HTTP_PROXY": "http://127.0.0.1:9", "HTTPS_PROXY": "http://127.0.0.1:9"})
    r = subprocess.run([sys.executable, "-B", "-c", code, str(tmp_path / "sub")], cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=300)
    assert r.returncode == 0 and "BAD []" in r.stdout, r.stdout[-2000:] + r.stderr[-2000:]


def test_live_mode_refuses_without_a_key(tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(SystemExit, match="ANTHROPIC_API_KEY"):
        _run("14K", tmp_path / "live", "--live", "--budget-usd", "0")
    assert not any((tmp_path / "live").glob("*.jsonl"))
