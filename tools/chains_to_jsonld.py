# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""Export the 174 released chains as JSON-LD: schema.org roles that map onto Wikidata qualified statements.

    python tools/chains_to_jsonld.py -o chains.jsonld                 # shipped links file used when present
    python tools/chains_to_jsonld.py --links path/to/links.jsonl -o chains.jsonld
    python tools/chains_to_jsonld.py --links my_rows.jsonl --links-format rows -o chains.jsonld
    python tools/chains_to_jsonld.py --no-links -o chains.jsonld
    python tools/chains_to_jsonld.py --check chains.jsonld            # well-formedness check only

The package ships the output of the first command as ``data/reference/wikistate_chains.jsonld``;
``tests/test_chains_to_jsonld.py`` checks that the shipped file equals what this tool writes.

Input: the 144 chains of ``data/reference/corpus_14K.json`` (the chains of the 42K and 104K volumes and
of the further histories are among them) and the 30 chains of
``data/held_out_histories/reference/corpus_104K_held_out.json``; the synthetic-day lists
``data/reference/chain_date_precision.json`` and ``data/held_out_histories/reference/facts.json``.

Shape of one chain (``DOCUMENTED_CONTEXT`` below holds the full context)::

    {"@type": "Dataset", "identifier": "wikiP108001",           # the release uid of the chain
     "about": {"@type": "Person",                               # blank node: no @id, no name, no identifier
               "worksFor": [ROLE, ...],                         # schema.org Role pattern
               "p:P108":   [{"@id": "_:wikiP108001-s0"}, ...]}} # the same roles as Wikidata statements
    ROLE = {"@id": "_:wikiP108001-s0", "@type": ["EmployeeRole", "wikibase:Statement"],
            "position": 0, "startDate": "1985-11-01", "endDate": null,
            "worksFor": {"@type": "Organization", "name": "<English label>", "sameAs": null},
            "ps:P108": null, "pq:P580": null, "pq:P582": null,
            "additionalProperty": [{"@type": "PropertyValue", "name": "startDayIsSynthetic", "value": false}]}

A person node is a blank node and carries only the roles.  Role and person blank-node labels are local
to the document (JSON-LD blank nodes); they are derived from the chain uid, which is a release
identifier, not an identifier of the person.

Slots filled from the links file (absent: ``null``, which JSON-LD processors drop):

    * ``sameAs`` of the value node and ``ps:<P>`` of the role: the Wikidata IRI of the value item;
    * ``pq:P580``: the start time as read from Wikidata (otherwise only when the day is not synthetic,
      from the released date, since the release date then is the Wikidata day);
    * ``endDate`` and ``pq:P582``: the end date as read, when the links file carries it (``endDate`` only
      when month and day are known).  The released chains hold start dates only; the end dates were used
      by the chain rules but are not in the package, and the shipped links file has none, so the
      shipped export has no end date.

Calendar.  Dates are the strings of Wikidata's JSON, in the calendar model of the statement, which was not
recorded; ``startDate`` is the released date unchanged.  Wikidata's RDF writes ``pq:`` times converted to
the Gregorian calendar, so ``pq:P580`` / ``pq:P582`` are left out for years before 1583, where a statement
is almost always Julian.  A Julian-calendar statement of a later year would still differ by 10 to 13 days.

Links file, two formats (``--links-format``):

    * ``release`` (default): the file the package ships, ``data/reference/wikidata_links.jsonl``: JSON
      lines, one line per chain, with ``uid``, ``property`` (the property IRI) and ``states``, a list of
      ``{"chain_index", "value", "start_date", "synthetic_day", "date_precision", "value_item"}``.  Every
      chain of the release must have one line holding all its states; ``property``, ``value``,
      ``start_date`` and ``synthetic_day`` must agree with the release.  Only ``value_item`` is taken
      into the export (no start or end time is in this file); the other keys of the line
      (``set``, ``read_window``, ``subject_kind_check``) are not copied.
    * ``rows``: the format of this tool, one row per state, keys ``uid`` (release uid), ``chain_index``
      (0-based; or ``position`` 1-based), ``value_item`` (``Q<n>`` or its IRI; ``value_iri`` /
      ``value_qid`` are accepted), and optionally ``start`` / ``end`` (Wikidata time string or
      ``YYYY-MM-DD``, ``00`` allowed), ``property`` (must agree with the uid) and ``label`` (must equal
      the released value).  Rows need not cover every state.

