# -*- coding: utf-8 -*-
"""Offline tests of ``tools/chains_to_jsonld.py`` on the released chains.

    PYTHONDONTWRITEBYTECODE=1 python -m pytest tests/test_chains_to_jsonld.py -q -p no:cacheprovider

The links files written here are invented: their item ids are built by ``item(n)`` from numbers far
above any id Wikidata has issued, and they are written to a temporary folder only.  The shipped links
file (``data/reference/wikidata_links.jsonl``) is read, and copies of it with one field broken are
written to a temporary folder; no item id of it is written into this file.
"""
from __future__ import annotations

import copy
import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("chains_to_jsonld", ROOT / "tools" / "chains_to_jsonld.py")
cj = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cj)

SCHEMA = "https://schema.org/"
P = "http://www.wikidata.org/prop/"
PS = "http://www.wikidata.org/prop/statement/"
PQ = "http://www.wikidata.org/prop/qualifier/"
RDF_TYPE = "http://www.w3.org/1999/02/22-rdf-syntax-ns#type"


def item(n: int) -> str:
    return "Q" + str(990_000_000 + n)


@pytest.fixture(scope="module")
def doc():
    return cj.export(ROOT, None)


def parts(d):
    return d["@graph"][0]["hasPart"]


def roles(part):
    prop = part["isBasedOn"].rsplit("/", 1)[-1]
    return part["about"][cj.MAPPING[prop][0]]


def test_counts_and_well_formed(doc):
    ps = parts(doc)
    assert len(ps) == cj.N_CHAINS == 174
    assert sum(len(roles(p)) for p in ps) == cj.N_STATES == 692
    assert len({p["identifier"] for p in ps}) == 174
    counts = cj.check_jsonld(doc)
    assert counts == {"blank_nodes_defined": 692, "references": 692}
    cj.check_jsonld(json.dumps(doc))                       # also from text


def test_same_values_and_dates_as_the_release(doc):
    chains = {c["uid"]: c for c in cj.released_chains(ROOT)}
    for p in parts(doc):
        c = chains[p["identifier"]]
        term = cj.MAPPING[c["property"]][0]
        assert [r[term]["name"] for r in roles(p)] == [s["value"] for s in c["states"]]
        assert [r["startDate"] for r in roles(p)] == [s["date"] for s in c["states"]]
        assert [r["position"] for r in roles(p)] == list(range(len(c["states"])))


def test_persons_are_blank_nodes_and_no_item_id_without_links(doc):
    text = json.dumps(doc, ensure_ascii=False)
    assert "wikidata.org/entity/Q" not in text and '"wd:Q' not in text
    for p in parts(doc):
        person = p["about"]
        assert person["@type"] == "Person"
        assert set(person) == {"@type", cj.MAPPING[p["isBasedOn"].rsplit("/", 1)[-1]][0],
                               "p:" + p["isBasedOn"].rsplit("/", 1)[-1]}
        for r in roles(p):
            assert r["ps:" + p["isBasedOn"].rsplit("/", 1)[-1]] is None and r["endDate"] is None
            value = r[cj.MAPPING[p["isBasedOn"].rsplit("/", 1)[-1]][0]]
            assert value["sameAs"] is None and "@id" not in value


def test_wikidata_statement_pattern_in_the_triples(doc):
    t = cj.to_triples(doc)
    by_pred = {}
    for s, pr, o in t:
        by_pred.setdefault(pr, []).append((s, o))
    p_links = [x for pr, xs in by_pred.items() if pr.startswith(P + "P") for x in xs]
    assert len(p_links) == 692
    role_ids = {o for _, o in p_links}
    assert all(o.startswith("_:wiki") for o in role_ids) and len(role_ids) == 692
    # the same role is reached by the schema.org property and by the Wikidata p: property
    schema_links = {o for pr in (SCHEMA + m[0] for m in cj.MAPPING.values()) for s, o in by_pred.get(pr, [])
                    if isinstance(o, str) and o.startswith("_:wiki")}
    assert schema_links == role_ids
    statement_typed = {s for s, o in by_pred[RDF_TYPE] if o == "http://wikiba.se/ontology#Statement"}
    assert statement_typed == role_ids
    starts = by_pred[SCHEMA + "startDate"]
    assert len(starts) == 692 and all(o[1] == "http://www.w3.org/2001/XMLSchema#date" for _, o in starts)
    assert not any(pr.startswith(PS) for pr in by_pred)                 # no value IRI without links


