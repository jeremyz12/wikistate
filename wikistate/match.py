# -*- coding: utf-8 -*-
"""Deterministic scorer of WikiState answers for the four question types and the value-on-date questions (no model
call, no network).

Used by ``python -m wikistate.eval_wikistate --judge match``. The model judge (``--judge claude``) stays the
judge of every accuracy reported in the paper; this scorer is an alternative that needs no API key. Its
agreement with the archived judge verdicts of the shipped row files is given in ``wikistate/README.md``.

Answer segment
    1. If the answer corrects itself (``wait``, ``actually``, ``let me correct`` / ``recalculate`` /
       ``reconsider`` / ``recheck`` / ``recount``, ``correction``, ``I need to correct``, ``on second
       thought``), only the text after the last such word is kept.
    2. If what is left has an answer marker (a line that starts with ``Answer:``, ``Final answer:``,
       ``**Answer:**`` or a heading ``# Answer``), only the text after the last marker is kept.
Normalisation of the gold, the chain values and the answer segment
    Unicode NFKD with accents removed, lower case, ``&`` read as ``and``, punctuation and ``_`` to spaces,
    the articles ``the``, ``a``, ``an`` removed, runs of white space collapsed. A value is named when its
    token sequence stands in the segment; where two named values overlap, the longer one counts.
change_count / count_before
    Rule v2 of ``scripts/mech_consistency_check.py`` (imported, not copied: the first integer or number word
    after stripping dates, ordinals and years 1800-2100), applied first to the bold spans (``**...**``) of
    the segment and, when they hold no number, to the whole segment. Correct iff the number equals the gold;
    no number = incorrect.
longest_tenure
    Incorrect if the segment declines or hedges (``cannot determine``, ``unable to tell``, ``don't have
    ... information``, ``not enough information`` and the like). Otherwise correct iff the segment names the
    gold value and no other value of the same chain is named before it.
first_vs_last
    Incorrect if the segment declines or hedges, or does not name both the first and the most recent value.
    If the segment has a word for each role (first: ``first``, ``earliest``, ``initial``, ``original``,
    ``originally``; most recent: ``most recent``, ``recent``, ``latest``, ``current``, ``currently``,
    ``last``, ``now``, ``newest``, ``today``), each role takes the value named right after the first of its
    words that is followed by a value before any other role word, and both roles must hold the gold values.
    Without words for both roles, the first value named must be the gold first value and the last value
    named the gold most recent value.
value_on_date (``data/value_on_date/``; added by a later build, see ``CHANGELOG.md``)
    The answer is the value named in the last bold span (``**...**``) of the segment that names a value of
    the chain; if no bold span names one, the segment is incorrect when it declines or hedges (the phrases
    of longest_tenure, and ``not stated`` / ``not mentioned`` / ``not specified`` / ``not recorded``),
    and otherwise the answer is the last value named in the segment. Correct iff that value is the gold
    value; no value named = incorrect. The rule was written on the rows of the histories outside the
    evaluation half of ``tests/test_match_scorer.py``; its agreement with the archived judge on the
    evaluation half is given in ``wikistate/README.md``.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Callable, Iterable, Optional

ARTICLES = {"the", "a", "an"}
_CORRECTION = re.compile(r"(?i)\b(?:wait|actually|let me (?:correct|recalculate|reconsider|re-?check|recount)|correction|"
                         r"i need to correct|on second thought)\b")
_MARKER = re.compile(r"(?im)^[ \t>*_#-]*(?:\*\*)?(?:final\s+)?answer(?:\*\*)?\s*(?::|\*\*:|:\*\*|$)")
_REFUSAL = re.compile(r"(?i)(?:can ?not|can't|unable to|not able to) (?:\w+ ){0,2}(?:determine|tell|say|identify|answer|"
                      r"confirm|calculate|compare)|(?:don't|do not) have (?:\w+ ){0,3}(?:information|record|details|data|"
                      r"evidence)|not enough information|insufficient information")
_BOLD = re.compile(r"\*\*(.+?)\*\*", re.S)
FIRST_WORDS = ("first", "earliest", "initial", "original", "originally")
LAST_WORDS = ("most recent", "latest", "current", "currently", "last", "now", "newest", "today", "recent")
QTYPES = ("change_count", "count_before", "longest_tenure", "first_vs_last")
VALUE_ON_DATE = "value_on_date"
SCORED_TYPES = QTYPES + (VALUE_ON_DATE,)
_NOT_STATED = re.compile(r"(?i)\bnot (?:stated|mentioned|specified|recorded)\b")


def normalise(s) -> list:
    """Token list of ``s`` after the normalisation described in the module docstring."""
    s = unicodedata.normalize("NFKD", str(s))
    s = "".join(c for c in s if not unicodedata.combining(c)).lower().replace("&", " and ")
    s = re.sub(r"[^\w\s]|_", " ", s)
    return [t for t in s.split() if t not in ARTICLES]


def answer_segment(answer: str) -> str:
    answer = answer or ""
    last_c = None
    for m in _CORRECTION.finditer(answer):
        last_c = m
    if last_c is not None and answer[last_c.end():].strip():
        answer = answer[last_c.end():]
    last = None
    for m in _MARKER.finditer(answer):
        last = m
    if last is None:
        return answer
    rest = answer[last.end():]
    return rest if rest.strip() else answer


def _find(seq: list, toks: list) -> list:
    n = len(seq)
    if not n:
        return []
    return [i for i in range(len(toks) - n + 1) if toks[i:i + n] == seq]


def mentions(values: Iterable[str], toks: list) -> list:
    """Sorted (start, end, value) of every whole-token mention; the longer value wins where mentions overlap."""
    cand = []
    for v in dict.fromkeys(values):
        seq = normalise(v)
        cand += [(i, i + len(seq), v) for i in _find(seq, toks)]
    cand.sort(key=lambda x: (-(x[1] - x[0]), x[0]))
    taken, out = set(), []
    for s, e, v in cand:
        if not taken.intersection(range(s, e)):
            taken.update(range(s, e))
            out.append((s, e, v))
    return sorted(out)


def parse_first_last(gold) -> Optional[tuple]:
    m = re.fullmatch(r"\s*first:\s*(.+?);\s*most recent:\s*(.+?)\s*", str(gold))
    return (m.group(1), m.group(2)) if m else None


def score_count(gold, answer: str, mech_extract: Callable) -> tuple:
    try:
        g = int(str(gold).strip())
    except ValueError:
        return False, "gold is not an integer"
    seg = answer_segment(answer)
    bold = " ; ".join(_BOLD.findall(seg))
    m = mech_extract(bold) if bold else None
    if m is None:
        m = mech_extract(seg)
    if m is None:
        return False, "no number"
    return m == g, f"number {m}"


def score_longest_tenure(gold, chain_values: list, answer: str) -> tuple:
    gold = str(gold)
    seg = answer_segment(answer)
    if _REFUSAL.search(seg):
        return False, "the answer declines or hedges"
    ms = mentions(list(chain_values) + [gold], normalise(seg))
    if not any(v == gold for _, _, v in ms):
        return False, "gold value not named"
    if ms[0][2] != gold:
        return False, f"another value named first: {ms[0][2]}"
    return True, "gold value named first"


def _positions(toks: list, words) -> list:
    return sorted(i for w in words for i in _find(w.split(), toks))


def score_first_vs_last(gold, chain_values: list, answer: str) -> tuple:
    fl = parse_first_last(gold)
    if fl is None:
        return False, "gold is not of the form 'first: ...; most recent: ...'"
    first, last = fl
    seg = answer_segment(answer)
    if _REFUSAL.search(seg):
        return False, "the answer declines or hedges"
    toks = normalise(seg)
    ms = mentions(list(chain_values) + [first, last], toks)
    named = [v for _, _, v in ms]
    if first not in named or last not in named:
        return False, "first or most recent value not named"
    fw, lw = _positions(toks, FIRST_WORDS), _positions(toks, LAST_WORDS)
    if fw and lw:
        events = sorted([(i, "first") for i in fw] + [(i, "last") for i in lw] + [(m[0], "value", m[2]) for m in ms])
        role = {}
        for k, ev in enumerate(events):
            if ev[1] in ("first", "last") and ev[1] not in role:
                nxt = next((e for e in events[k + 1:] if e[0] > ev[0]), None)
                if nxt is not None and nxt[1] == "value":
                    role[ev[1]] = nxt[2]
        a, b = role.get("first"), role.get("last")
        return a == first and b == last, f"role first -> {a}; role most recent -> {b}"
    ok = named[0] == first and named[-1] == last
    return ok, "no role words; order of the named values " + ("first ... most recent" if ok else "differs")


def score_value_on_date(gold, chain_values: list, answer: str) -> tuple:
    gold = str(gold)
    values = list(chain_values) + [gold]
    seg = answer_segment(answer)
    bold = [ms for ms in (mentions(values, normalise(b)) for b in _BOLD.findall(seg)) if ms]
    if bold:
        v = bold[-1][0][2]
        return v == gold, f"last bold value: {v}"
    if _REFUSAL.search(seg) or _NOT_STATED.search(seg):
        return False, "the answer declines or hedges"
    ms = mentions(values, normalise(seg))
    if not ms:
        return False, "no value named"
    v = ms[-1][2]
    return v == gold, f"last value named: {v}"


def score(qtype: str, gold, answer: str, chain_values: Optional[list] = None,
          mech_extract: Optional[Callable] = None) -> tuple:
    """(correct: bool, reason: str). ``chain_values``: the values of the history's chain (reference corpus);
    without them, only the gold values are looked for."""
    chain_values = list(chain_values or [])
    if qtype in ("change_count", "count_before"):
        if mech_extract is None:
            from wikistate import loader
            mech_extract = loader.import_script("mech_consistency_check").mech_extract
        return score_count(gold, answer, mech_extract)
    if qtype == "longest_tenure":
        return score_longest_tenure(gold, chain_values, answer)
    if qtype == "first_vs_last":
        return score_first_vs_last(gold, chain_values, answer)
    if qtype == VALUE_ON_DATE:
        return score_value_on_date(gold, chain_values, answer)
    raise ValueError(f"unknown question type {qtype!r}")
