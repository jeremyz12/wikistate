# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""Read one Wikidata item's dated statements of one property and write a chain in the package's format.

The item and the property are supplied by the user.  This package ships no item id of any person and
this tool has no list of items to read.  Two ways to give the statements:

    # from the public entity data interface (two read-only requests: the entity, then English labels)
    python tools/wikidata_chain.py --item Q<n> --property P<n> \\
        --user-agent "<your tool>/<version> (<your contact>)" -o chain.json

    # from local files (no network): the entity JSON as served by Special:EntityData, and English labels
    python tools/wikidata_chain.py --item Q<n> --property P<n> \\
        --entity-file entity.json --labels-file labels.json -o chain.json

Network use.  The Wikimedia User-Agent policy asks every client to identify itself with a way to contact
its operator.  The tool therefore sends no default User-Agent: without ``--user-agent`` it refuses to
open a connection.  Put your own tool name and contact in it; the tool adds no other identifying header
(only ``Accept: application/json`` and the headers urllib always sends).  It does not check that the string
you give holds a contact; it only refuses an empty one and common library defaults.

What is written.  A JSON object with the fields of a released history that do not depend on rendering
(``uid``, ``type``, ``slot``, ``chain``, ``attribution``; a chain state is ``{"value", "date"}``, with no
``state_span`` because no announcing line is written), and, for the user's own use, a ``wikidata`` block:
the item, the property, the revision id and modification time of the entity as read, for every state the
statement id, rank, value item id, the start and end time strings with their precision and calendar
model, and every statement that was read but is not a state, with the rule that left it out.  The
released package itself holds none of these ids (``docs/WEB_LINKS.md``).

Rules applied (``wikistate/chain_rules.py``, the code of ``docs/DATASHEET.md`` section 4.1), in order:

    collection  value is an item; start-time (P580) and end-time (P582) qualifiers present (the first
                qualifier value of each that is a value, not "unknown value" or "no value"); dates read
                as the strings ``YYYY-MM-DD`` of the Wikidata time (month or day may be ``00``; precision
                and calendar model are recorded here but not used by any rule, as in the release; the
                sign of a year is dropped, so a date before the common era sorts as one after it and is
                flagged ``*_before_common_era``); sorted by start; a value kept once, at its earliest
                start; at least three statements collected
    person      at most five sitelinks (``--max-sitelinks``; ``--max-sitelinks -1`` turns it off)
    building    non-overlap; start before end; English label (and no label used twice; as in the
                release, a label that starts with the capital letter Q counts as missing, see
                ``wikistate/chain_rules.py``); at least three states left
    rendering   only the first eight states are kept

Not applied, because they are not code or not shipped:

    * the selection probe (a model asked about the person without any history, section 4.2);
    * the day drawn inside a year- or month-precision interval (the release drew it seeded by the uid;
      how is not shipped).  Dates here keep ``00`` for a month or day that Wikidata does not give, and
      ``wikidata.states[*].start_precision`` says which;
    * the search for candidate persons (the release searched Wikidata; this tool reads one item);
    * any check of what kind of entity the item is (the release did not check either; two released chains
      are fictional characters).  The ``instance_of`` ids of the item are recorded so that the user can.

Ranks.  The release did not read the rank of a statement, so deprecated statements were read like any
other.  ``--ranks all`` (the default) does the same; ``--ranks no-deprecated`` skips deprecated ones.
Every state records its rank.

Standard library only; Python 3.9 or later.  ``tests/test_wikidata_chain.py`` runs it offline on invented
ids and values.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Mapping, Optional

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from wikistate import chain_rules as cr  # noqa: E402

ENTITY_URL = "https://www.wikidata.org/wiki/Special:EntityData/{item}.json"
API_URL = "https://www.wikidata.org/w/api.php"
START, END, INSTANCE_OF = "P580", "P582", "P31"
MAX_SITELINKS = 5
LABEL_BATCH = 50                     # wbgetentities accepts at most 50 ids per request
PROP_SLOT = {"P108": "employer", "P39": "position", "P54": "team", "P551": "residence"}
PRECISION_NAMES = {9: "year", 10: "month", 11: "day"}
ITEM_RE = re.compile(r"^Q[1-9][0-9]*$")
PROPERTY_RE = re.compile(r"^P[1-9][0-9]*$")
LIBRARY_DEFAULT_AGENTS = ("python-urllib", "python-requests", "curl/", "wget/")

