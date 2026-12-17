# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""Store audit rules (zero model calls): which chain values a store holds (writing), which reached the reader input
(retrieval), and in which category every wrong answer falls.

How each store is read (MODE):
  persisted     Mem0, Graphiti, HippoRAG 2, Letta-FS: the store was saved.  The text layers of the first three ship in
                outputs/systems/stores/ (written by the audit's own store readers from copies of the native stores) and
                ``load_export`` rebuilds the store view from them; HippoRAG 2 passages, Graphiti episodes and the Letta-FS
                files equal session texts and are rebuilt from the corpus.
  reader_input  timeline: search returns the whole store, so the store is the reader input of any question of the history.
  verbatim      BM25, lgstore, txtai, MemoryBank-style, ConvMemory v3, A-MEM: the store holds the session texts.
  unreadable    Engram, A-TMA-style: the stores lived only in process memory; writing and retrieval cannot be separated.

The labels are English translations of the labels of the code that ran, one to one.  The descriptive texts (VIEW_DESC,
RULES) are rewritten in English.
"""
from __future__ import annotations

import ast
import collections
import json
import re
from pathlib import Path

SYSTEMS = ["mem0", "graphiti_kuzu", "engram_bt", "hipporag2", "amem", "atma_style", "timeline", "letta_fs",
           "bm25", "lgstore", "txtai", "memorybank_style", "convmemory_v3"]          # row order of the system tables
LABEL = {"mem0": "Mem0", "graphiti_kuzu": "Zep/Graphiti(Kuzu)", "engram_bt": 'Engram (bitemporal)', "hipporag2": "HippoRAG 2",
         "amem": "A-MEM", "atma_style": 'A-TMA-style', "timeline": 'timeline (TReMu-style)', "letta_fs": "Letta-FS", "bm25": "BM25",
         "lgstore": "lgstore", "txtai": "txtai", "memorybank_style": 'MemoryBank-style', "convmemory_v3": "ConvMemory v3"}
# How a store is read: persisted = the saved store; reader_input = the store is the reader input; verbatim = the store
# holds the session texts and is rebuilt from them; unreadable = not saved, written by a model, cannot be read.
MODE = {"mem0": "persisted", "graphiti_kuzu": "persisted", "hipporag2": "persisted", "letta_fs": "persisted",
        "timeline": "reader_input", "bm25": "verbatim", "lgstore": "verbatim", "txtai": "verbatim", "memorybank_style": "verbatim",
        "convmemory_v3": "verbatim", "amem": "verbatim", "engram_bt": "unreadable", "atma_style": "unreadable"}
VIEW_DESC = {
    "mem0": "saved store: the memory texts of the Qdrant points and the history layer of history.db; the main view is every "
            "memory (search returns this layer, each item json.dumps(memory)[:300]).",
    "graphiti_kuzu": "saved store: the main view is the RelatesToNode_ edges (fact + valid_at / invalid_at; search returns edges); "
                     "entities (name + summary) and episode texts are reported as layers.",
    "hipporag2": "saved store: the passages of the OpenIE file (= the retrieval corpus, each a session text); triples and "
                 "entities are reported as layers.",
    "letta_fs": "saved store: one file per session, s<NNN>__<session date>.md, holding the session text.",
    "timeline": "not saved; search returns every memo line cut to 300 characters, so the store is the reader input of the "
                "history (used when the inputs of its questions are identical).",
    "bm25": "not saved; the harness indexes the session text of every session, so the store is rebuilt from them.",
    "lgstore": "not saved; the harness stores the session text of every session, so the store is rebuilt from them.",
    "txtai": "not saved; the harness indexes the session text of every session, so the store is rebuilt from them.",
    "memorybank_style": "not saved; the paragraphs are the session texts, so the store is rebuilt from them.",
    "convmemory_v3": "not saved; the candidate pool is the session texts, so the store is rebuilt from them.",
    "amem": "not saved; the note content is the session text (evolution changes only tags and context), so the store is "
            "rebuilt from them.",
    "engram_bt": "unreadable: facts extracted by a model lived only in process memory; only the reader-input side is split, "
                 "and the union of the reader inputs of the history is reported as a lower bound of the store.",
    "atma_style": "unreadable: records extracted by a model lived only in process memory (first run); only the reader-input "
                  "side is split, with the same lower bound.",
}
SESSION_ITEM_SYSTEMS = {"bm25", "lgstore", "txtai", "memorybank_style", "convmemory_v3", "amem", "hipporag2"}
GROUPS = {"all_13": SYSTEMS,
          "readable_11": [s for s in SYSTEMS if MODE[s] != "unreadable"],
          "llm_rewritten_3": ["mem0", "graphiti_kuzu", "timeline"],
          "raw_text_8": ["hipporag2", "amem", "letta_fs", "bm25", "lgstore", "txtai", "memorybank_style", "convmemory_v3"],
          "unreadable_2": ["engram_bt", "atma_style"]}
GROUP_LABEL = {"all_13": 'all 13 systems', "readable_11": 'of which: 11 with a readable store',
               "llm_rewritten_3": 'of which: 3 with an LLM-rewritten store (Mem0, Graphiti, timeline)',
               "raw_text_8": 'of which: 8 with a raw-text store (HippoRAG 2, A-MEM, Letta-FS, BM25, lgstore, txtai, MemoryBank-style, ConvMemory v3)',
               "unreadable_2": 'of which: 2 with an unreadable store (Engram, A-TMA-style)'}
F_MAP = {'not arrived': 'F1/F3 value not in the reader input', 'values arrived, years not': 'F2 value in, year not', 'values and years arrived': 'F4 both in, still wrong'}
CAT_W, CAT_R, CAT_U, CAT_Y, CAT_D, CAT_X = ('lost_at_writing', 'lost_at_retrieval', 'value_not_in_reader_input_store_unreadable', 'year_did_not_arrive',
                                          'lost_at_reading', 'not_decidable_no_reader_input')
CATS = [CAT_W, CAT_R, CAT_U, CAT_Y, CAT_D, CAT_X]
# lenient-layer stop words (sensitivity only)
GENERIC = {"the", "of", "and", "for", "at", "in", "on", "de", "da", "do", "dos", "das", "del", "della", "di", "du", "des", "la", "le",
           "les", "el", "los", "las", "university", "universidad", "universidade", "universite", "universitat", "universita",
           "college", "institute", "institut", "instituto", "school", "academy", "club", "team", "national", "state",
           "department", "company", "group", "center", "centre", "hospital", "council", "party", "league", "football",
           "sports", "sporting", "associacao", "association", "clube", "futebol", "calcio", "fc", "cf", "sc", "ac", "afc"}
YEAR_TOK = re.compile(r"(?<![0-9])(1[0-9]{3}|20[0-9]{2})(?![0-9])")
SESS_ITEM_RX = re.compile(r"(?m)^- (?=\(session date: )")
GEN_ITEM_RX = re.compile(r"(?m)^- ")
INGEST_YEARS = {"2026", "2027"}

RULES = {
    "matcher": "Strict layer (main rule): match.norm + match.Chain.find, a whole-substring match of any normalised form of the "
               "value in the normalised text.  Lenient layer (sensitivity only): every distinctive token of the value (length "
               ">= 4, not a stop word, not a number, not in another value of the chain) occurs as a whole word.",
    "store_value": "The store holds a value when at least one item of its main view mentions it under the strict layer.",
    "store_year": "The store holds a value with its year when an item that mentions the value contains the year of the value's "
                  "start date as a 4-digit word after the chain values are removed from the item, or when the item's own "
                  "start-date field (Graphiti edge valid_at, Letta-FS file name) has that year.  Write times do not count.",
    "required_values": "match.qspec: change_count and count_before need every value before the reference time; first_vs_last "
                       "the earliest and the latest; longest_tenure the gold value (and the value after it).",
    "reader_input": "match.arrival on the recorded reader input: all required values found = values arrived; a value's year "
                    "within 450 normalised characters before or 150 after it = year arrived.",
    "categories": "Wrong answers only: a value missing from the input and also missing from the store = lost_at_writing; missing "
                  "from the input but in the store = lost_at_retrieval; all values in, a year missing = year_did_not_arrive; "
                  "values and years in = lost_at_reading; for an unreadable store the first two are one category, "
                  "value_not_in_reader_input_store_unreadable.",
    "three_step": "steps.step_wide: any required value absent from the store or without its correct year there = writing; "
                  "else values or years missing from the reader input = retrieval; else reading; unreadable store: reading "
                  "when the category is lost_at_reading, else not_separable.",
}


def pct(k, n):
    return round(100.0 * k / n, 1) if n else None


def sess_text(s: dict) -> str:
    """Session text (date line + first 6 turns, each cut to 400 characters)."""
    return f"(session date: {s.get('date', 'undated')})\n" + "\n".join(str(t)[:400] for t in s.get("turns", [])[:6])


_MATCHER_MODULE = None


def matcher_module():
    """The value matcher module (audit.match)."""
    global _MATCHER_MODULE
    if _MATCHER_MODULE is None:
        from . import match as m  # noqa: PLC0415  standard library only
        _MATCHER_MODULE = m
    return _MATCHER_MODULE


def split_items(mt: str) -> list:
    """Splits a reader input into items: session systems at a line start '- (session date:', others at a line start '- '.
    The input is the items joined by newlines, so one separating newline is removed from every part but the last
    (an item's own trailing newline is kept)."""
    if not mt or mt.strip().startswith("(no memories retrieved)"):
        return []
    rx = SESS_ITEM_RX if mt.startswith("- (session date: ") else GEN_ITEM_RX
    parts = rx.split(mt)
    out = []
    for i, p in enumerate(parts):
        if i < len(parts) - 1 and p.endswith("\n"):
            p = p[:-1]
        if p.strip():
            out.append(p)
    return out


class NoStoreFiles:
    """Stands for the hasher of the original audit, which hashed the native store files before and after reading them;
    the shipped exports are read as plain JSON, so there is nothing to check."""

    def __init__(self):
        self.before = {}

    def verify(self) -> dict:
        return {"n_files": 0, "changed": [], "unchanged": True}


class Matcher:
    def __init__(self, entry: dict):
        mm = matcher_module()
        self.ch = mm.Chain(entry)
        vals = self.ch.values
        if len(set(vals)) != len(vals):
            raise SystemExit(f"[store_audit] {entry['uid']}: the chain repeats a value; per-value accounting does not apply")
        self.allforms = sorted({f for v in vals for f in self.ch.forms[v]}, key=len, reverse=True)
        toks = {v: {w for w in mm.norm(v).split() if len(w) >= 4 and w not in GENERIC and not w.isdigit()} for v in vals}
        self.distinct = {v: toks[v] - set().union(*[toks[o] for o in vals if o != v]) for v in vals}
        self.date = {v: d for v, d, _ in self.ch.items}
        self.year = {v: d[:4] for v, d, _ in self.ch.items}
        self.pos = {v: ('earliest value' if i == 0 else ('latest value' if i == len(vals) - 1 else 'middle value')) for i, v in enumerate(vals)}

    def strict(self, v, nt) -> bool:
        return self.ch.find(v, nt) >= 0

    def lenient(self, v, nt) -> bool:
        if self.strict(v, nt):
            return True
        dt = self.distinct[v]
        return bool(dt) and dt <= set(nt.split())

    def year_tokens(self, nt) -> set:
        s = nt
        for f in self.allforms:
            s = s.replace(f, " ")
        return set(YEAR_TOK.findall(s))


EXPORT_FOLDER = {"mem0": "mem0", "graphiti_kuzu": "graphiti", "hipporag2": "hipporag2"}


def letta_sess_text(s: dict) -> str:
    """Session text of a Letta-FS file (= adapters.letta_fs.sess_text)."""
    turns = s.get("turns", [])[:6]
    return f"(session date: {s.get('date','undated')})\n" + \
        "\n".join(str(t)[:400] for t in turns)


def load_export(system: str, uid: str, entry: dict, stores_root) -> dict:
    """Store view of a persisted store, rebuilt from outputs/systems/stores/<folder>/<uid>.json and the corpus entry: the
    items and layers that the original store readers returned (the exports were checked against them when written)."""
    if system == "letta_fs":
        sessions = sorted(entry.get("sessions", []), key=lambda s: s.get("date", ""))
        files = sorted((f"s{i:03d}__{str(s.get('date', 'undated'))}.md", letta_sess_text(s)) for i, s in enumerate(sessions))
        items = []
        for name, t in files:
            m = re.search(r"__(-?\d{4}-\d{2}-\d{2})\.md$", name)
            items.append({"t": t, "dstart": [m.group(1)] if m else [], "kind": "file", "name": name})
        return {"items": items, "layers": {}, "ops": {"n_files": len(items)}, "src": "rebuilt from the corpus"}
    p = Path(stores_root) / EXPORT_FOLDER[system] / f"{uid}.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    if system == "mem0":
        items = [{"t": m["text"], "dstart": [], "kind": "memory", "created_at": m.get("created_at")} for m in d["memories"]]
        h = d.get("history") or {}
        texts = [m["text"] for m in d["memories"]] if h.get("texts_identical_to_the_memory_texts_in_order") else h.get("texts", [])
        return {"items": items, "layers": {"history_text": [{"t": str(x), "kind": "history_text"} for x in texts]},
                "ops": {"n_points": len(items), "history_events": h.get("events", {}), "history_is_deleted": h.get("deleted", 0)},
                "src": p.as_posix()}
    if system == "graphiti_kuzu":
        items = [{"t": str(e.get("fact") or ""), "dstart": [e["valid_at"]] if e.get("valid_at") else [],
                  "dend": [e["invalid_at"]] if e.get("invalid_at") else [], "expired": e.get("expired_at"), "kind": "edge",
                  "name": e.get("name")} for e in d["edges"]]
        ents = [{"t": f"{e.get('name') or ''}. {e.get('summary') or ''}", "kind": "entity"} for e in d["entities"]]
        eps = [{"t": sess_text(s), "dstart": [s.get("date")], "kind": "episode"} for s in entry.get("sessions", [])]
        return {"items": items, "layers": {"entity": ents, "episode": eps},
                "ops": {"n_edges": len(items), "n_entities": len(ents), "n_episodes": len(eps)}, "src": p.as_posix()}
    if system == "hipporag2":
        texts = [sess_text(s) for s in entry.get("sessions", [])]
        items, trip, ent = [], [], []
        for dd in d["docs"]:
            si = dd.get("session_index")
            items.append({"t": texts[si] if si is not None else "", "dstart": [], "kind": "passage"})
            for key, bucket in (("triples", trip), ("entities", ent)):
                x = dd.get(key)
                if isinstance(x, str):
                    try:
                        x = ast.literal_eval(x)
                    except (ValueError, SyntaxError):
                        x = [x]
                for y in x or []:
                    bucket.append({"t": " ".join(str(z) for z in y) if isinstance(y, (list, tuple)) else str(y),
                                   "kind": "extracted_triples" if key == "triples" else "extracted_entities"})
        return {"items": items, "layers": {"triple": trip, "entity": ent}, "ops": {"n_passages": len(items)}, "src": p.as_posix()}
    raise ValueError(f"{system} has no exported store")


def rebuild_verbatim(entry: dict) -> dict:
    items = [{"t": sess_text(s), "dstart": [], "kind": "session_text", "sidx": i} for i, s in enumerate(entry["sessions"])]
    return {"items": items, "layers": {}, "ops": {"n_sessions": len(items)}, "src": "rebuilt from the session texts of the corpus"}


def rebuild_timeline(uid: str, rows: list, entry: dict) -> dict:
    mts = [r.get("memtext_full") for r in rows if r.get("uid") == uid]
    uniq = sorted({m for m in mts if m is not None})
    if len(uniq) != 1:
        return {"items": None, "error": f"the {len(mts)} questions of the history do not share one memtext_full ({len(uniq)} variants)", "layers": {}, "ops": {}}
    parts = split_items(uniq[0])
    items = [{"t": p, "dstart": [], "kind": "memo_line", "len": len(p), "at_300_cap": len(p) >= 300} for p in parts]
    return {"items": items, "layers": {},
            "ops": {"n_lines": len(items), "n_sessions": len(entry["sessions"]), "n_lines_at_300_cap": sum(1 for x in items if x["at_300_cap"]),
                    "memories_n_rows": sorted({r.get("memories_n") for r in rows if r.get("uid") == uid})},
            "src": 'memtext_full of the history'}


def audit_values(system: str, uid: str, M: Matcher, store: dict) -> list:
    mm = matcher_module()
    prep = [(mm.norm(it["t"]), it) for it in store["items"]]
    concat = mm.norm("\n".join(it["t"] for it in store["items"]))
    layers = {k: [mm.norm(x["t"]) for x in v] for k, v in (store.get("layers") or {}).items()}
    out = []
    for i, (v, d, _span) in enumerate(M.ch.items):
        Y = d[:4]
        hits = [(nt, it) for nt, it in prep if M.strict(v, nt)]
        ytext = [M.year_tokens(nt) for nt, _ in hits]
        yfield = [{str(x)[:4] for x in it.get("dstart", []) if x} for _, it in hits]
        year_text_ok = any(Y in s for s in ytext)
        year_field_ok = any(Y in s for s in yfield)
        seen = sorted(set().union(*ytext, *yfield)) if hits else []
        rec = {"system": system, "uid": uid, "i": i, "value": v, "date": d, "year": Y, "pos": M.pos[v],
               "present": bool(hits), "n_items_mentioning": len(hits), "present_concat": M.strict(v, concat),
               "present_lenient": any(M.lenient(v, nt) for nt, _ in prep),
               "year_ok": year_text_ok or year_field_ok, "year_ok_text": year_text_ok, "year_ok_field": year_field_ok,
               "years_seen_in_mentioning_items": seen,
               "ingest_year_in_mentioning_items": bool(set(seen) & INGEST_YEARS),
               "examples": [it["t"][:260] for _, it in hits[:3]]}
        if system == "graphiti_kuzu":
            rec["edge_with_invalid_at"] = any(it.get("dend") for _, it in hits)
            rec["edge_valid_at"] = sorted({str(x)[:10] for _, it in hits for x in it.get("dstart", [])})[:8]
            rec["year_ok_lenient_any_date_field"] = rec["year_ok"] or any(
                Y == str(x)[:4] for _, it in hits for x in it.get("dend", []))
        if system == "timeline":
            rec["mentioning_lines_at_300_cap"] = sum(1 for _, it in hits if it.get("at_300_cap"))
        for lk, lnts in layers.items():
            rec[f"layer_{lk}_present"] = any(M.strict(v, nt) for nt in lnts)
        out.append(rec)
    return out


def categorize(correct: bool, a: dict | None, vstat: dict | None):
    """a = the result of match.arrival; vstat = value -> {present, year_ok} (None when the store is unreadable). Returns (category, detail)."""
    if correct:
        return 'correct', None
    if a is None:
        return CAT_X, None
    if a["state"] == 'not arrived':
        if vstat is None:
            return CAT_U, None
        nis = [v for v in a["missing"] if not vstat[v]["present"]]
        return (CAT_W if nis else CAT_R), {"missing_not_in_store": nis,
                                           "missing_in_store": [v for v in a["missing"] if vstat[v]["present"]]}
    if a["dated_state"] == 'values arrived, years not':
        if vstat is None:
            return CAT_Y, {"year_sub": 'store unreadable'}
        lack = [v for v in a["arrived_values_without_year_nearby"] if not vstat[v]["year_ok"]]
        return CAT_Y, {"year_sub": 'the store lacks the correct year too' if lack else 'the store has the correct year, the reader input does not', "values_store_lacks_year": lack}
    return CAT_D, None


def audit_question(system: str, row: dict, meta: dict, M: Matcher, vstat: dict | None, ctx: dict) -> dict:
    mm = matcher_module()
    spec = mm.qspec(M.ch, meta["qtype"], meta["question"], meta["gold"])
    mt = row.get("memtext_full")
    correct = bool(row.get("judge_correct"))
    rec = {"system": system, "qid": row["question_id"], "uid": meta["uid"], "qtype": meta["qtype"], "slot": meta.get("slot"),
           "gold": meta["gold"], "correct": correct, "need": spec["need"], "required": spec["required"],
           "required_pos": [M.pos[v] for v in spec["required"]], "gold_ok": spec["gold_ok"],
           "memtext_kind": row.get("memtext_kind"), "memories_n": row.get("memories_n"),
           "memtext_chars": len(mt) if mt is not None else None, "answer": (row.get("answer") or "")[:240]}
    if mt is None:
        rec["category"], _ = categorize(correct, None, vstat)
        return rec
    a = mm.arrival(spec, M.ch, mt, truncated=False)
    rec["input"] = {"all_values": a["state"] == 'arrived', "all_values_and_years": a["dated_state"] == 'values and years arrived',
                    "missing": a["missing"], "missing_pos": a["missing_pos"], "dated_state": a["dated_state"],
                    "values_without_year_nearby": a["arrived_values_without_year_nearby"]}
    rec["f_label"] = F_MAP.get(a["dated_state"], a["dated_state"])
    if vstat is not None:
        rec["store"] = {v: {"present": vstat[v]["present"], "year_ok": vstat[v]["year_ok"]} for v in spec["required"]}
        nt_all = mm.norm(mt)
        rec["input_has_value_store_lacks"] = [v for v in spec["required"] if M.strict(v, nt_all) and not vstat[v]["present"]]
    cat, det = categorize(correct, a, vstat)
    rec["category"] = cat
    if det:
        rec["category_detail"] = det
    if not correct and a["state"] == 'not arrived' and vstat is not None:
        rec['two_way_rule_category'] = CAT_R if all(vstat[v]["present"] for v in spec["required"]) else CAT_W
    # -- sensitivity 1: item level (value and year in the same item)
    if rec["memtext_kind"] == "memories_slot":
        its = [mm.norm(x) for x in split_items(mt)]
        per = {}
        for v in spec["required"]:
            hits = [nt for nt in its if M.strict(v, nt)]
            per[v] = {"in_item": bool(hits), "year_same_item": any(M.year[v] in M.year_tokens(nt) for nt in hits)}
        rec["item_level"] = {"n_items": len(its), "all_values": all(x["in_item"] for x in per.values()),
                             "all_values_and_years_same_item": all(x["in_item"] and x["year_same_item"] for x in per.values()),
                             "per_value": per}
    # -- sensitivity 2: lenient matching
    if not correct:
        nt_all = mm.norm(mt)
        lmiss = [v for v in spec["required"] if not M.lenient(v, nt_all)]
        if a["state"] != 'not arrived':
            lc = 'all values arrived (strict layer)'
        elif not lmiss:
            lc = 'all values arrived under the lenient layer (other spelling)'
        elif vstat is None:
            lc = CAT_U
        else:
            lc = CAT_W if [v for v in lmiss if not vstat[v]["present_lenient"]] else CAT_R
        rec["lenient_category"] = lc
    # -- retrieval diagnosis: session systems
    if system in SESSION_ITEM_SYSTEMS:
        pre = ctx["prefix400"][meta["uid"]]
        its = split_items(mt)
        got, unmatched = set(), 0
        for x in its:
            m = [i for i, p in enumerate(pre) if x.startswith(p)]
            if m:
                got.update(m)
            else:
                unmatched += 1
        has = ctx["sess_has"][meta["uid"]]
        rec["retrieval_diag"] = {"n_items": len(its), "n_items_not_mapped_to_a_session": unmatched,
                                 "retrieved_sessions": sorted(got),
                                 "required_value_session_retrieved": {v: bool(has[v] & got) for v in spec["required"]},
                                 "missing_value_status": {v: ('session with the value retrieved, value cut after character 400' if has[v] & got
                                                              else 'session with the value not in the top 10') for v in a["missing"]}}
    # -- retrieval diagnosis: Mem0 (memory retrieved but cut at character 300?)
    if system == "mem0" and a["missing"] and vstat is not None:
        its = split_items(mt)
        cut = []
        for v in a["missing"]:
            if not vstat[v]["present"]:
                continue
            for x in its:
                if len(x) < 300:
                    continue
                pre = x[1:] if x.startswith('"') else x
                pre = pre.replace('\\"', '"')[:200]
                if any(t.startswith(pre) and M.strict(v, mm.norm(t)) for t in ctx["mem0_texts"][meta["uid"]]):
                    cut.append(v)
                    break
        rec["mem0_missing_value_in_retrieved_but_cut_at_300"] = cut
    # -- unreadable store: union of the retrieval views (a lower bound of the store)
    if vstat is None and a["missing"]:
        union = ctx["retr_union"][meta["uid"]]
        seen = [v for v in a["missing"] if any(M.strict(v, nt) for nt in union)]
        rec["missing_seen_in_retrieval_union"] = seen
        rec["unreadable_lower_bound"] = ('confirmed lost at retrieval (lower bound: every missing value occurs in the reader input of another question of the history)' if len(seen) == len(a["missing"])
                                         else 'undecidable (store unreadable)')
    # -- timeline: is the memo line of a session with the missing value cut at character 300?
    if system == "timeline" and a["missing"]:
        lines = ctx["timeline_lines"].get(meta["uid"], [])
        diag = {}
        for v in a["missing"]:
            ds = ctx["sess_dates_with_value"][meta["uid"]][v]
            hit = [ln for ln in lines if any(dd in ln["t"] for dd in ds)]
            diag[v] = {"anchor_dates": sorted(ds), "anchor_line_found": bool(hit),
                       "anchor_line_at_300_cap": any(ln["at_300_cap"] for ln in hit)}
        rec["timeline_diag"] = diag
    return rec


def summarize(system: str, vrows: list | None, qrows: list, earlier: dict | None) -> dict:
    S = {"label": LABEL[system], "mode": MODE[system], "view": VIEW_DESC[system]}
    if vrows is not None:
        n = len(vrows)
        k = sum(1 for r in vrows if r["present"])
        ky = sum(1 for r in vrows if r["present"] and r["year_ok"])
        S["write"] = {"n_segments": len({r["uid"] for r in vrows}), "n_values": n, "present": k, "present_pct": pct(k, n),
                      "present_and_year": ky, "present_and_year_pct": pct(ky, n), "present_no_year": k - ky,
                      "present_concat": sum(1 for r in vrows if r["present_concat"]),
                      "present_lenient": sum(1 for r in vrows if r["present_lenient"]),
                      "present_with_ingest_year_2026_2027": sum(1 for r in vrows if r["present"] and r["ingest_year_in_mentioning_items"]),
                      "by_pos": {p: {"n": sum(1 for r in vrows if r["pos"] == p), "present": sum(1 for r in vrows if r["pos"] == p and r["present"]),
                                     "present_and_year": sum(1 for r in vrows if r["pos"] == p and r["present"] and r["year_ok"])}
                                 for p in ('earliest value', 'middle value', 'latest value')}}
        if system == "graphiti_kuzu":
            S["write"]["present_edge_with_invalid_at"] = sum(1 for r in vrows if r["present"] and r.get("edge_with_invalid_at"))
            for lk in ("entity", "episode"):
                S["write"][f"layer_{lk}_present"] = sum(1 for r in vrows if r.get(f"layer_{lk}_present"))
        if system == "mem0":
            S["write"]["layer_history_text_present"] = sum(1 for r in vrows if r.get("layer_history_text_present"))
        if system == "hipporag2":
            S["write"]["layer_triple_present"] = sum(1 for r in vrows if r.get("layer_triple_present"))
    else:
        S["write"] = None
    qs = [q for q in qrows if "input" in q]
    S["retrieval"] = {"n_q": len(qrows), "n_q_with_memtext": len(qs),
                      "all_values_in_input": sum(1 for q in qs if q["input"]["all_values"]),
                      "all_values_and_years_in_input": sum(1 for q in qs if q["input"]["all_values_and_years"]),
                      "item_level_all_values_and_years": (sum(1 for q in qs if q.get("item_level", {}).get("all_values_and_years_same_item"))
                                                          if any("item_level" in q for q in qs) else None),
                      "correct": sum(1 for q in qrows if q["correct"])}
    if system in SESSION_ITEM_SYSTEMS:
        pairs = [(q["qid"], v, ok) for q in qs for v, ok in q["retrieval_diag"]["required_value_session_retrieved"].items()]
        S["retrieval"]["required_value_session_retrieved"] = {"k": sum(1 for *_x, ok in pairs if ok), "n": len(pairs)}
        S["retrieval"]["items_not_mapped_to_a_session"] = sum(q["retrieval_diag"]["n_items_not_mapped_to_a_session"] for q in qs)
        S["retrieval"]["items_total"] = sum(q["retrieval_diag"]["n_items"] for q in qs)
    wrong = [q for q in qrows if not q["correct"]]
    cats = collections.Counter(q["category"] for q in wrong)

    def pos_counter(qs, key):
        c = collections.Counter()
        for q in qs:
            pos = dict(zip(q["required"], q["required_pos"]))
            for v in (q.get("category_detail") or {}).get(key, []):
                c[pos.get(v, "?")] += 1
        return dict(c)
    S["wrong"] = {"n": len(wrong), **{c: cats.get(c, 0) for c in CATS},
                  "chain_pos_of_missing_values_not_in_store": pos_counter([q for q in wrong if q["category"] == CAT_W], "missing_not_in_store"),
                  "chain_pos_of_missing_values_in_store": pos_counter([q for q in wrong if q["category"] in (CAT_W, CAT_R)], "missing_in_store"),
                  "write_loss_q_also_missing_stored_values": sum(1 for q in wrong if q["category"] == CAT_W
                                                                 and (q.get("category_detail") or {}).get("missing_in_store")),
                  "year_sub": dict(collections.Counter((q.get("category_detail") or {}).get("year_sub") for q in wrong if q["category"] == CAT_Y)),
                  'two_way_rule_agrees': all(q.get('two_way_rule_category', q["category"]) == q["category"] for q in wrong),
                  "lenient_categories": dict(collections.Counter(q.get("lenient_category") for q in wrong))}
    if system in SESSION_ITEM_SYSTEMS:
        rl = [q for q in wrong if q["category"] == CAT_R]
        st = [s for q in rl for v, s in q["retrieval_diag"]["missing_value_status"].items()
              if v in (q.get("category_detail") or {}).get("missing_in_store", [])]
        S["wrong"]["retrieval_loss_value_status"] = dict(collections.Counter(st))
        S["wrong"]["retrieval_loss_q_any_cut_at_400"] = sum(
            1 for q in rl if any(s.startswith('session with the value retrieved') for s in q["retrieval_diag"]["missing_value_status"].values()))
    if MODE[system] == "unreadable":
        S["wrong"]["unreadable_lower_bound"] = dict(collections.Counter(q.get("unreadable_lower_bound") for q in wrong if q["category"] == CAT_U))
    if system == "mem0":
        S["wrong"]["retrieval_loss_q_memory_cut_at_300"] = sum(1 for q in wrong if q.get("mem0_missing_value_in_retrieved_but_cut_at_300"))
    if system == "timeline":
        S["wrong"]["write_loss_q_anchor_line_at_300_cap"] = sum(
            1 for q in wrong if q["category"] == CAT_W and any(d["anchor_line_at_300_cap"] for d in (q.get("timeline_diag") or {}).values()))
        S["wrong"]["write_loss_q_anchor_line_not_found"] = sum(
            1 for q in wrong if q["category"] == CAT_W and any(not d["anchor_line_found"] for d in (q.get("timeline_diag") or {}).values()))
    # -- comparison with earlier per-question labels (none on this volume)
    mine = collections.Counter(q.get("f_label") for q in wrong)
    comp = {"mine_f": dict(mine)}
    if earlier:
        fc = earlier.get("f_classes") or {}
        per = earlier.get("f_per_q") or {}
        mism = [{"qid": q["qid"], 'earlier': per.get(q["qid"]), "mine": q.get("f_label")} for q in wrong if per.get(q["qid"]) != q.get("f_label")]
        extra = [k for k in per if k not in {q["qid"] for q in wrong}]
        comp.update({'earlier_f': fc, 'earlier_n_wrong': (earlier.get("n") or 0) - (earlier.get("k") or 0), "per_q_mismatch": mism,
                     'earlier_labelled_but_not_wrong_here': extra, "agree": not mism and not extra and dict(mine) == fc})
    S['earlier_labels_compare'] = comp
    return S


def total_row(summ: dict, systems: list) -> dict:
    T = {"systems": systems, "n_wrong": 0, **{c: 0 for c in CATS}, "year_sub": collections.Counter(), "n_values": 0, "present": 0,
         "present_and_year": 0, "n_q": 0, "all_values_in_input": 0, "all_values_and_years_in_input": 0}
    for s in systems:
        S = summ[s]
        T["n_wrong"] += S["wrong"]["n"]
        for c in CATS:
            T[c] += S["wrong"][c]
        T["year_sub"].update(S["wrong"]["year_sub"])
        if S["write"]:
            T["n_values"] += S["write"]["n_values"]
            T["present"] += S["write"]["present"]
            T["present_and_year"] += S["write"]["present_and_year"]
        T["n_q"] += S["retrieval"]["n_q"]
        T["all_values_in_input"] += S["retrieval"]["all_values_in_input"]
        T["all_values_and_years_in_input"] += S["retrieval"]["all_values_and_years_in_input"]
    T["year_sub"] = dict(T["year_sub"])
    return T
