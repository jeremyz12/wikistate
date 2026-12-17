# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""Three-step rule, audit pipeline and the table of the thirteen systems.

The paper's audit table merges two audits: the seven systems of the rerun (Mem0, Engram, A-TMA-style, Letta-FS, BM25,
MemoryBank-style, ConvMemory v3) and the six systems that the rerun did not change (timeline, Graphiti, HippoRAG 2,
A-MEM, lgstore, txtai).  'main' takes every system at its main reading (MAIN_VARIANT, FIRST_RUN_MAIN_VARIANT: 'uncut' or
'as_configured'); 'as_configured' takes every system as configured.  ``audit_reading`` runs the pipeline of the
original audit on the shipped rows, reader inputs, store exports and corpus.
"""
from __future__ import annotations

import collections
import hashlib
import json
from pathlib import Path

from . import store_audit as OA

CAT_W, CAT_R, CAT_U, CAT_Y, CAT_D, CAT_X = OA.CAT_W, OA.CAT_R, OA.CAT_U, OA.CAT_Y, OA.CAT_D, OA.CAT_X
THREE_STEP_RULE = {
    "scope": "wrong answers only (correct is False in the question record)",
    "wide (main rule)": "readable store (the question record has a 'store' field): writing = a required value has store.present "
                        "false or store.year_ok false; else a value or a year missing from the reader input "
                        "(input.all_values_and_years false) = retrieval; else reading.  Unreadable store: the category "
                        "lost_at_reading = reading, every other = not_separable.",
    "narrow (check)": "only the values missing from the reader input or arriving without their year count; values and years "
                      "all in = reading.  Both versions are compared question by question.",
}
NT_SYSTEMS = ("bm25", "lgstore", "txtai", "amem", "memorybank_style", "convmemory_v3", "hipporag2")   # the seven session systems that have an uncut reading
DISK4 = ["mem0", "graphiti_kuzu", "hipporag2", "letta_fs"]
TIMELINE = ["timeline"]
REBUILT6 = ["amem", "bm25", "lgstore", "txtai", "memorybank_style", "convmemory_v3"]
UNREAD2 = ["engram_bt", "atma_style"]
STEP_GROUPS = [("disk4", 'persisted and readable, 4 systems (Mem0, Graphiti, HippoRAG 2, Letta-FS)', DISK4), ("timeline", 'timeline (store = reader input)', TIMELINE),
               ("rebuilt6", 'rebuilt from raw text, 6 systems (A-MEM, BM25, lgstore, txtai, MemoryBank-style, ConvMemory v3)', REBUILT6),
               ("unread2", 'Engram, A-TMA-style (store unreadable)', UNREAD2), ("all", 'total', DISK4 + TIMELINE + REBUILT6 + UNREAD2)]
STEPS = ['writing', 'retrieval', 'reading', 'not_separable']
# main reading of the seven systems of the rerun: 'uncut' or 'as_configured'
MAIN_VARIANT = {x: ("uncut" if x in ("bm25", "memorybank_style", "convmemory_v3") else "as_configured") for x in ("mem0", "engram_bt", "atma_style", "bm25", "memorybank_style", "convmemory_v3", "letta_fs")}
FIRST_RUN_MAIN_VARIANT = {"timeline": "as_configured", "graphiti_kuzu": "as_configured", "hipporag2": "uncut", "amem": "uncut", "lgstore": "uncut",
                          "txtai": "uncut"}
VARIANT_FILE = {"as_configured": "as_configured", "uncut": "uncut"}


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def step_wide(x: dict) -> str:
    if "store" not in x:
        return 'reading' if x["category"] == CAT_D else 'not_separable'
    st = x["store"]
    if any((not st[v]["present"]) or (not st[v]["year_ok"]) for v in x["required"]):
        return 'writing'
    if not x["input"]["all_values_and_years"]:
        return 'retrieval'
    return 'reading'


def step_narrow(x: dict) -> str:
    if "store" not in x:
        return 'reading' if x["category"] == CAT_D else 'not_separable'
    st, inp = x["store"], x["input"]
    if inp["all_values_and_years"]:
        return 'reading'
    rel_vals = set(inp["missing"]) | set(inp["values_without_year_nearby"])
    if any((not st[v]["present"]) or (not st[v]["year_ok"]) for v in rel_vals):
        return 'writing'
    return 'retrieval'


def tally(Q: dict, systems: list, fn, keep=None) -> dict:
    c, n = collections.Counter(), 0
    for s in systems:
        for x in Q.get(s, []):
            if x["correct"] is False and (keep is None or keep(x)):
                c[fn(x)] += 1
                n += 1
    out = {"n_wrong": n}
    for k in STEPS:
        out[k] = c.get(k, 0)
        out[k + "_pct"] = round(100 * c.get(k, 0) / n, 1) if n else None
    return out


def run_pipeline(*, systems, uids_by_sys, data, qmeta, rows_all, rows_scored, read_store, tolerant, earlier=None, H, alt_rows=None) -> dict:
    """systems: system list in table order; uids_by_sys: system -> histories; data: history -> volume entry;
    qmeta: question -> {uid, qtype, question, gold, slot}; rows_all: system -> every row with memtext_full
    (used to build the timeline store and the retrieval-view unions); rows_scored: system -> {question: row with judge_correct};
    read_store(system, history) -> store dict; tolerant: a failed store read makes the history unreadable instead of stopping;
    alt_rows (sensitivity only): system -> {question: row}, judged a second time; returned under alt_questions."""
    mm = OA.matcher_module()
    all_uids = list(dict.fromkeys(u for s in systems for u in uids_by_sys[s]))
    matchers = {u: OA.Matcher(data[u]) for u in all_uids}
    stores, store_meta, store_fail = {}, {}, {}
    for s in systems:
        stores[s], store_meta[s], store_fail[s] = {}, {}, {}
        for u in uids_by_sys[s]:
            if OA.MODE[s] == "unreadable":
                stores[s][u] = None
                continue
            try:
                r = read_store(s, u)
            except KeyboardInterrupt:
                raise
            except BaseException as ex:  # noqa: BLE001  a failed store read raises SystemExit
                if not tolerant:
                    raise
                stores[s][u] = None
                store_fail[s][u] = f"{type(ex).__name__}: {str(ex)[:300]}"
                continue
            stores[s][u] = r
            store_meta[s][u] = {k: v for k, v in r.items() if k not in ("items", "layers")}
            store_meta[s][u]["n_items"] = len(r["items"]) if r.get("items") is not None else None
            if r.get("items") is None:
                store_fail[s][u] = str(r.get("error") or 'store items are None')
        print(f"[audit] {s}: stores read ({OA.MODE[s]};{len(uids_by_sys[s])} histories, read failures {len(store_fail[s])})", flush=True)
    ver = H.verify()
    if not ver["unchanged"]:
        raise SystemExit(f"[audit] store files changed while they were read: {ver['changed'][:5]}")
    ctx = {"prefix400": {}, "sess_has": {}, "sess_dates_with_value": {}, "retr_union": {}, "timeline_lines": {}, "mem0_texts": {}}
    for u in all_uids:
        e, M = data[u], matchers[u]
        st_ = [OA.sess_text(x) for x in e["sessions"]]
        nst = [mm.norm(x) for x in st_]
        ctx["prefix400"][u] = [x[:400] for x in st_]
        ctx["sess_has"][u] = {v: {i for i, nt in enumerate(nst) if M.strict(v, nt)} for v in M.ch.values}
        ctx["sess_dates_with_value"][u] = {v: {e["sessions"][i]["date"] for i in ctx["sess_has"][u][v]} for v in M.ch.values}
        tl = (stores.get("timeline") or {}).get(u)
        if tl and tl.get("items") is not None:
            ctx["timeline_lines"][u] = tl["items"]
        m0 = (stores.get("mem0") or {}).get(u)
        if m0:
            ctx["mem0_texts"][u] = [it["t"] for it in m0["items"]]
    vrows_all, qrows_all, summ, alt_all = {}, {}, {}, {}
    for s in systems:
        uids = uids_by_sys[s]
        vrows = [] if OA.MODE[s] != "unreadable" else None
        vstat_by_uid = {}
        for u in uids:
            r = stores[s][u]
            if r is None or r.get("items") is None:
                vstat_by_uid[u] = None
                continue
            vr = OA.audit_values(s, u, matchers[u], r)
            vrows.extend(vr)
            vstat_by_uid[u] = {x["value"]: x for x in vr}
        ctx["retr_union"] = {}
        for u in uids:                      # union per history whose store is unreadable (on the recorded data equal to the union per system)
            if vstat_by_uid[u] is None:
                its = []
                for row in rows_all[s]:
                    if row.get("uid") == u and row.get("memtext_full"):
                        its.extend(OA.split_items(row["memtext_full"]))
                ctx["retr_union"][u] = [mm.norm(x) for x in dict.fromkeys(its)]
        rowmap = rows_scored[s]
        planned = [q for q in qmeta if qmeta[q]["uid"] in set(uids) and q in rowmap]
        qrows = [OA.audit_question(s, rowmap[q], qmeta[q], matchers[qmeta[q]["uid"]], vstat_by_uid.get(qmeta[q]["uid"]), ctx) for q in planned]
        vrows_all[s], qrows_all[s] = vrows, qrows
        alt = (alt_rows or {}).get(s) or {}
        alt_all[s] = [OA.audit_question(s, alt[q], qmeta[q], matchers[qmeta[q]["uid"]], vstat_by_uid.get(qmeta[q]["uid"]), ctx)
                      for q in qmeta if q in alt and qmeta[q]["uid"] in set(uids)]
        summ[s] = OA.summarize(s, vrows, qrows, (earlier or {}).get("systems", {}).get(s) if earlier else None)
        if s == "mem0":
            ev = collections.Counter()
            ok_u = [u for u in uids if u in store_meta["mem0"] and "ops" in store_meta["mem0"][u]]
            for u in ok_u:
                ev.update(store_meta["mem0"][u]["ops"]["history_events"])
            summ[s]["write"]["history_events_total"] = dict(ev)
            summ[s]["write"]["history_is_deleted_total"] = sum(store_meta["mem0"][u]["ops"]["history_is_deleted"] for u in ok_u)
        rr = [rowmap[q] for q in planned]
        summ[s]["retrieval"]["memories_n_distinct"] = sorted({r.get("memories_n") for r in rr}, key=lambda x: (x is None, x))
        summ[s]["retrieval"]["reader_items_per_q_distinct"] = sorted({len(OA.split_items(r.get("memtext_full") or "")) for r in rr
                                                                        if r.get("memtext_kind") == "memories_slot"})
    totals = {k: OA.total_row(summ, [s for s in v if s in systems]) for k, v in OA.GROUPS.items()}
    occ = {u: {v: len(ctx["sess_has"][u][v]) for v in matchers[u].ch.values} for u in all_uids}
    beyond400 = [f"{u}:{v}" for u in all_uids for v in matchers[u].ch.values
                 if not any(matchers[u].strict(v, mm.norm(ctx["prefix400"][u][i])) for i in ctx["sess_has"][u][v])]
    for s in systems:                       # the three-step rule is written into every question record
        for x in qrows_all[s] + alt_all[s]:
            if x["correct"] is False:
                x["step"], x["step_narrow"] = step_wide(x), step_narrow(x)
    return {"stores": stores, "store_meta": store_meta, "store_fail": store_fail, "hash_check": ver, "values": vrows_all, "questions": qrows_all,
            "alt_questions": alt_all, "summary": summ, "totals": totals, "occ": occ, "beyond400": beyond400,
            "n_chain_values": sum(len(m.ch.values) for m in matchers.values()),
            "n_chain_values_in_no_session_text": sum(1 for u in occ for v in occ[u] if occ[u][v] == 0)}


def three_step(Q: dict, systems: list) -> dict:
    per = {s: {"label": OA.LABEL[s], "mode": OA.MODE[s], "wide": tally(Q, [s], step_wide), "narrow": tally(Q, [s], step_narrow),
               "audit_5cat": dict(collections.Counter(x["category"] for x in Q[s] if x["correct"] is False)),
               "cross_5cat_to_3step": {f"{c} -> {t}": n for (c, t), n in sorted(collections.Counter(
                   (x["category"], step_wide(x)) for x in Q[s] if x["correct"] is False).items())}} for s in systems}
    grp = {}
    for key, label, ss in STEP_GROUPS:
        ss2 = [s for s in ss if s in systems]
        grp[key] = {"label": label, "systems": ss2, "wide": tally(Q, ss2, step_wide), "narrow": tally(Q, ss2, step_narrow)}
    diffs = [{"system": s, "qid": x["qid"], "wide": step_wide(x), "narrow": step_narrow(x), "category": x["category"]}
             for s in systems for x in Q[s] if x["correct"] is False and step_wide(x) != step_narrow(x)]
    per_q = [{"system": s, "qid": x["qid"], "qtype": x["qtype"], "audit_category": x["category"], "step": step_wide(x)}
             for s in systems for x in Q[s] if x["correct"] is False]
    return {"per_system": per, "groups": grp, "wide_vs_narrow_diffs": diffs, "per_question": per_q}


def join_rows(uid: str, qids: list, unit_rows: list, merged_rows: list, judge_rows: list) -> dict:
    """Unit rows (memtext_full) + merged rows (answer / reader error) + judge rows (same question, same answer sha256) -> audit rows."""
    ur, mr = {}, {}
    for r in unit_rows:
        if r.get("question_id") in qids:
            ur[r["question_id"]] = r                      # several rows of one question: the last one counts
    for r in merged_rows:
        if r.get("qid") in qids:
            mr[r["qid"]] = r
    jd = {}
    for j in judge_rows:
        if j.get("error") is None:
            jd[(j.get("qid"), j.get("answer_sha256"))] = j
    out = {"rows_all": [], "scored": {}, "flags": {}, "problems": []}
    for q in qids:
        r, m = ur.get(q), mr.get(q)
        if r is None or m is None:
            out["problems"].append(f"{q}: missing{' unit row' if r is None else ''}{' merged row' if m is None else ''}")
            continue
        base = {"question_id": q, "uid": uid, "memtext_full": r.get("memtext_full"), "memtext_kind": r.get("memtext_kind"),
                "memories_n": r.get("memories_n"), "answer": r.get("answer"), "judge_correct": None}
        out["rows_all"].append(base)
        if m.get("error") or m.get("answer") is None:
            out["scored"][q] = {**base, "judge_correct": False}
            out["flags"][q] = {"reader_error": True, "fallback": False, "judge_model": None}
            continue
        if sha256_text(str(r.get("answer"))) != sha256_text(str(m["answer"])):
            out["problems"].append(f"{q}: unit row and merged row differ in the answer (left out of the split)")
            continue
        j = jd.get((q, sha256_text(str(m["answer"]))))
        if j is None or j.get("judge_correct") is None:
            out["flags"][q] = {"unjudged": True}
            continue
        out["scored"][q] = {**base, "judge_correct": bool(j["judge_correct"])}
        out["flags"][q] = {"reader_error": False, "fallback": bool(j.get("fallback")), "judge_model": j.get("judge_model")}
    return out


# ------------------------------------------------------------------------------------------------------------------ shipped data
def sources(reading: str) -> dict:
    """system -> (run, variant) of the audit table for a reading ('main' or 'as_configured')."""
    out = {}
    for s in OA.SYSTEMS:
        if s in MAIN_VARIANT:
            out[s] = ("rerun", MAIN_VARIANT[s] if reading == "main" else "as_configured")
        else:
            out[s] = ("first_run", FIRST_RUN_MAIN_VARIANT[s] if reading == "main" else "as_configured")
    return out


def _jl(p) -> list:
    return [json.loads(ln) for ln in Path(p).read_text(encoding="utf-8").splitlines() if ln.strip()]


def input_text(row: dict):
    """Reader input of a shipped input row (the MEMORIES block, or the full agent input of Letta-FS)."""
    for k in ("memtext", "memtext_full", "reader_input"):
        if isinstance(row.get(k), str):
            return row[k]
    return None


def resolver(root, fallback=()):
    """rel path -> the first existing file under root, then under each fallback root (for a package assembled in parts)."""
    roots = [Path(root)] + [Path(r) for r in fallback]

    def P(rel: str) -> Path:
        for r in roots:
            if (r / rel).exists():
                return r / rel
        return roots[0] / rel
    return P


def find_inputs(P, run: str, system: str, variant: str):
    """The shipped reader-input file of a system line (also accepts '<system>_main.jsonl' for the main reading of the rerun)."""
    names = [f"{system}_{VARIANT_FILE[variant]}.jsonl"]
    if run == "rerun" and MAIN_VARIANT.get(system) == variant:
        names.append(f"{system}_main.jsonl")
    for n in names:
        p = P(f"outputs/systems/inputs/{run}/{n}")
        if p.exists():
            return p
    return None


def shipped_join_inputs(rows: list, inputs: list, system: str) -> tuple:
    """Shipped rows + reader inputs -> (unit rows, merged rows, judge rows) in the shapes that join_rows reads."""
    by_q = {r["question_id"]: r for r in inputs}
    unit, merged, judged = [], [], []
    kind = "full_reader_input" if system == "letta_fs" else "memories_slot"
    for r in rows:
        q = r["question_id"]
        mt = input_text(by_q[q]) if q in by_q else None
        unit.append({"question_id": q, "memtext_full": mt, "memtext_kind": (by_q.get(q) or {}).get("memtext_kind") or kind,
                     "memories_n": r.get("memories_n"), "answer": r.get("answer")})
        merged.append({"qid": q, "answer": r.get("answer"), "error": r.get("reader_error") or None})
        judged.append({"qid": q, "answer_sha256": sha256_text(str(r.get("answer"))), "judge_correct": r.get("judge_correct"),
                       "fallback": r.get("judge_fallback"), "judge_model": r.get("judge_model"), "error": None})
    return unit, merged, judged


def audit_reading(root, reading: str, systems=None, fallback=()) -> dict:
    """Runs the original pipeline on the shipped files of the package at root.  Returns the pipeline result, the three-step
    tables and the problems found while joining rows and inputs."""
    P = resolver(root, fallback)
    corpus = {e["uid"]: e for e in json.loads(P("data/reference/corpus_104K.json").read_text(encoding="utf-8"))}
    qmeta = {}
    for q in _jl(P("data/reference/questions_104K.jsonl")):
        qmeta[q["qid"]] = {"qid": q["qid"], "uid": q["uid"], "qtype": q["qtype"], "question": q["question"], "gold": q["gold"],
                           "slot": corpus[q["uid"]]["slot"]}
    src = sources(reading)
    systems = [s for s in OA.SYSTEMS if not systems or s in systems]
    rows_all, rows_scored, uids_by_sys, problems, used = {}, {}, {}, [], {}
    for s in systems:
        run, variant = src[s]
        rel = f"outputs/systems/{run}/{s}_{VARIANT_FILE[variant]}.jsonl"
        rp = P(rel)
        ip = find_inputs(P, run, s, variant)
        used[s] = {"run": run, "variant": variant, "rows": rel,
                   "inputs": f"outputs/systems/inputs/{run}/{ip.name}" if ip else None}
        rows = _jl(rp)
        inputs = _jl(ip) if ip else []
        if ip is None:
            problems.append(f"{s}: no reader-input file")
        rows_all[s], rows_scored[s], uids_by_sys[s] = [], {}, []
        for u in dict.fromkeys(r["uid"] for r in rows):
            ur, mr, jr = shipped_join_inputs([r for r in rows if r["uid"] == u], [x for x in inputs if x.get("uid") == u], s)
            j = join_rows(u, [r["question_id"] for r in rows if r["uid"] == u], ur, mr, jr)
            problems += [f"{s} {x}" for x in j["problems"]]
            rows_all[s] += j["rows_all"]
            rows_scored[s].update(j["scored"])
            uids_by_sys[s].append(u)
    stores_root = P("outputs/systems/stores/index.json").parent

    def read_store(s, u):
        mode = OA.MODE[s]
        if mode == "persisted":
            return OA.load_export(s, u, corpus[u], stores_root)
        if mode == "reader_input":
            return OA.rebuild_timeline(u, rows_all[s], corpus[u])
        return OA.rebuild_verbatim(corpus[u])
    R = run_pipeline(systems=systems, uids_by_sys=uids_by_sys, data=corpus, qmeta=qmeta, rows_all=rows_all,
                     rows_scored=rows_scored, read_store=read_store, tolerant=True, earlier=None, H=OA.NoStoreFiles())
    T3 = three_step(R["questions"], systems)
    return {"reading": reading, "sources": used, "problems": problems, "pipeline": R, "three_step": T3}


def per_system_rows(T3: dict, systems) -> list:
    """[(system, n_wrong, writing, retrieval, reading, not separable)] and the total row."""
    out = []
    for s in systems:
        w = T3["per_system"][s]["wide"]
        out.append((s, w["n_wrong"]) + tuple(w[k] for k in STEPS))
    tot = ("total", sum(r[1] for r in out)) + tuple(sum(r[2 + i] for r in out) for i in range(len(STEPS)))
    return out + [tot]
