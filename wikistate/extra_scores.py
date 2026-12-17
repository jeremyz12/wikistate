# -*- coding: utf-8 -*-
"""Further scores of the shipped per-question rows (no model call, no network, no key).

    python -m wikistate.extra_scores            # print RESULTS_extra.md to standard output
    python -m wikistate.extra_scores --write    # write RESULTS_extra.md in the package root
    python -m wikistate.extra_scores --check    # exit 1 if RESULTS_extra.md differs from what this module writes

Every score is computed from the row files of ``wikistate/results_table.py`` (``row_files``), under the two scorings
of ``RESULTS.md`` where both exist: the archived judge (``judge_correct`` of the row, not a judge fallback, not a
reader error) and the deterministic scorer (``wikistate/match.py``). Five scores:

1. accuracy on the off-prior questions: the questions on which the fixed answer of their type is wrong. The fixed
   answers are those of the answer priors of ``RESULTS.md`` and ``docs/DATASHEET.md`` (section 6.5): for
   ``change_count`` and ``count_before`` the most frequent gold of the type among the questions of the same set
   (the first line of the priors table of ``RESULTS.md``); for ``longest_tenure`` the first value of the chain;
   ``first_vs_last`` has no fixed answer, so every question of the type is off-prior. The value-on-date questions
   have no fixed answer of their type and are not scored here.
2. accuracy on the precision-safe questions: those whose gold has no other possible value when every start date
   that Wikidata gives only to the year or the month (``data/reference/chain_date_precision.json``; for the
   held-out set the list ``chain_start_dates_with_a_synthetic_day`` of
   ``data/held_out_histories/reference/facts.json``) is moved to any day of that year or month, the chain kept
   strictly increasing (``day_dependence``). A second, stricter tier also treats every other start date stored
   as 1 January as a year (``docs/DATASHEET.md``, section 6.6).
3. the paired margin of a row file over question-blind rule 3 + Claude Haiku 4.5 on the same questions (accuracy
   of the file minus accuracy of rule 3, in points).
4. for the value-on-date rows, the split of the wrong answers into answers that decline (or say "not stated"),
   answers that name no value of the chain, and answers that name another value of the chain.
5. accuracy per question type for the lines of the table "All 576 questions at 104K" of ``RESULTS.md``.

Intervals are those of ``RESULTS.md``: 95% percentile bootstrap over the histories of a file (each history keeps
all its questions), 10,000 resamples, the generator seeded with sha256('20261216|<row file>') (for a line over
several files: sha256('20261216|576|<label>')). For a file the resamples are therefore the very resamples of its
interval in ``RESULTS.md``; a history with no question in a subset stays in the resampling with weight zero. A
margin resamples the histories once and takes both files on the same resample. All intervals are descriptive.

How a question is decided to depend on the day (``day_dependence``)
    Every state gets an interval of possible start days: its own day, or the whole year or month if it is listed
    as coarse. One forward and one backward pass give the earliest and latest possible day of each state under a
    strictly increasing chain. "k states have started by the day B" is possible iff the k-th state can start on
    or before B and the (k+1)-th after B. ``change_count`` (B = Today), ``count_before`` (B = the day before the
    asked date), ``first_vs_last`` (most recent value as of Today, as in section 6.6) and value-on-date (B = the
    asked date) depend on k only. For ``longest_tenure``, state j can be the unique longest among k started
    states iff, for some integer M, the system "every other tenure <= M, tenure of j >= M + 1, days inside their
    intervals, strictly increasing, not after Today" is feasible; this is a system of difference constraints in
    the days for each fixed M (Bellman-Ford), its feasible values of M form an interval, and a negative cycle
    found at an infeasible M tells on which side the interval lies (binary search). Every other answer found
    possible is confirmed by a witness chain scored with ``tenure_gold`` of ``scripts/gen_wsc_v2.py``. A
    question depends on the day iff an answer other than the released gold, and not undefined, is possible; for
    ``change_count`` a chain with no state started by Today counts as another answer (as in section 6.6).

Standard library only.
"""
from __future__ import annotations

import argparse
import calendar
import collections
import json
import random
import sys
import textwrap
from datetime import date, timedelta
from pathlib import Path

from wikistate import loader
from wikistate import match
from wikistate import results_table as rt

ROOT = rt.ROOT
OUTPUT = "RESULTS_extra.md"
B = rt.B
QTYPES = rt.QTYPES
VOD = match.VALUE_ON_DATE

PRECISION_VOLUMES = "data/reference/chain_date_precision.json"
FACTS_HELD_OUT = "data/held_out_histories/reference/facts.json"
FACTS_KEY = "chain_start_dates_with_a_synthetic_day"

