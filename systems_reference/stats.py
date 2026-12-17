# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""Paired comparisons of the system table at 104K, recomputed from the shipped rows (zero model calls).

    python -m systems_reference.stats [--root <package root>]

The statistics are those of the scorers that produced the published numbers: exact two-sided McNemar test on the
questions both rows answered, Holm correction over the systems of a comparison, and a bootstrap that resamples the 30
histories with replacement (10,000 resamples; the generator of each comparison is seeded with sha256 of
'20261001|<comparison key>', with the keys of the scorers, so the intervals are reproduced exactly).  Where a scorer's key
named the as-configured reading by an internal tag (the reference design against the timeline and Graphiti, whose main
reading it is), this module writes the key with 'as_configured' and draws the interval at the seed of the scorer's key,
given as an integer in SCORER_SEEDS.  A row counts as correct when the judge said
correct and the verdict was neither a judge fallback nor a reader error.  The verdict rules (difference beyond the 8.3-point
noise band with p < 0.05; inside the band when the whole 95% interval is) were pre-specified; their words are English
translations, one to one, of the words of the scorers.

``comparisons(root)`` returns every number of the system table and of the bullets below it: the reference design (QVF,
first and second read) minus each system's main reading with Holm-corrected p; the same against the neutral-prompt
re-reads; each system against the best question-blind rule and against Claude Haiku 4.5 on the full history; uncut
against as configured (seven systems); neutral prompt against main reading (twelve systems).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import math
import random
import statistics
import sys
from pathlib import Path

from .audit.steps import resolver
from .config import MAIN_READING

N_NOISE = 8.3                  # two runs of the same day, store and questions at 104K can differ by 8.3 points
ALPHA = 0.05                   # exact two-sided McNemar; also the threshold after the Holm correction
BOOT_B = 10000                 # resamples of the bootstrap over histories
BOOT_SEED = 20261001           # fixed seed; the generator of a comparison = first 16 hex digits of sha256(f"{BOOT_SEED}|{comparison key}")
V_QVF, V_SYS, V_TIE, V_UND = 'reference design higher', 'system higher', 'tie', 'not decidable'
H2_YES, H2_NONE = 'the cut lowered it: confirmed', 'no measurable effect'
V1_YES, V1_NONE, V_UND = 'the chat prompt lowered it', 'no measurable effect', 'not decidable'
V1_REVERSED = V_UND + ' (reversed: neutral prompt lower; the pre-specified rule has no class for this)'


def pct(k, n):
    return None if not n else 100.0 * k / n


def wilson(k: int, n: int, z: float = 1.96) -> list:
    """Wilson 95% interval in percentage points."""
    if not n:
        return [None, None]
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [100 * (c - h), 100 * (c + h)]


def mcnemar_exact(b: int, c: int) -> float:
    """Exact two-sided McNemar p for b and c discordant pairs: min(1, 2 P[Bin(b + c, 0.5) <= min(b, c)])."""
    n, k = b + c, min(b, c)
    return 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def holm(pvals: list) -> list:
    """Holm step-down correction; corrected p in the input order (monotone, capped at 1)."""
    m = len(pvals)
    order = sorted(range(m), key=lambda i: (pvals[i], i))
    out, run = [None] * m, 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (m - rank) * pvals[i]))
        out[i] = run
    return out


def seed_of(key: str) -> int:
    return int(hashlib.sha256(f"{BOOT_SEED}|{key}".encode("utf-8")).hexdigest()[:16], 16)


def cluster_boot_ci(by_uid: dict, key: str, B: int) -> list:
    """by_uid: history -> [(a, b)] (0 / 1 per question).  Resamples the histories B times with replacement; statistic = 100 sum(a - b) / sum(n);
    returns the order statistics int(0.025 B) and int(0.975 B)."""
    us = sorted(by_uid)
    G = len(us)
    if G < 2:
        return [None, None]
    d = [sum(a for a, _b in by_uid[u]) - sum(b for _a, b in by_uid[u]) for u in us]
    n = [len(by_uid[u]) for u in us]
    rng = random.Random(seed_of(key))
    idx = rng.choices(range(G), k=G * B)
    diffs = []
    for i in range(0, G * B, G):
        num = den = 0
        for j in idx[i:i + G]:
            num += d[j]
            den += n[j]
        diffs.append(100.0 * num / den)
    diffs.sort()
    return [diffs[int(0.025 * B)], diffs[min(B - 1, int(0.975 * B))]]


