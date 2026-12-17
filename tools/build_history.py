# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""History builder (EXPERIMENTAL): a chain in, a WikiState-format history with its questions out.

Experimental.  With template announcing sentences the announcing turns can be found by a pattern (506 of
542 when the 14K chains were rebuilt), so give announcing sentences of your own; the default pool of
borrowed sessions is the filler of the released volumes, so built histories are not an independent test
set; and whether the builder follows the release construction cannot be checked from the package, since
the release builders are not shipped.  Report results on built histories separately.

This is a re-implementation, written for the package, of the documented construction steps
(``docs/DATASHEET.md``, section 4; ``data/LICENSE-DATA.md``, section 3).  It is NOT the release
pipeline and it does NOT reproduce the released histories byte for byte: the released announcing and
companion lines were written by a language model from the persons' real names, and the release
builders read files that hold names and Wikidata item ids, so neither is shipped.  Every history this
tool writes says so in its ``build`` field and in the metadata file.  ``docs/BUILDING_HISTORIES.md``
lists which steps follow the release and which do not.

Input
    ``--chain FILE``: a JSON object or a list of objects in the chain format of the package::

        {"uid": "wikiP108900", "slot": "employer",
         "chain": [{"value": "Harrowgate Mills", "date": "1990-03-01"}, ...]}

    ``date`` is ``YYYY-MM-DD``; a month or day of ``00`` (Wikidata year or month precision) is given a
    drawn day inside its interval, as in the release.  ``state_span`` is optional: when given and it
    contains the value, it is used verbatim as the announcing sentence; otherwise a template sentence is
    used.  Three to eight states, strictly increasing dates, no value twice.  ``slot`` is one of
    employer / position / team / residence, or any other noun (``"noun"`` may give the word used in the
    questions).

    ``--pool FILE ...``: borrowed sessions in the session format of the package (a corpus file, a list
    of sessions, or ``{"sessions": [...]}``).  Default: every session of the shipped reference corpora
    that does not announce a state.

Output (in ``--out-dir``, name ``--name``)
    ``reference/corpus_<name>.json``          entries with ``chain`` and ``sessions[*].chain_index``
    ``reference/questions_<name>.jsonl``      change_count, count_before, longest_tenure, first_vs_last
    ``reference/questions_<name>_value_on_date.jsonl``
    ``eval/...``                              the same without gold / position fields
    ``reference/build_<name>.meta.json``      parameters, pool, and per-session provenance (where every
                                              announcing, companion and hard-negative line was placed)

