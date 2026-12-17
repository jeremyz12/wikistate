# -*- coding: utf-8 -*-
"""Offline tests of ``tools/wikidata_chain.py``.  No network: every request goes to a stub, and
``urllib.request.urlopen`` is replaced by a function that fails.

    PYTHONDONTWRITEBYTECODE=1 python -m pytest tests/test_wikidata_chain.py -q -p no:cacheprovider

All ids, labels and dates below are invented.  Item ids are built by ``item(n)`` from numbers far above
any id Wikidata has issued, so no fixture names a real item.
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

_spec = importlib.util.spec_from_file_location("wikidata_chain", ROOT / "tools" / "wikidata_chain.py")
wc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(wc)
from wikistate import chain_rules as cr  # noqa: E402

BASE = 990_000_000


def item(n: int) -> str:
    return "Q" + str(BASE + n)


PERSON = item(0)
PROP = "P" + "108"
LABELS = {item(1): "Alder College", item(2): "Birch Institute", item(3): "Cedar Works", item(4): "Dogwood Lab",
          item(5): "Elm Agency", item(6): None}


def time(date: str, precision: int = 11, calendar: str = "") -> dict:
    calendar = calendar or item(98)                    # an invented calendar-model item
    return {"snaktype": "value", "property": "P580", "datatype": "time",
            "datavalue": {"type": "time", "value": {"time": "+" + date + "T00:00:00Z", "timezone": 0, "before": 0,
                                                    "after": 0, "precision": precision,
                                                    "calendarmodel": "http://www.wikidata.org/entity/" + calendar}}}


def statement(k: int, value, start=None, end=None, rank="normal", start_precision=11, extra_start=None) -> dict:
    if value is None:
        main = {"snaktype": "somevalue", "property": PROP}
    else:
        main = {"snaktype": "value", "property": PROP, "datatype": "wikibase-item",
                "datavalue": {"type": "wikibase-entityid",
                              "value": {"entity-type": "item", "numeric-id": int(value[1:]), "id": value}}}
    q = {}
    if start:
        q["P580"] = [time(start, start_precision)] + ([time(extra_start)] if extra_start else [])
    if end:
        q["P582"] = [time(end)]
    return {"mainsnak": main, "type": "statement", "id": f"{PERSON}$00000000-0000-4000-8000-{k:012d}",
            "rank": rank, "qualifiers": q}


def entity(statements, sitelinks: int = 2, served: str = PERSON) -> dict:
    return {"entities": {served: {
        "id": served, "type": "item", "lastrevid": 123456789, "modified": "2001-02-03" + "T04:05:06Z",
        "labels": {"en": {"language": "en", "value": "Invented Person"}},
        "sitelinks": {f"site{i}wiki": {"site": f"site{i}wiki", "title": "x"} for i in range(sitelinks)},
        "claims": {PROP: statements,
                   "P31": [{"mainsnak": {"snaktype": "value", "property": "P31",
                                         "datavalue": {"type": "wikibase-entityid",
                                                       "value": {"entity-type": "item", "id": item(99)}}},
                            "id": f"{PERSON}$p31", "rank": "normal"}]}}}}


STATEMENTS = [
    statement(1, item(1), "1990-09-01", "1995-06-30"),
    statement(2, item(2), "1994-00-00", "1999-00-00", start_precision=9),     # overlaps the first
    statement(3, item(3), "1995-07-00", "2001-00-00", start_precision=10),
    statement(4, item(4), "2003-00-00", "2003-00-00", start_precision=9),     # single year: start = end
    statement(5, item(6), "2004-00-00", "2006-00-00", start_precision=9),     # no English label
    statement(6, item(5), "2006-03-01", "2010-01-01", rank="deprecated"),
    statement(7, item(1), "2011-00-00", "2012-00-00", start_precision=9),     # value again
    statement(8, item(4), "2012-05-01", None),                               # still held: no end
    statement(9, None, "2013-01-01", "2014-01-01"),                           # unknown value
]


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*a, **k):
        raise AssertionError("a test tried to open a network connection")
    monkeypatch.setattr(urllib.request, "urlopen", refuse)


def write(tmp_path, name, obj) -> str:
    p = tmp_path / name
    p.write_text(json.dumps(obj), encoding="utf-8")
    return str(p)


def run_file(tmp_path, *extra, statements=STATEMENTS, sitelinks=2, labels=LABELS):
    ef = write(tmp_path, "entity.json", entity(statements, sitelinks))
    lf = write(tmp_path, "labels.json", labels)
    out = tmp_path / "chain.json"
    res = wc.run(["--item", PERSON, "--property", PROP, "--entity-file", ef, "--labels-file", lf, "-o", str(out),
                  *extra])
    assert json.loads(out.read_text(encoding="utf-8")) == json.loads(json.dumps(res))
    return res


def test_offline_chain_and_provenance(tmp_path):
    r = run_file(tmp_path)
    assert r["kept"] and r["why_not_kept"] == []
    assert r["chain"] == [{"value": "Alder College", "date": "1990-09-01"},
                          {"value": "Cedar Works", "date": "1995-07-00"},
                          {"value": "Elm Agency", "date": "2006-03-01"}]
    assert set(r) >= {"uid", "type", "slot", "chain", "attribution"}
    assert r["slot"] == "employer" and r["uid"] == f"wiki{PROP}-{PERSON}"
    w = r["wikidata"]
    assert w["revision_id"] == 123456789 and w["modified"] == "2001-02-03" + "T04:05:06Z"
    assert w["statements_read"] == len(STATEMENTS) and w["instance_of"] == [item(99)]
    assert [s["statement_id"][-2:] for s in w["states"]] == ["01", "03", "06"]
    assert all(s["statement_id"].startswith(PERSON + "$") for s in w["states"])
    assert [s["start_precision"] for s in w["states"]] == ["day", "month", "day"]
    assert [s["rank"] for s in w["states"]] == ["normal", "normal", "deprecated"]
    assert w["states"][0]["start_calendarmodel"] == item(98) and w["states"][0]["end_time"] == "+1995-06-30" + "T00:00:00Z"
    assert {s["value_item"]: s["rules"] for s in w["left_out_by_rules"]} == {
        item(2): [cr.NON_OVERLAP], item(4): [cr.START_BEFORE_END], item(6): [cr.ENGLISH_LABEL]}
    why = {s["statement_id"][-2:]: s["why"] for s in w["not_collected"]}
    assert set(why) == {"07", "08", "09"}
    assert "earlier" in why["07"] and "P582" in why["08"] and "not an item" in why["09"]
    assert any("probe" in x for x in r["rules_not_applied"])
    assert any("day drawn" in x for x in r["rules_not_applied"])
    assert r["wikidata"]["source"]["kind"] == "file"


def test_same_states_as_the_shipped_rules(tmp_path):
    r = run_file(tmp_path)
    simple = [{"value": s["value"], "start": wc._date(s["start"]), "end": wc._date(s["end"])}
              for s in wc.read_statements(entity(STATEMENTS)["entities"][PERSON], PROP)]
    ref = cr.chain_from_statements(simple, LABELS)
    assert [s["label"] for s in ref["states"]] == [c["value"] for c in r["chain"]]
    assert ref["kept"] == r["kept"]


def test_ranks_no_deprecated(tmp_path):
    r = run_file(tmp_path, "--ranks", "no-deprecated")
    assert [c["value"] for c in r["chain"]] == ["Alder College", "Cedar Works"]
    assert not r["kept"] and any("fewer than 3 states" in x for x in r["why_not_kept"])
    assert any("deprecated" in s["why"] for s in r["wikidata"]["not_collected"])


def test_sitelink_rule(tmp_path):
    r = run_file(tmp_path, sitelinks=6)
    assert not r["kept"] and any("sitelinks" in x for x in r["why_not_kept"])
    r = run_file(tmp_path, "--max-sitelinks", "-1", sitelinks=6)
    assert r["kept"] and any("turned off" in x for x in r["rules_not_applied"])


def test_eight_states(tmp_path):
    many = [statement(k, item(10 + k), f"{1900 + 2 * k}-01-01", f"{1901 + 2 * k}-01-01") for k in range(11)]
    labels = {item(10 + k): f"Place {chr(65 + k)}" for k in range(11)}
    r = run_file(tmp_path, statements=many, labels=labels)
    assert len(r["chain"]) == 8 and r["kept"]
    assert [s["rules"] for s in r["wikidata"]["left_out_by_rules"]] == [[cr.EIGHT_STATES]] * 3


def test_labels_from_an_entity_payload(tmp_path):
    payload = {"entities": {k: {"id": k, "labels": {"en": {"language": "en", "value": v}}} if v else
                            {"id": k, "labels": {}} for k, v in LABELS.items()}}
    payload["entities"][item(77)] = {"id": item(77), "missing": ""}
    r = run_file(tmp_path, labels=payload)
    assert [c["value"] for c in r["chain"]] == ["Alder College", "Cedar Works", "Elm Agency"]


def test_redirected_entity(tmp_path):
    ef = write(tmp_path, "entity.json", entity(STATEMENTS, served=item(500)))
    lf = write(tmp_path, "labels.json", LABELS)
    r = wc.run(["--item", PERSON, "--property", PROP, "--entity-file", ef, "--labels-file", lf, "-o",
                str(tmp_path / "c.json")])
    assert r["wikidata"]["served_as"] == item(500)


def test_refuses_network_without_a_user_agent(tmp_path, capsys):
    calls = []
    with pytest.raises(wc.ToolError, match="--user-agent"):
        wc.run(["--item", PERSON, "--property", PROP], get=lambda u, a: calls.append(u))
    with pytest.raises(wc.ToolError, match="--user-agent"):
        wc.run(["--item", PERSON, "--property", PROP, "--user-agent", "   "], get=lambda u, a: calls.append(u))
    with pytest.raises(wc.ToolError, match="library default"):
        wc.run(["--item", PERSON, "--property", PROP, "--user-agent", "Python-urllib/3.9"],
               get=lambda u, a: calls.append(u))
    assert calls == []
    assert wc.main(["--item", PERSON, "--property", PROP]) == 2
    assert "--user-agent" in capsys.readouterr().err


def test_network_path_with_a_stub(tmp_path):
    payload = entity(STATEMENTS)
    seen = []

    def stub(url, ua):
        seen.append((url, ua))
        if "Special:EntityData" in url:
            return payload
        ids = re.search(r"ids=([^&]+)", url).group(1).replace("%7C", "|").split("|")
        return {"entities": {i: {"id": i, "labels": {"en": {"language": "en", "value": LABELS[i]}}
                                 if LABELS.get(i) else {}} for i in ids}}

    ua = "invented-tool/0.0 (invented contact)"
    r = wc.run(["--item", PERSON, "--property", PROP, "--user-agent", ua, "--revision", "42",
                "-o", str(tmp_path / "c.json")], get=stub)
    assert [c["value"] for c in r["chain"]] == ["Alder College", "Cedar Works", "Elm Agency"]
    assert all(a == ua for _, a in seen) and len(seen) == 2
    assert seen[0][0].endswith(f"Special:EntityData/{PERSON}.json?revision=42")
    assert "action=wbgetentities" in seen[1][0] and "languages=en" in seen[1][0]
    assert r["wikidata"]["source"]["revision_requested"] == 42
    assert re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+00:00$", r["wikidata"]["source"]["read_at_utc"])


def test_label_requests_are_batched():
    ids = [item(1000 + k) for k in range(120)]
    urls = []
    wc.fetch_labels(ids, "ua", get=lambda u, a: (urls.append(u), {"entities": {}})[1])
    assert len(urls) == 3


def test_input_validation(tmp_path):
    for args in (["--item", "42", "--property", PROP], ["--item", PERSON, "--property", "108"],
                 ["--item", PERSON + " x", "--property", PROP]):
        with pytest.raises(wc.ToolError):
            wc.run(args + ["--user-agent", "x/0 (y)"], get=lambda u, a: {})
    ef = write(tmp_path, "e.json", {"entities": {item(1): {}, item(2): {}}})
    with pytest.raises(wc.ToolError, match="does not hold"):
        wc.run(["--item", PERSON, "--property", PROP, "--entity-file", ef])
    with pytest.raises(wc.ToolError, match="network use only"):
        wc.run(["--item", PERSON, "--property", PROP, "--entity-file", ef, "--revision", "1"])


def test_only_item_values_and_valued_qualifiers():
    prop_value = statement(20, item(1), "1990-01-01", "1991-01-01")
    prop_value["mainsnak"]["datavalue"]["value"] = {"entity-type": "property", "numeric-id": 31, "id": "P" + "31"}
    lexeme = statement(21, item(1), "1990-01-01", "1991-01-01")
    lexeme["mainsnak"]["datavalue"]["value"] = {"entity-type": "lexeme", "id": "L" + "7"}
    assert wc._item_of(prop_value["mainsnak"]) is None and wc._item_of(lexeme["mainsnak"]) is None
    unknown_first = statement(22, item(1), "1990-01-01", "1991-01-01")
    unknown_first["qualifiers"]["P580"].insert(0, {"snaktype": "somevalue", "property": "P580"})
    no_end = statement(23, item(2), "1992-01-01", "1993-01-01")
    no_end["qualifiers"]["P582"] = [{"snaktype": "novalue", "property": "P582"}]
    read = wc.read_statements(entity([prop_value, lexeme, unknown_first, no_end])["entities"][PERSON], PROP)
    assert [s["value"] for s in read] == [None, None, item(1), item(2)]
    assert read[2]["start"]["time"] == "+1990-01-01" + "T00:00:00Z" and read[3]["end"] is None
    assert wc.not_collected_reason(read[3]).startswith("no end-time")


def test_before_common_era_is_flagged(tmp_path):
    sts = [statement(1, item(1), "1990-01-01", "1991-01-01"), statement(2, item(2), "1992-01-01", "1993-01-01"),
           statement(3, item(3), "1994-01-01", "1995-01-01")]
    for q in ("P580", "P582"):
        t = sts[0]["qualifiers"][q][0]["datavalue"]["value"]
        t["time"] = "-" + t["time"][1:]
    r = run_file(tmp_path, statements=sts)
    s0 = [s for s in r["wikidata"]["states"] if s["value_item"] == item(1)][0]
    assert s0["start_before_common_era"] and s0["end_before_common_era"]


def test_labels_of_a_redirected_value():
    payload = {"entities": {item(1): {"id": item(2), "labels": {"en": {"value": "Alder College"}},
                                      "redirects": {"from": item(1), "to": item(2)}}}}
    labs = wc.labels_from_payload(payload)
    assert labs[item(1)] == labs[item(2)] == "Alder College"


def test_network_errors_are_tool_errors(monkeypatch):
    import urllib.error

    def fail(*a, **k):
        raise urllib.error.URLError("refused by the test")
    monkeypatch.setattr(urllib.request, "urlopen", fail)
    with pytest.raises(wc.ToolError, match="cannot connect"):
        wc.http_get_json("https://invalid.invalid/x", "invented-tool/0.0")


def test_the_tool_holds_no_default_agent_and_no_contact():
    text = (ROOT / "tools" / "wikidata_chain.py").read_text(encoding="utf-8")
    assert not re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text)          # no e-mail address
    assert not re.search(r"\bQ[0-9]{2,}\b", text)                      # no item id
    assert "default=" not in re.search(r'"--user-agent"[^)]*\)', text).group(0)
