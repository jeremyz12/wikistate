# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""Zero-API unit tests of the QVF reference design: prompts, schemas and the code steps.

    PYTHONDONTWRITEBYTECODE=1 python -m pytest tests/test_qvf_reference_units.py -q -p no:cacheprovider

No model is called and no network is used: the model steps get scripted fake clients.
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from qvf_reference import llm, prompts, read, verify, write  # noqa: E402

PKG = ROOT / "qvf_reference"
DASH = chr(0x2014)


def _sha256(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


# ----------------------------------------------------------------------------- prompts and alias table
def test_prompt_texts_are_the_pinned_ones():
    assert {k: _sha256(v) for k, v in prompts.PROMPTS.items()} == prompts.PROMPT_SHA256
    assert [len(prompts.EXTRACTION_PROMPT), len(prompts.AUDIT_PROMPT), len(prompts.READER_PROMPT)] == [1497, 1834, 1197]
    assert prompts.EXTRACTION_PROMPT.count(DASH) == 2 and prompts.AUDIT_PROMPT.count(DASH) == 2
    assert all(ord(c) < 128 for c in prompts.READER_PROMPT)
    assert sum(1 for ln in prompts.EXTRACTION_PROMPT.split("\n") if ln[:2] in ("1.", "2.", "3.", "4.", "5.", "6.", "7.")) == 7


def test_prompt_files_and_doc_equal_the_constants():
    doc = (ROOT / "docs" / "QVF_REFERENCE.md").read_bytes().decode("utf-8").replace("\r\n", "\n")
    for key, name in prompts.PROMPT_FILES.items():
        raw = (PKG / "prompts" / name).read_bytes()
        text = prompts.PROMPTS[key]
        assert raw.decode("utf-8").replace("\r\n", "\n") == text, name
        assert "```text\n" + text.rstrip("\n") + "\n```" in doc, key           # section 7 of the docs page
        assert prompts.PROMPT_SHA256[key] in doc


def test_reader_prompt_placeholders():
    out = prompts.READER_PROMPT.format(question="QQ", transcript="TT")
    assert "## Question: QQ\n\n## Conversation transcript: TT\n\nWork in TWO sections" in out
    assert out.endswith("ANSWER: <the specific value or decision the question asks for>")
    assert "{" not in out and "}" not in out


def test_alias_table():
    assert list(prompts.SLOT_ALIASES) == ["position", "employer", "team", "residence", "device", "location", "relationship"]
    assert set(prompts.SLOT_ALIASES) == write.CHAIN
    assert sum(len(v) for v in prompts.SLOT_ALIASES.values()) == 38
    assert all(ord(c) < 128 for v in prompts.SLOT_ALIASES.values() for a in v for c in a)


# ----------------------------------------------------------------------------- schemas (need pydantic)
def _field_pin(cls) -> str:
    rows = [[n, f.is_required(), (None if f.is_required() else f.default), f.description] for n, f in cls.model_fields.items()]
    return _sha256(json.dumps(rows, ensure_ascii=True))


def test_schemas_are_the_pinned_ones():
    pytest.importorskip("pydantic")
    from qvf_reference import schema
    assert tuple(schema.LeanRecord.model_fields) == schema.CARD_FIELDS == verify.CARD_FIELDS
    assert [n for n, f in schema.LeanRecord.model_fields.items() if f.is_required()] == list(schema.REQUIRED_CARD_FIELDS)
    # names, required flags, defaults and descriptions of every field, as sent in the registered runs
    assert _field_pin(schema.LeanRecord) == "a383faa347cf6a71f7cc3ada8c7e80df4c59ab1d01b787f2b5ebd9cd7180edf7"
    assert _field_pin(schema.CatalogExtractionLean) == "3e28074ecf764e9d2e42924d7cb47757ef9aeb2dc06b71359c0f68488aad2cd0"
    assert _field_pin(schema.Verdict) == "2fe6682aea9b466dd73331bb0646a31e7ba986bb1712feab262fb8b702ac2398"
    top = schema.CatalogExtractionLean.model_json_schema()
    assert top["description"].startswith("The full record contract minus the five fields") and all(ord(c) < 128 for c in top["description"])
    assert "description" not in top["$defs"]["LeanRecord"] and "description" not in schema.Verdict.model_json_schema()
    assert set(schema.Verdict.model_json_schema()["properties"]["assertion_type"]["enum"]) == {
        "start", "restate", "plan", "hypothetical", "task", "other_person", "ended", "unclear"}
    assert write.KEEP == {"start", "unclear", "unjudged", "ended"}


# ----------------------------------------------------------------------------- Step 1
def _entry(n_sessions=3, turns=2, uid="u1", text="x" * 40):
    return {"uid": uid, "sessions": [{"date": f"2001-01-{i + 1:02d}", "turns": [str({"role": "user", "content": f"{text} {i}.{j}"})
                                                                                for j in range(turns)]} for i in range(n_sessions)]}


def test_step1_payload_ids_dates_text():
    e = _entry()
    p = write.history_payload(e)
    assert [x["memory_id"] for x in p] == ["u1/s0#r0", "u1/s0#r1", "u1/s1#r0", "u1/s1#r1", "u1/s2#r0", "u1/s2#r1"]
    assert [x["date"] for x in p] == ["2001-01-01", "2001-01-01", "2001-01-02", "2001-01-02", "2001-01-03", "2001-01-03"]
    assert p[0]["text"] == e["sessions"][0]["turns"][0] and list(p[0]) == ["memory_id", "date", "text"]


def test_step1_greedy_batches():
    p = [{"memory_id": f"u/s0#r{i}", "date": "", "text": "a" * n} for i, n in enumerate([40, 40, 40, 500, 40])]
    # every turn weighs len(text) + 60: 100, 100, 100, 560, 100
    assert [[x["memory_id"][-1] for x in b] for b in write.split_into_batches(p, budget=250)] == [["0", "1"], ["2"], ["3"], ["4"]]
    assert [[x["memory_id"][-1] for x in b] for b in write.split_into_batches(p, budget=200)] == [["0", "1"], ["2"], ["3"], ["4"]]
    assert [[x["memory_id"][-1] for x in b] for b in write.split_into_batches(p, budget=300)] == [["0", "1", "2"], ["3"], ["4"]]
    assert write.split_into_batches(p) == [p] and write.split_into_batches([]) == []
    assert write.BATCH_CHAR_BUDGET == 320000
    flat = [x for b in write.split_into_batches(p, budget=1) for x in b]
    assert flat == p                                                    # an oversized turn still gets its own batch


# ----------------------------------------------------------------------------- Step 2 (scripted fake client)
class FakeParse:
    """messages.parse stand-in: ``rule(batch)`` returns a list of card dicts, or raises."""

    def __init__(self, rule):
        self.rule, self.calls, self.messages = rule, [], self

    def parse(self, **kw):
        self.calls.append(kw)
        user = kw["messages"][0]["content"]
        batch = json.loads(user.split("MEMORY ROUNDS (JSON):\n", 1)[1])
        cards = self.rule(batch)
        return SimpleNamespace(parsed_output=kw["output_format"](records=cards),
                               usage=SimpleNamespace(input_tokens=10 * len(batch), output_tokens=len(cards)))


def _card(mid, slot="employer", value="Acme Inc.", rid="r1", span="I joined Acme Inc.", date=""):
    return {"record_id": rid, "source_memory_id": mid, "source_span": span, "entity": " user ", "slot": slot, "value": value,
            "condition": "", "stated_date": date, "owner": "someone", "slot_class": "wrong"}


def _sizes(client):
    return [len(json.loads(kw["messages"][0]["content"].split("\n", 1)[1])) for kw in client.calls]


def test_step2_request_and_success():
    pytest.importorskip("pydantic")
    e = _entry(n_sessions=2)
    c = FakeParse(lambda batch: [_card(batch[0]["memory_id"])])
    store = write.extract_cards(c, e)
    kw = c.calls[0]
    assert list(kw) == ["model", "max_tokens", "system", "messages", "output_format", "temperature"]
    assert (kw["model"], kw["max_tokens"], kw["temperature"]) == ("claude-haiku-4-5", 16000, 0.0)
    assert kw["system"] == [{"type": "text", "text": prompts.EXTRACTION_PROMPT, "cache_control": {"type": "ephemeral"}}]
    assert kw["messages"][0]["role"] == "user" and kw["output_format"].__name__ == "CatalogExtractionLean"
    assert kw["messages"][0]["content"] == "MEMORY ROUNDS (JSON):\n" + json.dumps(write.history_payload(e), ensure_ascii=False)
    assert list(store) == ["uid", "records", "usage_in", "usage_out", "schema", "valnorm", "failed_batches", "n_batches"]
    assert (store["uid"], store["usage_in"], store["usage_out"], store["schema"], store["valnorm"], store["failed_batches"], store["n_batches"]) == (
        "u1", 40, 1, "lean", True, 0, 1)
    r = store["records"][0]                                             # Step 3 ran: keys overwritten, value normalized
    assert (r["slot_class"], r["owner"], r["value"], r["value_raw"]) == ("employer", "user", "Acme", "Acme Inc.")
    assert list(r) == list(verify.CARD_FIELDS) + ["value_raw"]


def test_step2_halving_on_failure_and_on_empty_large_batch():
    pytest.importorskip("pydantic")
    e = _entry(n_sessions=10, turns=2)                                  # 20 turns, one top-level batch

    def fail_above_five(batch):
        if len(batch) > 5:
            raise RuntimeError("too large")
        return [_card(batch[0]["memory_id"])]

    c = FakeParse(fail_above_five)
    store = write.extract_cards(c, e)
    assert _sizes(c) == [20, 10, 5, 5, 10, 5, 5]                        # depth-first, left half before right half
    assert [r["source_memory_id"] for r in store["records"]] == ["u1/s0#r0", "u1/s2#r1", "u1/s5#r0", "u1/s7#r1"]
    assert store["usage_in"] == 200 and store["failed_batches"] == 0    # failed calls add no usage

    c = FakeParse(lambda batch: [] if len(batch) > 8 else [_card(batch[0]["memory_id"])])
    store = write.extract_cards(c, e)                                   # an empty answer on more than eight turns is a failure
    assert _sizes(c) == [20, 10, 5, 5, 10, 5, 5] and len(store["records"]) == 4

    c = FakeParse(lambda batch: [])                                     # empty answers on small batches are accepted
    store = write.extract_cards(c, _entry(n_sessions=4, turns=2))
    assert _sizes(c) == [8] and store["records"] == [] and store["usage_in"] == 80 and store["failed_batches"] == 0


def test_step2_terminal_failure_stops_the_history(capsys):
    pytest.importorskip("pydantic")

    def always(batch):
        raise RuntimeError("down")

    c = FakeParse(always)
    with pytest.raises(RuntimeError, match="1/1 catalog batches failed terminally"):
        write.extract_cards(c, _entry(n_sessions=20, turns=2))          # 40 turns
    assert _sizes(c)[:5] == [40, 20, 10, 5, 2] and max(_sizes(c)) == 40 and len(c.calls) == 31    # full tree down to depth 4
    assert "catalog batch FAILED (RuntimeError)" in capsys.readouterr().out

    def lose_one_leaf(batch):                                           # a sub-batch that fails for good is skipped silently
        if len(batch) > 3 or batch[0]["memory_id"] == "u1/s0#r0":
            raise RuntimeError("x")
        return [_card(batch[0]["memory_id"])]

    c = FakeParse(lose_one_leaf)
    store = write.extract_cards(c, _entry(n_sessions=4, turns=2))
    assert store["failed_batches"] == 0 and [r["source_memory_id"] for r in store["records"]] == ["u1/s0#r1", "u1/s1#r0", "u1/s2#r0", "u1/s3#r0"]


def test_budget_stop_is_not_swallowed_by_the_halving():
    pytest.importorskip("pydantic")
    c = llm.MeteredClient(FakeParse(lambda batch: [_card(batch[0]["memory_id"])]), budget_usd=0.0)
    with pytest.raises(llm.BudgetStop):
        write.extract_cards(c, _entry())
    assert c.calls == 0 and not issubclass(llm.BudgetStop, Exception)


# ----------------------------------------------------------------------------- Step 3
def test_step3_classify_slot():
    cs = write.classify_slot
    assert cs("employer") == ("employer", "employer")
    assert cs("Current_Employer-Name") == ("employer", "employer")
    assert cs("job title") == ("position", "job")
    assert cs("works for") == ("employer", "works for")
    assert cs("football club") == ("team", "club")
    assert cs("home city") == ("residence", "city")
    assert cs("university position") == ("employer", "university")      # the longest alias decides
    assert cs("workplace") == ("location", "place")
    assert cs("committee member") == ("position", "committee")
    assert cs("Cycling_Activity") == ("other:cycling activity", "")
    assert cs("") == ("other:state", "") and cs(None) == ("other:state", "")


def test_step3_keys_overwrite_the_model_values():
    recs = [_card("u1/s0#r0", slot="diet"), {"slot": "team", "entity": None}]
    out = write._apply_card_keys(recs)
    assert out is recs
    assert (recs[0]["slot_class"], recs[0]["owner"]) == ("other:diet", "user")
    assert (recs[1]["slot_class"], recs[1]["owner"]) == ("team", "")


def test_step3_value_normalization():
    cv = write.canon_value
    assert cv("employer", "Acme Inc.") == "Acme"
    assert cv("employer", "The University of Leeds (lecturer)") == "University of Leeds"
    assert cv("employer", "Siemens, GmbH") == "Siemens"
    assert cv("team", "the Red Lions Ltd") == "Red Lions"
    assert cv("residence", "The Hague (since May)") == "Hague"
    assert cv("residence", "Acme Inc.") == "Acme Inc."                  # company suffix is not removed for residence
    assert cv("position", "the Mayor (acting)") == "the Mayor (acting)"
    assert cv("other:diet", " vegan ") == "vegan"
    assert cv("employer", "(unknown)") == "(unknown)"                   # never normalized to an empty string
    recs = [{"slot": "employer", "slot_class": "employer", "value": "Acme Inc."},
            {"slot": "employer", "slot_class": "employer", "value": "Acme"},
            {"slot": "employer", "slot_class": "employer", "value": " Acme "},
            {"slot": "employer", "value": "the Bank"}, {"slot": "position", "slot_class": "position", "value": None}]
    assert write._apply_valnorm(recs) == 2
    assert recs[0] == {"slot": "employer", "slot_class": "employer", "value": "Acme", "value_raw": "Acme Inc."}
    assert "value_raw" not in recs[1] and recs[2]["value"] == " Acme " and "value_raw" not in recs[2]
    assert recs[3]["value"] == "Bank" and recs[3]["value_raw"] == "the Bank" and recs[4]["value"] is None


# ----------------------------------------------------------------------------- Step 4
def test_step4_turn_text_and_mem_text():
    t = str({"role": "user", "content": "I'm \"here\"."})
    assert write.turn_text(t) == "I'm \"here\"."
    assert write.turn_text("{'role': 'user', 'content': 'cut off, and more") == "{'role': 'user', 'content': 'cut off, and more"
    assert write.turn_text("{'role': 'user', 'content': 'a b', 'x': unquoted}") == "a b"     # regex reader for a broken literal
    assert write.turn_text("plain") == "plain"
    assert write.mem_text({"uid": "u", "sessions": [{"turns": [t, "plain"]}]}) == {"u/s0#r0": "I'm \"here\".", "u/s0#r1": "plain"}


class FakeAudit:
    def __init__(self, rule):
        self.rule, self.calls, self.messages = rule, [], self

    def parse(self, **kw):
        self.calls.append(kw)
        kind, entailed, reason = self.rule(kw["messages"][0]["content"])
        return SimpleNamespace(parsed_output=kw["output_format"](assertion_type=kind, entailed=entailed, reason=reason),
                               usage=SimpleNamespace(input_tokens=7, output_tokens=3))


def test_step4_audit_scope_request_and_labels():
    pytest.importorskip("pydantic")
    long_turn = "I joined Acme. " + "z" * 3000
    e = {"uid": "u", "sessions": [{"date": "2001-01-01", "turns": [str({"role": "user", "content": long_turn}),
                                                                 str({"role": "user", "content": "My sister plays for the Owls."})]}]}
    recs = [{"source_memory_id": "u/s0#r0", "source_span": "I joined Acme.", "slot": "employer", "slot_class": "employer", "value": "Acme"},
            {"source_memory_id": "u/s0#r0", "source_span": "zzz", "slot": "diet", "slot_class": "other:diet", "value": "vegan"},
            {"source_memory_id": "u/s9#r9", "source_span": "My sister plays for the Owls.", "slot": "team", "slot_class": "team", "value": "Owls"},
            {"source_memory_id": "u/s9#r9", "source_span": "not in any turn", "slot": "club", "slot_class": "", "value": "X"},
            {"source_memory_id": "u/s0#r1", "source_span": "s", "slot": "city", "slot_class": "residence", "value": "Y"}]

    def rule(user):
        if '"value": "Y"' in user:
            raise TimeoutError("slow")
        return ("other_person", False, "sister") if "sister" in user.split("\n\nCARD:\n")[1] else ("start", True, "joined")

    c = FakeAudit(rule)
    tin, tout = write.audit_cards(c, e, recs, workers=1)
    assert len(c.calls) == 3 and (tin, tout) == (14, 6)                 # the other: card and the card without a class are not sent
    kw = c.calls[0]
    assert list(kw) == ["model", "max_tokens", "temperature", "system", "messages", "output_format"]
    assert (kw["model"], kw["max_tokens"], kw["temperature"], kw["output_format"].__name__) == ("claude-haiku-4-5", 300, 0.0, "Verdict")
    assert kw["system"] == [{"type": "text", "text": prompts.AUDIT_PROMPT, "cache_control": {"type": "ephemeral"}}]
    assert kw["messages"][0]["content"] == ("SOURCE TEXT (one memory round):\n" + long_turn[:2500] + "\n\nCARD:\n"
                                            + '{"source_span": "I joined Acme.", "slot": "employer", "value": "Acme"}')
    # a card that cites an unknown turn is audited against the first turn that contains its span
    assert c.calls[1]["messages"][0]["content"].startswith("SOURCE TEXT (one memory round):\nMy sister plays for the Owls.\n\nCARD:\n")
    assert [(r["assertion_type"], r["entailed"], r["entail_reason"]) for r in recs] == [
        ("start", True, "joined"), ("unjudged", True, ""), ("other_person", False, "sister"), ("unjudged", True, ""),
        ("unclear", True, "error: TimeoutError")]
    assert write.audit_errors(recs) == 1
    assert [r["value"] for r in write.keep_by_type(recs)] == ["Acme", "vegan", "X", "Y"]


def test_step4_filter_uses_the_type_only():
    types = ["start", "restate", "plan", "hypothetical", "task", "other_person", "ended", "unclear", "unjudged"]
    recs = [{"assertion_type": t, "entailed": t in ("plan", "task")} for t in types]
    assert [r["assertion_type"] for r in write.keep_by_type(recs)] == ["start", "ended", "unclear", "unjudged"]
    with pytest.raises(KeyError):
        write.keep_by_type([{"slot": "not audited"}])


# ----------------------------------------------------------------------------- Step 5
def test_step5_ledger_text():
    e = {"uid": "u", "sessions": [{"date": "2003-03-03", "turns": ["a", "b"]}, {"date": "2001-01-01", "turns": ["c"]}]}
    recs = [{"source_memory_id": "u/s0#r1", "slot": "employer", "value": "Acme", "source_span": "S" * 130, "stated_date": ""},
            {"source_memory_id": "u/s1#r0", "slot": "team", "value": "Owls", "source_span": "t1", "stated_date": "2002"},
            {"source_memory_id": "u/s1#r0", "slot": "city", "value": "Leeds", "source_span": "c1"},
            {"source_memory_id": "u/s7#r0", "value": None, "source_span": None, "stated_date": ""},
            {"source_memory_id": "u/s0#r0", "slot": "job", "value": 7, "source_span": "j", "stated_date": "2001-01-01"}]
    want = "\n".join([
        f'[entry 1] 2001-01-01 | city: Leeds {DASH} "c1"',             # session date, first of the two 2001-01-01 cards in store order
        f'[entry 2] 2001-01-01 | job: 7 {DASH} "j"',
        f'[entry 3] 2002 | team: Owls {DASH} "t1"',                    # sorted as strings: "2002" < "2003-03-03"
        f'[entry 4] 2003-03-03 | employer: Acme {DASH} "{"S" * 120}"',  # span cut to 120 characters
        f'[entry 5] undated | ?: None {DASH} ""'])
    assert read.render_card_ledger(e, recs) == want
    assert read.render_card_ledger(e, []) == ""


# ----------------------------------------------------------------------------- Step 6
def test_step6_request_and_hash():
    req = read.build_request("How many?", "LEDGER")
    assert req["system"] is None and req["user"] == prompts.READER_PROMPT.format(question="How many?", transcript="LEDGER")
    literal = '{"max_tokens": 800, "model": "claude-haiku-4-5", "system": null, "temperature": 0.0, "user": "hi \\" ' + DASH + '"}'
    assert read.request_sha1({"system": None, "user": 'hi " ' + DASH}) == hashlib.sha1(literal.encode("utf-8")).hexdigest()
    assert read.sha1("") == "da39a3ee5e6b4b0d3255bfef95601890afd80709"


def test_step6_parse_answer():
    pa = read.parse_answer
    assert pa("trace\nANSWER: 3\n") == ("3", False)
    assert pa("ANSWER: 1\nmore\n  answer: first: A; most recent: B  ") == ("first: A; most recent: B", False)
    assert pa("ANSWER:") == ("", False)
    assert pa("The ANSWER: 2\nso it is two") == ("so it is two", True)
    assert pa("") == ("", True) and pa("\n \n") == ("", True)


class FakeCreate:
    def __init__(self, fails=0):
        self.fails, self.calls, self.messages = fails, [], self

    def create(self, **kw):
        self.calls.append(kw)
        if len(self.calls) <= self.fails:
            raise ConnectionError("no")
        blocks = [SimpleNamespace(type="thinking", text="hidden"), SimpleNamespace(type="text", text="a\nANSWER: "), SimpleNamespace(type="text", text="2")]
        return SimpleNamespace(content=blocks, usage=SimpleNamespace(input_tokens=11, output_tokens=5), stop_reason="end_turn")


def test_step6_call_reader(monkeypatch, capsys):
    sleeps = []
    monkeypatch.setattr(read.time, "sleep", sleeps.append)
    c = FakeCreate()
    raw, tin, tout, dt, stop = read.call_reader(c, {"system": None, "user": "U"})
    assert (raw, tin, tout, stop) == ("a\nANSWER: 2", 11, 5, "end_turn") and dt >= 0 and sleeps == []
    assert c.calls[0] == {"model": "claude-haiku-4-5", "max_tokens": 800, "temperature": 0.0, "messages": [{"role": "user", "content": "U"}]}
    c = FakeCreate(fails=3)
    assert read.call_reader(c, {"system": "S", "user": "U"})[0] == "a\nANSWER: 2"
    assert len(c.calls) == 4 and sleeps == [4, 8, 16] and c.calls[0]["system"] == "S"
    with pytest.raises(read.ReaderFailed, match="ConnectionError"):
        read.call_reader(FakeCreate(fails=9), {"system": None, "user": "U"})
    assert sleeps == [4, 8, 16, 4, 8, 16, 32]
    assert "reader retry 0: ConnectionError" in capsys.readouterr().out


# ----------------------------------------------------------------------------- clients, meter, hygiene
def test_meter_cost_and_budget():
    assert llm.usd_of("claude-haiku-4-5", 1_000_000, 100_000) == pytest.approx(1.5)
    assert llm.usd_of("claude-haiku-4-5", 0, 0, cache_write=1_000_000, cache_read=1_000_000) == pytest.approx(1.35)
    inner = FakeCreate()
    m = llm.MeteredClient(inner, budget_usd=0.00003)
    m.messages.create(model="claude-haiku-4-5", messages=[{"role": "user", "content": "U"}])
    assert m.snapshot() == {"calls": 1, "failed_calls": 0, "input_tokens": 11, "output_tokens": 5, "cache_write_tokens": 0,
                            "cache_read_tokens": 0, "usd": 3.6e-05, "failed_calls_upper_usd": 0.0, "stub": False}
    with pytest.raises(llm.BudgetStop):
        m.messages.create(model="claude-haiku-4-5", messages=[{"role": "user", "content": "U"}])
    assert len(inner.calls) == 1
    # a call that raises returns no usage; the meter charges an upper bound and counts it towards the budget
    kw = dict(model="claude-haiku-4-5", max_tokens=16000, system=[{"type": "text", "text": "S" * 100}],
              messages=[{"role": "user", "content": "U" * 2800}])
    bound = llm.failed_call_upper_usd(kw)
    assert 0.08 + 2900 / 2.8 / 1e6 < bound < 0.08 + 3100 / 2.8 / 1e6             # 16,000 output tokens + the request text
    inner = FakeCreate(fails=1)
    m = llm.MeteredClient(inner, budget_usd=0.05)
    with pytest.raises(ConnectionError):
        m.messages.create(**kw)
    assert m.failed_calls == 1 and m.calls == 0 and m.spent == 0.0 and m.snapshot()["failed_calls_upper_usd"] == round(bound, 6)
    with pytest.raises(llm.BudgetStop, match="1 failed calls"):
        m.messages.create(**kw)
    assert len(inner.calls) == 1
    stub = llm.MeteredClient(llm.StubClient(), None)
    with pytest.raises(TypeError):
        stub.messages.parse(model="m", messages=[{"role": "user", "content": "x"}], output_format=dict)
    assert stub.failed_calls == 1 and stub.failed_upper == 0.0                   # the stub costs nothing


def test_stub_client_is_deterministic_and_marked():
    pytest.importorskip("pydantic")
    from qvf_reference import schema
    c = llm.StubClient()
    assert c.is_stub and llm.MeteredClient(c).is_stub
    batch = [{"memory_id": "u/s0#r0", "date": "2001-01-01", "text": str({"role": "user", "content": "Big news! I joined Acme Inc. in 2001-01, yes."})},
             {"memory_id": "u/s0#r1", "date": "2001-01-01", "text": str({"role": "assistant", "content": "You joined Acme, congratulations."})},
             {"memory_id": "u/s0#r2", "date": "2001-01-01", "text": str({"role": "user", "content": "Nothing to report."})}]
    kw = dict(model="m", messages=[{"role": "user", "content": "MEMORY ROUNDS (JSON):\n" + json.dumps(batch)}], output_format=schema.CatalogExtractionLean)
    a, b = c.messages.parse(**kw), c.messages.parse(**kw)
    assert a.parsed_output == b.parsed_output and len(a.parsed_output.records) == 1
    r = a.parsed_output.records[0].model_dump()
    assert (r["source_memory_id"], r["slot"], r["value"], r["source_span"], r["stated_date"]) == (
        "u/s0#r0", "employer", "Acme Inc", "I joined Acme Inc.", "")
    v = c.messages.parse(model="m", messages=[{"role": "user", "content": "SOURCE TEXT (one memory round):\nI am hoping to join.\n\nCARD:\n{}"}],
                         output_format=schema.Verdict).parsed_output
    assert (v.assertion_type, v.entailed) == ("plan", False) and "stub" in v.reason
    out = c.messages.create(model="m", messages=[{"role": "user", "content": read.build_request("q", "[entry 1] a\n[entry 2] b")["user"]}])
    assert read.parse_answer(out.content[0].text) == ("STUB-NO-MODEL (2 ledger entries)", False)


def test_live_client_needs_a_key_in_the_environment(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(SystemExit, match="ANTHROPIC_API_KEY"):
        llm.live_client()


def _imports(tree) -> set:
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            out.add((node.module or "").split(".")[0])
    return out


def test_package_source_hygiene():
    std_or_dep = {"__future__", "argparse", "ast", "collections", "concurrent", "hashlib", "json", "os", "pathlib", "re", "sys", "threading",
                  "time", "types", "typing", "pydantic", "anthropic"}
    files = sorted(PKG.glob("*.py"))
    assert [p.name for p in files] == ["__init__.py", "__main__.py", "llm.py", "paths.py", "prompts.py", "read.py", "schema.py", "verify.py", "write.py"]
    for p in files:
        raw = p.read_bytes()
        assert all(b < 128 for b in raw), f"{p.name} is not ASCII"
        tree = ast.parse(raw.decode("ascii"))
        assert _imports(tree) <= std_or_dep, (p.name, _imports(tree) - std_or_dep)     # no key-file loader, no judge module
        if p.name not in ("llm.py",):
            assert "anthropic" not in _imports(tree), p.name
        if p.name not in ("schema.py",):
            assert "pydantic" not in _imports(tree), p.name
        assert b".env" not in raw.replace(b".environ", b""), p.name                    # no key file is named
        assert not re.search(rb"[A-Za-z]:[\\/]+\w+[\\/]|/Users/|/home/", raw), p.name     # no absolute path


def test_stub_path_imports_no_sdk_and_no_key_loader():
    code = ("import sys; import qvf_reference.__main__, qvf_reference.write, qvf_reference.read, qvf_reference.verify; "
            "bad = [m for m in ('anthropic', 'dotenv', 'qvf', 'pydantic', 'httpx') if m in sys.modules]; print(bad); sys.exit(1 if bad else 0)")
    env = {k: v for k, v in os.environ.items() if "API_KEY" not in k.upper() and "TOKEN" not in k.upper()}
    env.update({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": str(ROOT)})
    r = subprocess.run([sys.executable, "-B", "-c", code], cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
