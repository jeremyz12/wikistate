# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""Reader requests of systems_reference with a recording fake client (no model, no network, no key).

    PYTHONDONTWRITEBYTECODE=1 python -m pytest tests/test_systems_reference_readers.py -q -p no:cacheprovider
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from systems_reference import readers as R  # noqa: E402
from systems_reference.common import READER_MODEL, READER_SYS  # noqa: E402

MEMTEXT = "- (session date: 2001-02-03)\nhello"
QUESTION = "(Today is 2001-02-04.) Where?"


class FakeClient:
    def __init__(self):
        self.calls = []
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **kw):
        self.calls.append(json.loads(json.dumps(kw)))
        return SimpleNamespace(content=[SimpleNamespace(type="text", text="ok")], usage=SimpleNamespace(input_tokens=5, output_tokens=1),
                               stop_reason="end_turn")


def test_chat_prompt_is_the_same_request_in_the_first_run_and_the_rerun():
    c = FakeClient()
    q = {"qid": "x", "question": QUESTION}
    assert R.read_chat(c, MEMTEXT, q) == ("ok", 5, 1)
    _r, isha = R.read_rerun(c, MEMTEXT, q)
    want = R.chat_request(MEMTEXT, QUESTION)
    assert c.calls[0] == c.calls[1] == want
    assert want == {"model": "claude-haiku-4-5", "max_tokens": 300, "temperature": 0.0, "system": READER_SYS,
                    "messages": [{"role": "user", "content": "MEMORIES:\n" + MEMTEXT + "\n\nUSER'S NEW MESSAGE: " + QUESTION}]}
    assert isha == R.rerun_input_sha(MEMTEXT, QUESTION) == hashlib.sha256(
        (READER_SYS + "\x00" + "MEMORIES:\n" + MEMTEXT + "\n\nUSER'S NEW MESSAGE: " + QUESTION).encode("utf-8")).hexdigest()
    assert isha == "41432442ca8b51acc21e92a40f07b90386ab27fa123ec27f74e20403594deb7d"


def test_reader_prompt_constants():
    assert READER_MODEL == "claude-haiku-4-5"
    assert READER_SYS.startswith("You are the user's personal AI assistant. You will be shown MEMORIES")
    assert hashlib.sha256(READER_SYS.encode()).hexdigest()[:12] == hashlib.sha256(R.READER_SYS.encode()).hexdigest()[:12]
    assert R.memories_text([]) == R.memtext_of([]) == "(no memories retrieved)"
    assert R.memories_text(["- a", "- b"]) == R.memtext_of(["- a", "- b"]) == "- a\n- b"


def test_neutral_prompt_request_and_hash():
    system, whole, prefix, suffix, sha1 = R.plain_request(MEMTEXT, QUESTION)
    assert system == "You are a helpful assistant." and prefix + suffix == whole
    assert whole == ("Below is the complete record of my past conversations with you, in chronological order.\n\n"
                     + MEMTEXT + "\n\nQuestion: " + QUESTION)
    assert sha1 == hashlib.sha1((system + "\x00" + whole).encode("utf-8")).hexdigest() == R.neutral_input_sha1(MEMTEXT, QUESTION)
    assert sha1 == "66d417e32064ddad7cdcf249e56f7ca4f3d59464"
    kw = R.neutral_request(READER_MODEL, system, prefix, suffix, R.READER_MAX_TOKENS)
    assert kw["max_tokens"] == 800 and kw["temperature"] == 0.0 and kw["system"] == system
    blocks = kw["messages"][0]["content"]
    assert [b["text"] for b in blocks] == [prefix, suffix]
    assert blocks[0]["cache_control"] == {"type": "ephemeral"} and "cache_control" not in blocks[1]
    assert "temperature" not in R.neutral_request("claude-sonnet-5", system, prefix, suffix, 800)


def test_live_client_refuses_without_live():
    with pytest.raises(SystemExit):
        R.live_client(False)


def test_session_sort_is_by_date_and_stable():
    e = {"sessions": [{"date": "2001-01-02", "i": 0}, {"date": "2000-05-05", "i": 1}, {"date": "2001-01-02", "i": 2}]}
    assert [s["i"] for s in R.sorted_sessions(e)] == [1, 0, 2]


def test_readers_command_line_prints_a_request(tmp_path, capsys):
    inp = tmp_path / "x.jsonl"
    inp.write_text(json.dumps({"question_id": "q1", "uid": "u", "memtext": MEMTEXT}) + "\n", encoding="utf-8")
    qs = tmp_path / "q.jsonl"
    qs.write_text(json.dumps({"qid": "q1", "uid": "u", "question": QUESTION}) + "\n", encoding="utf-8")
    assert R.main(["--inputs", str(inp), "--question-id", "q1", "--questions", str(qs)]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["request"] == R.chat_request(MEMTEXT, QUESTION) and out["input_sha"] == R.rerun_input_sha(MEMTEXT, QUESTION)
    assert R.main(["--inputs", str(inp), "--question-id", "q1", "--questions", str(qs), "--prompt", "neutral"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["input_sha1"] == R.neutral_input_sha1(MEMTEXT, QUESTION)