def cluster_boot_ci_at_seed(by_uid: dict, seed: int, B: int) -> list:
    """cluster_boot_ci with the generator seeded by an integer (the seed that seed_of gives for a key) in place of a key."""
    us = sorted(by_uid)
    G = len(us)
    if G < 2:
        return [None, None]
    d = [sum(a for a, _b in by_uid[u]) - sum(b for _a, b in by_uid[u]) for u in us]
    n = [len(by_uid[u]) for u in us]
    rng = random.Random(seed)
    idx = rng.choices(range(G), k=G * B)
    diffs = []
    for i in range(0, G * B, G):
        num = den = 0
        for j in idx[i:i + G]:
            num += d[j]
            den += n[j]
        diffs.append(100.0 * num / den)
    diffs.sort()
    return [diffs[int(0.025 * B)], diffs[min(B - 1, int(0.975 * B))]]


def paired(a: dict, b: dict, qids: list, uid_of: dict, key: str, B: int, want_ci: bool = True) -> dict:
    """Paired comparison: a, b map question id -> True / False / None (None = no verdict, left out).  diff = a - b in points;
    wins = a right and b wrong; losses = a wrong and b right."""
    q = [x for x in qids if a.get(x) is not None and b.get(x) is not None]
    n = len(q)
    ka, kb = sum(1 for x in q if a[x]), sum(1 for x in q if b[x])
    w = sum(1 for x in q if a[x] and not b[x])
    l_ = sum(1 for x in q if b[x] and not a[x])
    by = collections.defaultdict(list)
    for x in q:
        by[uid_of[x]].append((int(a[x]), int(b[x])))
    return {"n": n, "expected": len(qids), "k_a": ka, "k_b": kb, "acc_a": pct(ka, n), "acc_b": pct(kb, n),
            "diff": (100.0 * (ka - kb) / n if n else None), "wins": w, "losses": l_, "p": (mcnemar_exact(w, l_) if n else None),
            "cluster_ci": (cluster_boot_ci(by, key, B) if (want_ci and n) else [None, None]), "clusters": len(by), "boot_key": key}


def inside_band(ci: list) -> bool:
    return ci[0] is not None and ci[1] is not None and ci[0] >= -N_NOISE and ci[1] <= N_NOISE


def verdict_h1(P: dict) -> str:
    """Reference design minus system: the pre-specified rule, applied in its order."""
    if P["diff"] is None or P["p"] is None:
        return V_UND
    if P["diff"] > N_NOISE and P["p"] < ALPHA:
        return V_QVF
    if P["diff"] < -N_NOISE and P["p"] < ALPHA:
        return V_SYS
    if inside_band(P["cluster_ci"]):
        return V_TIE
    return V_UND


def verdict_h2(P: dict) -> str:
    """Uncut minus as configured: the pre-specified rule."""
    if P["diff"] is None or P["p"] is None:
        return V_UND
    if P["diff"] > N_NOISE and P["p"] < ALPHA:
        return H2_YES
    if inside_band(P["cluster_ci"]):
        return H2_NONE
    if P["diff"] < -N_NOISE and P["p"] < ALPHA:
        return V_UND + ' (reversed: uncut lower; the pre-specified rule has no class for this)'
    return V_UND


def verdict_all(verdicts: dict, holm_p: dict) -> dict:
    """All systems of a comparison: verdicts / holm_p map system -> value."""
    cnt = collections.Counter(verdicts.values())
    holm_ok = all(holm_p[x] is not None and holm_p[x] < ALPHA for x in verdicts)
    if cnt.get(V_SYS) or cnt.get(V_TIE):
        v = 'refuted'
    elif cnt.get(V_QVF) == len(verdicts) and holm_ok:
        v = 'confirmed'
    else:
        v = 'not decidable'
    return {"verdict": v, "n_systems": len(verdicts), "n_qvf_higher": cnt.get(V_QVF, 0), "n_system_higher": cnt.get(V_SYS, 0),
            "n_tie": cnt.get(V_TIE, 0), "n_undecided": cnt.get(V_UND, 0),
            "n_qvf_higher_and_holm_below_alpha": sum(1 for x in verdicts if verdicts[x] == V_QVF and holm_p[x] is not None and holm_p[x] < ALPHA),
            "holm_all_below_alpha": holm_ok, "holm_max": max((holm_p[x] for x in verdicts if holm_p[x] is not None), default=None),
            "system_higher": [x for x in verdicts if verdicts[x] == V_SYS], "tie": [x for x in verdicts if verdicts[x] == V_TIE],
            "undecided": [x for x in verdicts if verdicts[x] == V_UND]}


def verdict_neu1(P: dict) -> str:
    """Neutral prompt minus chat prompt: the pre-specified rule, applied in its order."""
    if P["diff"] is None or P["p"] is None:
        return V_UND
    if P["diff"] > N_NOISE and P["p"] < ALPHA:
        return V1_YES
    if inside_band(P["cluster_ci"]):
        return V1_NONE
    if P["diff"] < -N_NOISE and P["p"] < ALPHA:
        return V1_REVERSED
    return V_UND