RULES_APPLIED = [
    "collection: value is an item; P580 and P582 qualifiers present; dates read as YYYY-MM-DD strings",
    "collection: sorted by start date (stable); a value kept once, at its earliest start",
    "collection: at least three statements collected",
    "person: at most five sitelinks (unless turned off)",
    "building: non-overlap",
    "building: start before end (string comparison)",
    "building: English label present and not used twice (a label starting with capital Q counts as missing)",
    "building: at least three states left",
    "rendering: only the first eight states kept",
]
RULES_NOT_APPLIED = [
    "selection probe (a model asked about the person without any history; DATASHEET section 4.2)",
    "a day drawn inside a year- or month-precision interval (dates keep 00; precision is recorded)",
    "search for candidate persons (this tool reads one item given by the user)",
    "kind of entity (not checked; instance_of ids are recorded)",
]


class ToolError(Exception):
    """An input or usage error; the message is printed and the tool exits with status 2."""


# --------------------------------------------------------------------------- reading the entity JSON

def _time_of(snak: Mapping) -> Optional[dict]:
    """The time value of a qualifier snak, or None when it has no value (unknown or no value)."""
    if not isinstance(snak, Mapping) or snak.get("snaktype") != "value":
        return None
    dv = snak.get("datavalue") or {}
    v = dv.get("value")
    if dv.get("type") != "time" or not isinstance(v, Mapping) or not v.get("time"):
        return None
    return {"time": v["time"], "precision": v.get("precision"), "calendarmodel": v.get("calendarmodel")}


def _item_of(snak: Mapping) -> Optional[str]:
    """The item id of a main snak, or None when the value is not an item (a property, lexeme, form or
    sense id, an unknown value or no value)."""
    if not isinstance(snak, Mapping) or snak.get("snaktype") != "value":
        return None
    dv = snak.get("datavalue") or {}
    v = dv.get("value")
    if dv.get("type") != "wikibase-entityid" or not isinstance(v, Mapping):
        return None
    if v.get("entity-type") not in (None, "item"):
        return None
    if v.get("id"):
        return v["id"] if ITEM_RE.match(str(v["id"])) else None
    if v.get("entity-type") == "item" and v.get("numeric-id") is not None:
        return "Q" + str(v["numeric-id"])
    return None


def read_statements(entity: Mapping, prop: str) -> List[dict]:
    """Every statement of ``prop`` in the order of the entity JSON, as dicts with ``statement_id``,
    ``rank``, ``value`` (item id or None), ``start`` / ``end`` (the time dicts of the first P580 / P582
    qualifier with a value, or None) and ``extra_start`` / ``extra_end`` (how many further values those
    qualifiers have; the release read the first only)."""
    out = []
    for st in (entity.get("claims") or {}).get(prop, []):
        quals = st.get("qualifiers") or {}
        starts = [t for t in (_time_of(s) for s in quals.get(START, [])) if t]
        ends = [t for t in (_time_of(s) for s in quals.get(END, [])) if t]
        out.append({"statement_id": st.get("id"), "rank": st.get("rank"), "value": _item_of(st.get("mainsnak")),
                    "start": starts[0] if starts else None, "end": ends[0] if ends else None,
                    "extra_start": max(0, len(starts) - 1), "extra_end": max(0, len(ends) - 1)})
    return out


def instance_of(entity: Mapping) -> List[str]:
    return [v for v in (_item_of(st.get("mainsnak")) for st in (entity.get("claims") or {}).get(INSTANCE_OF, [])) if v]