In both formats other keys are ignored and never copied; in particular no person or statement id is
read from the file.

Mapping of the four properties (an approximation where schema.org has no exact term):

    P108 employer               worksFor       EmployeeRole      Organization
    P54  member of sports team  memberOf       OrganizationRole  SportsTeam
    P39  position held          hasOccupation  Role              Occupation  (approximate: a position
                                                                            held is not an occupation)
    P551 residence              homeLocation   Role              Place

``position`` (order in the chain) and ``additionalProperty`` (the synthetic-day flags) are schema.org terms
used on a Role outside the domains schema.org lists for them (CreativeWork / ListItem; Place, Product and
others); schema.org domains are guidance, and a validator may warn.

Standard library only; Python 3.9 or later.  ``check_jsonld`` checks what the standard library allows:
JSON syntax, a closed context whose every term and prefix expands to an absolute IRI, no undefined
term, blank-node labels defined once and every reference defined, value objects well-formed, dates
valid, and no identifier on a person node.  It is not a JSON-LD processor; ``to_triples`` expands the
document to subject-predicate-object triples by the same context for the tests.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import sys
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
CORPUS = ROOT / "data/reference/corpus_14K.json"
HELD_OUT = ROOT / "data/held_out_histories/reference/corpus_104K_held_out.json"
PRECISION = ROOT / "data/reference/chain_date_precision.json"
HELD_OUT_FACTS = ROOT / "data/held_out_histories/reference/facts.json"
DEFAULT_LINKS = ROOT / "data/reference/wikidata_links.jsonl"
SHIPPED_EXPORT = "data/reference/wikistate_chains.jsonld"     # the output of the default command, shipped
LINKS_FORMATS = ("release", "rows")
N_CHAINS, N_STATES = 174, 692
FIRST_GREGORIAN_YEAR = 1583          # pq: times of earlier years are left out (see _gregorian_only)