def test_synthetic_days(doc):
    synth = cj.synthetic_days(ROOT)
    assert len(synth) == 231 + 47
    n_flag = n_null = n_early = 0
    for p in parts(doc):
        for r in roles(p):
            flags = {x["name"]: x["value"] for x in r["additionalProperty"]}
            early = int(r["startDate"][:4]) < cj.FIRST_GREGORIAN_YEAR
            if flags["startDayIsSynthetic"]:
                n_flag += 1
                assert r["pq:P580"] is None and flags["startPrecisionInWikidata"] in ("year", "month")
            elif early:                                           # very likely Julian: not written
                n_early += 1
                assert r["pq:P580"] is None
            else:
                assert r["pq:P580"] == r["startDate"] + "T00:00:00Z"
            n_null += r["pq:P580"] is None
    assert n_flag == 278 and n_null == n_flag + n_early and n_early > 0


def test_no_pq_time_before_1583():
    assert cj._gregorian_only("1582-12-31" + "T00:00:00Z") is None
    assert cj._gregorian_only("-0044-03-15" + "T00:00:00Z") is None
    assert cj._gregorian_only("1583-01-01" + "T00:00:00Z") == "1583-01-01" + "T00:00:00Z"
    assert cj._gregorian_only(None) is None


def _links(tmp_path, rows):
    path = tmp_path / "links.jsonl"
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return path


def test_links_fill_the_slots(tmp_path):
    chains = cj.released_chains(ROOT)
    c = chains[0]
    synth = cj.synthetic_days(ROOT)
    rows = [{"uid": c["uid"], "chain_index": 0, "value_item": item(1), "start": "+1900-00-00" + "T00:00:00Z",
             "end": "+1903-04-05" + "T00:00:00Z", "property": c["property"], "label": c["states"][0]["value"],
             "person": "never read"},
            {"uid": c["uid"], "position": 2, "value_iri": "http://www.wikidata.org/entity/" + item(2),
             "end": "1910-00-00"}]
    d = cj.export(ROOT, _links(tmp_path, rows), "rows")
    cj.check_jsonld(d)
    r0, r1 = roles(parts(d)[0])[:2]
    term = cj.MAPPING[c["property"]][0]
    iri0 = "http://www.wikidata.org/entity/" + item(1)
    assert r0[term]["sameAs"] == iri0 and r0["ps:" + c["property"]] == iri0
    assert r0["pq:P580"] == "1900-01-01" + "T00:00:00Z" and r0["pq:P582"] == "1903-04-05" + "T00:00:00Z"
    assert r0["endDate"] == "1903-04-05"
    assert r1["endDate"] is None and r1["pq:P582"] == "1910-01-01" + "T00:00:00Z"   # year precision: no xsd:date
    assert r1[term]["sameAs"].endswith(item(2))
    assert "never read" not in json.dumps(d)
    t = cj.to_triples(d)
    assert (r0["@id"], PS + c["property"], iri0) in t
    others = [r for p in parts(d)[1:] for r in roles(p)]
    assert all(r[cj.MAPPING[p["isBasedOn"].rsplit('/', 1)[-1]][0]]["sameAs"] is None
               for p in parts(d)[1:] for r in roles(p))
    assert len(others) == 692 - len(c["states"])
    if (c["uid"], 2) in synth:                                    # no start in the row: synthetic stays empty
        assert roles(parts(d)[0])[2]["pq:P580"] is None


@pytest.mark.parametrize("row, msg", [
    ({"uid": "wikiP108999999", "chain_index": 0, "value_item": item(1)}, "not one of the released"),
    ({"uid": None, "chain_index": 0, "value_item": item(1)}, "not one of the released"),
    ({"chain_index": 99, "value_item": item(1)}, "has no state"),
    ({"chain_index": 0, "value_item": "not an id"}, "not a Wikidata item"),
    ({"chain_index": 0, "value_item": item(1), "label": "a label that is not the value"}, "label"),
    ({"chain_index": 0, "value_item": item(1), "property": "P1"}, "property"),
    ({"value_item": item(1)}, "chain_index"),
    ({"chain_index": 0, "value_item": item(1), "end": "sometime"}, "not a date"),
    ({"chain_index": 0, "value_item": item(1), "end": "+1903-02-30" + "T00:00:00Z"}, "line 1"),
    ({"chain_index": "first", "value_item": item(1)}, "whole number"),
    ({"chain_index": 0, "value_item": "P" + "108"}, "not a Wikidata item"),
])
def test_links_file_errors(tmp_path, row, msg):
    uid = cj.released_chains(ROOT)[0]["uid"]
    row = dict(row)
    row.setdefault("uid", uid)
    with pytest.raises(cj.LinksError, match=msg):
        cj.export(ROOT, _links(tmp_path, [row]), "rows")