# question sets: label -> (reference corpus files, reference question files, precision source)
QUESTION_SETS = collections.OrderedDict([
    ("14K volume (144 histories)", (["data/reference/corpus_14K.json"], ["data/reference/questions_14K.jsonl"], "volumes")),
    ("core set (30 histories)", (["data/reference/corpus_104K.json"], ["data/reference/questions_104K.jsonl"], "volumes")),
    ("long extension (84 histories)", ([f"data/further_histories/reference/corpus_104K_further_p{k}.json" for k in (1, 2, 3)],
                                       [f"data/further_histories/reference/questions_104K_further_p{k}.jsonl" for k in (1, 2, 3)],
                                       "volumes")),
    ("held-out set (30 histories)", (["data/held_out_histories/reference/corpus_104K_held_out.json"],
                                     ["data/held_out_histories/reference/questions_104K_held_out.jsonl"], "held_out")),
    ("value-on-date, core set", (["data/reference/corpus_104K.json"],
                                 ["data/value_on_date/reference/questions_104K_value_on_date.jsonl"], "volumes")),
    ("value-on-date, held-out set", (["data/held_out_histories/reference/corpus_104K_held_out.json"],
                                     ["data/value_on_date/reference/questions_104K_held_out_value_on_date.jsonl"], "held_out")),
])
SET_OF_ROWS = {   # set label of a row file (results_table.row_files) -> question set of the off-prior fixed answers
    "core set, 14K": "core set (30 histories)", "core set, 42K": "core set (30 histories)",
    "core set, 104K": "core set (30 histories)", "core set, 104K, hard-negative comparison": "core set (30 histories)",
    "long extension, 104K": "long extension (84 histories)", "held-out set, 104K": "held-out set (30 histories)",
}
RULE3 = {         # set label of a row file -> row file of question-blind rule 3 on the same questions and volume
    "core set, 104K": "outputs/readers/question_blind_rule3_104K.jsonl",
    "core set, 104K, hard-negative comparison": "outputs/readers/question_blind_rule3_104K.jsonl",
    "long extension, 104K": "outputs/further_histories/readers/question_blind_rule3_104K_further.jsonl",
    "held-out set, 104K": "outputs/held_out_additions/readers/question_blind_rule3_104K_held_out.jsonl",
    "core set, 104K, value-on-date questions": "outputs/value_on_date/rows/question_blind_rule3_104K_value_on_date.jsonl",
    "held-out set, 104K, value-on-date questions":
        "outputs/value_on_date/reference_lines/question_blind_rule3_104K_held_out_value_on_date.jsonl",
}
RULE3_576 = "question-blind rule 3 + Claude Haiku 4.5"
# the label shown for a line of the 576 questions: results_table.shown where it exists (the key of a line, which also
# seeds its intervals, is kept, so that the intervals agree with RESULTS.md)
_shown = getattr(rt, "shown", lambda label: label)


def _jsonl(p: Path) -> list:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def _json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


# ==================================================================================================== day dependence
def _D(s: str) -> date:
    return date.fromisoformat(s[:10])


def coarse_states(root: Path, source: str) -> dict:
    """uid -> {chain index: 'year' | 'month'} of the start dates with a synthetic day."""
    if source == "volumes":
        entries = _json(root / PRECISION_VOLUMES)["entries"]
    else:
        entries = _json(root / FACTS_HELD_OUT)[FACTS_KEY]["entries"]
    return {u: {r["chain_index"]: r["precision_in_wikidata"] for r in rows} for u, rows in entries.items()}


def intervals(chain: list, coarse: dict, jan1: bool) -> list:
    """[(earliest, latest)] possible start day of every state, before the order of the chain is imposed."""
    out = []
    for i, c in enumerate(chain):
        x = _D(c["date"])
        p = coarse.get(i)
        if p == "year" or (jan1 and p is None and (x.month, x.day) == (1, 1)):
            out.append((date(x.year, 1, 1), date(x.year, 12, 31)))
        elif p == "month":
            out.append((date(x.year, x.month, 1), date(x.year, x.month, calendar.monthrange(x.year, x.month)[1])))
        else:
            out.append((x, x))
    return out


def earliest_latest(iv: list) -> tuple:
    n = len(iv)
    e, l = [None] * n, [None] * n
    for i in range(n):
        e[i] = iv[i][0] if i == 0 else max(iv[i][0], e[i - 1] + timedelta(days=1))
    for i in range(n - 1, -1, -1):
        l[i] = iv[i][1] if i == n - 1 else min(iv[i][1], l[i + 1] - timedelta(days=1))
    if not all(e[i] <= l[i] for i in range(n)):
        raise ValueError("no strictly increasing chain fits the intervals")
    return e, l


def possible_k(e: list, l: list, bound: date) -> list:
    """Numbers k of states that can have started on or before ``bound``."""
    n = len(e)
    return [k for k in range(n + 1) if (k == 0 or e[k - 1] <= bound) and (k == n or l[k] > bound)]


def _bellman_ford(nn: int, edges: list, m: int):
    """edges (u, v, c, s): x_v - x_u <= c + s*m. Returns ('ok', x) or ('cycle', slope of a negative cycle)."""
    dist = [0] * nn
    pred = [None] * nn
    last = None
    for _ in range(nn + 1):
        last = None
        for u, v, c, s in edges:
            w = c + s * m
            if dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
                pred[v] = (u, s)
                last = v
        if last is None:
            return "ok", dist
    v = last
    for _ in range(nn):
        v = pred[v][0]
    start, slope, x = v, 0, v
    while True:
        u, s = pred[x]
        slope += s
        x = u
        if x == start:
            break
    return "cycle", slope


