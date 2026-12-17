# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""python -m systems_reference.audit --reading main|as_configured [--check] [--root <package root>]

Runs the store audit on the shipped rows, reader inputs, store exports and corpus (zero model calls, no network) and
prints, per system, the wrong answers and the step at which each was lost (writing, retrieval, reading, not separable),
then the total.  --check compares every wrong answer with outputs/systems/audit/steps_<reading>.jsonl and exits 1 on a
difference.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import steps as ST


def _expected(path: Path) -> dict:
    out = {}
    for ln in path.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            r = json.loads(ln)
            q = r.get("question_id") or r.get("qid")
            out[(r["system"], q)] = {"step": r.get("step") or r.get("audit_step"), "audit_category": r.get("audit_category")}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m systems_reference.audit")
    ap.add_argument("--reading", choices=["main", "as_configured"], default="main")
    ap.add_argument("--root", default=".", help="package root (holds data/ and outputs/)")
    ap.add_argument("--systems", default="", help="comma-separated subset (default: all thirteen)")
    ap.add_argument("--check", action="store_true", help="compare with outputs/systems/audit/steps_<reading>.jsonl")
    ap.add_argument("--json", default="", help="also write the per-answer steps to this new JSON-lines file")
    ap.add_argument("--fallback-root", action="append", default=[], help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    root = Path(a.root)
    want = [x for x in a.systems.split(",") if x]
    res = ST.audit_reading(root, a.reading, want or None, fallback=a.fallback_root)
    T3 = res["three_step"]
    systems = [s for s in ST.OA.SYSTEMS if s in T3["per_system"]]
    print(f"store audit, reading '{a.reading}' (wrong answers and the step at which a needed value was lost)")
    print(f"{'system':<18}{'run':<11}{'reading':<15}{'wrong':>6}" + "".join(f"{k:>15}" for k in ST.STEPS))
    for row in ST.per_system_rows(T3, systems):
        s = row[0]
        src = res["sources"].get(s, {})
        print(f"{s:<18}{src.get('run', ''):<11}{ST.VARIANT_FILE.get(src.get('variant'), ''):<15}{row[1]:>6}"
              + "".join(f"{x:>15}" for x in row[2:]))
    if res["problems"]:
        print(f"problems while joining rows and inputs: {len(res['problems'])}; first: {res['problems'][:5]}")
    got = {(x["system"], x["qid"]): {"step": x["step"], "audit_category": x["audit_category"]} for x in T3["per_question"]}
    if a.json:
        p = Path(a.json)
        if p.exists():
            raise SystemExit(f"refusing to overwrite {p}")
        with open(p, "w", encoding="utf-8") as fh:
            for x in T3["per_question"]:
                fh.write(json.dumps({"system": x["system"], "run": res["sources"][x["system"]]["run"],
                                     "reading": ST.VARIANT_FILE[res["sources"][x["system"]]["variant"]], "question_id": x["qid"],
                                     "audit_category": x["audit_category"], "step": x["step"]}, ensure_ascii=False) + "\n")
    if not a.check:
        return 0
    exp_p = ST.resolver(root, a.fallback_root)(f"outputs/systems/audit/steps_{a.reading}.jsonl")
    exp = _expected(exp_p)
    if want:
        exp = {k: v for k, v in exp.items() if k[0] in want}
    diff = sorted(set(exp) ^ set(got))
    diff += sorted(k for k in set(exp) & set(got) if exp[k]["step"] != got[k]["step"]
                   or (exp[k]["audit_category"] is not None and exp[k]["audit_category"] != got[k]["audit_category"]))
    print(f"check against {exp_p.as_posix()}: {len(got)} wrong answers recomputed, {len(exp)} expected, {len(diff)} differ")
    for k in diff[:20]:
        print("  differs:", k, exp.get(k), got.get(k))
    return 0 if not diff and not res["problems"] else 1


if __name__ == "__main__":
    sys.exit(main())