def test_duplicate_link_row(tmp_path):
    uid = cj.released_chains(ROOT)[0]["uid"]
    row = {"uid": uid, "chain_index": 0, "value_item": item(1)}
    with pytest.raises(cj.LinksError, match="second row"):
        cj.export(ROOT, _links(tmp_path, [row, {"uid": uid, "position": 1, "value_item": item(2)}]), "rows")


def _bad(doc, mutate):
    d = copy.deepcopy(doc)
    mutate(d)
    with pytest.raises(ValueError):
        cj.check_jsonld(d)


def test_check_rejects_malformed_documents(doc):
    first = lambda d: parts(d)[0]                                          # noqa: E731
    _bad(doc, lambda d: first(d)["about"].__setitem__("@id", "_:person"))  # an identifier on a person
    _bad(doc, lambda d: first(d)["about"].__setitem__("name", "x"))
    _bad(doc, lambda d: first(d).__setitem__("undefinedTerm", 1))
    _bad(doc, lambda d: first(d).__setitem__("zz:thing", 1))               # undefined prefix
    _bad(doc, lambda d: roles(first(d))[0].__setitem__("startDate", "2001-13-01"))
    _bad(doc, lambda d: roles(first(d))[0].__setitem__("pq:P580", "2001-01-01"))
    _bad(doc, lambda d: roles(first(d))[0].__setitem__("@id", "_:other"))  # a reference to nothing
    _bad(doc, lambda d: roles(first(d))[1].__setitem__("@id", roles(first(d))[0]["@id"]))   # defined twice
    _bad(doc, lambda d: d.__setitem__("@context", "https://schema.org/"))  # not a closed context
    _bad(doc, lambda d: d["@context"].__setitem__("p", "not an iri"))
    _bad(doc, lambda d: first(d).__setitem__("@foo", 1))


def test_context_documents_the_wikidata_pattern(doc):
    ctx = doc["@context"]
    assert ctx["p"] == P and ctx["ps"] == PS and ctx["pq"] == PQ
    assert ctx["wd"] == "http://www.wikidata.org/entity/" and ctx["@vocab"] == SCHEMA
    assert ctx["pq:P580"] == {"@type": "xsd:dateTime"} and ctx["startDate"]["@type"] == "xsd:date"
    for prop in cj.MAPPING:
        assert ctx["ps:" + prop] == {"@type": "@id"}


def test_command_line(tmp_path, capsys):
    out = tmp_path / "chains.jsonld"
    assert cj.main(["--root", str(ROOT), "--no-links", "-o", str(out)]) == 0
    assert re.search(r"174 chains, 692 states; links file: none", capsys.readouterr().err)
    text = out.read_text(encoding="utf-8")
    assert text.endswith("\n") and "\r\n" not in text
    assert json.loads(text) == cj.export(ROOT, None)
    assert cj.main(["--check", str(out)]) == 0
    assert json.loads(capsys.readouterr().out.strip().splitlines()[-1]) == {"blank_nodes_defined": 692,
                                                                             "references": 692}


# --------------------------------------------------------------------------- the shipped links file and export
SHIPPED_LINKS = ROOT / "data" / "reference" / "wikidata_links.jsonl"
WD = "http://www.wikidata.org/entity/"


def _release_lines():
    return [json.loads(x) for x in SHIPPED_LINKS.read_text(encoding="utf-8").splitlines() if x.strip()]


@pytest.fixture(scope="module")
def linked():
    return cj.export(ROOT, SHIPPED_LINKS)


def test_shipped_links_file_fills_the_value_items(doc, linked):
    lines = {x["uid"]: x for x in _release_lines()}
    cj.check_jsonld(linked)
    n = 0
    for p, p0 in zip(parts(linked), parts(doc)):
        prop = p["isBasedOn"].rsplit("/", 1)[-1]
        states = lines[p["identifier"]]["states"]
        for r, r0, s in zip(roles(p), roles(p0), states):
            term = cj.MAPPING[prop][0]
            assert r[term]["sameAs"] == r["ps:" + prop] == s["value_item"] and s["value_item"].startswith(WD)
            assert r["endDate"] is None and r["pq:P582"] is None                 # no end date is shipped
            assert r["pq:P580"] == r0["pq:P580"] and r["startDate"] == r0["startDate"] == s["start_date"]
            assert {k: v for k, v in r.items() if k not in ("ps:" + prop, term)} == \
                {k: v for k, v in r0.items() if k not in ("ps:" + prop, term)}
            n += 1
    assert n == 692
    c = cj.export_counts(linked)
    assert (c["chains"], c["roles"], c["roles_with_a_value_item"], c["roles_with_an_end_date"]) == (174, 692, 692, 0)
    assert c["triples"] == cj.export_counts(doc)["triples"] + 2 * 692      # sameAs and ps: per role
    assert "given (value items only" in linked["@graph"][0]["description"]