def _lt_witness(iv: list, k: int, T: date, j: int):
    """Start days of the first k states (inside their intervals, strictly increasing, not after T) under which state
    j has a longer tenure than each other of the k states, or None."""
    t0 = T.toordinal()
    lo = [iv[i][0].toordinal() - t0 for i in range(k)]
    hi = [min(iv[i][1], T).toordinal() - t0 for i in range(k)]
    if any(a > b for a, b in zip(lo, hi)):
        return None
    if k == 1:              # the only started state wins iff it started before T
        if lo[0] > -1:
            return None
        return [date.fromordinal(t0 + min(hi[0], -1))]
    Z = k
    edges = []
    for i in range(k):
        edges.append((Z, i, hi[i], 0))
        edges.append((i, Z, -lo[i], 0))
    for i in range(k - 1):
        edges.append((i + 1, i, -1, 0))
    for i in range(k):
        a, b = (i + 1, i) if i < k - 1 else (Z, k - 1)     # tenure of state i = x_a - x_b
        if i == j:
            edges.append((a, b, -1, -1))                    # x_b - x_a <= -1 - M
        else:
            edges.append((b, a, 0, 1))                      # x_a - x_b <= M
    lo_m, hi_m = 0, -lo[0]
    while lo_m <= hi_m:
        mid = (lo_m + hi_m) // 2
        kind, out = _bellman_ford(k + 1, edges, mid)
        if kind == "ok":
            return [date.fromordinal(t0 + out[i] - out[Z]) for i in range(k)]
        if out > 0:
            lo_m = mid + 1
        elif out < 0:
            hi_m = mid - 1
        else:
            return None
    return None


def possible_answers(chain: list, coarse: dict, qtype: str, question: str, jan1: bool,
                     reference_date=None) -> tuple:
    """(released gold, set of possible answers; None stands for an undefined answer)."""
    iv = intervals(chain, coarse, jan1)
    e, l = earliest_latest(iv)
    rel_days = [_D(c["date"]) for c in chain]
    n = len(chain)
    vals = [c["value"] for c in chain]
    if len(set(vals)) != n:
        raise ValueError("a chain returns to an earlier value; day_dependence assumes it does not")
    if qtype == VOD:
        bound = _D(reference_date)
        released = next((vals[i] for i in range(n - 1, -1, -1) if rel_days[i] <= bound), None)
        return released, {None if k == 0 else vals[k - 1] for k in possible_k(e, l, bound)}
    T = loader.today_of(question)
    if qtype == "count_before":
        bound = T - timedelta(days=1)
        return sum(1 for x in rel_days if x <= bound), set(possible_k(e, l, bound))
    if qtype == "change_count":
        return sum(1 for x in rel_days if x <= T) - 1, {k - 1 for k in possible_k(e, l, T)}
    if qtype == "first_vs_last":
        released = f"first: {vals[0]}; most recent: {vals[-1]}"
        return released, {None if k == 0 else f"first: {vals[0]}; most recent: {vals[k - 1]}" for k in possible_k(e, l, T)}
    if qtype == "longest_tenure":
        g = loader.gen_wsc()
        released, _ = g.tenure_gold(chain, T)
        got = set()
        for k in possible_k(e, l, T):
            if k == 0:
                got.add(None)
                continue
            for j in range(k):
                days = _lt_witness(iv, k, T, j)
                if days is None:
                    continue
                days = days + [l[i] for i in range(k, n)]
                w = [{"value": v, "date": x.isoformat()} for v, x in zip(vals, days)]
                ok_order = all(a < b for a, b in zip(days, days[1:])) and all(iv[i][0] <= days[i] <= iv[i][1] for i in range(n))
                wv, wu = g.tenure_gold(w, T)
                if not (ok_order and wu and wv == vals[j]):
                    raise AssertionError("witness chain does not confirm the answer")
                got.add(wv)
        return released, got
    raise ValueError(f"unknown question type {qtype!r}")


def depends_on_day(chain, coarse, qtype, question, gold, jan1, reference_date=None) -> bool:
    released, possible = possible_answers(chain, coarse, qtype, question, jan1, reference_date)
    if released != gold:
        raise AssertionError(f"released gold {gold!r} is not recomputed ({released!r})")
    return any(x is not None and x != gold for x in possible)


def question_sets(root: Path) -> dict:
    """label -> list of question dicts with the fields 'depends' and 'depends_jan1' added and the chain's first value."""
    out = collections.OrderedDict()
    cache = {}
    for label, (corpora, qfiles, source) in QUESTION_SETS.items():
        if not all((root / p).is_file() for p in corpora + qfiles):
            continue
        if source not in cache:
            cache[source] = coarse_states(root, source)
        coarse = cache[source]
        chains = {}
        for p in corpora:
            chains.update({e["uid"]: e["chain"] for e in loader.load_corpus(root / p)})
        qs = []
        for p in qfiles:
            for q in _jsonl(root / p):
                ch = chains[q["uid"]]
                c = coarse.get(q["uid"], {})
                q = dict(q)
                q["depends"] = depends_on_day(ch, c, q["qtype"], q["question"], q["gold"], False, q.get("reference_date"))
                q["depends_jan1"] = depends_on_day(ch, c, q["qtype"], q["question"], q["gold"], True, q.get("reference_date"))
                q["first_value"] = ch[0]["value"]
                qs.append(q)
        out[label] = qs
    return out


