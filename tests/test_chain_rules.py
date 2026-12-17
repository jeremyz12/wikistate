# -*- coding: utf-8 -*-
"""Zero-cost tests of the chain rules (``wikistate/chain_rules.py``): invented statements for every rule,
and the released chains against what the rules imply.

    PYTHONDONTWRITEBYTECODE=1 python -m pytest tests/test_chain_rules.py -q -p no:cacheprovider

The statements below are invented; no value, date or id comes from a real record.  Item ids are
written as ``item(n)`` so that this file holds no id-like token.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from wikistate import chain_rules as cr  # noqa: E402
from wikistate import loader  # noqa: E402


def item(n: int) -> str:
    return cr.ID_LETTER + str(n)


def st(n: int, start, end) -> dict:
    return {"value": item(n), "start": start, "end": end}


LABELS = {item(n): name for n, name in enumerate(
    ["Alder College", "Birch Institute", "Cedar Works", "Dogwood Lab", "Elm Agency", "Fir Union",
     "Gum Society", "Hazel Trust", "Ivy Board", "Juniper Office", "Kapok Guild"])}


def values(states) -> list:
    return [s["value"] for s in states]


def test_date_string():
    midnight = "T" + "00:00:00Z"                      # a Wikidata time string: sign, date, time of day
    assert cr.date_string("+1985-11-01" + midnight) == "1985-11-01"
    assert cr.date_string("+2003-00-00" + midnight) == "2003-00-00"
    assert cr.date_string(None) is None and cr.date_string("") is None


def test_collection_needs_both_dates_and_keeps_a_value_once():
    raw = [st(2, "2010-05-01", "2012-01-01"),
           st(0, "2001-00-00", "2004-00-00"),
           st(1, "2004-03-00", None),                 # no end date: never collected
           st(3, None, "2015-01-01"),                 # no start date: never collected
           st(0, "2013-00-00", "2014-00-00"),         # the value occurs again: kept once, at its earliest start
           {"value": None, "start": "2000-01-01", "end": "2001-01-01"}]   # the value is not an item
    got = cr.collect(raw)
    assert got == [st(0, "2001-00-00", "2004-00-00"), st(2, "2010-05-01", "2012-01-01")]
    assert cr.collect(got) == got                     # collecting twice changes nothing
    assert raw[0] == st(2, "2010-05-01", "2012-01-01")   # the input is not modified


def test_collection_sort_is_stable():
    raw = [st(5, "2000-00-00", "2001-00-00"), st(4, "1999-00-00", "2000-00-00"), st(6, "2000-00-00", "2002-00-00")]
    assert values(cr.collect(raw)) == [item(4), item(5), item(6)]     # same start: source order kept


def test_non_overlap():
    c = [st(0, "2000-01-01", "2005-01-01"),
         st(1, "2003-01-01", "2004-01-01"),      # starts before the first ends
         st(2, "2005-01-01", "2008-01-01"),      # starts on the day the first ends: passed on
         st(3, "2007-06-00", "2009-00-00"),      # starts before the third ends
         st(4, "2008-01-01", "2010-01-01")]
    states, left = cr.build(c, LABELS)
    assert values(states) == [item(0), item(2), item(4)]
    assert [(s["value"], s["rules"]) for s in left] == [(item(1), [cr.NON_OVERLAP]), (item(3), [cr.NON_OVERLAP])]


def test_same_start_date_keeps_the_statement_listed_first():
    raw = [st(0, "1990-00-00", "1995-00-00"), st(1, "1995-00-00", "1999-00-00"), st(2, "1995-00-00", "1997-00-00"),
           st(3, "1999-00-00", "2003-00-00")]
    r = cr.chain_from_statements(raw, LABELS)
    assert values(r["states"]) == [item(0), item(1), item(3)]
    assert [(s["value"], s["rules"]) for s in r["left_out"]] == [(item(2), [cr.NON_OVERLAP])]
    swapped = [raw[0], raw[2], raw[1], raw[3]]
    assert values(cr.chain_from_statements(swapped, LABELS)["states"]) == [item(0), item(2), item(3)]


def test_start_before_end_is_a_string_comparison():
    c = [st(0, "2001-00-00", "2003-00-00"),
         st(1, "2005-00-00", "2005-00-00"),      # dated to a single year: start equals end
         st(2, "2006-01-01", "2006-01-01"),      # the same with day precision
         st(3, "2007-03-00", "2007-10-00"),
         st(4, "2010-00-00", "2012-00-00")]
    states, left = cr.build(c, LABELS)
    assert values(states) == [item(0), item(3), item(4)]
    assert [(s["value"], s["rules"]) for s in left] == [(item(1), [cr.START_BEFORE_END]), (item(2), [cr.START_BEFORE_END])]


def test_a_statement_can_fail_both_date_rules():
    both = [st(0, "2001-00-00", "2005-00-00"), st(1, "2004-00-00", "2004-00-00"), st(2, "2005-00-00", "2006-00-00")]
    states, left = cr.build(both, LABELS)
    assert values(states) == [item(0), item(2)]
    assert [(s["value"], s["rules"]) for s in left] == [(item(1), [cr.NON_OVERLAP, cr.START_BEFORE_END])]


def test_the_two_date_rules_commute_on_collected_statements():
    """The construction ran the non-overlap pass first and the start-before-end rule second.  On
    statements sorted by start (what ``collect`` returns) the order does not change the states: a
    statement whose start is not earlier than its end cannot block a later one."""
    from itertools import combinations
    pool = [st(0, "2000-00-00", "2003-00-00"), st(1, "2002-00-00", "2002-00-00"), st(2, "2003-00-00", "2003-00-00"),
            st(3, "2003-00-00", "2006-00-00"), st(4, "2004-06-00", "2004-00-00"), st(5, "2005-00-00", "2009-00-00"),
            st(6, "2006-00-00", "2006-00-00"), st(7, "2006-00-00", "2008-00-00"), st(8, "2009-00-00", "2011-00-00")]
    n = 0
    for k in range(1, len(pool) + 1):
        for sub in combinations(pool, k):
            c = cr.collect(sub)
            as_built = values(cr.build(c, LABELS)[0])
            other_order = values(cr.non_overlapping([s for s in c if s["start"] < s["end"]]))
            assert as_built == other_order, values(c)
            n += 1
    assert n == 2 ** len(pool) - 1


def test_english_label():
    c = [st(0, "2000-01-01", "2001-01-01"), st(20, "2001-01-01", "2002-01-01"),   # no label at all
         st(21, "2002-01-01", "2003-01-01"),                                       # label given as None
         st(22, "2003-01-01", "2004-01-01"),                                       # same label as an earlier value
         st(23, "2004-01-01", "2005-01-01"),                                       # an English name that starts with the id letter
         st(1, "2005-01-01", "2006-01-01"), st(2, "2006-01-01", "2007-01-01")]
    labels = dict(LABELS)
    labels.update({item(21): None, item(22): "Alder College", item(23): "Quince Hall"})
    states, left = cr.build(c, labels)
    assert [s["label"] for s in states] == ["Alder College", "Birch Institute", "Cedar Works"]
    assert [s["value"] for s in left] == [item(20), item(21), item(22), item(23)]
    assert all(s["rules"] == [cr.ENGLISH_LABEL] for s in left)
    assert cr.label_of(item(20), labels) == item(20) and cr.label_of(item(0), labels) == "Alder College"


def test_eight_states_and_three_states():
    raw = [st(n, f"{1990 + n}-01-01", f"{1991 + n}-01-01") for n in range(11)]
    r = cr.chain_from_statements(raw, LABELS)
    assert r["kept"] and len(r["collected"]) == 11
    assert values(r["states"]) == [item(n) for n in range(8)]
    assert [(s["value"], s["rules"]) for s in r["left_out"]] == [(item(n), [cr.EIGHT_STATES]) for n in (8, 9, 10)]
    two = cr.chain_from_statements(raw[:2], LABELS)
    assert not two["kept"]
    # three collected statements, but one fails a building rule: the person is not used
    lost = cr.chain_from_statements([raw[0], raw[1], st(2, "1990-06-01", "1993-01-01")], LABELS)
    assert len(lost["collected"]) == 3 and len(lost["states"]) == 2 and not lost["kept"]


def test_rules_applied_in_order_on_one_invented_person():
    raw = [st(3, "2011-00-00", "2011-00-00"),            # single year: start = end
           st(0, "1998-09-01", "2004-06-30"),
           st(1, "2003-01-00", "2006-00-00"),            # overlaps the first
           st(9, "2004-07-00", "2008-00-00"),
           st(0, "2012-00-00", "2013-00-00"),            # the first value again: not collected
           st(30, "2008-00-00", "2010-00-00"),           # no English label
           st(2, "2010-00-00", "2011-00-00"),
           st(4, "2014-00-00", None)]                    # still held: no end date, not collected
    r = cr.chain_from_statements(raw, LABELS)
    assert values(r["collected"]) == [item(n) for n in (0, 1, 9, 30, 2, 3)]
    assert [s["label"] for s in r["states"]] == ["Alder College", "Juniper Office", "Cedar Works"]
    assert {s["value"]: s["rules"] for s in r["left_out"]} == {
        item(1): [cr.NON_OVERLAP], item(30): [cr.ENGLISH_LABEL], item(3): [cr.START_BEFORE_END]}
    assert r["kept"]
    assert set(sum((s["rules"] for s in r["left_out"]), [])) <= set(cr.RULES)


def test_rendering_acceptance_check():
    state = {"value": item(0), "start": "2004-07-00", "end": "2008-00-00", "label": "Juniper Office"}
    turns = ["Morning! Long day ahead.", "Big news: I have started at the juniper office this week.", "Remind me to buy milk."]
    span = "I have started at the juniper office this week."
    assert cr.rendering_accepted("2004-07-00", turns, span, state)
    assert not cr.rendering_accepted("2004-07-01", turns, span, state)                       # another date
    assert not cr.rendering_accepted("2004-07-00", turns, "I have started at the Juniper Office.", state)   # not verbatim
    assert not cr.rendering_accepted("2004-07-00", turns, "Remind me to buy milk.", state)   # the label is missing


def test_released_chains_have_the_form_the_rules_imply():
    """What the rules imply for every released chain: three to eight states, no value twice, strictly
    increasing start dates, and no value that starts with the letter of item ids."""
    for v in loader.VOLUMES:
        for e in loader.load_corpus(volume=v):
            chain = e["chain"]
            vals = [c["value"] for c in chain]
            dates = [c["date"] for c in chain]
            assert cr.MIN_STATES <= len(chain) <= cr.MAX_STATES, e["uid"]
            assert len(set(vals)) == len(vals), e["uid"]
            assert all(a < b for a, b in zip(dates, dates[1:])), e["uid"]
            assert not any(x.startswith(cr.ID_LETTER) for x in vals), e["uid"]
