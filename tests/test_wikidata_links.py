# -*- coding: utf-8 -*-
"""Zero-cost tests of data/reference/wikidata_links.jsonl: one line per chain of the package (144 chains and 30
held-out chains), the values and start dates of the chains of the package, the property IRI of the uid, the flag for
a synthetic day as in the package's precision files, the counts of chains, states and distinct value items, the two
chains that are characters of a novel, and no identifier other than the items of the values (no item of a person, no
statement id). The check that no person item stands in the file is made by the build against the collection records,
which are not in this package; here every item token of the file must sit in a ``value_item`` field."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from wikistate import loader  # noqa: E402

LINKS = ROOT / "data" / "reference" / "wikidata_links.jsonl"
WD, WDT = "http://www.wikidata.org/entity/", "http://www.wikidata.org/prop/direct/"
VALUE_ITEM = re.compile(re.escape(WD) + r"Q[0-9]+")
ITEM_TOKEN = re.compile(r"(?<![A-Za-z0-9])Q[0-9]+")
CHAIN_KEYS = ["uid", "set", "property", "read_window", "subject_kind_check", "states"]
STATE_KEYS = ["chain_index", "value", "start_date", "synthetic_day", "date_precision", "value_item"]
NOVEL = {"wikiP551004", "wikiP551005"}          # docs/DATASHEET.md, section 4.1


def _lines() -> list:
    return [json.loads(x) for x in LINKS.read_text(encoding="utf-8").splitlines() if x.strip()]


def _chains() -> dict:
    out = {}
    for rel, name in (("data/reference/corpus_14K.json", "144_chains"),
                      ("data/held_out_histories/reference/corpus_104K_held_out.json", "held_out")):
        out.update({e["uid"]: (name, e["chain"]) for e in loader.load_corpus(ROOT / rel)})
    return out


def _precision() -> dict:
    out = {}
    for rel, key in (("data/reference/chain_date_precision.json", None),
                     ("data/held_out_histories/reference/facts.json", "chain_start_dates_with_a_synthetic_day")):
        d = json.loads((ROOT / rel).read_text(encoding="utf-8"))
        d = d[key] if key else d
        out.update({(u, x["chain_index"]): x["precision_in_wikidata"] for u, xs in d["entries"].items() for x in xs})
    return out


def test_counts_of_chains_states_and_value_items():
    lines = _lines()
    assert len(lines) == 174
    assert sum(x["set"] == "144_chains" for x in lines) == 144 and sum(x["set"] == "held_out" for x in lines) == 30
    assert sum(len(x["states"]) for x in lines) == 692
    assert sum(len(x["states"]) for x in lines if x["set"] == "144_chains") == 542
    items = lambda which: {s["value_item"] for x in lines if which in (None, x["set"]) for s in x["states"]}  # noqa: E731
    assert len(items(None)) == 511 and len(items("144_chains")) == 398 and len(items("held_out")) == 115
    precision = [s["date_precision"] for x in lines for s in x["states"]]
    assert (precision.count("day"), precision.count("month"), precision.count("year")) == (414, 39, 239)


def test_one_line_per_chain_with_the_chain_of_the_package():
    lines, chains, prec = _lines(), _chains(), _precision()
    assert [x["uid"] for x in lines] == sorted(chains)
    for x in lines:
        assert list(x) == CHAIN_KEYS
        assert x["set"] == chains[x["uid"]][0]
        assert x["property"] == WDT + loader.property_of(x["uid"])
        w = x["read_window"]
        assert list(w) == ["from", "to", "time_zone", "basis", "method"] and "no dump" in w["method"]
        assert (w["from"], w["to"]) == (("2026-08-07", "2026-08-10") if x["set"] == "144_chains" else ("2026-09-02", "2026-09-04"))
        ch = chains[x["uid"]][1]
        assert [(s["value"], s["start_date"]) for s in x["states"]] == [(s["value"], s["date"]) for s in ch]
        for i, s in enumerate(x["states"]):
            assert list(s) == STATE_KEYS and s["chain_index"] == i
            assert VALUE_ITEM.fullmatch(s["value_item"])
            assert s["date_precision"] == prec.get((x["uid"], i), "day")
            assert s["synthetic_day"] is (s["date_precision"] != "day")


def test_subjects_that_are_characters_of_a_novel_or_were_not_checked():
    kinds = {x["uid"]: (x["set"], x["subject_kind_check"]) for x in _lines()}
    assert {u for u, (_, k) in kinds.items() if k == "character_of_a_novel"} == NOVEL
    assert all(k == "not_checked_one_by_one" for u, (s, k) in kinds.items() if s == "144_chains" and u not in NOVEL)
    assert all(k == "not_checked" for s, k in kinds.values() if s == "held_out")


def test_no_identifier_other_than_value_items():
    text = LINKS.read_text(encoding="utf-8")
    assert "entity/statement/" not in text and "/prop/statement/" not in text
    assert not re.search(r"Q[0-9]+\$", text) and not re.search(r"Q[0-9]+-[0-9A-Fa-f]{8}-", text)
    assert not re.search(r"wikiP[0-9]+-Q[0-9]+", text)
    for x in _lines():
        rest = dict(x, states=[{k: v for k, v in s.items() if k != "value_item"} for s in x["states"]])
        assert not ITEM_TOKEN.search(json.dumps(rest, ensure_ascii=False)), x["uid"]
    tokens = ITEM_TOKEN.findall(text)
    assert len(tokens) == 692 and set(tokens) == {s["value_item"][len(WD):] for x in _lines() for s in x["states"]}