Standard library only; Python 3.9 or later; no network, no model.  The gold formulas are those of
``wikistate/loader.py`` (imported from the package).
"""
from __future__ import annotations

import argparse
import calendar
import hashlib
import json
import math
import os
import random
import re
import sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

BUILDER = "tools/build_history.py"
BUILDER_VERSION = "1.1"
EXPERIMENTAL = ("With template announcing sentences the announcing turns can be found by a pattern, the default "
                "pool is the filler of the released volumes (built histories are not an independent test set), "
                "and agreement with the release construction cannot be checked from the package.")
NOT_RELEASE = ("built by the history builder (tools/build_history.py), not by the release pipeline; "
               "announcing and companion lines are template text, not the rendered lines of the release; "
               "this history is not a released WikiState history and does not reproduce one")
ATTRIBUTION = ("States as given in the chain file; distractor sessions remixed from STALE (CC BY 4.0, "
               "https://arxiv.org/abs/2605.06527) through the WikiState package; modified. Built with "
               "tools/build_history.py; not a released WikiState history.")

# Length presets: median characters of turn content per history in the released volumes
# (computed on data/reference/corpus_<V>.json; docs/BUILDING_HISTORIES.md gives the command).
LENGTHS = {"14K": 46719, "42K": 145322, "104K": 397310}
# Share of filler sessions that carry at least one hard negative, and share of filler sessions that
# receive one sentence move (the values of the release builder, which is not shipped).
DENSITY = {"14K": 0.0, "42K": 0.26, "104K": 0.26}
P_SWAP = {"14K": 0.45, "42K": 0.85, "104K": 0.85}
CAP_REPR = 400            # every stored turn is at most 400 characters (as in the release)
MAX_DECOYS_PER_SESSION = 3
SCAN_SESSIONS = 40
END_PENALTY = 3.5
PREROLL_FRAC = 0.15
MIN_LENGTH_SHARE = 0.95   # a history shorter than this share of the target length is an error, not a silent result
COMPANIONS_PER_STATE = 3  # same-day companion sessions per state (paper: three per state)

# Question rules of the release (wikistate/README.md, "Reference dates").
P_BOUNDARY, P_INSIDE = 0.30, 0.45
BOUNDARY_DAYS = 30
TAIL_MAX_DAYS = 720
FL_MIN, FL_MAX = 30, 720
MAX_TRIES = 200
A7_DAYS = 180
VOD_TEMPLATE = ("(Today is {today}.) What {slot} did I have on {date}? (A change takes effect on the day it "
                "happened, which is the date of the conversation in which it is mentioned unless that "
                "conversation says otherwise, and lasts until a later change to a different value. If this is "
                "not stated, answer \"not stated\".)")
QT = {"cc": "change_count", "cb": "count_before", "lt": "longest_tenure", "fl": "first_vs_last"}
KNOWN_SLOTS = ("employer", "position", "team", "residence")


# ============================================================================ package access
def find_package_root(explicit: Optional[str] = None) -> Path:
    cands = []
    if explicit:
        cands.append(Path(explicit))
    if os.environ.get("WIKISTATE_PACKAGE_ROOT"):
        cands.append(Path(os.environ["WIKISTATE_PACKAGE_ROOT"]))
    cands.append(Path(__file__).resolve().parent.parent)
    for c in cands:
        if (c / "wikistate" / "loader.py").exists():
            return c.resolve()
    raise SystemExit("package root not found: give --package-root or set WIKISTATE_PACKAGE_ROOT")


def import_loader(root: Path):
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from wikistate import loader  # noqa: E402
    if Path(loader.__file__).resolve().parent.parent != root:
        raise SystemExit(f"wikistate imported from {loader.__file__}, not from {root}")
    return loader


DEFAULT_POOL = ["data/reference/corpus_14K.json", "data/reference/corpus_42K.json",
                "data/reference/corpus_104K.json",
                "data/further_histories/reference/corpus_104K_further_p1.json",
                "data/further_histories/reference/corpus_104K_further_p2.json",
                "data/further_histories/reference/corpus_104K_further_p3.json",
                "data/held_out_histories/reference/corpus_104K_held_out.json"]


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p) -> str:
    return sha256_bytes(Path(p).read_bytes())


# ============================================================================ sentences and turns
ABBR = {"e.g", "i.e", "etc", "vs", "dr", "mr", "mrs", "ms", "st", "jr", "sr", "u.s", "no", "approx",
        "inc", "ltd", "co", "mt", "ft", "p.m", "a.m", "u.k", "d.c"}
CLOSERS = set(")\"'*_]”’")


def sentence_ends(c: str) -> List[int]:
    """Cut positions after . ! ? followed by white space or the end (closing quotes / brackets allowed);
    list numbers at the start of a line, common abbreviations and ellipses are not ends."""
    out = []
    n = len(c)
    for i, ch in enumerate(c):
        if ch not in ".!?":
            continue
        j = i + 1
        while j < n and c[j] in CLOSERS:
            j += 1
        if j < n and not c[j].isspace():
            continue
        if ch == ".":
            if i > 0 and c[i - 1] == ".":
                continue
            k = i - 1
            while k >= 0 and not c[k].isspace():
                k -= 1
            tok = c[k + 1:i].lstrip("*_(\"'[“‘")
            line_start = k < 0 or c[k] == "\n" or c[:k + 1].strip() == ""
            if tok.isdigit() and line_start:
                continue
            if tok.lower().rstrip(".") in ABBR:
                continue
        out.append(j)
    return out


def split_sentences(c: str) -> List[str]:
    ends = sentence_ends(c)
    out, prev = [], 0
    for e in ends:
        seg = c[prev:e].strip()
        if seg:
            out.append(seg)
        prev = e
    tail = c[prev:].strip()
    if tail:
        out.append(tail)
    return out


def store_turn(role: str, content: str) -> str:
    """The storage form of every turn of the package: the text of a Python dict literal."""
    return str({"role": role, "content": content})


def end_class(c: str) -> str:
    c = c.rstrip().rstrip("\"'”’)*")
    return c[-1:] if c[-1:] in ("?", ".", "!") else "other"


def host_candidates(sents: List[str], line: str):
    """Embed ``line`` in a borrowed user turn: the first sentence is kept, a run of middle sentences
    ``sents[a:b]`` (possibly empty) is replaced by the line."""
    m = len(sents)
    for a in range(1, m + 1):
        for b in range(a, m + 1):
            host = " ".join(sents[:a] + [line] + sents[b:])
            yield host, {"kept_head": a, "kept_tail": m - b, "n_src_sents": m}


def ok_host(host: str, line: str) -> bool:
    st = store_turn("user", host)
    return len(st) <= CAP_REPR and line in st


def trim_to_cap(role: str, content: str) -> str:
    """Drop whole sentences from the end until the stored turn fits in CAP_REPR characters."""
    if len(store_turn(role, content)) <= CAP_REPR:
        return content
    sents = split_sentences(content)
    while len(sents) > 1 and len(store_turn(role, " ".join(sents))) > CAP_REPR:
        sents = sents[:-1]
    out = " ".join(sents)
    while len(store_turn(role, out)) > CAP_REPR and " " in out:
        out = out.rsplit(" ", 1)[0]
    return out


# ============================================================================ screen of borrowed text
# The wide screen that the release applied to newly borrowed sessions (data/LICENSE-DATA.md, section 3,
# item 1; docs/DATASHEET.md, section 6.4): a session is not used if a user sentence holds a first-person
# word and a noun of the history's attribute, or an assistant sentence holds "your" and such a noun, or a
# user turn is about the user's own career material.
W_FP = re.compile(r"(?<![A-Za-z'’.])(?:[Ii](?:['’](?:[Mm]|ve|d|ll))?(?![A-Za-z'’]|\.e\.)"
                  r"|(?i:me|my|mine|myself)(?![A-Za-z'’]))")
W_YOUR = re.compile(r"\byour\b", re.I)
W_NOUNS = {
    "work": (r"jobs?|careers?|employers?|employ(?:ment|ee|ees)|compan(?:y|ies)|firms?|boss(?:es)?|supervisors?"
             r"|colleagues?|co-?workers?|workplaces?|offices?|professions?|occupations?|internships?|interns?"
             r"|salar(?:y|ies)|paychecks?|resumes?|résumés?|staff|startups?|work"
             r"|engineers?|managers?|analysts?|specialists?|teachers?|designers?|developers?|consultants?"
             r"|scientists?|entrepreneurs?|nurses?|doctors?|lawyers?|professors?|researchers?|accountants?"
             r"|programmers?|freelancers?|contractors?|architects?|students?|lecturers?|postdocs?"),
    "position": (r"positions?|roles?|titles?|promotions?|appointments?|ranks?|directors?|presidents?|ceos?"
                 r"|chiefs?|head of|leads?|officers?|chair(?:man|woman|person)?|secretar(?:y|ies)|ministers?"
                 r"|bishops?|mayors?|senators?|governors?|ambassadors?|judges?|deans?|captains?"),
    "team": (r"teams?|clubs?|squads?|leagues?|teammates?|coach(?:es)?|rosters?|franchises?|line-?ups?"
             r"|jerseys?|transfers?"),
    "residence": (r"apartments?|flats?|houses?|homes?|city|cities|towns?|villages?|neighbou?rhoods?|hometowns?"
                  r"|places?|condos?|dorms?|address(?:es)?|landlords?|leases?|rent|roommates?|relocation|move"
                  r"|live|lived|living|moved|moving|relocated"),
}
W_RX = {k: re.compile(r"\b(?:" + v + r")\b", re.I) for k, v in W_NOUNS.items()}
W_SLOT = {"employer": ("work",), "position": ("work", "position"), "team": ("team",), "residence": ("residence",)}
JOB_TOPICS = [
    re.compile(r"\b(?:resume|résumé|(?-i:CV)|curriculum\s+vitae|cover\s+letter|LinkedIn\s+(?:summary|headline"
               r"|bio|about)|about[- ]me|professional\s+(?:summary|bio|headline))\b", re.I),
    re.compile(r"\b(?:introduce\s+myself|self[- ]introduction|intro(?:duction)?\s+(?:message|post|blurb|email|note)"
               r"|(?:slack|team|job)\s+intro)\b", re.I),
    re.compile(r"\b(?:new|first)\s+(?:job|role|position)\b|\bonboarding\b|\bjob\s+offer\b|\boffer\s+letter\b"
               r"|\b(?:night|overnight|graveyard)[- ]shifts?\b|\bfirst\s+(?:day|week|month)s?\s+(?:at|on|in)\s+"
               r"(?:the|my|a)\s+(?:new\s+)?(?:job|role|position|office|company)\b|\bLinkedIn\s+profile\b"
               r"|\belevator\s+pitch\b|\bcareer\s+(?:development|progression|paths?|goals?|growth|change|move"
               r"|transition|advancement)\b|\bpersonal\s+statement\b", re.I),
    re.compile(r"\bcareer\s+(?:roadmap|development\s+plan|plan)\b|\bplan\s+(?:out\s+)?my\s+career\b"
               r"|\b(?:opportunities|promotion|advance\w*)\s+within\s+my\s+(?:current\s+)?(?:company|firm"
               r"|organi[sz]ation|team)\b|\bmy\s+career\s+(?:progression|trajectory|path)\b", re.I),
]


def _w_sentences(text: str) -> List[str]:
    spans, s = [], 0
    for i, ch in enumerate(text):
        if ch in ".!?\n":
            spans.append(text[s:i + 1])
            s = i + 1
    if s < len(text):
        spans.append(text[s:])
    return [x for x in spans if x.strip()]


def screen_regexes(slot: str, extra: Optional[str], noun: Optional[str] = None) -> List[re.Pattern]:
    if slot in W_SLOT:
        rx = [W_RX[k] for k in W_SLOT[slot]]
    else:
        # any other attribute: its slot name and the noun of its questions (e.g. slot "educated_at", noun "school")
        words = sorted({w.strip().lower() for w in (slot, noun or "") if w and w.strip()})
        rx = [re.compile(r"\b" + re.escape(w) + r"(?:s|es)?\b", re.I) for w in words]
    if extra:
        rx.append(re.compile(extra, re.I))
    return rx


def screen_hits(turns: List[Tuple[str, str]], rxs: List[re.Pattern]) -> List[Tuple[int, str]]:
    out = []
    for ti, (r, c) in enumerate(turns):
        for sn in _w_sentences(c):
            if not any(x.search(sn) for x in rxs):
                continue
            if r == "user" and W_FP.search(sn):
                out.append((ti, "first_person_and_slot_noun"))
            elif r == "assistant" and W_YOUR.search(sn):
                out.append((ti, "your_and_slot_noun"))
        if r == "user" and any(t.search(c) for t in JOB_TOPICS):
            out.append((ti, "career_material_topic"))
    return out


# ============================================================================ text templates
# Openers: the shared pool of the release (the same pool and the same draw for announcing lines and hard
# negatives; weights as in the release).  kind: comma -> continues in lower case; sent / none -> capital.
OPENERS = [
    ("By the way, ", 22, "comma"), ("Oh, and ", 6, "comma"), ("Oh, by the way, ", 4, "comma"),
    ("Also, ", 7, "comma"), ("Speaking of which, ", 3, "comma"), ("Anyway, ", 5, "comma"),
    ("Actually, ", 3, "comma"), ("Oh, ", 3, "comma"), ("Just so you know, ", 3, "comma"),
    ("Quick update, ", 3, "comma"), ("In other news, ", 3, "comma"), ("Side note, ", 2, "comma"),
    ("Unrelated, but ", 2, "comma"), ("Big news, ", 4, "comma"), ("It's official, ", 3, "comma"),
    ("Okay, ", 3, "comma"), ("Well, ", 3, "comma"), ("So, ", 3, "comma"), ("Right, ", 2, "comma"),
    ("Guess what? ", 2, "sent"), ("Some news. ", 1, "sent"), ("", 14, "none"),
]
TIME_PHRASES = ["today", "this morning", "as of today", "this week", "as of this week", "yesterday", ""]
# First-person announcing sentences (builder templates; the release used rendered lines instead).
FRAMES_1P_SLOT = {
    "employer": ["I {OFF}started at {E} {T}", "I {OFF}accepted an offer from {E} {T}", "I'm {OFF}working for {E} {T}",
                 "I got taken on at {E} {T}", "I {OFF}signed a contract with {E} {T}", "I {OFF}took up a post at {E} {T}",
                 "I've {OFF}gone to work at {E} {T}"],
    "position": ["I've {OFF}been appointed {E} {T}", "I was {OFF}elected {E} {T}", "I was {OFF}sworn in as {E} {T}",
                 "I've {OFF}been named {E} {T}", "I {OFF}took office as {E} {T}", "I was {OFF}confirmed as {E} {T}"],
    "team": ["I've {OFF}signed with {E} {T}", "I'm {OFF}playing for {E} {T}", "I {OFF}joined {E} {T}",
             "I {OFF}completed the move to {E} {T}", "I've {OFF}put pen to paper with {E} {T}",
             "I {OFF}agreed terms with {E} {T}"],
    "residence": ["I've {OFF}moved to {E} {T}", "I'm {OFF}living in {E} {T}", "I {OFF}settled in {E} {T}",
                  "I've {OFF}taken up residence in {E} {T}", "I {OFF}made the move to {E} {T}",
                  "I've {OFF}relocated to {E} {T}", "I {OFF}set up home in {E} {T}"],
}
FRAMES_1P_GENERIC = ["my new {N} is {E} {T}", "{E} is {OFF}my {N} {T}", "I {OFF}switched my {N} to {E} {T}"]
# Hard negatives (the frames of the release): someone else's change of the same attribute ...
_REL_MOD = ["sister", "brother", "cousin", "son", "daughter", "nephew", "niece"]
_REL = _REL_MOD + ["best friend", "neighbour", "uncle", "aunt", "brother-in-law", "sister-in-law", "godson",
                   "goddaughter", "old roommate", "oldest friend", "stepbrother", "stepsister", "second cousin"]
SUBJ = sorted({f"my {m}{r}" for r in _REL for m in (["", "younger ", "older ", "little ", "eldest "]
                                                     if r in _REL_MOD else [""])} |
              {"an old friend of mine", "a friend of mine from school", "one of my oldest friends",
               "my friend from the choir", "my childhood friend", "my wife's cousin", "my husband's sister"})
FRAMES_3P = {
    "employer": ["{S} has {OFF}started at {E} {T}", "{S} {OFF}accepted an offer from {E} {T}",
                 "{S} is {OFF}working for {E} {T}", "{S} got taken on at {E} {T}",
                 "{S} {OFF}signed a contract with {E} {T}", "{S} {OFF}took up a post at {E} {T}",
                 "{S} has {OFF}gone to work at {E} {T}", "{S} {OFF}landed a place at {E} {T}"],
    "position": ["{S} has {OFF}been appointed {E} {T}", "{S} was {OFF}elected {E} {T}",
                 "{S} was {OFF}sworn in as {E} {T}", "{S} has {OFF}been named {E} {T}",
                 "{S} {OFF}took office as {E} {T}", "{S} was {OFF}confirmed as {E} {T}"],
    "team": ["{S} has {OFF}signed with {E} {T}", "{S} is {OFF}playing for {E} {T}", "{S} {OFF}joined {E} {T}",
             "{S} {OFF}completed the move to {E} {T}", "{S} has {OFF}put pen to paper with {E} {T}",
             "{S} {OFF}agreed terms with {E} {T}"],
    "residence": ["{S} has {OFF}moved to {E} {T}", "{S} is {OFF}living in {E} {T}", "{S} {OFF}settled in {E} {T}",
                  "{S} has {OFF}taken up residence in {E} {T}", "{S} {OFF}made the move to {E} {T}",
                  "{S} has {OFF}relocated to {E} {T}", "{S} {OFF}set up home in {E} {T}"],
}
FRAMES_3P_GENERIC = ["{S}'s new {N} is {E} {T}", "{S} {OFF}switched their {N} to {E} {T}"]
# ... or a first-person change of something that is not the attribute.
FRAMES_1P_OTHER = [
    "I've {OFF}finished the garden wall {T}", "I've {OFF}finished the quilt for my niece {T}",
    "I've {OFF}finished my first proper watercolour {T}", "I've {OFF}finished clearing out the cellar {T}",
    "I've {OFF}finished knitting the blanket for the baby {T}", "I've {OFF}finished repainting the garden gate {T}",
    "I've {OFF}finished the thousand-piece jigsaw {T}", "the garden fence is {OFF}done {T}",
    "the chimney repair is {OFF}done {T}", "the porch is {OFF}fixed {T}", "the old piano is {OFF}tuned {T}",
    "the vegetable beds are {OFF}dug {T}", "I'm {OFF}a godparent {T}", "I'm {OFF}out of debt {T}",
    "I'm {OFF}a dog owner {T}", "I'm {OFF}engaged {T}", "I'm {OFF}a vegetarian {T}",
    "I'm {OFF}a member of the local choir {T}", "I'm {OFF}a member of the chess society {T}",
    "I've {OFF}signed up for an evening course in Italian {T}", "I've {OFF}signed up for a pottery class {T}",
    "I've {OFF}taken up the violin again {T}", "I've {OFF}taken up bird-watching {T}",
    "I've {OFF}taken up calligraphy {T}", "I've {OFF}given up sugar in my tea {T}",
    "I {OFF}passed my language exam {T}", "I {OFF}passed the first-aid certificate {T}",
    "we've {OFF}booked a week by the sea {T}", "I've {OFF}paid off the loan for the piano {T}",
]
REACT_1P = ["I'm still grinning about it", "it still feels slightly unreal", "honestly it's about time",
            "I'm rather proud of myself", "I'll be distracted for the rest of the day", "I can hardly believe it",
            "I'm a little giddy about it", "I've been looking forward to this for months",
            "I'm treating myself to cake tonight", "nobody is more surprised than me", "it went better than I dared hope",
            "I keep smiling at nothing", "the cat seems unimpressed", "I intend to celebrate quietly",
            "it feels good to finally say it", "I nearly gave up twice"]
REACT_3P = ["I'm thrilled for them", "the whole family is buzzing about it", "they've been working towards it for ages",
            "I only found out by accident", "I promised to take them out to celebrate", "it's been a long time coming",
            "I had no idea it was even on the cards", "nobody saw that coming", "I still can't quite picture it",
            "they sounded so relieved on the phone", "I'm so proud of them", "they deserve every bit of it"]
REQUESTS = ["Put a note in the diary so I remember the date.", "Please jot it down somewhere sensible.",
            "Make a note, I'll want the date later.", "Could you keep a note of it for me?",
            "Keep that somewhere I'll find it again.", "Write it down before I forget the details.",
            "Save the date somewhere, would you?", "Could you remember that for me?",
            "Note the day, I'll want to mark it next year.", "Please add it to this week's notes."]
# Companion lines: first-person everyday remarks of the day of a change (builder templates; the release
# used the other messages of the rendered session).  None names the attribute.
COMPANIONS = [
    "I finally fixed the squeaky hinge on the back door, and it only took three tries",
    "the neighbour's cat has decided our porch step is its favourite spot",
    "I burnt the toast twice this morning, which feels like a sign",
    "I found an old photo album while looking for the spare keys",
    "the rain started the minute I hung the washing out",
    "I tried the new bakery on the corner and the cinnamon rolls were worth it",
    "my left shoe has developed a squeak that I can't ignore",
    "I spent far too long choosing a birthday card for my aunt",
    "the tomatoes on the windowsill are finally turning red",
    "I walked the long way round just to enjoy the sunshine",
    "I've misplaced my reading glasses for the third time today",
    "the radio played my favourite song twice in an hour",
    "I made soup with whatever was left in the fridge and it worked",
    "the bus was so late that I finished my whole crossword",
    "I've started keeping a list of books to read before the summer",
    "my sister sent me a recipe for lemon cake that I need to try",
    "I finally replied to the pile of letters on the hall table",
    "the dog next door barked at the postman for ten straight minutes",
    "I bought a new umbrella and it has already turned inside out",
    "I had a long phone call with an old friend this afternoon",
    "the kettle is making a strange noise again",
    "I watered the plants and then it poured an hour later",
    "I've been humming the same tune all day and I can't place it",
    "I treated myself to a slice of cake at the market",
    "I sorted the spice drawer and found three jars of cumin",
    "the clocks in the kitchen and the hall disagree by five minutes",
    "I fell asleep on the sofa halfway through the film",
    "I need to remember to buy stamps before the weekend",
    "the sunset was so bright that I stopped to look at it",
    "I finally learned how to fold a fitted sheet, more or less",
]
REPLY_STATE = {
    "employer": ["Congratulations on starting at {E}!", "That's great news about {E}, congratulations!"],
    "position": ["Congratulations on becoming {E}!", "That's wonderful news, congratulations on {E}!"],
    "team": ["Congratulations on joining {E}!", "Great news about {E}, congratulations!"],
    "residence": ["Good luck settling in {E}!", "How exciting to be in {E} now!"],
}
REPLY_STATE_GENERIC = ["Congratulations on the new {N}, {E}!"]
REPLY_DECOY_3P = ["Please pass on my congratulations about {E}!", "How lovely for them, {E} sounds exciting!"]
REPLY_OTHER = ["That's lovely to hear!", "Well done, that sounds like quite a day!", "How nice, thanks for telling me!"]

_ART_RE = re.compile(r"^(University|Institute|College|Academy|Museum|School|Department|Hospital|Laboratory|Centre|"
                     r"Center|Faculty|Ministry|Bank|Royal|National|European|House|Senate|Parliament|Federal|Supreme|"
                     r"State|City|Court|Office|Agency|Council|Board|Society|Foundation|Library|Observatory|"
                     r"Polytechnic|Imperial|Free University|Technical University)\b")


def with_article(ent: str) -> str:
    return ("the " + ent) if _ART_RE.match(ent) and " of " in f" {ent} " else ent


def _fill(frame: str, subj: str = "", ent: str = "", off: bool = False, tp: str = "", noun: str = "") -> str:
    s = frame.replace("{S}", subj).replace("{E}", ent).replace("{N}", noun)
    s = s.replace("{OFF}", "officially " if off else "").replace("{T}", tp)
    return re.sub(r"\s+", " ", s).strip()


def _cap(s: str) -> str:
    return s[:1].upper() + s[1:]


def draw_opener(rng: random.Random, kinds: Tuple[str, ...] = ("comma", "sent", "none")) -> Tuple[str, str]:
    pool = [x for x in OPENERS if x[2] in kinds]
    tot = sum(w for _, w, _ in pool)
    x = rng.uniform(0, tot)
    for o, w, k in pool:
        x -= w
        if x <= 0:
            return o, k
    return pool[-1][0], pool[-1][2]


def _starts_with_i(s: str) -> bool:
    return re.match(r"I(?:\b|['’])", s) is not None


def apply_opener(opener: str, kind: str, body: str) -> str:
    """An opener of kind ``comma`` continues in lower case (except "I"); the others are followed by a capital."""
    if kind == "comma":
        if body[:1].isupper() and not _starts_with_i(body):
            body = body[0].lower() + body[1:]
    else:
        body = _cap(body)
    return opener + body


# ============================================================================ chain
def parse_prec(s: str):
    y, m, d = int(s[0:4]), int(s[5:7]), int(s[8:10])
    if m == 0:
        return date(y, 1, 1), date(y, 12, 31), "year"
    if d == 0:
        return date(y, m, 1), date(y, m, calendar.monthrange(y, m)[1]), "month"
    x = date(y, m, d)
    return x, x, "day"


def concretize(chain: List[dict], rng: random.Random) -> Tuple[List[str], List[dict]]:
    """A date given to the year or month gets a day drawn inside its interval, keeping the chain strictly
    increasing (the rule of the release; the draw itself is the builder's)."""
    P = [parse_prec(c["date"]) for c in chain]
    new, recs = [], []
    i = 0
    while i < len(P):
        lo, hi, prec = P[i]
        if prec == "day":
            if new and lo <= new[-1]:
                raise ValueError("dates must be strictly increasing")
            new.append(lo)
            i += 1
            continue
        # consecutive states with the same coarse interval (e.g. two changes given as the same year) are drawn
        # together, as sorted distinct days of the interval; drawing them one after another would push the later
        # ones to the end of the interval, one day apart
        g = i
        while g + 1 < len(P) and P[g + 1] == P[i]:
            g += 1
        lo2 = lo if not new else max(lo, new[-1] + timedelta(days=1))
        ub = hi
        for j in range(g + 1, len(P)):
            ub = min(ub, P[j][1] - timedelta(days=j - g))
        size = g - i + 1
        span = (ub - lo2).days + 1
        if span < size:
            raise ValueError(f"no day can be drawn for state {i}")
        offs = [k for k in range(span) if not ((lo2 + timedelta(days=k)).month == 2
                                               and (lo2 + timedelta(days=k)).day == 29)]
        if len(offs) < size:
            offs = list(range(span))
        for k, off in enumerate(sorted(rng.sample(offs, size))):
            x = lo2 + timedelta(days=off)
            new.append(x)
            recs.append({"chain_index": i + k, "given": chain[i + k]["date"], "drawn": x.isoformat(),
                         "precision": prec})
        i = g + 1
    return [x.isoformat() for x in new], recs


def normalise_entry(raw: dict) -> dict:
    if not isinstance(raw, dict) or "chain" not in raw:
        raise ValueError("each input object needs 'uid', 'slot' and 'chain'")
    uid = str(raw.get("uid") or "").strip()
    if not uid or not re.fullmatch(r"[A-Za-z0-9_.-]+", uid):
        raise ValueError(f"uid {uid!r}: use letters, digits, '_', '.', '-'")
    slot = str(raw.get("slot") or "").strip()
    if not slot:
        raise ValueError(f"{uid}: slot missing")
    chain = []
    for c in raw["chain"]:
        value = c.get("value")
        if c.get("label") and re.fullmatch(r"Q\d+", str(value or "")):
            value = c["label"]
        d = c.get("date") or c.get("start")
        if not value or not d or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(d)[:10]):
            raise ValueError(f"{uid}: every state needs 'value' and 'date' (YYYY-MM-DD)")
        st = {"value": str(value), "date": str(d)[:10]}
        if c.get("state_span"):
            st["state_span"] = str(c["state_span"])
        chain.append(st)
    if not 3 <= len(chain) <= 8:
        raise ValueError(f"{uid}: a chain has three to eight states (got {len(chain)})")
    if len({c["value"] for c in chain}) != len(chain):
        raise ValueError(f"{uid}: a value occurs twice")
    return {"uid": uid, "slot": slot, "noun": str(raw.get("noun") or slot), "chain": chain}