# ==================================================================================================== off-prior
def fixed_answers(qs: list) -> dict:
    """Most frequent gold of change_count and count_before among ``qs`` (results_table._priors, same tie order)."""
    return {t: collections.Counter(q["gold"] for q in qs if q["qtype"] == t).most_common(1)[0][0]
            for t in ("change_count", "count_before")}


def off_prior(q: dict, fixed: dict) -> bool:
    t = q["qtype"]
    if t in fixed:
        return q["gold"] != fixed[t]
    if t == "longest_tenure":
        return q["gold"] != q["first_value"]
    if t == "first_vs_last":
        return True
    raise ValueError(t)


# ==================================================================================================== rows
def score_rows(root: Path, rel: str, chains: dict, mech) -> dict:
    """{'rows': [(uid, qid, qtype, judge ok, scorer ok, answer, reader error)], 'judged', 'scorable'}."""
    rows = _jsonl(root / rel)
    judged = all("judge_correct" in r for r in rows)
    scorable = all(r["question_type"] in match.SCORED_TYPES for r in rows)
    out = []
    for r in rows:
        j = bool(r.get("judge_correct")) and not r.get("judge_fallback") and not r.get("reader_error")
        s = scorable and bool(match.score(r["question_type"], r["gold_answer"], r.get("answer") or "",
                                          chains.get(r["uid"], []), mech)[0])
        out.append({"uid": r["uid"], "qid": r["question_id"], "qtype": r["question_type"], "judge": j, "scorer": s,
                    "answer": r.get("answer") or "", "reader_error": bool(r.get("reader_error")),
                    "gold": r["gold_answer"], "abstention": r.get("abstention")})
    return {"rows": out, "judged": judged, "scorable": scorable}


def _ci(vals: list) -> list:
    vals.sort()
    lo, hi = int(0.025 * len(vals)), min(len(vals) - 1, int(0.975 * len(vals)))
    return [vals[lo], vals[hi]]


def resamples(uids: list, label: str, b: int = B) -> list:
    """The resamples of results_table.bootstrap for ``label`` (sorted histories; the same generator and calls)."""
    rng = random.Random(rt.seed_of(label))
    g = len(uids)
    return [rng.choices(range(g), k=g) for _ in range(b)]


def subset_stats(rows: list, keep, label: str, idx: list = None) -> dict:
    """Accuracy of the rows for which keep(row) holds, with the intervals of both scorings (resamples of ``label``
    over all histories of ``rows``)."""
    uids = sorted({r["uid"] for r in rows})
    pos = {u: i for i, u in enumerate(uids)}
    n, cj, cs = [0] * len(uids), [0] * len(uids), [0] * len(uids)
    for r in rows:
        if keep(r):
            i = pos[r["uid"]]
            n[i] += 1
            cj[i] += r["judge"]
            cs[i] += r["scorer"]
    N, J, S = sum(n), sum(cj), sum(cs)
    if N == 0:
        return {"n": 0, "judge": 0, "scorer": 0, "ci_judge": None, "ci_scorer": None}
    idx = idx if idx is not None else resamples(uids, label)
    aj, as_ = [], []
    for ix in idx:
        den = sum(map(n.__getitem__, ix))
        if den == 0:
            continue
        aj.append(100.0 * sum(map(cj.__getitem__, ix)) / den)
        as_.append(100.0 * sum(map(cs.__getitem__, ix)) / den)
    return {"n": N, "judge": J, "scorer": S, "ci_judge": _ci(aj), "ci_scorer": _ci(as_), "resamples_used": len(aj)}


def paired_margin(rows: list, base: list, label: str) -> dict:
    """Accuracy of ``rows`` minus accuracy of ``base`` (points) on the same questions, paired by history."""
    a = {r["qid"]: r for r in rows}
    bq = {r["qid"]: r for r in base}
    if set(a) != set(bq):
        raise ValueError(f"{label}: the two row files do not hold the same questions")
    uids = sorted({r["uid"] for r in rows})
    pos = {u: i for i, u in enumerate(uids)}
    g = len(uids)
    n, dj, ds = [0] * g, [0] * g, [0] * g
    for q, r in a.items():
        i = pos[r["uid"]]
        n[i] += 1
        dj[i] += int(r["judge"]) - int(bq[q]["judge"])
        ds[i] += int(r["scorer"]) - int(bq[q]["scorer"])
    N = sum(n)
    mj, ms = [], []
    for ix in resamples(uids, label):
        den = sum(map(n.__getitem__, ix))
        mj.append(100.0 * sum(map(dj.__getitem__, ix)) / den)
        ms.append(100.0 * sum(map(ds.__getitem__, ix)) / den)
    return {"n": N, "histories": g, "judge": 100.0 * sum(dj) / N, "scorer": 100.0 * sum(ds) / N,
            "ci_judge": _ci(mj), "ci_scorer": _ci(ms),
            "higher": sum(1 for x in dj if x > 0), "lower": sum(1 for x in dj if x < 0), "equal": sum(1 for x in dj if x == 0)}