def pick_entity(payload: Mapping, item: str) -> tuple:
    """The entity of ``item`` in a Special:EntityData / wbgetentities payload.  Returns
    ``(entity, served_id)``; ``served_id`` differs from ``item`` when Wikidata redirected it."""
    ents = payload.get("entities") if isinstance(payload, Mapping) else None
    if not isinstance(ents, Mapping) or not ents:
        raise ToolError("the entity JSON has no 'entities' object")
    if item in ents:
        return ents[item], item
    if len(ents) == 1:                                # a redirect: the payload is keyed by the target
        (served, ent), = ents.items()
        return ent, served
    raise ToolError(f"the entity JSON does not hold {item}")


def labels_from_payload(payload: Mapping) -> Dict[str, Optional[str]]:
    """English labels from either a plain mapping ``{item id: label}`` or an entity payload
    (``{"entities": {...}}`` from wbgetentities or Special:EntityData)."""
    if not isinstance(payload, Mapping):
        raise ToolError("a labels file must hold a JSON object")
    if "entities" in payload and isinstance(payload["entities"], Mapping):
        out = {}
        for k, e in payload["entities"].items():
            if not isinstance(e, Mapping) or "missing" in e:
                continue
            lab = ((e.get("labels") or {}).get("en") or {}).get("value")
            # a redirected id is answered by its target: the label is filed under the requested key,
            # the served id and the id redirected from, so that a statement naming either finds it
            redirect_from = (e.get("redirects") or {}).get("from") if isinstance(e.get("redirects"), Mapping) else None
            for key in (k, e.get("id"), redirect_from):
                if key:
                    out[key] = lab
        return out
    return {k: (v if isinstance(v, str) and v else None) for k, v in payload.items()}


# --------------------------------------------------------------------------- the rules

def _date(t: Optional[dict]) -> Optional[str]:
    return cr.date_string(t["time"]) if t else None


def not_collected_reason(s: Mapping) -> Optional[str]:
    if not s["value"]:
        return "value is not an item (or is unknown / no value)"
    if not s["start"]:
        return "no start-time qualifier (P580) with a value"
    if not s["end"]:
        return "no end-time qualifier (P582) with a value"
    return None