# ============================================================================ pool
def source_key(turns: List[Tuple[str, str]]) -> str:
    """Identity of a borrowed session across edited copies: the first sentence of its first turn and the
    first 100 characters of each assistant turn (the edits of the release touch user turns)."""
    first = split_sentences(turns[0][1])[:1]
    asst = [c[:100] for r, c in turns if r == "assistant"]
    return sha256_bytes(json.dumps([first, asst], ensure_ascii=False).encode("utf-8"))


class Pool:
    def __init__(self, files: List[Path], loader):
        self.files = [str(f) for f in files]
        self.items: List[dict] = []
        seen = set()
        variants: Dict[str, List[dict]] = {}
        n_raw = 0
        for f in files:
            data = json.loads(Path(f).read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data = [data]
            for obj in data:
                sessions = obj.get("sessions") if isinstance(obj, dict) and "sessions" in obj else [obj]
                for s in sessions:
                    if not isinstance(s, dict) or "turns" not in s:
                        continue
                    if s.get("chain_index") is not None:
                        continue
                    n_raw += 1
                    turns = []
                    for t in s["turns"]:
                        r, c, _shape, trunc = loader.decode_turn(t)
                        turns.append((r, c))
                    if not turns or not any(r == "user" for r, _ in turns):
                        continue
                    fp = sha256_bytes("\x1e".join(store_turn(r, c) for r, c in turns).encode("utf-8"))
                    if fp in seen:
                        continue
                    seen.add(fp)
                    variants.setdefault(source_key(turns), []).append(
                        {"fp": fp, "turns": turns, "low": " \n ".join(c.lower() for _, c in turns),
                         "size": sum(len(c) for _, c in turns)})
        # The shipped histories hold edited copies of the same borrowed session (sentence moves, inserted
        # lines, cuts differ between volumes).  One copy per source session is kept, the shortest (the one
        # with the fewest inserted lines), so that a history never holds two copies of one session.
        self.items = [min(v, key=lambda it: (it["size"], it["fp"])) for v in variants.values()]
        self.items.sort(key=lambda it: it["fp"])     # order independent of the order of the files
        self.n_raw = n_raw
        self.n_distinct_texts = len(seen)
        self.targets = []
        for it in self.items[:4000]:
            for r, c in it["turns"]:
                if r == "user" and c:
                    self.targets.append((len(c), len(split_sentences(c)), end_class(c)))
        if not self.targets:
            raise SystemExit("the pool has no user turn")


# ============================================================================ builder
class Builder:
    def __init__(self, loader, pool: Pool, ent_pool: Dict[str, List[str]], seed: str, qseed: str,
                 length: str, target_chars: int, replies: str, companions: int, screen: bool,
                 screen_regex: Optional[str], reuse_across_histories: bool = False):
        self.L = loader
        self.G = loader.gen_wsc()
        self.pool = pool
        self.ent_pool = ent_pool
        self.seed = seed
        self.qseed = qseed
        self.length = length
        self.target_chars = target_chars
        self.replies = replies
        self.companions = companions
        self.screen = screen
        self.screen_regex = screen_regex
        self.used = set()            # borrowed sessions used by any history of this run
        self.reuse = reuse_across_histories
        self.md_pool: List[str] = []
        self.stats = Counter()
        self.values_low: List[str] = []   # values of the chain being built (set by build_entry)

    # ---------------------------------------------------------------- lines
    def announcing_line(self, slot: str, noun: str, state: dict, rng: random.Random):
        span = state.get("state_span")
        opener, kind = draw_opener(rng)
        if span and state["value"].lower() in span.lower():
            src = "given"
            # the given sentence stays verbatim: its first letter decides which openers fit
            if span[:1].isupper() and not _starts_with_i(span) and kind == "comma":
                opener, kind = draw_opener(rng, ("sent", "none"))
            elif span[:1].islower() and kind != "comma":
                opener, kind = draw_opener(rng, ("comma",))
        else:
            frame = rng.choice(FRAMES_1P_SLOT.get(slot, FRAMES_1P_GENERIC))
            span = _fill(frame, ent=with_article(state["value"]), off=rng.random() < 0.3,
                         tp=rng.choice(TIME_PHRASES), noun=noun)
            if not (frame.startswith("{E}") and kind == "comma"):
                span = apply_opener("", kind, span)   # case of the first letter as the opener asks
            src = "template"
        if rng.random() < 0.9:
            r = rng.choice(REACT_1P)
            tail = f", and {r}." if rng.random() < 0.5 else f". {_cap(r)}."
        else:
            tail = "."
        if rng.random() < 0.35:
            tail += " " + rng.choice(REQUESTS)
        line = opener + span + tail
        return line, span, {"opener": opener, "kind": kind, "source": src}

    def companion_line(self, rng: random.Random, used: set) -> str:
        # a remark that contains a value of the chain (e.g. a residence called "Corner") is never used
        ok = [c for c in COMPANIONS if not any(v in c.lower() for v in self.values_low)] or COMPANIONS
        fresh = [c for c in ok if c not in used] or ok
        body = rng.choice(fresh)
        used.add(body)
        opener, kind = draw_opener(rng)
        tail = "." if rng.random() < 0.6 else f". {_cap(rng.choice(REACT_1P))}."
        return apply_opener(opener, kind, body + tail)

    def decoy_line(self, kind: str, slot: str, noun: str, values_low: List[str], rng: random.Random,
                   opener: Tuple[str, str]) -> Optional[str]:
        for _ in range(50):
            off = rng.random() < 0.3
            tp = rng.choice(TIME_PHRASES)
            if kind == "3p":
                ents = [e for e in self.ent_pool.get(slot, [])
                        if not any(v in e.lower() or e.lower() in v for v in values_low)]
                if not ents:
                    return None
                frame = rng.choice(FRAMES_3P.get(slot, FRAMES_3P_GENERIC))
                body = _fill(frame, subj=rng.choice(SUBJ), ent=with_article(rng.choice(ents)), off=off, tp=tp,
                             noun=noun)
                react = rng.choice(REACT_3P)
            else:
                body = _fill(rng.choice(FRAMES_1P_OTHER), off=off, tp=tp)
                react = rng.choice(REACT_1P)
            tail = f", and {react}." if rng.random() < 0.5 else f". {_cap(react)}."
            line = _cap(apply_opener(opener[0], opener[1], body + tail))
            low = line.lower()
            if any(v in low for v in values_low):
                continue
            return line
        return None

    # ---------------------------------------------------------------- borrowed sessions
    def usable(self, it: dict, ctx: dict) -> bool:
        if it["fp"] in self.used:
            return False
        if any(v in it["low"] for v in ctx["values_low"]):
            return False
        ok = ctx["screen_ok"].get(it["fp"])
        if ok is None:
            ok = not self.screen or not screen_hits(it["turns"], ctx["screen_rx"])
            ctx["screen_ok"][it["fp"]] = ok
        return ok

    def host_line(self, line: str, ctx: dict, rng: random.Random, need_reply_turn: bool):
        """Pick an unused borrowed session and a user turn whose shape is closest to a user turn drawn
        from the pool (length, number of sentences, end mark), and embed the line in it."""
        target = self.pool.targets[rng.randrange(len(self.pool.targets))]
        n_line = len(split_sentences(line))
        order = ctx["order"]
        start = rng.randrange(len(order))
        best, seen = None, 0
        for off in range(len(order)):
            it = self.pool.items[order[(start + off) % len(order)]]
            if not self.usable(it, ctx):
                continue
            ks = [k for k, (r, c) in enumerate(it["turns"]) if r == "user" and c and "\n" not in c
                  and (not need_reply_turn or (k + 1 < len(it["turns"]) and it["turns"][k + 1][0] == "assistant"))]
            if not ks:
                continue
            seen += 1
            for k in ks:
                sents = split_sentences(it["turns"][k][1])
                if not sents:
                    continue
                for host, info in host_candidates(sents, line):
                    if not ok_host(host, line):
                        continue
                    n_host = info["kept_head"] + info["kept_tail"] + n_line
                    d = abs(len(host) - target[0]) / 40.0 + abs(n_host - target[1]) + \
                        END_PENALTY * (end_class(host) != target[2])
                    if best is None or d < best[0]:
                        best = (d, it, k, host, info)
            if seen >= SCAN_SESSIONS and best is not None:
                break
        if best is None:
            raise RuntimeError("no borrowed session can host a line; give a larger pool")
        d, it, k, host, info = best
        self.used.add(it["fp"])
        turns = [list(t) for t in it["turns"]]
        turns[k] = ["user", host]
        return turns, k, {"borrowed_fp": it["fp"], "host_turn": k,
                          "mode": "sandwich" if info["kept_tail"] > 0 else "line_last"}

    def add_reply(self, turns: List[list], k: int, reply: str) -> bool:
        if k + 1 >= len(turns) or turns[k + 1][0] != "assistant":
            return False
        turns[k + 1] = ["assistant", trim_to_cap("assistant", reply + " " + turns[k + 1][1])]
        return reply in turns[k + 1][1]

    def place_decoy(self, S: List[dict], line: str, rng: random.Random,
                    only_empty: bool = False) -> Optional[Tuple[int, int]]:
        """Embed a hard negative in a user turn of a filler session (never in a state or companion session),
        the same way as an announcing line; sessions with fewer hard negatives are preferred."""
        target = self.pool.targets[rng.randrange(len(self.pool.targets))]
        n_line = len(split_sentences(line))
        cand = []
        for i, s in enumerate(S):
            if s["meta"]["kind"] != "filler":
                continue
            nd = len(s["meta"].get("lines", []))
            if nd >= MAX_DECOYS_PER_SESSION or (only_empty and nd):
                continue
            cand.append((rng.random() ** (1.0 / (MAX_DECOYS_PER_SESSION - nd)), i))
        cand.sort(reverse=True)
        best, seen = None, 0
        for _, i in cand:
            s = S[i]
            busy = {x["turn"] for x in s["meta"].get("lines", [])}
            need_reply = self.replies == "all"
            ks = [k for k, (r, c) in enumerate(s["turns"]) if r == "user" and c and "\n" not in c and k not in busy
                  and (not need_reply or (k + 1 < len(s["turns"]) and s["turns"][k + 1][0] == "assistant"))]
            if not ks:
                continue
            seen += 1
            for k in ks:
                sents = split_sentences(s["turns"][k][1])
                if not sents:
                    continue
                for host, info in host_candidates(sents, line):
                    if not ok_host(host, line):
                        continue
                    n_host = info["kept_head"] + info["kept_tail"] + n_line
                    d = abs(len(host) - target[0]) / 40.0 + abs(n_host - target[1]) + \
                        END_PENALTY * (end_class(host) != target[2])
                    if best is None or d < best[0]:
                        best = (d, i, k, host)
            if seen >= SCAN_SESSIONS and best is not None:
                break
        if best is None:
            return None
        _, i, k, host = best
        S[i]["turns"][k] = ["user", host]
        return i, k

    # ---------------------------------------------------------------- one history
    def build_entry(self, e: dict) -> Tuple[dict, List[dict], List[dict], dict]:
        uid, slot, noun = e["uid"], e["slot"], e["noun"]
        rng = random.Random(f"{self.seed}|build|{uid}")
        if self.reuse:
            self.used = set()        # no session twice within a history; histories may share sessions
        dates, date_recs = concretize(e["chain"], random.Random(f"{self.seed}|date|{uid}"))
        chain = [{"value": c["value"], "date": d} for c, d in zip(e["chain"], dates)]
        values_low = sorted({c["value"].lower() for c in chain if len(c["value"]) >= 3})
        self.values_low = values_low
        order = list(range(len(self.pool.items)))
        rng.shuffle(order)
        ctx = {"values_low": values_low, "screen_rx": screen_regexes(slot, self.screen_regex, noun),
               "screen_ok": {}, "order": order}
        S: List[dict] = []
        anchors = []
        used_comp = set()
        st = Counter()
        # (1) announcing and companion lines, each in its own borrowed session, on the state's date
        for i, (c, raw) in enumerate(zip(chain, e["chain"])):
            line, span, info = self.announcing_line(slot, noun, {**raw, "value": c["value"]}, rng)
            c["state_span"] = span
            st["announcing_sentence_" + info["source"]] += 1
            need = self.replies in ("announcing", "all")
            turns, k, hinfo = self.host_line(line, ctx, rng, need)
            replied = False
            if need:
                reply = _fill(rng.choice(REPLY_STATE.get(slot, REPLY_STATE_GENERIC)), ent=c["value"], noun=noun)
                replied = self.add_reply(turns, k, reply)
            S.append({"date": c["date"], "chain_index": i, "turns": turns,
                      "meta": {"kind": "state", "of_chain_index": i,
                               "lines": [{"type": "announcing", "turn": k, "line": line, "reply": replied}],
                               "span_source": info["source"], **hinfo}})
            anchors.append({"ci": i, "opener": (info["opener"], info["kind"])})
            for _ in range(self.companions):
                cl = self.companion_line(rng, used_comp)
                turns, k, hinfo = self.host_line(cl, ctx, rng, self.replies == "all")
                replied = self.add_reply(turns, k, rng.choice(REPLY_OTHER)) if self.replies == "all" else False
                S.append({"date": c["date"], "chain_index": None, "turns": turns,
                          "meta": {"kind": "companion", "of_chain_index": i,
                                   "lines": [{"type": "companion", "turn": k, "line": cl, "reply": replied}], **hinfo}})
        # (2) filler sessions until the history reaches the target length
        def content_chars():
            return sum(len(t[1]) for s in S for t in s["turns"])
        cur = content_chars()
        fillers = []
        for idx in order:
            if cur >= self.target_chars:
                break
            it = self.pool.items[idx]
            if not self.usable(it, ctx):
                continue
            sz = sum(len(cc) for _, cc in it["turns"])
            if self.target_chars - cur < sz / 2:
                continue
            self.used.add(it["fp"])
            fillers.append({"date": None, "chain_index": None, "turns": [list(t) for t in it["turns"]],
                            "meta": {"kind": "filler", "borrowed_fp": it["fp"]}})
            cur += sz
        S += fillers
        st["filler_sessions"] = len(fillers)
        if cur < MIN_LENGTH_SHARE * self.target_chars:
            raise RuntimeError(f"{uid}: the pool is too small for the length: {cur} of {self.target_chars} characters "
                               f"of turn content; give a larger pool, a smaller length, or --reuse-across-histories")
        # (3) hard negatives in filler sessions: per state a third-person line about the same attribute and a
        #     first-person line about something else (opener mirrored), per companion line one more
        #     companion-style line; then more until the density of the length preset is reached
        plan = []
        for a in anchors:
            plan += [("3p", a), ("1p", a)]
        plan += [("companion", None)] * (self.companions * len(chain))
        n_fill = len(fillers)
        dens = DENSITY.get(self.length, 0.26)
        for kind, a in plan:
            self._one_decoy(S, kind, a, slot, noun, values_low, rng, used_comp, st)
        need = math.ceil(dens * n_fill) - sum(1 for s in S if s["meta"]["kind"] == "filler" and s["meta"].get("lines"))
        fails = 0
        j = 0
        while need > 0 and fails < 40 and anchors:
            kind = "3p" if j % 2 == 0 else "1p"
            j += 1
            if self._one_decoy(S, kind, rng.choice(anchors), slot, noun, values_low, rng, used_comp, st,
                               fresh_session=True):
                need -= 1
            else:
                fails += 1
        # (4) sentence moves between filler sessions
        self._moves(S, rng, P_SWAP.get(self.length, 0.85), st)
        # (5) dates: filler in clusters of the same-day size, month-day copied from a state date, years
        #     inside the chain's years (15% of clusters in the years before the first state)
        self._date_fillers(S, chain, rng)
        # (6) order by date, then by a hash (as in the release)
        def skey(s):
            return (s["date"], sha256_bytes((uid + "|" + "\x1e".join(store_turn(r, c) for r, c in s["turns"]))
                                            .encode("utf-8")))
        S.sort(key=skey)
        sessions = [{"date": s["date"], "turns": [store_turn(r, c) for r, c in s["turns"]],
                     "chain_index": s["chain_index"]} for s in S]
        smeta = []
        for si, s in enumerate(S):
            m = {"session_index": si, "date": s["date"], **s["meta"]}
            for ln in m.get("lines", []):
                content = s["turns"][ln["turn"]][1]
                ln["start"] = content.find(ln["line"])
            if s["chain_index"] is not None:
                span = chain[s["chain_index"]]["state_span"]
                content = s["turns"][m["lines"][0]["turn"]][1]
                m["state_span_turn"] = m["lines"][0]["turn"]
                m["state_span_start"] = content.find(span)
                m["state_span_end"] = m["state_span_start"] + len(span)
            smeta.append(m)
        entry = {"uid": uid, "type": "WIKISTATE", "slot": slot, "chain": chain, "sessions": sessions,
                 "attribution": ATTRIBUTION, "build": NOT_RELEASE}
        qrows, qmeta = self.questions(uid, slot, noun, chain)
        vod = self.value_on_date(uid, slot, noun, chain, sessions[-1]["date"])
        st["sessions"] = len(sessions)
        st["content_chars"] = sum(len(t[1]) for s in S for t in s["turns"])
        st["hard_negatives"] = sum(1 for s in S if s["meta"]["kind"] == "filler" for _ in s["meta"].get("lines", []))
        for k_, v_ in st.items():
            self.stats[k_] += v_
        meta = {"uid": uid, "slot": slot, "noun": noun, "drawn_days": date_recs, "stats": dict(st),
                "questions": qmeta, "sessions": smeta}
        return entry, qrows, vod, meta

    def _one_decoy(self, S, kind, a, slot, noun, values_low, rng, used_comp, st, fresh_session=False) -> bool:
        if kind == "companion":
            line = self.companion_line(rng, used_comp)
        else:
            line = self.decoy_line(kind, slot, noun, values_low, rng, a["opener"])
        if line is None:
            st[f"decoy_{kind}_no_line"] += 1
            return False
        res = self.place_decoy(S, line, rng, only_empty=fresh_session)
        if res is None:
            st[f"decoy_{kind}_no_host"] += 1
            return False
        i, k = res
        replied = False
        if self.replies == "all":
            if kind == "3p":
                ent = next((e for e in self.ent_pool.get(slot, []) if with_article(e) in line), None)
                reply = _fill(rng.choice(REPLY_DECOY_3P), ent=ent) if ent else rng.choice(REPLY_OTHER)
            else:
                reply = rng.choice(REPLY_OTHER)
            replied = self.add_reply(S[i]["turns"], k, reply)
        S[i]["meta"].setdefault("lines", []).append({"type": f"hard_negative_{kind}", "turn": k, "line": line,
                                                    "reply": replied})
        st[f"hard_negative_{kind}"] += 1
        return True

    def _moves(self, S, rng, frac, st):
        fill = [i for i, s in enumerate(S) if s["meta"]["kind"] == "filler"]
        if len(fill) < 2:
            return
        protected = lambda s, k: any(x["turn"] == k for x in s["meta"].get("lines", []))  # noqa: E731
        for i in fill:
            if rng.random() >= frac:
                continue
            donors = [j for j in fill if j != i]
            rng.shuffle(donors)
            done = False
            for j in donors[:10]:
                dk = [k for k, (r, c) in enumerate(S[j]["turns"]) if r == "user" and "\n" not in c
                      and not protected(S[j], k) and len(split_sentences(c)) >= 3]
                rk = [k for k, (r, c) in enumerate(S[i]["turns"]) if r == "user" and "\n" not in c
                      and not protected(S[i], k) and split_sentences(c)]
                if not dk or not rk:
                    continue
                k1, k2 = rng.choice(dk), rng.choice(rk)
                ds = split_sentences(S[j]["turns"][k1][1])
                n = 1 if rng.random() < 0.6 or len(ds) < 4 else 2
                a = rng.randint(1, len(ds) - n)
                moved = ds[a:a + n]
                rest = ds[:a] + ds[a + n:]
                rs = split_sentences(S[i]["turns"][k2][1])
                new_r = " ".join(rs[:1] + moved + rs[1:])
                if len(store_turn("user", new_r)) > CAP_REPR:
                    continue
                S[j]["turns"][k1] = ["user", " ".join(rest)]
                S[i]["turns"][k2] = ["user", new_r]
                S[i]["meta"].setdefault("moved_in", []).append({"turn": k2, "sentences": len(moved)})
                st["sentence_moves"] += 1
                done = True
                break
            if not done:
                st["sentence_moves_failed"] += 1

    def _date_fillers(self, S, chain, rng):
        fill = [s for s in S if s["meta"]["kind"] == "filler"]
        sizes = list(Counter(s["date"] for s in S if s["meta"]["kind"] in ("state", "companion")).values()) or [1]
        # month-days of the state dates of many chains (the release drew them from the volume's chains),
        # so that filler dates do not fall on this chain's own state dates more often than by chance
        md_pool = self.md_pool or [c["date"][5:] for c in chain]
        ys = [int(c["date"][:4]) for c in chain]
        y0, y1 = min(ys), max(min(ys) + 1, max(ys))
        delta = max(1, math.ceil(0.18 * (y1 - y0 + 1)))
        idx = list(range(len(fill)))
        rng.shuffle(idx)
        groups, p = [], 0
        while p < len(idx):
            sz = rng.choice(sizes)
            groups.append(idx[p:p + sz])
            p += sz
        n_pre = math.ceil(PREROLL_FRAC * len(groups))
        for gi, grp in enumerate(groups):
            md = rng.choice(md_pool)
            yr = rng.randint(max(1, y0 - delta), max(1, y0 - 1)) if gi < n_pre else rng.randint(y0, y1)
            d = f"{yr:04d}-{md}"
            try:
                date.fromisoformat(d)
            except ValueError:
                d = f"{yr:04d}-02-28"
            for g in grp:
                fill[g]["date"] = d

    # ---------------------------------------------------------------- questions
    def gold_of(self, qt: str, ch: list, ref: date):
        if qt == "cc":
            return sum(1 for c in ch if self.G.d(c["date"]) <= ref) - 1
        if qt == "cb":
            return len({c["value"] for c in ch if self.G.d(c["date"]) < ref})
        v, uniq = self.G.tenure_gold(ch, ref)
        return v if (v is not None and uniq) else None

    @staticmethod
    def valid(qt: str, g, ref: date, D: list) -> bool:
        if ref <= D[0]:
            return False
        if qt == "cc":
            return g >= 0
        if qt == "cb":
            return g >= 1
        return ref > D[1] and g is not None

    @staticmethod
    def draw_ref(r: random.Random, D: list):
        x = r.random()
        if x < P_BOUNDARY:
            i = r.randint(1, len(D) - 1)
            off = r.randint(-BOUNDARY_DAYS, BOUNDARY_DAYS)
            return D[i] + timedelta(days=off), "boundary"
        if x < P_BOUNDARY + P_INSIDE:
            return D[0] + timedelta(days=r.randint(1, (D[-1] - D[0]).days)), "inside"
        return D[-1] + timedelta(days=r.randint(1, TAIL_MAX_DAYS)), "tail"

    def question_text(self, qt: str, w: str, ref: date) -> str:
        if qt == "cc":
            return f"(Today is {ref.isoformat()}.) How many times did I change my {w}?" + self.G.CC_NOTE
        if qt == "cb":
            return f"How many different {w} values did I have before {ref.isoformat()}? (strictly before that date)"
        if qt == "lt":
            return f"(Today is {ref.isoformat()}.) Which {w} did I hold the longest?" + self.G.LT_NOTE
        return f"(Today is {ref.isoformat()}.) What was my first {w}, and what is my most recent one?"

    def questions(self, uid: str, slot: str, noun: str, ch: list):
        """The question rules of the release (wikistate/README.md, "Reference dates"), including the
        rejection rule; the random draws are seeded by ``--question-seed`` and the uid."""
        w = noun
        D = [self.G.d(c["date"]) for c in ch]
        far = D[-1] + timedelta(days=A7_DAYS)
        rows_by, metas = {}, []
        lt_fallback = False
        for qt in ("lt", "cc", "cb"):
            g_far = self.gold_of(qt, ch, far)
            got, fallback, n_rej = None, False, 0
            for strict in {"lt": (True, False), "cc": (False,), "cb": (lt_fallback,)}[qt]:
                r = random.Random(f"{self.qseed}|q|{uid}|{qt}")
                for t in range(1, MAX_TRIES + 1):
                    ref, mode = self.draw_ref(r, D)
                    if ref <= D[0]:
                        continue
                    g = self.gold_of(qt, ch, ref)
                    if not self.valid(qt, g, ref, D):
                        continue
                    if strict and g_far is not None and g == g_far:
                        n_rej += 1
                        continue
                    got = (ref, mode, g, t)
                    break
                if got is not None:
                    fallback = qt == "lt" and not strict
                    break
            if qt == "lt":
                lt_fallback = fallback
            qid = f"{uid}_v30b{qt}"
            if got is None:
                metas.append({"qid": qid, "skipped": True})
                continue
            ref, mode, g, t = got
            rows_by[qt] = {"uid": uid, "qid": qid, "qtype": QT[qt], "question": self.question_text(qt, w, ref),
                           "gold": g}
            metas.append({"qid": qid, "ref": ref.isoformat(), "mode": mode, "tries": t, "rejections": n_rej,
                          "fallback": fallback})
        rows = [rows_by[q] for q in ("cc", "cb", "lt") if q in rows_by]
        r = random.Random(f"{self.qseed}|q|{uid}|fl")
        ref = D[-1] + timedelta(days=r.randint(FL_MIN, FL_MAX))
        rows.append({"uid": uid, "qid": f"{uid}_v30bfl", "qtype": QT["fl"], "question": self.question_text("fl", w, ref),
                     "gold": f"first: {ch[0]['value']}; most recent: {ch[-1]['value']}"})
        metas.append({"qid": f"{uid}_v30bfl", "ref": ref.isoformat(), "mode": "fl_tail"})
        return rows, metas

    def value_on_date(self, uid: str, slot: str, noun: str, ch: list, last_session: str) -> List[dict]:
        """One question per state at a date inside its period, or after the last change (builder's draw)."""
        r = random.Random(f"{self.qseed}|vod|{uid}")
        D = [date.fromisoformat(c["date"]) for c in ch]
        out = []
        for i in range(len(ch)):
            if i + 1 < len(ch):
                lo, hi = D[i] + timedelta(days=1), D[i + 1] - timedelta(days=1)
                if lo > hi:
                    continue
                rd = lo + timedelta(days=r.randint(0, (hi - lo).days))
                pos = "MID_FIRST" if i == 0 else "MID_INNER"
            else:
                rd = D[i] + timedelta(days=r.randint(30, TAIL_MAX_DAYS))
                pos = "POST"
            today = max(rd, date.fromisoformat(last_session)) + timedelta(days=r.randint(30, 730))
            out.append({"uid": uid, "qid": f"{uid}_vod_s{i}", "qtype": "value_on_date",
                        "question": VOD_TEMPLATE.format(today=today.isoformat(), slot=noun, date=rd.isoformat()),
                        "gold": ch[i]["value"], "reference_date": rd.isoformat(), "today": today.isoformat(),
                        "slot": slot, "pos": pos, "state_index": i, "n_states": len(ch),
                        "later_state_exists": i + 1 < len(ch)})
        return out


def vod_gold(chain: List[dict], ref: str):
    """Value of the last state that started on or before the asked date."""
    g = None
    for c in chain:
        if c["date"] <= ref:
            g = c["value"]
    return g


def chain_month_days(root: Path, files: Iterable[str]) -> List[str]:
    """MM-DD of every state date of the shipped chains (one per state; 02-29 left out)."""
    out = []
    for f in files:
        p = root / f
        if not p.exists():
            continue
        for e in json.loads(p.read_text(encoding="utf-8")):
            if isinstance(e, dict):
                out += [c["date"][5:] for c in e.get("chain") or [] if c["date"][5:] != "02-29"]
    return sorted(out)


def entity_pool(root: Path, files: Iterable[str]) -> Dict[str, List[str]]:
    out: Dict[str, set] = {}
    for f in files:
        p = root / f
        if not p.exists():
            continue
        for e in json.loads(p.read_text(encoding="utf-8")):
            if isinstance(e, dict) and e.get("chain"):
                out.setdefault(e.get("slot", ""), set()).update(c["value"] for c in e["chain"])
    return {k: sorted(v) for k, v in out.items()}


# ============================================================================ checks and output
def check_output(loader, corpus: List[dict], questions: List[dict], vod: List[dict], metas: List[dict]) -> dict:
    g = loader.check_golds(corpus, questions)
    chains = {e["uid"]: e["chain"] for e in corpus}
    vod_ok = sum(1 for q in vod if vod_gold(chains[q["uid"]], q["reference_date"]) == q["gold"])
    anchors = [loader.anchors_in_own_session(e) for e in corpus]
    pos_ok = n_pos = 0
    for e, m in zip(corpus, metas):
        for sm in m["sessions"]:
            for ln in sm.get("lines", []):
                n_pos += 1
                turn = loader.decode_turn(e["sessions"][sm["session_index"]]["turns"][ln["turn"]])[1]
                pos_ok += ln["start"] >= 0 and turn[ln["start"]:ln["start"] + len(ln["line"])] == ln["line"]
    return {"golds_recomputed_ok": g["ok"], "questions": g["total"], "gold_mismatches": g["mismatches"],
            "value_on_date_golds_ok": vod_ok, "value_on_date_questions": len(vod),
            "anchors": sum(a for a, _ in anchors), "anchors_in_own_session": sum(b for _, b in anchors),
            "placed_lines": n_pos, "placed_lines_where_metadata_says": pos_ok,
            "max_stored_turn": max(len(t) for e in corpus for s in e["sessions"] for t in s["turns"])}


def write_jsonl(path: Path, rows: List[dict]) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def write_json(path: Path, obj, indent=None) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=indent))
        if indent is not None:
            f.write("\n")