NT7 = ("bm25", "lgstore", "txtai", "amem", "memorybank_style", "convmemory_v3", "hipporag2")
FIXED = tuple(x for x, (run, _r) in MAIN_READING.items() if run == "rerun")
REFS = {"Q_r1": "outputs/qvf/rows/qvf_104K_run1.jsonl", "Q_r2": "outputs/qvf/rows/qvf_104K_run2.jsonl",
        "F3": "outputs/readers/question_blind_rule3_104K.jsonl", "M1": "outputs/readers/haiku_full_history_104K.jsonl"}
# seed_of() of the scorers' keys of the four comparisons whose key named the as-configured reading by an internal tag
SCORER_SEEDS = {"H1|timeline|as_configured|Q_r1|all": 10656318189016195770,
                "H1|timeline|as_configured|Q_r2|all": 16795058255639938176,
                "H1|graphiti_kuzu|as_configured|Q_r1|all": 6176125363191582769,
                "H1|graphiti_kuzu|as_configured|Q_r2|all": 3464401181887286225}


def _by_history(a: dict, b: dict, qids: list, uid_of: dict) -> dict:
    """history -> [(a, b)] over the questions that both rows answered, as paired() builds them for its interval."""
    by = collections.defaultdict(list)
    for x in qids:
        if a.get(x) is not None and b.get(x) is not None:
            by[uid_of[x]].append((int(a[x]), int(b[x])))
    return by


def correct_map(path) -> dict:
    """question id -> True / False / None (no verdict).  Correct = judge said correct, no judge fallback, no reader error."""
    out = {}
    for ln in Path(path).read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        r = json.loads(ln)
        if r.get("reader_error") or r.get("answer") is None:
            out[r["question_id"]] = False
            continue
        jc = r.get("judge_correct")
        fb = bool(r.get("judge_fallback")) or str(r.get("judge_reason") or "").startswith("FALLBACK")
        out[r["question_id"]] = None if jc is None else (bool(jc) and not fb)
    return out


def comparisons(root=".", fallback=(), B=None) -> dict:
    P = resolver(root, fallback)
    B = B or BOOT_B
    refs = {k: correct_map(P(v)) for k, v in REFS.items()}
    qids = list(refs["Q_r1"])
    uid_of = {q: q.rsplit("_", 1)[0] for q in qids}
    systems = list(MAIN_READING)
    main = {x: correct_map(P(f"outputs/systems/{run}/{x}_{rd}.jsonl")) for x, (run, rd) in MAIN_READING.items()}
    cfg = {x: correct_map(P(f"outputs/systems/{MAIN_READING[x][0]}/{x}_as_configured.jsonl")) for x in NT7}
    neu = {x: correct_map(P(f"outputs/systems/{MAIN_READING[x][0]}/{x}_neutral_prompt.jsonl")) for x in systems if x != "letta_fs"}
    out = {"questions": len(qids)}

    def mv(x):
        return "main" if x in FIXED else ("nt" if x in NT7 else "as_configured")

    # reference design minus each system (main reading), Holm over the thirteen
    for rk in ("Q_r1", "Q_r2"):
        pr = {x: paired(refs[rk], main[x], qids, uid_of, f"H1|{x}|{mv(x)}|{rk}|all", B) for x in systems}
        for x in systems:
            if pr[x]["boot_key"] in SCORER_SEEDS:
                pr[x]["cluster_ci"] = cluster_boot_ci_at_seed(_by_history(refs[rk], main[x], qids, uid_of),
                                                              SCORER_SEEDS[pr[x]["boot_key"]], B)
        hp = holm([pr[x]["p"] for x in systems])
        verd = {x: verdict_h1(pr[x]) for x in systems}
        out[f"reference_minus_system_{rk}"] = {x: {"system_acc": pr[x]["acc_b"], "k": pr[x]["k_b"], "diff": pr[x]["diff"],
                                                   "wins": pr[x]["wins"], "losses": pr[x]["losses"], "p": pr[x]["p"], "holm_p": h,
                                                   "ci": pr[x]["cluster_ci"], "verdict": verd[x]} for x, h in zip(systems, hp)}
        out[f"all_{rk}"] = verdict_all(verd, dict(zip(systems, hp)))
    # reference design minus each neutral re-read, Holm over the twelve
    ns = list(neu)
    pr = {x: paired(refs["Q_r1"], neu[x], qids, uid_of, f"NEU2|{x}|Q_r1|all", B) for x in ns}
    hp = holm([pr[x]["p"] for x in ns])
    out["reference_minus_neutral_Q_r1"] = {x: {"neutral_acc": pr[x]["acc_b"], "diff": pr[x]["diff"], "p": pr[x]["p"], "holm_p": h}
                                           for x, h in zip(ns, hp)}
    out["reference_minus_neutral_Q_r1_holm_max"] = max(hp)
    # each system against the best question-blind rule (F3) and Claude Haiku 4.5 on the full history (M1)
    for rk in ("F3", "M1"):
        out[f"system_minus_{rk}"] = {}
        for x in systems:
            p = paired(main[x], refs[rk], qids, uid_of, f"DESC|{x}|{mv(x)}|{rk}|all", B, want_ci=False)
            out[f"system_minus_{rk}"][x] = {"k": p["k_a"], "k_ref": p["k_b"], "wins": p["wins"], "losses": p["losses"], "p": p["p"]}
        for x in ns:
            p = paired(neu[x], refs[rk], qids, uid_of, f"NEUdesc|{x}|{rk}|all", B, want_ci=False)
            out[f"system_minus_{rk}"][x + "|neutral"] = {"k": p["k_a"], "k_ref": p["k_b"], "wins": p["wins"], "losses": p["losses"], "p": p["p"]}
    # uncut minus as configured (seven systems; questions whose two readings rank differently would be left out: none here)
    h2 = {x: paired(main[x], cfg[x], qids, uid_of, f"H2|{x}|all", B) for x in NT7}
    out["uncut_minus_as_configured"] = {x: {"diff": h2[x]["diff"], "wins": h2[x]["wins"], "losses": h2[x]["losses"], "p": h2[x]["p"],
                                            "ci": h2[x]["cluster_ci"], "verdict": verdict_h2(h2[x])} for x in NT7}
    out["uncut_minus_as_configured_median"] = statistics.median(h2[x]["diff"] for x in NT7)
    # neutral prompt minus main reading (twelve systems)
    n1 = {x: paired(neu[x], main[x], qids, uid_of, f"NEU1|{x}|all", B) for x in ns}
    out["neutral_minus_main"] = {x: {"neutral_acc": n1[x]["acc_a"], "diff": n1[x]["diff"], "wins": n1[x]["wins"], "losses": n1[x]["losses"],
                                     "p": n1[x]["p"], "ci": n1[x]["cluster_ci"], "verdict": verdict_neu1(n1[x])} for x in ns}
    out["neutral_minus_main_median"] = statistics.median(n1[x]["diff"] for x in ns)
    out["neutral_minus_main_counts"] = dict(collections.Counter(verdict_neu1(n1[x]) for x in ns))
    return out