def make_chain(entity: Mapping, item: str, prop: str, labels: Mapping, *, ranks: str = "all",
               max_sitelinks: Optional[int] = MAX_SITELINKS, served_id: Optional[str] = None,
               source: Optional[dict] = None) -> dict:
    """Apply the rules to the statements of ``prop`` of one entity.  Pure function: no network, no file."""
    read = read_statements(entity, prop)
    not_collected, candidates = [], []
    for s in read:
        why = not_collected_reason(s)
        if why is None and ranks == "no-deprecated" and s["rank"] == "deprecated":
            why = "deprecated rank (skipped by --ranks no-deprecated)"
        if why:
            not_collected.append({"statement_id": s["statement_id"], "value": s["value"], "rank": s["rank"],
                                  "why": why})
        else:
            candidates.append(s)

    # collection, as in chain_rules.collect; statements are matched back by position after the same
    # stable sort and first-occurrence rule, and the result is checked against chain_rules.collect
    simple = [{"value": s["value"], "start": _date(s["start"]), "end": _date(s["end"])} for s in candidates]
    order = sorted(range(len(simple)), key=lambda i: simple[i]["start"])
    seen, kept_idx = set(), []
    for i in order:
        if simple[i]["value"] in seen:
            not_collected.append({"statement_id": candidates[i]["statement_id"], "value": simple[i]["value"],
                                  "rank": candidates[i]["rank"],
                                  "why": "value already collected at an earlier or equal start"})
            continue
        seen.add(simple[i]["value"])
        kept_idx.append(i)
    collected = cr.collect(simple)
    if collected != [simple[i] for i in kept_idx]:            # pragma: no cover - guards the matching above
        raise AssertionError("collection does not match wikistate.chain_rules.collect")
    by_key = {}
    for i in kept_idx:
        by_key[(simple[i]["value"], simple[i]["start"], simple[i]["end"])] = candidates[i]

    built, left_out = cr.build(collected, labels)
    states, over = cr.cut(built)
    left_out = left_out + over

    sitelinks = len(entity.get("sitelinks") or {})
    why_not = []
    if len(collected) < cr.MIN_STATES:
        why_not.append(f"fewer than {cr.MIN_STATES} statements collected")
    if len(built) < cr.MIN_STATES:
        why_not.append(f"fewer than {cr.MIN_STATES} states left after the building rules")
    if max_sitelinks is not None and max_sitelinks >= 0 and sitelinks > max_sitelinks:
        why_not.append(f"{sitelinks} sitelinks, more than {max_sitelinks}")

    def detail(s: Mapping) -> dict:
        src = by_key[(s["value"], s["start"], s["end"])]
        d = {"statement_id": src["statement_id"], "rank": src["rank"], "value_item": s["value"]}
        for side in ("start", "end"):
            t = src[side]
            d[side + "_time"] = t["time"]
            d[side + "_precision"] = PRECISION_NAMES.get(t["precision"], t["precision"])
            d[side + "_calendarmodel"] = (t["calendarmodel"] or "").rsplit("/", 1)[-1] or None
            if t["time"].startswith("-"):
                d[side + "_before_common_era"] = True
        if src["extra_start"] or src["extra_end"]:
            d["further_qualifier_values_not_read"] = {"P580": src["extra_start"], "P582": src["extra_end"]}
        return d

    state_details = [dict(detail(s), label=s["label"], date=s["start"], end=s["end"]) for s in states]
    left_details = [dict(detail(s), date=s["start"], end=s["end"], rules=s["rules"]) for s in left_out]
    return {
        "uid": f"wiki{prop}-{item}",
        "type": "WIKISTATE",
        "slot": PROP_SLOT.get(prop, prop),
        "chain": [{"value": s["label"], "date": s["start"]} for s in states],
        "attribution": f"States derived from Wikidata {item} {prop} qualifiers (CC0); read by tools/wikidata_chain.py",
        "kept": not why_not,
        "why_not_kept": why_not,
        "wikidata": {
            "item": item,
            "served_as": served_id if served_id and served_id != item else None,
            "property": prop,
            "revision_id": entity.get("lastrevid"),
            "modified": entity.get("modified"),
            "sitelinks": sitelinks,
            "instance_of": instance_of(entity),
            "source": source or {},
            "ranks": ranks,
            "statements_read": len(read),
            "states": state_details,
            "left_out_by_rules": left_details,
            "not_collected": not_collected,
        },
        "rules_applied": RULES_APPLIED if max_sitelinks is not None and max_sitelinks >= 0
        else [r for r in RULES_APPLIED if not r.startswith("person:")],
        "rules_not_applied": RULES_NOT_APPLIED + ([] if max_sitelinks is not None and max_sitelinks >= 0
                                                  else ["person: at most five sitelinks (turned off)"]),
    }


# --------------------------------------------------------------------------- network

def check_user_agent(user_agent: Optional[str]) -> str:
    ua = (user_agent or "").strip()
    if not ua:
        raise ToolError("network use needs --user-agent with your own tool name and contact "
                        "(Wikimedia User-Agent policy); no default is sent.  Use --entity-file to work offline.")
    if ua.lower().startswith(LIBRARY_DEFAULT_AGENTS):
        raise ToolError("--user-agent looks like a library default; give your own tool name and contact")
    return ua


def http_get_json(url: str, user_agent: str, timeout: float = 30.0) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": user_agent, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 (https URL built above)
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise ToolError(f"{url}: HTTP {e.code} {e.reason}") from e
    except (urllib.error.URLError, OSError) as e:
        raise ToolError(f"{url}: cannot connect ({e})") from e
    except ValueError as e:
        raise ToolError(f"{url}: the response is not JSON ({e})") from e


def fetch_entity(item: str, user_agent: str, revision: Optional[int] = None,
                 get: Callable[[str, str], dict] = http_get_json) -> tuple:
    url = ENTITY_URL.format(item=item)
    if revision is not None:
        url += "?" + urllib.parse.urlencode({"revision": int(revision)})
    return get(url, user_agent), url