def build(chain_entries: List[dict], out_dir: Path, name: str, root: Optional[Path] = None,
          pool_files: Optional[List[str]] = None, seed: str = "0", question_seed: Optional[str] = None,
          length: str = "14K", target_chars: Optional[int] = None, replies: str = "off",
          companions: int = COMPANIONS_PER_STATE, screen: bool = True, screen_regex: Optional[str] = None,
          entity_files: Optional[List[str]] = None, overwrite: bool = False,
          reuse_across_histories: bool = False) -> dict:
    root = find_package_root(str(root) if root else None)
    loader = import_loader(root)
    if replies not in ("off", "announcing", "all"):
        raise ValueError("replies: off / announcing / all")
    if length not in LENGTHS and target_chars is None:
        raise ValueError(f"length one of {sorted(LENGTHS)}, or give target_chars")
    entries = [normalise_entry(x) for x in chain_entries]
    if len({e["uid"] for e in entries}) != len(entries):
        raise ValueError("two chains have the same uid")
    pfiles = [Path(p) if Path(p).is_absolute() or Path(p).exists() else root / p for p in (pool_files or DEFAULT_POOL)]
    pfiles = [p.resolve() for p in pfiles if p.exists()]   # absolute, so that relative_to(root) below works
    if not pfiles:
        raise SystemExit("no pool file found")
    pool = Pool(pfiles, loader)
    ents = entity_pool(root, DEFAULT_POOL)
    for f in entity_files or []:
        for k, v in json.loads(Path(f).read_text(encoding="utf-8")).items():
            ents.setdefault(k, [])
            ents[k] = sorted(set(ents[k]) | set(v))
    b = Builder(loader, pool, ents, str(seed), str(question_seed if question_seed is not None else seed),
                length, target_chars or LENGTHS[length], replies, companions, screen, screen_regex,
                reuse_across_histories)
    b.md_pool = chain_month_days(root, DEFAULT_POOL[:1])   # the 144 chains of the 14K volume
    corpus, qs, vods, metas = [], [], [], []
    for e in entries:
        en, q, v, m = b.build_entry(e)
        corpus.append(en)
        qs += q
        vods += v
        metas.append(m)
    chk = check_output(loader, corpus, qs, vods, metas)
    problems = []
    if chk["golds_recomputed_ok"] != chk["questions"]:
        problems.append("golds")
    if chk["value_on_date_golds_ok"] != chk["value_on_date_questions"]:
        problems.append("value_on_date golds")
    if chk["anchors_in_own_session"] != chk["anchors"]:
        problems.append("announcing sentences")
    if chk["placed_lines_where_metadata_says"] != chk["placed_lines"]:
        problems.append("line positions")
    if chk["max_stored_turn"] > CAP_REPR:
        problems.append("turn length")
    if problems:
        raise RuntimeError(f"self-check failed: {problems}: {chk}")
    out_dir = Path(out_dir)
    (out_dir / "reference").mkdir(parents=True, exist_ok=True)
    (out_dir / "eval").mkdir(parents=True, exist_ok=True)
    paths = {
        "corpus": out_dir / "reference" / f"corpus_{name}.json",
        "questions": out_dir / "reference" / f"questions_{name}.jsonl",
        "value_on_date": out_dir / "reference" / f"questions_{name}_value_on_date.jsonl",
        "eval_corpus": out_dir / "eval" / f"corpus_{name}.eval.json",
        "eval_questions": out_dir / "eval" / f"questions_{name}.eval.jsonl",
        "eval_value_on_date": out_dir / "eval" / f"questions_{name}_value_on_date.eval.jsonl",
        "meta": out_dir / "reference" / f"build_{name}.meta.json",
    }
    if not overwrite:
        for p in paths.values():
            if p.exists():
                raise SystemExit(f"{p} exists; use --overwrite")
    # the metadata is assembled before any file is written, so that a failure leaves no partial output
    meta = {
        "produced_by": BUILDER, "builder_version": BUILDER_VERSION, "release_pipeline": False,
        "note": NOT_RELEASE,
        "builder_sha256": sha256_file(__file__),
        "package_root_loader_sha256": sha256_file(root / "wikistate" / "loader.py"),
        "parameters": {"seed": str(seed), "question_seed": str(question_seed if question_seed is not None else seed),
                       "length": length, "target_chars": target_chars or LENGTHS[length], "replies": replies,
                       "companions_per_state": companions, "screen": screen, "screen_regex": screen_regex,
                       "density": DENSITY.get(length, 0.26), "p_sentence_move": P_SWAP.get(length, 0.85),
                       "reuse_across_histories": reuse_across_histories,
                       "filler_month_days_from": "state dates of the chains of " + DEFAULT_POOL[0]},
        "pool": {"files": [{"path": (str(p.relative_to(root)) if root in p.resolve().parents else p.name).replace("\\", "/"),
                            "sha256": sha256_file(p)} for p in pfiles],
                 "sessions_read": pool.n_raw, "distinct_texts": pool.n_distinct_texts,
                 "source_sessions_kept": len(pool.items)},
        "checks": {k: v for k, v in chk.items() if k != "gold_mismatches"},
        "stats": dict(b.stats),
        "files": {k: p.name for k, p in paths.items()},
        "entries": metas,
    }
    write_json(paths["corpus"], corpus)
    write_jsonl(paths["questions"], qs)
    write_jsonl(paths["value_on_date"], vods)
    write_json(paths["eval_corpus"], [loader.eval_projection(x) for x in corpus])
    write_jsonl(paths["eval_questions"], [{k: q[k] for k in ("uid", "qid", "qtype", "question")} for q in qs])
    write_jsonl(paths["eval_value_on_date"], [{k: q[k] for k in ("uid", "qid", "qtype", "question")} for q in vods])
    write_json(paths["meta"], meta, indent=1)
    if b.stats.get("announcing_sentence_template"):
        print(f"warning: {b.stats['announcing_sentence_template']} announcing sentences are builder templates; "
              "a rule that matches the templates finds them without the question "
              "(docs/BUILDING_HISTORIES.md); give state_span sentences of your own", file=sys.stderr)
    return {"paths": {k: str(p) for k, p in paths.items()}, "checks": meta["checks"], "stats": meta["stats"]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="EXPERIMENTAL. Build WikiState-format histories from chains (no model, no "
                                             "network). The output is not a released history. " + EXPERIMENTAL
                                             + " See docs/BUILDING_HISTORIES.md.")
    ap.add_argument("--chain", required=True, help="JSON file: one chain object or a list of them")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--name", default="built")
    ap.add_argument("--pool", nargs="*", default=None, help="session files (default: the shipped reference corpora)")
    ap.add_argument("--length", default="14K", choices=sorted(LENGTHS))
    ap.add_argument("--target-chars", type=int, default=None, help="characters of turn content per history "
                                                                    "(overrides the length preset)")
    ap.add_argument("--seed", default="0")
    ap.add_argument("--question-seed", default=None, help="seed of the reference-date draws (default: --seed)")
    ap.add_argument("--assistant-replies", default="off", choices=["off", "announcing", "all"],
                    help="announcing: a template assistant reply follows every announcing line; all: also every "
                         "companion and hard-negative line")
    ap.add_argument("--companions", type=int, default=COMPANIONS_PER_STATE)
    ap.add_argument("--no-screen", action="store_true", help="do not screen borrowed sessions")
    ap.add_argument("--screen-regex", default=None, help="extra nouns of the attribute for the screen (regex)")
    ap.add_argument("--entities", nargs="*", default=None,
                    help="JSON {slot: [values]} for third-person hard negatives (added to the shipped values)")
    ap.add_argument("--reuse-across-histories", action="store_true",
                    help="let the histories of one run share borrowed sessions (never twice within a history)")
    ap.add_argument("--package-root", default=None)
    ap.add_argument("--overwrite", action="store_true")
    a = ap.parse_args(argv)
    raw = json.loads(Path(a.chain).read_text(encoding="utf-8"))
    rep = build(raw if isinstance(raw, list) else [raw], Path(a.out_dir), a.name,
                root=Path(a.package_root) if a.package_root else None, pool_files=a.pool, seed=a.seed,
                question_seed=a.question_seed, length=a.length, target_chars=a.target_chars,
                replies=a.assistant_replies, companions=a.companions, screen=not a.no_screen,
                screen_regex=a.screen_regex, entity_files=a.entities, overwrite=a.overwrite,
                reuse_across_histories=a.reuse_across_histories)
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