def _f(p):
    return f"{p:.1e}" if p is not None and p < 0.001 else (f"{p:.2g}" if p is not None else "-")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m systems_reference.stats")
    ap.add_argument("--root", default=".")
    ap.add_argument("--json", default="", help="also write every number to this new JSON file")
    ap.add_argument("--fallback-root", action="append", default=[], help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    c = comparisons(a.root, a.fallback_root)
    t = c["reference_minus_system_Q_r1"]
    print(f"{'system':<18}{'main %':>8}{'k':>5}{'ref - sys':>11}{'W/L':>8}{'Holm p':>10}{'neutral %':>11}")
    for x in sorted(t, key=lambda x: -t[x]["system_acc"]):
        nn = c["neutral_minus_main"].get(x, {}).get("neutral_acc")
        print(f"{x:<18}{t[x]['system_acc']:>8.1f}{t[x]['k']:>5}{t[x]['diff']:>+11.1f}{str(t[x]['wins']) + '/' + str(t[x]['losses']):>8}"
              f"{_f(t[x]['holm_p']):>10}{('%.1f' % nn) if nn is not None else 'not re-read':>11}")
    print(f"largest Holm p: first read {_f(c['all_Q_r1']['holm_max'])}, second read {_f(c['all_Q_r2']['holm_max'])}, "
          f"against the neutral re-reads {_f(c['reference_minus_neutral_Q_r1_holm_max'])}")
    u = c["uncut_minus_as_configured"]
    print("uncut - as configured: " + "; ".join(f"{x} {u[x]['diff']:+.1f} ({u[x]['wins']}/{u[x]['losses']}, {u[x]['verdict']})" for x in u)
          + f"; median {c['uncut_minus_as_configured_median']:+.1f}")
    n = c["neutral_minus_main"]
    best = max(n, key=lambda x: n[x]["diff"])
    print(f"neutral - main: median {c['neutral_minus_main_median']:+.1f}; largest {best} {n[best]['diff']:+.1f} "
          f"({n[best]['wins']}/{n[best]['losses']}, p = {_f(n[best]['p'])}, 95% interval [{n[best]['ci'][0]:+.1f}, {n[best]['ci'][1]:+.1f}]); "
          f"verdicts {c['neutral_minus_main_counts']}")
    if a.json:
        p = Path(a.json)
        if p.exists():
            raise SystemExit(f"refusing to overwrite {p}")
        p.write_text(json.dumps(c, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