def fetch_labels(ids: Iterable[str], user_agent: str, get: Callable[[str, str], dict] = http_get_json) -> tuple:
    ids = sorted(set(ids))
    labels, urls = {}, []
    for i in range(0, len(ids), LABEL_BATCH):
        q = {"action": "wbgetentities", "ids": "|".join(ids[i:i + LABEL_BATCH]), "props": "labels",
             "languages": "en", "format": "json"}
        url = API_URL + "?" + urllib.parse.urlencode(q)
        labels.update(labels_from_payload(get(url, user_agent)))
        urls.append(url)
    return labels, urls


# --------------------------------------------------------------------------- command line

def _read_json_file(path: str) -> dict:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ToolError(f"cannot read {path}: {e}") from e


def run(argv: Optional[List[str]] = None, get: Callable[[str, str], dict] = http_get_json) -> dict:
    ap = argparse.ArgumentParser(prog="wikidata_chain.py", description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--item", required=True, help="Wikidata item id, e.g. Q<n> (given by you)")
    ap.add_argument("--property", required=True, help="Wikidata property id, e.g. P<n> (given by you)")
    ap.add_argument("--entity-file", help="entity JSON as served by Special:EntityData (no network)")
    ap.add_argument("--labels-file", help="English labels: {id: label} or a wbgetentities payload")
    ap.add_argument("--user-agent", help="required for network use: your tool name and contact")
    ap.add_argument("--revision", type=int, help="read this revision of the entity (network only)")
    ap.add_argument("--ranks", choices=("all", "no-deprecated"), default="all",
                    help="'all' reads every rank, as the release did (default)")
    ap.add_argument("--max-sitelinks", type=int, default=MAX_SITELINKS,
                    help="person rule of the release (default 5); -1 turns it off")
    ap.add_argument("-o", "--output", help="write the chain here (default: standard output)")
    a = ap.parse_args(argv)

    item, prop = a.item.strip(), a.property.strip()
    if not ITEM_RE.match(item):
        raise ToolError(f"--item must look like Q<n>, got {a.item!r}")
    if not PROPERTY_RE.match(prop):
        raise ToolError(f"--property must look like P<n>, got {a.property!r}")

    now = _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat()
    if a.entity_file:
        if a.revision is not None:
            raise ToolError("--revision applies to network use only; the file is read as it is")
        payload = _read_json_file(a.entity_file)
        entity, served = pick_entity(payload, item)
        labels = labels_from_payload(payload)
        if a.labels_file:
            labels.update({k: v for k, v in labels_from_payload(_read_json_file(a.labels_file)).items() if v})
        source = {"kind": "file", "entity_file": Path(a.entity_file).name,
                  "labels_file": Path(a.labels_file).name if a.labels_file else None}
    else:
        ua = check_user_agent(a.user_agent)
        payload, url = fetch_entity(item, ua, a.revision, get=get)
        entity, served = pick_entity(payload, item)
        values = [s["value"] for s in read_statements(entity, prop) if s["value"]]
        labels, label_urls = fetch_labels(values, ua, get=get) if values else ({}, [])
        source = {"kind": "Special:EntityData", "url": url, "label_requests": len(label_urls),
                  "read_at_utc": now, "revision_requested": a.revision}
    labels = {k: v for k, v in labels.items() if k != item}
    out = make_chain(entity, item, prop, labels, ranks=a.ranks,
                     max_sitelinks=None if a.max_sitelinks < 0 else a.max_sitelinks,
                     served_id=served, source=source)
    text = json.dumps(out, ensure_ascii=False, indent=1) + "\n"
    if a.output:
        with open(a.output, "w", encoding="utf-8", newline="\n") as f:     # Python 3.9: no newline= in write_text
            f.write(text)
    else:
        sys.stdout.write(text)
    print(f"{len(out['chain'])} states; {len(out['wikidata']['left_out_by_rules'])} left out by the rules; "
          f"{len(out['wikidata']['not_collected'])} not collected; kept={out['kept']}"
          + ("" if out["kept"] else " (" + "; ".join(out["why_not_kept"]) + ")"), file=sys.stderr)
    return out


def main(argv: Optional[List[str]] = None) -> int:
    try:
        run(argv)
    except ToolError as e:
        print(f"wikidata_chain.py: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
