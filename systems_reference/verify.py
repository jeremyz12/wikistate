# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""Zero-cost checks of the shipped reader inputs, rows and store exports of the thirteen systems (no model, no network).

    python -m systems_reference.verify [--root <package root>] [--only name,name] [--no-audit]

  inputs_match_rows           every reader-input file has one record per row of its row file, in the same order, with the
                              same question, history, item count and character count; memtext_sha256 recomputes in
                              every record (in the two Engram records marked 'masked', which index.json counts, it is
                              the hash of the masked text)
  uncut_items_are_sessions    every item of an uncut reading is '- ' + the session text of a session of the history
                              (ConvMemory v3: before its validity note)
  as_configured_cuts_uncut    where a run has both readings, the as-configured items are the uncut items cut to 400
                              characters, in the same ranking (ConvMemory v3: the note follows the cut text)
  engram_rerun_is_fix_text    the Engram rerun inputs equal fix_text() of the first-run inputs
  mem0_rerun_first_ten        the ten Mem0 items of the rerun are the first ten of the first run's twenty
  convmemory_notes_only       the ConvMemory v3 rerun items equal the first-run items once the validity notes are removed
  bm25_recomputed             BM25 rebuilt from the corpus gives the shipped items of both runs and readings (needs
                              rank-bm25 0.2.2 and numpy; when they are missing the check is skipped and printed as
                              'skip')
  letta_tools_recomputed      every tool result in the Letta-FS reader inputs is recomputed with FsTools on files
                              written by materialize() from the corpus
  audit_reproduced            the store audit of both readings gives outputs/systems/audit/steps_<reading>.jsonl
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

from .adapters.convmemory_v3 import split_note, strip_note
from .adapters.engram import fix_text
from .audit import steps as ST
from .audit.store_audit import split_items
from .common import sess_text, sess_text_undated
from .readers import NO_MEM, memtext_of, sorted_sessions

UNCUT_PAIRS = {"first_run": ("amem", "bm25", "convmemory_v3", "hipporag2", "lgstore", "memorybank_style", "txtai"),
               "rerun": ("bm25", "convmemory_v3", "memorybank_style")}
CUT = 400


def _jl(p) -> list:
    return [json.loads(ln) for ln in Path(p).read_text(encoding="utf-8").splitlines() if ln.strip()]