# ==================================================================================================== value-on-date errors
ERROR_KINDS = ("declines or says not stated", "gives no value of the chain", "names another value of the chain",
               "reader error or empty answer")


def vod_error_kind(answer: str, gold: str, chain_values: list, reader_error: bool) -> str:
    """Kind of a value-on-date answer by the reading rules of match.score_value_on_date."""
    if reader_error or not answer.strip():
        return ERROR_KINDS[3]
    ok, why = match.score_value_on_date(gold, chain_values, answer)
    if ok:
        return "names the gold value"
    if why == "the answer declines or hedges":
        return ERROR_KINDS[0]
    if why == "no value named":
        return ERROR_KINDS[1]
    return ERROR_KINDS[2]


# ==================================================================================================== text
def _p(k, n) -> str:
    return f"{100.0 * k / n:.1f}" if n else "n/a"


def _cell(k, n, ci) -> str:
    if n == 0:
        return "no question"
    return f"{k}/{n} ({_p(k, n)}%) [{ci[0]:.1f}, {ci[1]:.1f}]"


def _m(x: float, ci: list) -> str:
    return f"{x:+.1f} [{ci[0]:+.1f}, {ci[1]:+.1f}]"


def _wrap(s: str) -> list:
    return textwrap.wrap(s, width=110, break_long_words=False, break_on_hyphens=False)


def compute(root: Path = ROOT) -> dict:
    mech = loader.import_script("mech_consistency_check").mech_extract
    chains = rt.chain_values(root)
    files = rt.row_files(root)
    qsets = question_sets(root)
    qinfo = {}
    for label, qs in qsets.items():
        for q in qs:
            qinfo.setdefault(q["qid"], q)
    fixed = {label: fixed_answers(qs) for label, qs in qsets.items() if not label.startswith("value-on-date")}
    scored = {rel: score_rows(root, rel, chains, mech) for rel, _, _ in files}
    return {"files": files, "qsets": qsets, "qinfo": qinfo, "fixed": fixed, "scored": scored, "chains": chains}


def _off_keep(st: str, c: dict):
    qs_label = SET_OF_ROWS.get(st)
    if qs_label is None:
        return None
    fx = c["fixed"][qs_label]
    return lambda r: off_prior(c["qinfo"][r["qid"]], fx)


def _576_rows(c: dict, files: list) -> list:
    out = []
    for f in files:
        out += c["scored"][f]["rows"]
    if len({r["uid"] for r in out}) * 4 != len(out):
        raise ValueError("a history of a 576 line does not have its four questions")
    return out


def _576_off_keep(c: dict, files: list):
    labels = ["core set (30 histories)", "long extension (84 histories)", "held-out set (30 histories)"]
    which = {}
    for f, lab in zip(files, labels):
        for r in c["scored"][f]["rows"]:
            which[r["qid"]] = lab
    return lambda r: off_prior(c["qinfo"][r["qid"]], c["fixed"][which[r["qid"]]])


