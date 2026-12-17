# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""The rules by which a WikiState chain was taken from a person's dated Wikidata statements.

A chain is a filtered subsequence of a person's statements of one property, not the person's record
(``docs/DATASHEET.md``, section 4.1).  This module holds the statement-level rules of the original
construction as code, in the order in which they were applied:

collection (``collect``)
    * a statement is read only if its value is an item and it has a start-time and an end-time
      qualifier; a date is the ten characters ``YYYY-MM-DD`` of the Wikidata time string (month or day
      can be ``00``), the precision field is not read;
    * statements are sorted by the start-date string (a stable sort: statements with the same start
      keep the order of the source list);
    * a value that occurs again is kept once, at its earliest start.

building (``build``)
    * non-overlap: going through the collected statements in order, a statement is passed on only if
      its start is not earlier than the end of the statement passed on before it (string comparison);
    * start before end: of the statements passed on, one whose start is not earlier than its own end
      (string comparison) is dropped.  On statements sorted by start, the two date rules give the
      same states in either order; a statement that fails both is reported with both;
    * English label: a value without an English label is dropped, and so is a second value with a
      label already used.  As implemented in the construction, "without an English label" is tested
      on the label string: the item id stands in for a missing label, and a label that starts with
      the capital letter of item ids is dropped.  A value whose English name starts with that letter
      would be dropped as well.

rendering (``cut``)
    * only the first eight states are kept.

A person is kept only with at least three states after ``build`` (``MIN_STATES``).  Two person-level
conditions are not statement rules and are not in this module: at most five sitelinks, and the
selection probe (``docs/DATASHEET.md``, section 4.2).

The module reads no file and needs no network.  It holds no name, no item id and nothing about how
any random draw of the construction was made.  ``tests/test_chain_rules.py`` runs it on invented
statements and checks the released chains against what the rules imply.
"""
from __future__ import annotations

from typing import Iterable, Mapping, Optional

MIN_STATES = 3
MAX_STATES = 8
ID_LETTER = "Q"          # first letter of a Wikidata item id; a missing English label falls back to the id

NON_OVERLAP = "non_overlap"
START_BEFORE_END = "start_before_end"
ENGLISH_LABEL = "english_label"
EIGHT_STATES = "eight_states"
RULES = (NON_OVERLAP, START_BEFORE_END, ENGLISH_LABEL, EIGHT_STATES)


def date_string(wikidata_time: Optional[str]) -> Optional[str]:
    """The ten characters after the sign of a Wikidata time string: ``1985-11-01`` for a day,
    ``2003-00-00`` for a date given to the year (the time of day that follows is dropped)."""
    return wikidata_time[1:11] if wikidata_time else None


def collect(statements: Iterable[Mapping]) -> list:
    """Collection rules.  ``statements``: mappings with ``value`` (an item id), ``start`` and ``end``
    (date strings, or None when the qualifier is missing), in the order of the source list.
    Returns the collected statements as new dicts ``{"value", "start", "end"}``."""
    dated = [{"value": s["value"], "start": s["start"], "end": s["end"]}
             for s in statements if s.get("value") and s.get("start") and s.get("end")]
    dated.sort(key=lambda s: s["start"])
    seen, out = [], []
    for s in dated:
        if s["value"] not in seen:
            seen.append(s["value"])
            out.append(s)
    return out


def non_overlapping(statements: Iterable[Mapping]) -> list:
    """The statements passed on by the non-overlap rule."""
    out = []
    for s in statements:
        if not out or s["start"] >= out[-1]["end"]:
            out.append(s)
    return out


def label_of(value: str, labels: Mapping) -> str:
    """The English label of a value; the value itself (an item id) when there is none."""
    return labels.get(value) or value


def build(collected: Iterable[Mapping], labels: Mapping) -> tuple:
    """Building rules.  ``labels`` maps a value to its English label (absent or None: no label).
    Returns ``(states, left_out)``: ``states`` are dicts ``{"value", "start", "end", "label"}``;
    ``left_out`` are the other statements, each with ``rules``, the list of rules it fails
    (``non_overlap`` and ``start_before_end`` are both listed when both apply)."""
    collected = list(collected)
    passed = non_overlapping(collected)
    passed_ids = {id(s) for s in passed}
    states, left_out, used = [], [], set()
    for s in collected:
        rules = []
        if id(s) not in passed_ids:
            rules.append(NON_OVERLAP)
        if not (s["start"] and s["end"] and s["start"] < s["end"]):
            rules.append(START_BEFORE_END)
        if not rules:
            label = label_of(s["value"], labels)
            if label in used or label.startswith(ID_LETTER):
                rules.append(ENGLISH_LABEL)
            else:
                used.add(label)
                states.append({**s, "label": label})
                continue
        left_out.append({**s, "rules": rules})
    return states, left_out


def cut(states: list) -> tuple:
    """Rendering rule: the first eight states are kept.  Returns ``(kept, left_out)``."""
    return list(states[:MAX_STATES]), [{**s, "rules": [EIGHT_STATES]} for s in states[MAX_STATES:]]


def chain_from_statements(statements: Iterable[Mapping], labels: Mapping) -> dict:
    """All statement rules in order.  Returns a dict with

    ``collected``   the statements after the collection rules;
    ``states``      the states of the chain (at most eight), each ``{"value", "start", "end", "label"}``;
    ``left_out``    the collected statements that are not states, each with ``rules``;
    ``kept``        False when fewer than three statements were collected or fewer than three states
                    are left after the building rules (the person is then not used)."""
    collected = collect(statements)
    built, left_out = build(collected, labels)
    states, over = cut(built)
    return {"collected": collected, "states": states, "left_out": left_out + over,
            "kept": len(collected) >= MIN_STATES and len(built) >= MIN_STATES}


def rendering_accepted(session_date: str, turns: Iterable[str], span: str, state: Mapping) -> bool:
    """The acceptance check of a rendered announcing session (``docs/DATASHEET.md``, section 4.3):
    the session date equals the start date of the state, the announcing sentence is a verbatim part
    of one message, and it contains the label of the state (case-insensitive)."""
    return (session_date == state["start"] and any(span in t for t in turns)
            and state["label"].lower() in span.lower())