def test_shipped_export_equals_what_the_tool_writes(linked):
    shipped = (ROOT / cj.SHIPPED_EXPORT).read_text(encoding="utf-8")
    assert shipped == json.dumps(linked, ensure_ascii=False, indent=1) + "\n"
    assert "\r" not in shipped
    assert cj.check_jsonld(shipped) == {"blank_nodes_defined": 692, "references": 692}
    for p in parts(json.loads(shipped)):                                     # persons stay blank nodes
        assert set(p["about"]) & cj.PERSON_FORBIDDEN == set()


def _broken(tmp_path, change):
    lines = _release_lines()
    change(lines)
    path = tmp_path / "links_release.jsonl"
    path.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lines), encoding="utf-8")
    return path


@pytest.mark.parametrize("change, msg", [
    (lambda L: L.pop(), "have no line"),
    (lambda L: L.append(dict(L[0])), "second line"),
    (lambda L: L[0].__setitem__("property", "http://www.wikidata.org/prop/direct/P1"), "property"),
    (lambda L: L[0]["states"][0].__setitem__("value", "a value that is not released"), "not the released value"),
    (lambda L: L[0]["states"][0].__setitem__("start_date", "1000-01-01"), "not the released date"),
    (lambda L: L[0]["states"][0].__setitem__("synthetic_day", not L[0]["states"][0]["synthetic_day"]), "synthetic_day"),
    (lambda L: L[0]["states"][0].__setitem__("value_item", "P" + "108"), "not a Wikidata item"),
    (lambda L: L[0]["states"].pop(), "chain_index 0 to"),
    (lambda L: L[0].pop("states"), "no list 'states'"),
    (lambda L: L[0].__setitem__("uid", "wikiP108999999"), "not one of the released"),
])
def test_shipped_format_errors(tmp_path, change, msg):
    with pytest.raises(cj.LinksError, match=msg):
        cj.export(ROOT, _broken(tmp_path, change))


def test_the_two_formats_are_not_mixed_up(tmp_path):
    with pytest.raises(cj.LinksError, match="chain_index or position"):
        cj.export(ROOT, SHIPPED_LINKS, "rows")
    rows = tmp_path / "rows.jsonl"
    rows.write_text(json.dumps({"uid": cj.released_chains(ROOT)[0]["uid"], "chain_index": 0, "value_item": item(1)}) + "\n",
                    encoding="utf-8")
    with pytest.raises(cj.LinksError, match="no list 'states'"):
        cj.export(ROOT, rows)
    with pytest.raises(cj.LinksError, match="unknown links format"):
        cj.export(ROOT, rows, "other")


def test_command_line_reads_the_shipped_links_file_by_default(tmp_path, capsys):
    out = tmp_path / "chains.jsonld"
    assert cj.main(["--root", str(ROOT), "-o", str(out)]) == 0
    err = capsys.readouterr().err
    assert "links file: wikidata_links.jsonl" in err and "roles with a value item 692" in err
    assert out.read_text(encoding="utf-8") == (ROOT / cj.SHIPPED_EXPORT).read_text(encoding="utf-8")
    bad = _broken(tmp_path, lambda L: L.pop())
    assert cj.main(["--root", str(ROOT), "--links", str(bad), "-o", str(tmp_path / "x.jsonld")]) == 2
    assert not (tmp_path / "x.jsonld").exists()


def test_command_line_errors_give_exit_code_2_and_no_folder_path(tmp_path, capsys):
    capsys.readouterr()
    missing = tmp_path / "sub" / "no_such_links.jsonl"
    assert cj.main(["--root", str(ROOT), "--links", str(missing), "-o", str(tmp_path / "x.jsonld")]) == 2
    err = capsys.readouterr().err
    assert "no_such_links.jsonl" in err and tmp_path.name not in err
    assert not (tmp_path / "x.jsonld").exists()
    for name, text in (("not_json.jsonld", "{not json"), ("bad_date.jsonld", None), ("absent.jsonld", "")):
        f = tmp_path / name
        if text is None:
            doc = json.loads((ROOT / cj.SHIPPED_EXPORT).read_text(encoding="utf-8"))
            s = json.dumps(doc)
            i = s.index('"startDate": "') + len('"startDate": "')
            f.write_text(s[:i] + "not-a-date" + s[i + 10:], encoding="utf-8")
        elif text:
            f.write_text(text, encoding="utf-8")
        assert cj.main(["--check", str(f)]) == 2, name
        err = capsys.readouterr().err
        assert err.startswith(name + ": ") and tmp_path.name not in err, (name, err)