def _sha(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


class Ctx:
    def __init__(self, root, fallback=()):
        self.P = ST.resolver(root, fallback)
        self.corpus = {e["uid"]: e for e in json.loads(self.P("data/reference/corpus_104K.json").read_text(encoding="utf-8"))}
        self._inputs = {}

    def inputs(self, run, name):
        k = (run, name)
        if k not in self._inputs:
            p = self.P(f"outputs/systems/inputs/{run}/{name}.jsonl")
            self._inputs[k] = {r["question_id"]: r for r in _jl(p)} if p.exists() else None
        return self._inputs[k]

    def items(self, row) -> list:
        """The items of a MEMORIES block without their '- ' prefix (audit.store_audit.split_items)."""
        mt = row["memtext"]
        return [] if mt == NO_MEM else split_items(mt)

    def session_texts(self, uid) -> set:
        e = self.corpus[uid]
        return {sess_text(s) for s in e["sessions"]} | {sess_text_undated(s) for s in e["sessions"]}


def check_inputs_match_rows(c: Ctx) -> dict:
    out = {"files": 0, "records": 0, "masked": 0, "problems": []}
    index = json.loads(c.P("outputs/systems/inputs/index.json").read_text(encoding="utf-8"))
    listed_masked = sum(e.get("records_masked", 0) for e in index["files"])
    for p in sorted(c.P("outputs/systems/inputs/index.json").parent.rglob("*.jsonl")):
        run = p.parent.name
        rows_p = c.P(f"outputs/systems/{run}/{p.name}")
        ins, rows = _jl(p), _jl(rows_p) if rows_p.exists() else None
        out["files"] += 1
        if rows is None:
            out["problems"].append(f"{run}/{p.name}: no row file")
            continue
        if [r["question_id"] for r in ins] != [r["question_id"] for r in rows]:
            out["problems"].append(f"{run}/{p.name}: question ids or order differ")
            continue
        for i, r in zip(ins, rows):
            out["records"] += 1
            bad = [k for k in ("uid", "memtext_chars", "memories_n") if k in r and i.get(k) != r.get(k)]
            if len(i["memtext"]) != i["memtext_chars"]:
                bad.append("memtext_chars")
            if i.get("masked"):
                out["masked"] += 1        # its hash is that of the masked text (docs/DATASHEET.md, section 7.4)
            if _sha(i["memtext"]) != i["memtext_sha256"]:
                bad.append("memtext_sha256")
            if bad:
                out["problems"].append(f"{run}/{p.name} {i['question_id']}: {bad}")
    out["ok"] = not out["problems"] and out["files"] > 0 and out["masked"] == listed_masked
    return out


def check_uncut_sessions(c: Ctx) -> dict:
    out = {"items": 0, "problems": []}
    for run, systems in UNCUT_PAIRS.items():
        for s in systems:
            ins = c.inputs(run, f"{s}_uncut")
            if ins is None:
                out["problems"].append(f"{run}/{s}_uncut: missing")
                continue
            for q, r in ins.items():
                st = c.session_texts(r["uid"])
                for it in c.items(r):
                    out["items"] += 1
                    x = strip_note(it) if s == "convmemory_v3" else it
                    if x not in st:
                        out["problems"].append(f"{run}/{s} {q}: an item is not a session text of the history")
                        break
    out["ok"] = not out["problems"] and out["items"] > 0
    return out


def check_as_configured_cuts_uncut(c: Ctx) -> dict:
    out = {"questions": 0, "problems": []}
    for run, systems in UNCUT_PAIRS.items():
        for s in systems:
            cfg, nt = c.inputs(run, f"{s}_as_configured"), c.inputs(run, f"{s}_uncut")
            if cfg is None or nt is None:
                out["problems"].append(f"{run}/{s}: a reading is missing")
                continue
            for q, r in nt.items():
                out["questions"] += 1
                a, b = c.items(cfg[q]), c.items(r)
                if s == "convmemory_v3":
                    want = [strip_note(x)[:CUT] + x[len(strip_note(x)):] for x in b]
                else:
                    want = [x[:CUT] for x in b]
                if a != want:
                    out["problems"].append(f"{run}/{s} {q}: as-configured items are not the uncut items cut to {CUT}")
    out["ok"] = not out["problems"] and out["questions"] > 0
    return out


def check_engram(c: Ctx) -> dict:
    first, rerun = c.inputs("first_run", "engram_bt_as_configured"), c.inputs("rerun", "engram_bt_as_configured")
    out = {"questions": 0, "replaced": 0, "problems": []}
    for q, r in (rerun or {}).items():
        out["questions"] += 1
        fixed, n = fix_text(first[q]["memtext"])
        out["replaced"] += n
        if fixed != r["memtext"]:
            out["problems"].append(q)
    out["ok"] = bool(rerun) and bool(first) and not out["problems"]
    return out


def check_mem0(c: Ctx) -> dict:
    first, rerun = c.inputs("first_run", "mem0_as_configured"), c.inputs("rerun", "mem0_as_configured")
    out = {"questions": 0, "first_ten": 0, "not_first_ten": []}
    for q, r in (rerun or {}).items():
        out["questions"] += 1
        a = r["memtext"].split("\n")
        b = first[q]["memtext"].split("\n")
        if a == b[:len(a)] and len(a) == 10:
            out["first_ten"] += 1
        else:
            out["not_first_ten"].append(q)
    out["ok"] = out["questions"] > 0 and out["first_ten"] == out["questions"]
    return out


def check_convmemory(c: Ctx) -> dict:
    out = {"questions": 0, "problems": [], "notes": {}}
    for reading in ("as_configured", "uncut"):
        first, rerun = c.inputs("first_run", f"convmemory_v3_{reading}"), c.inputs("rerun", f"convmemory_v3_{reading}")
        for q, r in (rerun or {}).items():
            out["questions"] += 1
            a, b = c.items(r), c.items(first[q])
            if [strip_note(x) for x in a] != [strip_note(x) for x in b]:
                out["problems"].append(f"{reading} {q}")
            for x in a:
                st = split_note(x)["status"]
                out["notes"][st] = out["notes"].get(st, 0) + 1
            if any(split_note(x)["status"] for x in b):
                out["problems"].append(f"{reading} {q}: a first-run note is not empty")
    out["ok"] = out["questions"] > 0 and not out["problems"]
    return out


def check_bm25(c: Ctx) -> dict:
    try:
        import numpy  # noqa: F401
        import rank_bm25  # noqa: F401
    except ImportError:
        return {"ok": True, "skipped": "rank-bm25 or numpy is not installed"}
    from .adapters.bm25 import Bm25System
    from .readers import memories_text
    out = {"questions": 0, "problems": []}
    lines = {("first_run", "as_configured"): ("ingest", "search", memories_text), ("first_run", "uncut"): ("ingest", "search_uncut", memories_text),
             ("rerun", "as_configured"): ("ingest_alnum", "search_alnum", memtext_of),
             ("rerun", "uncut"): ("ingest_alnum", "search_alnum_uncut", memtext_of)}
    for (run, reading), (ing, srch, join) in lines.items():
        ins = c.inputs(run, f"bm25_{reading}")
        if ins is None:
            out["problems"].append(f"{run}/{reading}: missing")
            continue
        by_uid = {}
        for q, r in ins.items():
            by_uid.setdefault(r["uid"], []).append(r)
        for uid, rs in by_uid.items():
            sysm = Bm25System()
            getattr(sysm, ing)(uid, sorted_sessions(c.corpus[uid]))
            qs = {q["qid"]: q for q in _jl(c.P("data/reference/questions_104K.jsonl")) if q["uid"] == uid}
            for r in rs:
                out["questions"] += 1
                got = join(getattr(sysm, srch)(uid, qs[r["question_id"]]["question"]))
                if got != r["memtext"]:
                    out["problems"].append(f"{run}/{reading} {r['question_id']}")
    out["ok"] = out["questions"] > 0 and not out["problems"]
    return out


_TOOL_SPLIT = re.compile(r"(?m)^\[tool_result\] ")


def _turns(full: str) -> list:
    """(role, text) of a Letta-FS reader input (content_text of each message, joined with '<role>' headers)."""
    parts = re.split(r"(?:^|\n\n)<(user|assistant)>\n", full)
    if len(parts) < 3:
        return [("user", full)]
    return list(zip(parts[1::2], parts[2::2]))


def check_letta(c: Ctx) -> dict:
    from .adapters.letta_fs import LETTA_FINAL_NOTE, FsTools, materialize
    out = {"questions": 0, "tool_results": 0, "equal": 0, "final_notes": 0, "problems": []}
    with tempfile.TemporaryDirectory() as td:
        made = {}
        for run in ("first_run", "rerun"):
            ins = c.inputs(run, "letta_fs_as_configured") or {}
            for q, r in ins.items():
                out["questions"] += 1
                uid = r["uid"]
                if uid not in made:
                    made[uid] = materialize(uid, sorted_sessions(c.corpus[uid]), Path(td))
                tools = FsTools(made[uid])
                turns = _turns(r["memtext"])
                pending = []
                for role, text in turns:
                    if role == "assistant":
                        pending = [json.loads(m) for m in re.findall(r"(?m)^\[tool_use\] (.*)$", text)]
                    elif pending:
                        body = text
                        if body.endswith("\n" + LETTA_FINAL_NOTE):
                            body = body[:-len(LETTA_FINAL_NOTE) - 1]
                            out["final_notes"] += 1
                        res = _TOOL_SPLIT.split(body)[1:]
                        for inp, got in zip(pending, res):
                            if inp == {}:
                                want = tools.list_files()
                            elif "pattern" in inp:
                                want = tools.grep_files(str(inp.get("pattern", "")))
                            elif "name" in inp:
                                want = tools.read_file(str(inp.get("name", "")))
                            else:
                                continue
                            out["tool_results"] += 1
                            if got.rstrip("\n") == want[:20000].rstrip("\n"):
                                out["equal"] += 1
                            else:
                                out["problems"].append(f"{run} {q}: a tool result differs")
                        pending = []
    out["ok"] = out["questions"] > 0 and out["tool_results"] > 0 and out["equal"] == out["tool_results"]
    out["problems"] = out["problems"][:20]
    return out


def check_audit(c: Ctx, root, fallback) -> dict:
    out = {}
    for reading in ("main", "as_configured"):
        res = ST.audit_reading(root, reading, fallback=fallback)
        got = {(x["system"], x["qid"]): (x["step"], x["audit_category"]) for x in res["three_step"]["per_question"]}
        exp = {(r["system"], r["question_id"]): (r["step"], r["audit_category"])
               for r in _jl(c.P(f"outputs/systems/audit/steps_{reading}.jsonl"))}
        rows = ST.per_system_rows(res["three_step"], [s for s in ST.OA.SYSTEMS if s in res["three_step"]["per_system"]])
        out[reading] = {"wrong": len(got), "expected": len(exp), "differ": len(set(got.items()) ^ set(exp.items())),
                        "total_row": list(rows[-1][1:]), "join_problems": len(res["problems"])}
    out["ok"] = all(v["differ"] == 0 and v["wrong"] == v["expected"] and v["join_problems"] == 0 for v in out.values())
    return out


CHECKS = {"inputs_match_rows": check_inputs_match_rows, "uncut_items_are_sessions": check_uncut_sessions,
          "as_configured_cuts_uncut": check_as_configured_cuts_uncut, "engram_rerun_is_fix_text": check_engram,
          "mem0_rerun_first_ten": check_mem0, "convmemory_notes_only": check_convmemory, "bm25_recomputed": check_bm25,
          "letta_tools_recomputed": check_letta}


def run(root=".", only=None, audit=True, fallback=()) -> dict:
    c = Ctx(root, fallback)
    rep = {}
    for name, fn in CHECKS.items():
        if only and name not in only:
            continue
        rep[name] = fn(c)
    if audit and (not only or "audit_reproduced" in only):
        rep["audit_reproduced"] = check_audit(c, root, fallback)
    return rep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m systems_reference.verify")
    ap.add_argument("--root", default=".")
    ap.add_argument("--only", default="")
    ap.add_argument("--no-audit", action="store_true")
    ap.add_argument("--fallback-root", action="append", default=[], help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    rep = run(a.root, [x for x in a.only.split(",") if x], not a.no_audit, a.fallback_root)
    for name, r in rep.items():
        detail = {k: v for k, v in r.items() if k not in ("ok", "problems") and not isinstance(v, (dict, list))}
        status = "skip" if r.get("skipped") else ("ok " if r["ok"] else "FAIL")
        print(f"{status} {name:<28} {json.dumps(detail)}"
              + (f"  problems: {r['problems'][:3]}" if r.get("problems") else ""))
    return 0 if all(r["ok"] for r in rep.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