WD = "http://www.wikidata.org/entity/"
UID_RE = re.compile(r"^wiki(P(?:108|39|54|551))\d+$")
QID_RE = re.compile(r"^Q[1-9][0-9]*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DATETIME_RE = re.compile(r"^[+-]?\d{4,}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

# property -> (schema.org property on person and role, role type, value type)
MAPPING = {
    "P108": ("worksFor", "EmployeeRole", "Organization"),
    "P54": ("memberOf", "OrganizationRole", "SportsTeam"),
    "P39": ("hasOccupation", "Role", "Occupation"),
    "P551": ("homeLocation", "Role", "Place"),
}

DOCUMENTED_CONTEXT = {
    "@vocab": "https://schema.org/",
    "schema": "https://schema.org/",
    "xsd": "http://www.w3.org/2001/XMLSchema#",
    "wd": WD,
    "wdt": "http://www.wikidata.org/prop/direct/",
    "p": "http://www.wikidata.org/prop/",
    "ps": "http://www.wikidata.org/prop/statement/",
    "pq": "http://www.wikidata.org/prop/qualifier/",
    "wikibase": "http://wikiba.se/ontology#",
    "startDate": {"@id": "schema:startDate", "@type": "xsd:date"},
    "endDate": {"@id": "schema:endDate", "@type": "xsd:date"},
    "sameAs": {"@id": "schema:sameAs", "@type": "@id"},
    "isBasedOn": {"@id": "schema:isBasedOn", "@type": "@id"},
}
for _p in MAPPING:
    DOCUMENTED_CONTEXT["ps:" + _p] = {"@type": "@id"}
DOCUMENTED_CONTEXT["pq:P580"] = {"@type": "xsd:dateTime"}
DOCUMENTED_CONTEXT["pq:P582"] = {"@type": "xsd:dateTime"}

# plain terms (resolved by @vocab) that the export uses; anything else is reported as undefined
SCHEMA_TERMS = {"name", "identifier", "about", "position", "additionalProperty", "value", "description",
                "hasPart", "license", "version"} | {m[0] for m in MAPPING.values()}
SCHEMA_TYPES = {"Dataset", "Person", "PropertyValue"} | {m[1] for m in MAPPING.values()} | \
    {m[2] for m in MAPPING.values()}
KEYWORDS = {"@context", "@id", "@type", "@value", "@language", "@graph", "@list"}
PERSON_FORBIDDEN = {"@id", "name", "identifier", "sameAs", "givenName", "familyName", "url"}


class LinksError(ValueError):
    pass


# --------------------------------------------------------------------------- reading the package

def _load(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def released_chains(root: Path = ROOT) -> List[dict]:
    """The 144 + 30 released chains as ``{"uid", "property", "set", "states": [{"value", "date"}]}``."""
    root = Path(root)
    out = []
    for path, name in ((root / CORPUS.relative_to(ROOT), "14K volume"),
                       (root / HELD_OUT.relative_to(ROOT), "held-out histories")):
        for e in _load(path):
            m = UID_RE.match(e["uid"])
            if not m:
                raise ValueError(f"unexpected uid {e['uid']!r}")
            out.append({"uid": e["uid"], "property": m.group(1), "set": name,
                        "states": [{"value": s["value"], "date": s["date"]} for s in e["chain"]]})
    return out


def synthetic_days(root: Path = ROOT) -> Dict[Tuple[str, int], str]:
    """``(uid, chain_index) -> "year" | "month"`` for start dates whose day is synthetic."""
    root = Path(root)
    out = {}
    entries = dict(_load(root / PRECISION.relative_to(ROOT))["entries"])
    entries.update(_load(root / HELD_OUT_FACTS.relative_to(ROOT))["chain_start_dates_with_a_synthetic_day"]["entries"])
    for uid, rows in entries.items():
        for r in rows:
            out[(uid, int(r["chain_index"]))] = r["precision_in_wikidata"]
    return out


# --------------------------------------------------------------------------- links file

def _item_iri(v) -> str:
    v = str(v).strip()
    if v.startswith(WD):
        v = v[len(WD):]
    elif v.startswith("wd:"):
        v = v[3:]
    if not QID_RE.match(v):
        raise LinksError(f"not a Wikidata item id or IRI: {v!r}")
    return WD + v


def _as_datetime(v: str) -> str:
    """A Wikidata time string or ``YYYY-MM-DD`` (``00`` for an unknown month or day, as Wikidata stores
    year and month precision as January or the first) as ``xsd:dateTime`` the way Wikidata's RDF writes it."""
    v = str(v).strip()
    if DATETIME_RE.match(v):
        sign = "-" if v.startswith("-") else ""
        v = sign + v.lstrip("+-")
        y, mo, rest = v.lstrip("-").split("-", 2)
        d, t = rest.split("T", 1)
        return f"{sign}{y}-{mo if mo != '00' else '01'}-{d if d != '00' else '01'}T{t}"
    if DATE_RE.match(v):
        y, mo, d = v.split("-")
        return f"{y}-{mo if mo != '00' else '01'}-{d if d != '00' else '01'}T00:00:00Z"
    raise LinksError(f"not a date: {v!r}")


def _as_date(v: str) -> Optional[str]:
    """``YYYY-MM-DD`` for ``endDate``, only when month and day are known (None otherwise)."""
    s = str(v).strip().lstrip("+")
    s = s.split("T", 1)[0]
    if DATE_RE.match(s) and not s.endswith("-00") and "-00-" not in s:
        _dt.date.fromisoformat(s)
        return s
    return None


def read_links(path: Path, chains: List[dict], fmt: str = "release",
               synth: Optional[Dict[Tuple[str, int], str]] = None) -> Dict[Tuple[str, int], dict]:
    """The links file as ``{(uid, chain_index): {"value_iri", ...}}``, checked against the chains.
    ``fmt`` is ``release`` (the shipped file, one line per chain) or ``rows`` (one row per state)."""
    if fmt == "release":
        return _read_release_links(path, chains, synth if synth is not None else {})
    if fmt == "rows":
        return _read_link_rows(path, chains)
    raise LinksError(f"unknown links format {fmt!r} (one of {', '.join(LINKS_FORMATS)})")


def _read_release_links(path: Path, chains: List[dict], synth: Dict[Tuple[str, int], str]) -> Dict[Tuple[str, int], dict]:
    """The shipped links file: one line per chain with all its states; only ``value_item`` is taken."""
    by_uid = {c["uid"]: c for c in chains}
    out = {}
    seen = set()
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except ValueError as e:
                raise LinksError(f"line {n}: not JSON ({e})") from e
            if not isinstance(r, dict) or not isinstance(r.get("states"), list):
                raise LinksError(f"line {n}: no list 'states' (is this a file of the format 'rows'?)")
            uid = r.get("uid")
            if uid not in by_uid:
                raise LinksError(f"line {n}: uid {uid!r} is not one of the released chains")
            if uid in seen:
                raise LinksError(f"line {n}: a second line for {uid}")
            seen.add(uid)
            c = by_uid[uid]
            prop = str(r.get("property", "")).rsplit("/", 1)[-1].split(":")[-1]
            if prop != c["property"]:
                raise LinksError(f"line {n}: property {prop or None} does not agree with {uid}")
            states = c["states"]
            if [s.get("chain_index") if isinstance(s, dict) else None for s in r["states"]] != list(range(len(states))):
                raise LinksError(f"line {n}: the states of {uid} are not chain_index 0 to {len(states) - 1} in order")
            for i, s in enumerate(r["states"]):
                if s.get("value") != states[i]["value"]:
                    raise LinksError(f"line {n}: the value of {uid} state {i} is not the released value")
                if s.get("start_date") != states[i]["date"]:
                    raise LinksError(f"line {n}: the start date of {uid} state {i} is not the released date")
                if s.get("synthetic_day") is not bool(synth.get((uid, i))):
                    raise LinksError(f"line {n}: synthetic_day of {uid} state {i} does not agree with the "
                                     "synthetic-day lists of the package")
                try:
                    iri = _item_iri(s.get("value_item"))
                except LinksError as e:
                    raise LinksError(f"line {n}: {uid} state {i}: {e}") from e
                out[(uid, i)] = {"value_iri": iri}
    missing = sorted(set(by_uid) - seen)
    if missing:
        raise LinksError(f"{len(missing)} released chains have no line, for example {missing[0]}")
    return out


def _read_link_rows(path: Path, chains: List[dict]) -> Dict[Tuple[str, int], dict]:
    """Rows of a links file of the format ``rows`` keyed by ``(uid, chain_index)``; every row is checked
    against the chains."""
    by_uid = {c["uid"]: c for c in chains}
    out = {}
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except ValueError as e:
                raise LinksError(f"line {n}: not JSON ({e})") from e
            uid = r.get("uid")
            if uid not in by_uid:
                raise LinksError(f"line {n}: uid {uid!r} is not one of the released chains")
            if "chain_index" not in r and "position" not in r:
                raise LinksError(f"line {n}: no chain_index or position")
            try:
                i = int(r["chain_index"]) if "chain_index" in r else int(r["position"]) - 1
            except (TypeError, ValueError) as e:
                raise LinksError(f"line {n}: chain_index or position is not a whole number ({e})") from e
            states = by_uid[uid]["states"]
            if not 0 <= i < len(states):
                raise LinksError(f"line {n}: {uid} has no state {i}")
            if (uid, i) in out:
                raise LinksError(f"line {n}: a second row for {uid} state {i}")
            prop = r.get("property")
            if prop is not None:
                prop = str(prop).rsplit("/", 1)[-1].split(":")[-1]
                if prop != by_uid[uid]["property"]:
                    raise LinksError(f"line {n}: property {prop} does not agree with {uid}")
            if r.get("label") is not None and r["label"] != states[i]["value"]:
                raise LinksError(f"line {n}: label does not equal the released value of {uid} state {i}")
            raw = next((r[k] for k in ("value_item", "value_iri", "value_qid") if r.get(k)), None)
            try:
                row = {"value_iri": _item_iri(raw) if raw else None}
                if r.get("start"):
                    row["start_dt"] = _as_datetime(r["start"])
                if r.get("end"):
                    row["end_dt"] = _as_datetime(r["end"])
                    row["end_date"] = _as_date(r["end"])
            except ValueError as e:                     # LinksError, or an impossible day such as 30 February
                raise LinksError(f"line {n}: {e}") from e
            out[(uid, i)] = row
    return out


# --------------------------------------------------------------------------- export

def _gregorian_only(dt: Optional[str]) -> Optional[str]:
    """``dt`` unless its year is before ``FIRST_GREGORIAN_YEAR`` (then None).  The time strings here are
    the strings of Wikidata's JSON, in the calendar model of the statement, which was not recorded;
    Wikidata's RDF writes ``pq:`` times converted to the Gregorian calendar.  Before 1583 a statement is
    almost always in the Julian calendar, so the string would not be the value Wikidata's RDF holds."""
    if not dt:
        return None
    year = int(dt.lstrip("+").split("-")[0] or 0) if not dt.startswith("-") else -1
    return dt if year >= FIRST_GREGORIAN_YEAR else None


def chain_node(c: dict, synth: Dict[Tuple[str, int], str], links: Dict[Tuple[str, int], dict]) -> dict:
    prop = c["property"]
    term, role_type, value_type = MAPPING[prop]
    roles = []
    for i, s in enumerate(c["states"]):
        link = links.get((c["uid"], i), {})
        precision = synth.get((c["uid"], i))
        start_dt = _gregorian_only(link.get("start_dt") or (None if precision else s["date"] + "T00:00:00Z"))
        extra = [{"@type": "PropertyValue", "name": "startDayIsSynthetic", "value": bool(precision)}]
        if precision:
            extra.append({"@type": "PropertyValue", "name": "startPrecisionInWikidata", "value": precision})
        roles.append({
            "@id": f"_:{c['uid']}-s{i}",
            "@type": [role_type, "wikibase:Statement"],
            "position": i,
            "startDate": s["date"],
            "endDate": link.get("end_date"),
            term: {"@type": value_type, "name": s["value"], "sameAs": link.get("value_iri")},
            "ps:" + prop: link.get("value_iri"),
            "pq:P580": start_dt,
            "pq:P582": _gregorian_only(link.get("end_dt")),
            "additionalProperty": extra,
        })
    return {
        "@type": "Dataset",
        "identifier": c["uid"],
        "description": f"WikiState chain ({c['set']}); Wikidata property {prop}",
        "isBasedOn": WD + prop,
        "about": {"@type": "Person", term: roles, "p:" + prop: [{"@id": r["@id"]} for r in roles]},
    }


def export(root: Path = ROOT, links_path: Optional[Path] = None, links_format: str = "release") -> dict:
    chains = released_chains(root)
    synth = synthetic_days(root)
    links = read_links(Path(links_path), chains, links_format, synth) if links_path else {}
    if not links:
        given = "no links file was given"
    elif links_format == "release":
        given = "the links file of the package was given (value items only; it has no end date)"
    else:
        given = "a links file of the format 'rows' was given"
    return {
        "@context": DOCUMENTED_CONTEXT,
        "@graph": [{
            "@type": "Dataset",
            "name": "WikiState v3.0c chains as schema.org roles and Wikidata qualified statements",
            "description": ("174 chains (144 of the 14K volume, 30 held-out). Persons are blank nodes "
                            "without identifiers. Value IRIs, Wikidata start times of synthetic-day states "
                            "and end dates are filled from a links file when it gives them; "
                            + given + "."),
            "isBasedOn": "https://www.wikidata.org/",
            "hasPart": [chain_node(c, synth, links) for c in chains],
        }],
    }


# --------------------------------------------------------------------------- checking

class _Ctx:
    def __init__(self, ctx: dict):
        if not isinstance(ctx, dict):
            raise ValueError("@context must be an object (a closed, inline context)")
        self.raw = ctx
        self.vocab = ctx.get("@vocab")
        self.prefixes = {k: v for k, v in ctx.items() if isinstance(v, str) and not k.startswith("@")}
        for k, v in self.prefixes.items():
            if not _absolute(v):
                raise ValueError(f"prefix {k!r} does not expand to an absolute IRI")
        if self.vocab is not None and not _absolute(self.vocab):
            raise ValueError("@vocab is not an absolute IRI")

    def expand(self, term: str, vocab: bool = True) -> str:
        d = self.raw.get(term)
        if isinstance(d, dict):
            if "@id" in d:
                return self.expand(d["@id"], vocab)
        if isinstance(d, str) and not term.startswith("@"):
            return d
        if term.startswith("_:"):
            return term
        if ":" in term:
            pre, rest = term.split(":", 1)
            if pre in self.prefixes and not rest.startswith("//"):
                return self.prefixes[pre] + rest
            if pre in ("http", "https") and _absolute(term):
                return term
            raise ValueError(f"undefined prefix in {term!r} (only http and https IRIs are taken as absolute)")
        if vocab and self.vocab and (term in SCHEMA_TERMS or term in SCHEMA_TYPES or term in self.raw):
            return self.vocab + term
        raise ValueError(f"undefined term {term!r}")

    def coercion(self, term: str) -> Optional[str]:
        d = self.raw.get(term)
        return d.get("@type") if isinstance(d, dict) else None


def _absolute(iri: str) -> bool:
    return bool(re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:[^\s<>\"{}|\\^`]+$", iri or ""))


def _check_literal(ctx: _Ctx, key: str, v) -> None:
    t = ctx.coercion(key)
    if v is None:
        return
    if t == "xsd:date":
        if not (isinstance(v, str) and DATE_RE.match(v)):
            raise ValueError(f"{key}: not an xsd:date: {v!r}")
        _dt.date.fromisoformat(v)
    elif t == "xsd:dateTime":
        if not (isinstance(v, str) and DATETIME_RE.match(v)):
            raise ValueError(f"{key}: not an xsd:dateTime: {v!r}")
    elif t == "@id":
        if not (isinstance(v, str) and (v.startswith("_:") or _absolute(ctx.expand(v, vocab=False)))):
            raise ValueError(f"{key}: not an IRI: {v!r}")


def _walk(ctx: _Ctx, node, defined: Dict[str, int], refs: List[str], path: str) -> None:
    if isinstance(node, list):
        for i, x in enumerate(node):
            _walk(ctx, x, defined, refs, f"{path}[{i}]")
        return
    if not isinstance(node, dict):
        return
    if "@value" in node:
        if set(node) - {"@value", "@type", "@language"}:
            raise ValueError(f"{path}: a value object has other keys")
        return
    nid = node.get("@id")
    if nid is not None:
        if not isinstance(nid, str):
            raise ValueError(f"{path}: @id is not a string")
        if set(node) == {"@id"}:
            refs.append(nid)
        elif nid.startswith("_:"):
            defined[nid] = defined.get(nid, 0) + 1
        ctx.expand(nid, vocab=False)
    types = node.get("@type", [])
    for t in types if isinstance(types, list) else [types]:
        ctx.expand(t)
    if "Person" in (types if isinstance(types, list) else [types]):
        bad = PERSON_FORBIDDEN & set(node)
        if bad:
            raise ValueError(f"{path}: a person node has {sorted(bad)}")
    for k, v in node.items():
        if k in KEYWORDS:
            if k in ("@graph", "@list"):
                _walk(ctx, v, defined, refs, f"{path}.{k}")
            continue
        if k.startswith("@"):
            raise ValueError(f"{path}: unknown keyword {k!r}")
        ctx.expand(k)
        for x in v if isinstance(v, list) else [v]:
            if isinstance(x, (dict, list)):
                _walk(ctx, x, defined, refs, f"{path}.{k}")
            elif x is not None and not isinstance(x, (str, int, float, bool)):
                raise ValueError(f"{path}.{k}: unsupported value {x!r}")
            else:
                _check_literal(ctx, k, x)


def check_jsonld(doc) -> dict:
    """Raise ValueError when ``doc`` fails a check; return counts otherwise."""
    if isinstance(doc, (str, bytes)):
        doc = json.loads(doc)
    if not isinstance(doc, dict) or "@context" not in doc:
        raise ValueError("the document must be an object with an @context")
    ctx = _Ctx(doc["@context"])
    for k, d in doc["@context"].items():
        if isinstance(d, dict):
            for kk in d:
                if kk not in ("@id", "@type"):
                    raise ValueError(f"term {k!r}: unsupported key {kk!r} in its definition")
            ctx.expand(k)
            t = d.get("@type")
            if t and t not in ("@id", "@vocab"):
                ctx.expand(t)
    defined, refs = {}, []
    _walk(ctx, {k: v for k, v in doc.items() if k != "@context"}, defined, refs, "$")
    twice = [k for k, n in defined.items() if n > 1]
    if twice:
        raise ValueError(f"blank node defined more than once: {twice[:3]}")
    missing = [r for r in refs if r.startswith("_:") and r not in defined]
    if missing:
        raise ValueError(f"reference to an undefined blank node: {missing[:3]}")
    return {"blank_nodes_defined": len(defined), "references": len(refs)}


def to_triples(doc: dict) -> List[Tuple[str, str, object]]:
    """Expand the document to ``(subject, predicate IRI, object)`` triples by its context.  Nodes without
    @id get labels ``_:n<k>``; literals are ``(lexical form, datatype IRI or None)``; nulls give no triple."""
    ctx = _Ctx(doc["@context"])
    triples, counter = [], [0]
    rdf_type = "http://www.w3.org/1999/02/22-rdf-syntax-ns#type"

    def node_id(n: dict) -> str:
        if "@id" in n:
            return ctx.expand(n["@id"], vocab=False)
        counter[0] += 1
        return f"_:n{counter[0]}"

    def obj(key: str, v):
        if isinstance(v, dict):
            if "@value" in v:
                return (str(v["@value"]), ctx.expand(v["@type"]) if "@type" in v else None)
            return emit(v)
        t = ctx.coercion(key)
        if t == "@id":
            return ctx.expand(v, vocab=False)
        return (v if isinstance(v, str) else json.dumps(v), ctx.expand(t) if t else None)

    def emit(n: dict) -> str:
        s = node_id(n)
        types = n.get("@type", [])
        for t in types if isinstance(types, list) else [types]:
            triples.append((s, rdf_type, ctx.expand(t)))
        for k, v in n.items():
            if k in KEYWORDS:
                continue
            pred = ctx.expand(k)
            for x in v if isinstance(v, list) else [v]:
                if x is not None:
                    triples.append((s, pred, obj(k, x)))
        return s

    for n in doc.get("@graph", []):
        emit(n)
    return triples


def export_counts(doc: dict) -> dict:
    """Chains, roles (states), roles whose value has a Wikidata item IRI, roles with an end date, and the
    triples of ``to_triples``."""
    parts = doc["@graph"][0]["hasPart"]
    roles = []
    for p in parts:
        prop = p["isBasedOn"].rsplit("/", 1)[-1]
        roles += [(prop, r) for r in p["about"][MAPPING[prop][0]]]
    return {"chains": len(parts), "roles": len(roles),
            "roles_with_a_value_item": sum(1 for prop, r in roles if r["ps:" + prop]),
            "roles_with_an_end_date": sum(1 for _, r in roles if r["endDate"] or r["pq:P582"]),
            "triples": len(to_triples(doc))}


# --------------------------------------------------------------------------- command line

def _error_text(e: Exception) -> str:
    """The message of an error with at most the name of a file, never the path of the folders that hold it."""
    if isinstance(e, OSError) and e.filename:
        return f"{e.strerror or type(e).__name__}: {Path(str(e.filename)).name}"
    return f"{e}"


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="chains_to_jsonld.py", description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", default=str(ROOT), help="package root (default: the folder above tools/)")
    ap.add_argument("--links", help="links file (default: data/reference/wikidata_links.jsonl when present)")
    ap.add_argument("--links-format", choices=LINKS_FORMATS, default="release",
                    help="release: one line per chain, as shipped (default); rows: one row per state")
    ap.add_argument("--no-links", action="store_true", help="do not read a links file")
    ap.add_argument("-o", "--output", help="write here (default: standard output)")
    ap.add_argument("--check", metavar="FILE", help="only check that FILE is well-formed")
    a = ap.parse_args(argv)
    if a.check:
        try:
            counts = check_jsonld(json.loads(Path(a.check).read_text(encoding="utf-8")))
        except (ValueError, OSError) as e:             # the file name only, not the path of the user's folders
            print(f"{Path(a.check).name}: {_error_text(e)}", file=sys.stderr)
            return 2
        print(json.dumps(counts))
        return 0
    root = Path(a.root)
    links = None
    if not a.no_links:
        links = Path(a.links) if a.links else (root / DEFAULT_LINKS.relative_to(ROOT))
        if not a.links and not links.exists():
            links = None
    try:
        doc = export(root, links, a.links_format)
    except LinksError as e:
        print(f"error in the links file {links.name if links else ''}: {e}", file=sys.stderr)
        return 2
    except (ValueError, OSError) as e:                 # for example a --links or --root that does not exist
        print(f"error: {_error_text(e)}", file=sys.stderr)
        return 2
    counts = check_jsonld(doc)
    parts = doc["@graph"][0]["hasPart"]
    n_states = sum(len(p["about"]["p:" + p["isBasedOn"].rsplit("/", 1)[-1]]) for p in parts)
    if len(parts) != N_CHAINS or n_states != N_STATES:
        print(f"warning: {len(parts)} chains and {n_states} states (expected {N_CHAINS} and {N_STATES})",
              file=sys.stderr)
    text = json.dumps(doc, ensure_ascii=False, indent=1) + "\n"
    if a.output:
        with open(a.output, "w", encoding="utf-8", newline="\n") as f:     # Python 3.9: no newline= in write_text
            f.write(text)
    else:
        sys.stdout.write(text)
    ec = export_counts(doc)
    print(f"{len(parts)} chains, {n_states} states; links file: {links.name if links else 'none'}; "
          f"roles with a value item {ec['roles_with_a_value_item']}, triples {ec['triples']}; "
          f"blank nodes {counts['blank_nodes_defined']}, references {counts['references']}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