def render(root: Path = ROOT) -> str:
    c = compute(root)
    files, scored, qsets = c["files"], c["scored"], c["qsets"]
    both = lambda rel: scored[rel]["judged"] and scored[rel]["scorable"]  # noqa: E731
    lines576 = [(label, fs) for label, *fs in rt.LINES_576 if all(f in scored for f in fs)]
    L = ["# Further scores on WikiState", ""]
    L += _wrap("This file is generated by `python -m wikistate.extra_scores --write` from the per-question rows shipped in "
               "`outputs/` (the row files of `RESULTS.md`); `tests/test_extra_scores.py` regenerates it and compares. Do not "
               "edit it by hand. No model was called to make it. The two scorings are those of `RESULTS.md` (archived judge; "
               "deterministic scorer `wikistate/match.py`). The intervals are those of `RESULTS.md` (95% percentile bootstrap "
               "over the histories of a file, 10,000 resamples, seeded with sha256('20261216|<row file>'), so a file is "
               "resampled exactly as for its interval in `RESULTS.md`; for a line over the three sets of 104K the seed of "
               "its line in `RESULTS.md`). A history with no question in a subset stays in the resampling with weight "
               "zero. Every interval and every comparison in this file is descriptive: none was pre-specified, and the "
               "subsets were defined after the runs.")

    # ---------------------------------------------------------------- 1. off-prior
    L += ["", "## 1. Accuracy on off-prior questions", ""]
    L += _wrap("An off-prior question is one on which the fixed answer of its type is wrong. The fixed answers are those of "
               "the answer priors (`RESULTS.md`, *Answer priors*; `docs/DATASHEET.md`, section 6.5): for `change_count` and "
               "`count_before` the most frequent gold of the type among the questions of the same set (the core set, the "
               "long extension or the held-out set; the same 120 core questions at 14K, 42K and 104K); for "
               "`longest_tenure` the first value of the chain; `first_vs_last` has no fixed answer, so all its questions "
               "are off-prior. A system that only returned the fixed answers would score 0 on these questions. The "
               "value-on-date questions have no fixed answer of their type and are not in this section.")
    L += ["", "| Question set | Fixed `change_count` | Fixed `count_before` | Off-prior: `change_count` | `count_before` "
              "| `longest_tenure` | `first_vs_last` | All four |", "|---|---|---|---|---|---|---|---|"]
    for label, qs in qsets.items():
        if label not in c["fixed"] or label.startswith("14K"):
            continue
        fx = c["fixed"][label]
        cells = []
        for t in QTYPES:
            tq = [q for q in qs if q["qtype"] == t]
            cells.append(f"{sum(off_prior(q, fx) for q in tq)}/{len(tq)}")
        k = sum(off_prior(q, fx) for q in qs)
        L.append(f"| {label} | {fx['change_count']} | {fx['count_before']} | " + " | ".join(cells) + f" | {k}/{len(qs)} |")
    L += ["", "| Set | System or reader | Row file | Off-prior questions | Archived judge: correct/n (accuracy) [95% interval] "
              "| Deterministic scorer: correct/n (accuracy) [95% interval] |", "|---|---|---|---|---|---|"]
    for rel, st, name in files:
        keep = _off_keep(st, c)
        if keep is None:
            continue
        s = subset_stats(scored[rel]["rows"], keep, rel)
        L.append(f"| {st} | {name} | `{rel}` | {s['n']} | {_cell(s['judge'], s['n'], s['ci_judge'])} "
                 f"| {_cell(s['scorer'], s['n'], s['ci_scorer'])} |")
    L += ["", "All 576 questions at 104K (the lines of `RESULTS.md`; fixed answers taken per set):", "",
          "| Line | Off-prior questions | Archived judge [95% interval] | Deterministic scorer [95% interval] "
          "| Archived judge, all 576 (for comparison) |", "|---|---|---|---|---|"]
    for label, fs in lines576:
        rows = _576_rows(c, fs)
        s = subset_stats(rows, _576_off_keep(c, fs), "576|" + label)
        a = subset_stats(rows, lambda r: True, "576|" + label)
        L.append(f"| {_shown(label)} | {s['n']} | {_cell(s['judge'], s['n'], s['ci_judge'])} | {_cell(s['scorer'], s['n'], s['ci_scorer'])} "
                 f"| {_cell(a['judge'], a['n'], a['ci_judge'])} |")

    # ---------------------------------------------------------------- 2. precision-safe
    L += ["", "## 2. Accuracy on precision-safe questions", ""]
    L += _wrap("A start date that Wikidata gives only to the year or the month carries a day drawn inside that year or month "
               "(`docs/DATASHEET.md`, section 6.6). A question is precision-safe when its gold has no other possible value "
               "when every such start is moved to any day of its year or month, the chain kept strictly increasing; it "
               "depends on the day otherwise. The coarse starts are those listed in `data/reference/chain_date_precision.json` "
               "(volumes, long extension, value-on-date questions of the core set) and in the list "
               "`chain_start_dates_with_a_synthetic_day` of `data/held_out_histories/reference/facts.json` (held-out set). "
               "How it is decided: the docstring of `wikistate/extra_scores.py` (*How a question is decided to depend on "
               "the day*); `first_vs_last` depends on the day when the last state could start after the question's Today, "
               "as in section 6.6. An undefined answer (no state started, or a tie of tenures) is not counted as another "
               "answer, except for `change_count`: a chain with no state started by the question's Today counts as another "
               "answer there, as in the counts of section 6.6. The stricter tier also treats every other start stored as 1 January as a year (the precision field "
               "of Wikidata was not read). For the value-on-date questions the last column compares the recorded tier with "
               "the shipped label `synthetic_day_risk`, which uses a simpler rule (the asked date in the year or month of a "
               "coarse start of the asked state or of the next one).")
    L += ["", "| Question set | Questions | Depend on the day | by type (`change_count` / `count_before` / `longest_tenure` / "
              "`first_vs_last`) | Precision-safe | Depend, 1 January also as a year | Agreement with `synthetic_day_risk` |",
          "|---|---|---|---|---|---|---|"]
    for label, qs in qsets.items():
        dep = [q for q in qs if q["depends"]]
        dep2 = sum(q["depends_jan1"] for q in qs)
        if label.startswith("value-on-date"):
            bt = "value-on-date only"
            agree = sum(bool(q.get("synthetic_day_risk")) == q["depends"] for q in qs)
            flag = sum(bool(q.get("synthetic_day_risk")) for q in qs)
            ag = f"{agree}/{len(qs)} (label set on {flag})"
        else:
            cnt = collections.Counter(q["qtype"] for q in dep)
            bt = " / ".join(str(cnt[t]) for t in QTYPES)
            ag = ""
        L.append(f"| {label} | {len(qs)} | {len(dep)} | {bt} | {len(qs) - len(dep)} | {dep2} | {ag} |")
    nall = sum(len(qsets[k]) for k in ("core set (30 histories)", "long extension (84 histories)", "held-out set (30 histories)")
               if k in qsets)
    dall = sum(q["depends"] for k in ("core set (30 histories)", "long extension (84 histories)", "held-out set (30 histories)")
               if k in qsets for q in qsets[k])
    L += [""] + _wrap(f"All {nall} questions at 104K (core set, long extension, held-out set): {dall} depend on the day, "
                      f"{nall - dall} are precision-safe. The 14K volume line is the count of `docs/DATASHEET.md` (section 6.6), "
                      "whose 576 questions are not the 576 questions at 104K.")
    L += ["", "| Set | System or reader | Row file | Precision-safe: archived judge [95% interval] | Precision-safe: "
              "deterministic scorer [95% interval] | Stricter tier: archived judge [95% interval] | Stricter tier: "
              "deterministic scorer [95% interval] |", "|---|---|---|---|---|---|---|"]
    qi = c["qinfo"]
    for rel, st, name in files:
        rows = scored[rel]["rows"]
        if not all(r["qid"] in qi for r in rows):
            continue
        s = subset_stats(rows, lambda r: not qi[r["qid"]]["depends"], rel)
        s2 = subset_stats(rows, lambda r: not qi[r["qid"]]["depends_jan1"], rel)
        L.append(f"| {st} | {name} | `{rel}` | {_cell(s['judge'], s['n'], s['ci_judge'])} | {_cell(s['scorer'], s['n'], s['ci_scorer'])} "
                 f"| {_cell(s2['judge'], s2['n'], s2['ci_judge'])} | {_cell(s2['scorer'], s2['n'], s2['ci_scorer'])} |")
    L += ["", "All 576 questions at 104K:", "", "| Line | Precision-safe: archived judge [95% interval] | Precision-safe: "
          "deterministic scorer [95% interval] | Questions that depend on the day: archived judge | Questions that depend "
          "on the day: deterministic scorer |", "|---|---|---|---|---|"]
    for label, fs in lines576:
        rows = _576_rows(c, fs)
        s = subset_stats(rows, lambda r: not qi[r["qid"]]["depends"], "576|" + label)
        d = [r for r in rows if qi[r["qid"]]["depends"]]
        L.append(f"| {_shown(label)} | {_cell(s['judge'], s['n'], s['ci_judge'])} | {_cell(s['scorer'], s['n'], s['ci_scorer'])} "
                 f"| {sum(r['judge'] for r in d)}/{len(d)} ({_p(sum(r['judge'] for r in d), len(d))}%) "
                 f"| {sum(r['scorer'] for r in d)}/{len(d)} ({_p(sum(r['scorer'] for r in d), len(d))}%) |")

    # ---------------------------------------------------------------- 3. margins
    L += ["", "## 3. Paired margins over question-blind rule 3", ""]
    L += _wrap("The question-blind baseline is question-blind rule 3 + Claude Haiku 4.5 (the best of the three rules on the core "
               "set, `docs/DATASHEET.md` section 7, and the only rule with rows on every set). For every other row file on "
               "the same questions and the same volume: accuracy of the file minus accuracy of rule 3, in points, with a 95% "
               "interval from paired resamples of the histories (both files on the same resample; the resamples of the "
               "file's row in `RESULTS.md`). Histories higher / lower / equal: histories on which the file has more / fewer "
               "/ as many correct answers as rule 3 under the archived judge. Descriptive: these are not the pre-specified "
               "comparisons of the paper (`docs/DATASHEET.md`, section 7), and no correction for the number of rows is "
               "made.")
    L += ["", "| Set | System or reader | Row file | Questions | Archived judge: margin [95% interval] | Deterministic "
              "scorer: margin [95% interval] | Histories higher / lower / equal |", "|---|---|---|---|---|---|---|"]
    for rel, st, name in files:
        base = RULE3.get(st)
        if base is None or base == rel or base not in scored or not (both(rel) and both(base)):
            continue
        m = paired_margin(scored[rel]["rows"], scored[base]["rows"], rel)
        L.append(f"| {st} | {name} | `{rel}` | {m['n']} | {_m(m['judge'], m['ci_judge'])} | {_m(m['scorer'], m['ci_scorer'])} "
                 f"| {m['higher']} / {m['lower']} / {m['equal']} |")
    base576 = next((fs for label, fs in lines576 if label == RULE3_576), None)
    if base576:
        L += ["", "All 576 questions at 104K (resamples of the line's interval in `RESULTS.md`):", "",
              "| Line | Questions | Archived judge: margin [95% interval] | Deterministic scorer: margin [95% interval] "
              "| Histories higher / lower / equal |", "|---|---|---|---|---|"]
        brows = _576_rows(c, base576)
        for label, fs in lines576:
            if label == RULE3_576:
                continue
            m = paired_margin(_576_rows(c, fs), brows, "576|" + label)
            L.append(f"| {_shown(label)} | {m['n']} | {_m(m['judge'], m['ci_judge'])} | {_m(m['scorer'], m['ci_scorer'])} "
                     f"| {m['higher']} / {m['lower']} / {m['equal']} |")

    # ---------------------------------------------------------------- 4. value-on-date errors
    vod = [(rel, st, name) for rel, st, name in files if "value-on-date" in st]
    if vod:
        L += ["", "## 4. Value-on-date questions: abstentions and wrong values", ""]
        L += _wrap("Every wrong answer of a value-on-date row file is put in one class by the reading rules of the deterministic "
                   "scorer (`wikistate/match.py`, *value_on_date*): an answer whose bold spans name no value of the chain and "
                   "that declines or says \"not stated\" (or \"not mentioned\", \"not specified\", \"not recorded\"); an answer "
                   "that gives no value of the chain (a value that is not a state of the chain, such as a hard negative, or no "
                   "value at all); an answer that names another value of the chain (by its last bold value, or else its last "
                   "named value); a reader error or an empty answer. The gold is never \"not stated\" "
                   "(`data/value_on_date/README.md`), so every abstention is wrong. Under the archived judge, a wrong answer "
                   "that the scorer reads as the gold value is counted in its own column. Where the rows carry the field "
                   "`abstention` of their run (`docs/DATASHEET.md`, section 3.8), its count over all rows is given in the "
                   "last column; that field was set by the rule of its run, not by the rule of this table, and the two "
                   "counts differ.")
        L += ["", "| Set | System or reader | Rows | Scoring | Wrong | Declines or says not stated | Gives no value of the "
                  "chain | Names another value of the chain | Reader error or empty | Read as the gold value by the scorer "
                  "| Field `abstention` set |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        for rel, st, name in vod:
            rows = scored[rel]["rows"]
            kinds = [vod_error_kind(r["answer"], r["gold"], c["chains"].get(r["uid"], []), r["reader_error"]) for r in rows]
            ab = [r["abstention"] for r in rows if r["abstention"] is not None]
            abs_cell = str(sum(1 for x in ab if x is True or x == "True")) + f"/{len(ab)}" if ab else "not in the rows"
            for scoring in ("judge", "scorer"):
                wrong = [k for r, k in zip(rows, kinds) if not r[scoring]]
                cnt = collections.Counter(wrong)
                nw = len(wrong)
                cells = [f"{cnt[k]} ({_p(cnt[k], nw)}%)" if nw else "0" for k in ERROR_KINDS]
                gold_read = cnt["names the gold value"] if scoring == "judge" else 0
                L.append(f"| {st} | {name} | {len(rows)} | {'archived judge' if scoring == 'judge' else 'deterministic scorer'} "
                         f"| {nw} | " + " | ".join(cells) + f" | {gold_read} | {abs_cell if scoring == 'judge' else ''} |")

    # ---------------------------------------------------------------- 5. per type
    if lines576:
        L += ["", "## 5. Accuracy per question type (lines of the 576 questions at 104K)", ""]
        L += _wrap("`RESULTS.md` gives accuracy per row file and the answer priors per type, but not accuracy per type. Each cell: "
                   "correct/questions (accuracy) [95% interval]; the interval of a set uses the resamples of its row file in "
                   "`RESULTS.md`, that of all 576 the resamples of the line. Compare each column with the answer priors of "
                   "`RESULTS.md` (for example the first value of the chain is the gold of 24 of the 30 `longest_tenure` "
                   "questions of the core set).")
        setnames = ("core set", "long extension", "held-out set")
        for scoring, title in (("judge", "Archived judge"), ("scorer", "Deterministic scorer")):
            L += ["", f"{title}:", "", "| Line | Questions | `change_count` | `count_before` | `longest_tenure` | `first_vs_last` |",
                  "|---|---|---|---|---|---|"]
            for label, fs in lines576:
                parts = [(sn, scored[f]["rows"], f) for sn, f in zip(setnames, fs)] + [("all 576", _576_rows(c, fs), "576|" + label)]
                for sn, rows, seed_label in parts:
                    idx = resamples(sorted({r["uid"] for r in rows}), seed_label)
                    cells = []
                    for t in QTYPES:
                        s = subset_stats(rows, lambda r, t=t: r["qtype"] == t, seed_label, idx)
                        cells.append(_cell(s[scoring], s["n"], s["ci_" + scoring]))
                    L.append(f"| {_shown(label)}, {sn} | {len(rows)} | " + " | ".join(cells) + " |")
    L += ["", "The tables of `RESULTS.md` come first; this file adds scores, not rows.", ""]
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--write", action="store_true", help=f"write {OUTPUT} in the package root")
    g.add_argument("--check", action="store_true", help=f"exit 1 if {OUTPUT} differs from what this module writes")
    a = ap.parse_args(argv)
    text = render(ROOT)
    if a.write:
        (ROOT / OUTPUT).write_bytes(text.encode("utf-8"))
        return 0
    if a.check:
        same = (ROOT / OUTPUT).is_file() and (ROOT / OUTPUT).read_bytes() == text.encode("utf-8")
        print(f"{OUTPUT} is up to date" if same else f"{OUTPUT} differs from the shipped rows")
        return 0 if same else 1
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
