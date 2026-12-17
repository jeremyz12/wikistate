# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""QVF reference design, write side: Steps 1-4 (once per history, no question is seen).

    Step 1  split into batches          history_payload, split_into_batches   (code)
    Step 2  extract cards               _catalog, extract_cards               (model)
    Step 3  keys and value normalization classify_slot, _apply_card_keys,
                                        canon_value, _apply_valnorm           (code)
    Step 4  type audit and filter       turn_text, mem_text, audit_card,
                                        audit_cards, keep_by_type             (model + code)

The function bodies are those of the code that produced the registered runs on WikiState
v3.0c, reduced to the configuration of those runs (every switch that was off is removed).
A ``client`` is any object with ``messages.parse`` in the form of the Anthropic Python SDK;
``qvf_reference.llm`` provides the live client and a stub that calls no model.
The code steps need the standard library only; the two model steps import ``schema``
(pydantic) when they are called.
"""
from __future__ import annotations

import ast
import json
import re
from concurrent.futures import ThreadPoolExecutor
from typing import List, Tuple

from .prompts import AUDIT_PROMPT, EXTRACTION_PROMPT, SLOT_ALIASES

MODEL = "claude-haiku-4-5"          # Steps 2 and 4 of the registered runs
BATCH_CHAR_BUDGET = 320000          # Step 1: characters per batch (text length + 60 per turn)
EXTRACTION_MAX_TOKENS = 16000       # Step 2
AUDIT_MAX_TOKENS = 300              # Step 4
AUDIT_WORKERS = 8                   # Step 4: parallel audit calls in the registered runs

# Step 4: cards with one of these assertion types are kept; the 'entailed' flag is not used.
KEEP = {"start", "unclear", "unjudged", "ended"}
# Step 4: only cards of these slot classes are audited; every other card is 'unjudged' and kept.
CHAIN = {"position", "employer", "team", "residence", "device", "location", "relationship"}


# ---------------------------------------------------------------------------- Step 1
def history_payload(entry: dict) -> List[dict]:
    """One row per turn of a history: memory id ``<uid>/s<session>#r<turn>``, session date, turn text.

    ``entry`` is one element of ``data/eval/corpus_<V>.eval.json``.  The text is the turn as stored
    (the text of a Python dict literal with ``role`` and ``content``), not its decoded content.
    """
    uid = entry["uid"]
    payload = []
    for si, sess in enumerate(entry.get("sessions", [])):
        for ri, turn in enumerate(sess.get("turns", [])):
            payload.append({"memory_id": f"{uid}/s{si}#r{ri}",
                            "date": sess.get("date", ""),
                            "text": str(turn)})
    return payload


def split_into_batches(payload: List[dict], budget: int = BATCH_CHAR_BUDGET) -> List[List[dict]]:
    """Greedy packing in history order: a batch is closed before the turn that would exceed the budget."""
    batches, cur, cur_len = [], [], 0
    for p in payload:
        plen = len(p["text"]) + 60
        if cur and cur_len + plen > budget:
            batches.append(cur)
            cur, cur_len = [], 0
        cur.append(p)
        cur_len += plen
    if cur:
        batches.append(cur)
    return batches


# ---------------------------------------------------------------------------- Step 2
def _catalog(client, batch, depth=0):
    """Extract the cards of one batch.  When the call fails, the output cannot be parsed, or a batch
    of more than eight turns returns no card, the batch is cut in half and both halves are tried,
    at most four levels deep.  Returns (cards, input tokens, output tokens) of the calls that succeeded.
    """
    from .schema import CatalogExtractionLean
    try:
        _user = "MEMORY ROUNDS (JSON):\n" + json.dumps(batch, ensure_ascii=False)
        resp = client.messages.parse(
            model=MODEL, max_tokens=EXTRACTION_MAX_TOKENS,
            system=[{"type": "text",
                     "text": EXTRACTION_PROMPT,
                     "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": _user}],
            output_format=CatalogExtractionLean,
            temperature=0.0,
        )
        cat = resp.parsed_output
        u = resp.usage
        in_t, out_t = u.input_tokens, u.output_tokens
        recs_out = [r.model_dump() for r in (cat.records if cat else [])]
        # an empty result on a large batch is treated as a failure, so that the batch is halved
        if not recs_out and len(batch) > 8:
            raise ValueError("empty catalog on large batch")
        return recs_out, in_t, out_t
    except Exception as e:  # noqa: BLE001
        if len(batch) <= 1 or depth >= 4:
            print(f"  catalog batch FAILED ({type(e).__name__}), "
                  f"{len(batch)} rounds skipped", flush=True)
            return [], 0, 0
        mid = len(batch) // 2
        r1, i1, o1 = _catalog(client, batch[:mid], depth + 1)
        r2, i2, o2 = _catalog(client, batch[mid:], depth + 1)
        return r1 + r2, i1 + i2, o1 + o2


def extract_cards(client, entry: dict, budget: int = BATCH_CHAR_BUDGET) -> dict:
    """Steps 1-3 for one history.  Returns the card store of the history:
    ``{"uid", "records", "usage_in", "usage_out", "schema", "valnorm", "failed_batches", "n_batches"}``.

    A top-level batch that returns no card and no usage has failed for good; the history is then
    not written (RuntimeError), as in the registered runs.
    """
    uid = entry["uid"]
    payload = history_payload(entry)
    batches = split_into_batches(payload, budget)
    recs, item_in, item_out = [], 0, 0
    _failed_batches = 0
    for bi, batch in enumerate(batches):
        br, bi_in, bi_out = _catalog(client, batch)
        item_in += bi_in
        item_out += bi_out
        # failure signature: the terminal failure path returns ([], 0, 0), while a call that
        # succeeded with no card always has input tokens > 0
        if not br and bi_in == 0:
            _failed_batches += 1
        recs.extend(br)
    if _failed_batches:
        raise RuntimeError(
            f"[{uid}] {_failed_batches}/{len(batches)} catalog batches "
            f"failed terminally; refusing to cache a partial card library")
    _apply_card_keys(recs)
    _apply_valnorm(recs)
    return {"uid": uid, "records": recs,
            "usage_in": item_in, "usage_out": item_out,
            "schema": "lean", "valnorm": True,
            "failed_batches": _failed_batches, "n_batches": len(batches)}


# ---------------------------------------------------------------------------- Step 3
def _norm(s: str) -> str:
    return " ".join(str(s).lower().replace("_", " ").replace("-", " ").split())


def classify_slot(slot: str) -> Tuple[str, str]:
    """Free-text slot name -> (slot class, alias that matched).

    The longest alias of ``SLOT_ALIASES`` found in the normalized slot string decides the class;
    when no alias is found the class is ``other:<normalized slot>``, and ``other:state`` for an
    empty slot.
    """
    fs = _norm(slot or "")
    best_cls, best_alias = "", ""
    for cls, aliases in SLOT_ALIASES.items():
        for al in aliases:
            if al in fs and len(al) > len(best_alias):
                best_cls, best_alias = cls, al
    if best_cls:
        return best_cls, best_alias
    return ("other:" + fs if fs else "other:state"), ""


def _apply_card_keys(recs: List[dict]) -> List[dict]:
    """Set ``slot_class`` and ``owner`` of every card in place (the model's own values are overwritten).

    slot_class: first item of ``classify_slot(card["slot"])``.
    owner:      ``card["entity"]`` with surrounding blanks removed.
    """
    for r in recs:
        cls, _alias = classify_slot(r.get("slot", ""))
        r["slot_class"] = cls
        r["owner"] = (r.get("entity") or "").strip()
    return recs


_VN_PAREN = re.compile(r"\s*\([^)]*\)\s*$")
_VN_CORP = re.compile(r"[,\s]+(llc|inc\.?|ltd\.?|corp\.?|corporation|limited|gmbh|plc)\b\.?$", re.I)


def canon_value(slot_class: str, value: str) -> str:
    """Value normalization by slot class.
    employer / team: a trailing bracket and a company suffix are removed, then a leading "the";
    residence: a trailing bracket and a leading "the"; every other class: the value as it is."""
    v = str(value or "").strip()
    cls = (slot_class or "").split(":")[0]
    if cls in ("employer", "team", "residence"):
        v2 = _VN_PAREN.sub("", v)
        if cls != "residence":
            v2 = _VN_CORP.sub("", v2)
        v2 = re.sub(r"^(the)\s+", "", v2, flags=re.I).strip()
        return v2 or v
    return v


def _apply_valnorm(recs: List[dict]) -> int:
    """Normalize ``value`` in place; a card that changes keeps the model's value in ``value_raw``.
    Returns the number of cards changed."""
    n = 0
    for r in recs:
        raw = str(r.get("value") or "")
        nv_ = canon_value(r.get("slot_class") or classify_slot(r.get("slot", ""))[0], raw)
        if nv_ != raw.strip():
            r["value_raw"] = raw
            r["value"] = nv_
            n += 1
    return n


# ---------------------------------------------------------------------------- Step 4
def turn_text(t: str) -> str:
    """A turn is stored as the text of a dict literal; return its ``content`` (the whole string if
    it cannot be parsed)."""
    try:
        d = ast.literal_eval(t)
        if isinstance(d, dict):
            return str(d.get("content", t))
    except Exception:  # noqa: BLE001
        m = re.search(r"'content':\s*(\"(.*)\"|'(.*)')\s*[,}]", t, re.S)
        if m:
            return m.group(2) if m.group(2) is not None else m.group(3)
    return t


def mem_text(entry: dict) -> dict:
    out = {}
    for si, s in enumerate(entry["sessions"]):
        for ti, t in enumerate(s["turns"]):
            out[f'{entry["uid"]}/s{si}#r{ti}'] = turn_text(t)
    return out


def audit_card(client, ctx: str, card: dict):
    """One audit call: the source turn (first 2,500 characters) and the card's span, slot class and value."""
    from .schema import Verdict
    user = ("SOURCE TEXT (one memory round):\n" + ctx[:2500] +
            "\n\nCARD:\n" + json.dumps({"source_span": card.get("source_span", ""),
                                        "slot": card.get("slot_class") or card.get("slot", ""),
                                        "value": card.get("value", "")}, ensure_ascii=False))
    resp = client.messages.parse(
        model=MODEL, max_tokens=AUDIT_MAX_TOKENS, temperature=0.0,
        system=[{"type": "text", "text": AUDIT_PROMPT, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": user}],
        output_format=Verdict,
    )
    v = resp.parsed_output
    return v, resp.usage.input_tokens, resp.usage.output_tokens


def audit_cards(client, entry: dict, recs: List[dict], workers: int = AUDIT_WORKERS) -> Tuple[int, int]:
    """Label every card of one history in place with ``assertion_type``, ``entailed`` and
    ``entail_reason``.  Cards outside the chain slot classes are not sent to the model
    ('unjudged').  A call that raises gives the label 'unclear' with a reason that starts with
    "error:".  Returns (input tokens, output tokens)."""
    from .schema import Verdict
    mt = mem_text(entry)
    tot_in = tot_out = 0
    jobs = []
    with ThreadPoolExecutor(workers) as ex:
        for i, r in enumerate(recs):
            if (r.get("slot_class") or "other").split(":")[0] not in CHAIN:
                r["assertion_type"] = "unjudged"; r["entailed"] = True; r["entail_reason"] = ""
                continue
            ctx = mt.get(r.get("source_memory_id"), "")
            if not ctx:  # the card cites a turn that does not exist: use a turn that contains the span
                sp = (r.get("source_span") or "").strip()
                ctx = next((t for t in mt.values() if sp and sp in t), "")
            jobs.append((i, ex.submit(audit_card, client, ctx or r.get("source_span", ""), r)))
        for i, fut in jobs:
            try:
                v, ui, uo = fut.result()
            except Exception as e:  # noqa: BLE001
                v, ui, uo = Verdict(assertion_type="unclear", entailed=True, reason=f"error: {type(e).__name__}"), 0, 0
            recs[i]["assertion_type"] = v.assertion_type
            recs[i]["entailed"] = bool(v.entailed)
            recs[i]["entail_reason"] = v.reason
            tot_in += ui; tot_out += uo
    return tot_in, tot_out


def audit_errors(recs: List[dict]) -> int:
    """Number of cards whose audit call failed.  The registered runs did not accept a history with
    such a card."""
    return sum(1 for r in recs if str(r.get("entail_reason", "")).lower().startswith("error"))


def keep_by_type(recs: List[dict]) -> List[dict]:
    """The filter of Step 4: only the assertion type decides (the ``entailed`` flag is not used)."""
    return [r for r in recs if r["assertion_type"] in KEEP]


def dump_store(store: dict) -> str:
    """Serialization of a card store as written in the registered runs (UTF-8, indent 1)."""
    return json.dumps(store, ensure_ascii=False, indent=1)
