# -*- coding: utf-8 -*-
"""Reference results of WikiState, recomputed from the shipped per-question rows (no model call, no network, no key).

    python -m wikistate.results_table            # print RESULTS.md to standard output
    python -m wikistate.results_table --write    # write RESULTS.md in the package root
    python -m wikistate.results_table --check    # exit 1 if RESULTS.md differs from what this module writes

For every shipped row file (``outputs/index.json``, its list ``held_out_histories`` and ``outputs/qvf/rows/``) the
table gives the number of correct answers under two scorings side by side:

* the archived judge: the verdict of the paper's model judge stored in each row (``judge_correct``); a row counts
  as correct when the verdict is correct and the row is neither a judge fallback nor a reader error (the definition
  of ``outputs/index.json``);
* the deterministic scorer of this package (``wikistate/match.py``, ``--judge match`` of the harness), applied to
  the field ``answer`` of the row with the chain values of the reference corpus.

The 95% interval of an accuracy is a percentile bootstrap over the histories of the file (each history keeps its
four questions): 10,000 resamples with replacement, the generator seeded with the first 16 hex digits of
sha256('20261216|<row file>'); the same resamples serve both scorings. The answer priors are scored against the
reference golds by equality, without a judge.

Summary tables follow the table of row files (all from the same rows and the same two scorings):

* all 576 questions at 104K: the core set (120), the long extension (336) and the held-out set (120) together, for every
  line that has rows on all three sets;
* the recent-dates subset (``data/reference/recent_subset_104K.json``: 64 histories, 256 questions) and the other 80
  histories, for the same lines;
* the value-on-date questions (``data/value_on_date/``), with the agreement of the deterministic scorer with the archived
  judge per row file;
* the clean variant of the core set (``data/clean_variant/``), when its row files are listed: each line beside the same
  line on the core set as shipped.

The intervals of a summary line resample the histories of all its files together (seed: sha256('20261216|<label>')).
Standard library only.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import random
import sys
import textwrap
from pathlib import Path

from wikistate import loader
from wikistate import match

ROOT = Path(__file__).resolve().parent.parent
RESULTS = "RESULTS.md"
INDEX_ADDITIONS = "outputs/index_additions.json"   # row files added after outputs/index.json was frozen (optional)
B = 10000
SEED = 20261216
QTYPES = ("change_count", "count_before", "longest_tenure", "first_vs_last")
QVF_NAMES = {1: "reference design of the paper (QVF), first read", 2: "reference design of the paper (QVF), second read"}


def _jsonl(p: Path) -> list:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def _json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def row_files(root: Path = ROOT) -> list:
    """[(path, set, description)] of every shipped row file, in the order: reference design, plain reading,
    question-blind rules, thirteen systems (first run, rerun), held-out set."""
    ix = _json(root / "outputs" / "index.json")
    out = []
    for p in sorted((root / "outputs" / "qvf" / "rows").glob("qvf_*_run*.jsonl")):
        name = p.stem                                   # qvf_<V>_run<k>
        vol, run = name.split("_")[1], int(name.rsplit("run", 1)[1])
        out.append((p.relative_to(root).as_posix(), f"core set, {vol}", QVF_NAMES[run]))
    order = {"14K": 0, "42K": 1, "104K": 2}
    out.sort(key=lambda x: (x[2], order[x[1].split(", ")[1]]))
    readers = [f for f in ix["files"] if f["kind"] == "reader"]
    readers.sort(key=lambda f: ("question_blind" in f["path"], order.get(f["volume"], 9), f["path"]))
    for f in readers:
        out.append((f["path"], f"core set, {f['volume']}", row_name(f["path"], f["name"])))
    for f in ix["files"]:
        if f["kind"] == "system":
            run = "first run" if f["run"] == "first_run" else "rerun with the fixed adapters"
            out.append((f["path"], f"core set, {f['volume']}",
                        f"{f['name']}; {run}; reading {f['reading'].replace('_', ' ')}"))
    for f in ix["held_out_histories"]["files"]:
        out.append((f["path"], "held-out set, 104K", row_name(f["path"], f["name"])))
    if (root / INDEX_ADDITIONS).is_file():
        for f in _json(root / INDEX_ADDITIONS)["files"]:
            out.append((f["path"], f["set"], row_name(f["path"], f["name"])))
    kinds = {f["kind"] for f in ix["files"]}
    if kinds - {"reader", "system"}:
        raise SystemExit(f"outputs/index.json has a kind this module does not know: {sorted(kinds)}")
    return out


def chain_values(root: Path = ROOT) -> dict:
    out = {}
    corpora = ["data/reference/corpus_14K.json", "data/held_out_histories/reference/corpus_104K_held_out.json"]
    if (root / INDEX_ADDITIONS).is_file():
        for f in _json(root / INDEX_ADDITIONS)["files"]:
            c = f.get("corpus")
            corpora += [x for x in ([c] if isinstance(c, str) else (c or [])) if x not in corpora]
    for rel in corpora:
        out.update({e["uid"]: [s["value"] for s in e["chain"]] for e in loader.load_corpus(root / rel)})
    return out


def seed_of(rel: str) -> int:
    return int(hashlib.sha256(f"{SEED}|{rel}".encode("utf-8")).hexdigest()[:16], 16)


def bootstrap(per_uid: dict, rel: str, b: int = B) -> list:
    """per_uid: history -> (rows, correct by the judge, correct by the scorer); [[lo, hi] judge, [lo, hi] scorer]."""
    us = sorted(per_uid)
    g = len(us)
    n = [per_uid[u][0] for u in us]
    cj = [per_uid[u][1] for u in us]
    cs = [per_uid[u][2] for u in us]
    rng = random.Random(seed_of(rel))
    aj, as_ = [], []
    for _ in range(b):
        idx = rng.choices(range(g), k=g)
        den = sum(n[i] for i in idx)
        aj.append(100.0 * sum(cj[i] for i in idx) / den)
        as_.append(100.0 * sum(cs[i] for i in idx) / den)
    aj.sort()
    as_.sort()
    lo, hi = int(0.025 * b), min(b - 1, int(0.975 * b))
    return [[aj[lo], aj[hi]], [as_[lo], as_[hi]]]


def score_file(root: Path, rel: str, chains: dict, mech) -> dict:
    rows = _jsonl(root / rel)
    per_uid = {}
    judged = all("judge_correct" in r for r in rows)
    scorable = all(r["question_type"] in getattr(match, "SCORED_TYPES", match.QTYPES) for r in rows)
    for r in rows:
        j = bool(r.get("judge_correct")) and not r.get("judge_fallback") and not r.get("reader_error")
        s = scorable and bool(match.score(r["question_type"], r["gold_answer"], r.get("answer") or "",
                                          chains.get(r["uid"], []), mech)[0])
        n0, j0, s0 = per_uid.get(r["uid"], (0, 0, 0))
        per_uid[r["uid"]] = (n0 + 1, j0 + j, s0 + s)
    n = sum(v[0] for v in per_uid.values())
    cj = sum(v[1] for v in per_uid.values())
    cs = sum(v[2] for v in per_uid.values())
    ci_j, ci_s = bootstrap(per_uid, rel)
    return {"rows": n, "histories": len(per_uid), "judge": cj if judged else None, "scorer": cs if scorable else None,
            "ci_judge": ci_j, "ci_scorer": ci_s, "per_uid": per_uid}


# ---------------------------------------------------------------------------------------------------- summary tables
RECENT = "data/reference/recent_subset_104K.json"
LINES_576 = [   # label, row file on the core set, on the long extension, on the held-out set
    ("reference design of the paper (QVF), first read", "outputs/qvf/rows/qvf_104K_run1.jsonl",
     "outputs/further_histories/qvf/rows/qvf_104K_further_run1.jsonl", "outputs/held_out/qvf/rows/qvf_104K_held_out_run1.jsonl"),
    ("reference design of the paper (QVF), second read", "outputs/qvf/rows/qvf_104K_run2.jsonl",
     "outputs/further_histories/qvf/rows/qvf_104K_further_run2.jsonl", "outputs/held_out/qvf/rows/qvf_104K_held_out_run2.jsonl"),
    ("Claude Haiku 4.5 on the full history, plain prompt", "outputs/readers/haiku_full_history_104K.jsonl",
     "outputs/further_histories/readers/haiku_full_history_104K_further.jsonl",
     "outputs/held_out/readers/haiku_full_history_104K_held_out.jsonl"),
    ("question-blind rule 3 + Claude Haiku 4.5", "outputs/readers/question_blind_rule3_104K.jsonl",
     "outputs/further_histories/readers/question_blind_rule3_104K_further.jsonl",
     "outputs/held_out_additions/readers/question_blind_rule3_104K_held_out.jsonl"),
    ("BM25 (uncut reading on the core set)", "outputs/systems/rerun/bm25_uncut.jsonl",
     "outputs/further_histories/systems/bm25_104K_further.jsonl", "outputs/held_out_additions/systems/bm25_104K_held_out.jsonl"),
    ("txtai (uncut reading on the core set)", "outputs/systems/first_run/txtai_uncut.jsonl",
     "outputs/further_histories/systems/txtai_104K_further.jsonl", "outputs/held_out_additions/systems/txtai_104K_held_out.jsonl"),
    ("GPT-5-mini on the complete history", "outputs/core_additions/readers/gpt5mini_full_history_104K.jsonl",
     "outputs/further_histories/readers/gpt5mini_full_history_104K_further.jsonl",
     "outputs/held_out_additions/readers/gpt5mini_full_history_104K_held_out.jsonl"),
]


# Labels shown in RESULTS.md (and RESULTS_extra.md) where the key of a line would mislead. The keys of LINES_576 are
# kept, because they also seed the intervals of their lines (seed_of("576|" + key)).
SHOWN = {
    "Claude Haiku 4.5 on the full history, plain prompt": "Claude Haiku 4.5 on the last 400,000 characters of the full "
                                                          "history, plain prompt",
    "BM25 (uncut reading on the core set)": "BM25 (uncut reading of the rerun on the core set)",
    "txtai (uncut reading on the core set)": "txtai (uncut reading of the first run on the core set)",
}


def shown(label: str) -> str:
    """The label of a line of the 576 questions as RESULTS.md shows it."""
    return SHOWN.get(label, label)


def row_name(rel: str, name: str) -> str:
    """The name of a row file as RESULTS.md shows it: at 104K, Claude Haiku 4.5 read the history cut to its last
    400,000 characters (row field context_chars), which the name says."""
    if "haiku_full_history_104K" in rel and name.startswith("Claude Haiku 4.5 on the full history"):
        return name.replace("Claude Haiku 4.5 on the full history",
                            "Claude Haiku 4.5 on the last 400,000 characters of the full history", 1)
    return name


def _merge(parts: list, keep=None) -> dict:
    out = {}
    for per_uid in parts:
        for u, v in per_uid.items():
            if keep is not None and u not in keep:
                continue
            if u in out:
                raise SystemExit(f"history {u} stands in two files of one summary line")
            out[u] = v
    return out


def _summary(per_uid: dict, label: str) -> dict:
    n = sum(v[0] for v in per_uid.values())
    cj = sum(v[1] for v in per_uid.values())
    cs = sum(v[2] for v in per_uid.values())
    ci_j, ci_s = bootstrap(per_uid, label)
    return {"rows": n, "histories": len(per_uid), "judge": cj, "scorer": cs, "ci_judge": ci_j, "ci_scorer": ci_s}


def recent_subset(root: Path = ROOT) -> set:
    if not (root / RECENT).is_file():
        return set()
    return {u for us in _json(root / RECENT)["uids"].values() for u in us}


def summary_576(root: Path, scored: dict) -> list:
    """[(label, all 576, by set {core, long extension, held-out}, recent subset, other histories)] of the lines whose three
    row files are shipped."""
    recent = recent_subset(root)
    out = []
    for label, *files in LINES_576:
        if not all(f in scored for f in files):
            continue
        parts = [scored[f]["per_uid"] for f in files]
        allu = _merge(parts)
        rec = _merge(parts, recent) if recent else {}
        oth = _merge(parts, set(allu) - recent) if recent else {}
        out.append((label, _summary(allu, "576|" + label), [scored[f] for f in files],
                    _summary(rec, "recent|" + label) if rec else None, _summary(oth, "other|" + label) if oth else None))
    return out


def recent_mix(root: Path) -> dict:
    """Slots of the histories in and outside the recent-dates subset (104K reference corpora)."""
    recent = recent_subset(root)
    corpora = ["data/reference/corpus_104K.json", "data/held_out_histories/reference/corpus_104K_held_out.json"] + \
              [f"data/further_histories/reference/corpus_104K_further_p{k}.json" for k in (1, 2, 3)]
    mix = {"in": collections.Counter(), "out": collections.Counter()}
    for rel in corpora:
        if (root / rel).is_file():
            for e in loader.load_corpus(root / rel):
                mix["in" if e["uid"] in recent else "out"][e["slot"]] += 1
    return mix


# ---------------------------------------------------------------------------------------------------- answer priors
def _priors(corpus_rel: str, q_rel: str, root: Path, modes=None) -> dict:
    corpus = {e["uid"]: e for e in loader.load_corpus(root / corpus_rel)}
    qs = _jsonl(root / q_rel)
    by_t = collections.defaultdict(list)
    for q in qs:
        by_t[q["qtype"]].append(q)
    res, used = {}, {}
    for t in ("change_count", "count_before"):
        golds = [q["gold"] for q in by_t[t]]
        mode = collections.Counter(golds).most_common(1)[0][0] if modes is None else modes[t]
        used[t] = mode
        res[t] = (sum(g == mode for g in golds), len(golds))
    lt = by_t["longest_tenure"]
    res["longest_tenure"] = (sum(corpus[q["uid"]]["chain"][0]["value"] == q["gold"] for q in lt), len(lt))
    res["first_vs_last"] = (0, len(by_t["first_vs_last"]))
    return {"by_type": res, "modes": used, "histories": len({q["uid"] for q in qs})}


def priors(root: Path = ROOT) -> list:
    core_c, core_q = "data/reference/corpus_104K.json", "data/reference/questions_104K.jsonl"
    core = {e["uid"] for e in loader.load_corpus(root / core_c)}
    q14 = _jsonl(root / "data/reference/questions_14K.jsonl")
    oos = {t: collections.Counter(q["gold"] for q in q14 if q["qtype"] == t and q["uid"] not in core).most_common(1)[0][0]
           for t in ("change_count", "count_before")}
    return [
        ("core set, 104K (constant counts: most frequent gold of the same questions)", _priors(core_c, core_q, root)),
        ("core set, 104K (constant counts: most frequent gold of the other 114 histories of the 14K volume)",
         _priors(core_c, core_q, root, oos)),
        ("14K volume, 144 histories", _priors("data/reference/corpus_14K.json", "data/reference/questions_14K.jsonl", root)),
        ("held-out set, 104K", _priors("data/held_out_histories/reference/corpus_104K_held_out.json",
                                       "data/held_out_histories/reference/questions_104K_held_out.jsonl", root)),
    ]


# ---------------------------------------------------------------------------------------------------- text
def _p(k: int, n: int) -> str:
    return f"{100.0 * k / n:.1f}"


def _cell(k, n: int, ci: list, missing: str) -> str:
    if k is None:
        return missing
    return f"{k} ({_p(k, n)}%) [{ci[0]:.1f}, {ci[1]:.1f}]"


def render(root: Path = ROOT) -> str:
    mech = loader.import_script("mech_consistency_check").mech_extract
    chains = chain_values(root)
    files = row_files(root)
    res = [(rel, st, name, score_file(root, rel, chains, mech)) for rel, st, name in files]
    scored = {rel: r for rel, _, _, r in res}
    both = [r for *_, r in res if r["judge"] is not None and r["scorer"] is not None]
    tot_n = sum(r["rows"] for r in both)
    tot_j = sum(r["judge"] for r in both)
    tot_s = sum(r["scorer"] for r in both)
    agree_files = sum(r["judge"] == r["scorer"] for r in both)
    L = ["# Reference results on WikiState", ""]
    L += [
        "This file is generated by `python -m wikistate.results_table --write` from the per-question rows shipped in",
        "`outputs/`; `tests/test_results_table.py` regenerates it and compares. Do not edit it by hand. No model was",
        "called to make it.",
        "",
        "**Two scorings.** *Archived judge*: the verdict of the paper's model judge (Claude Opus 5, prompt in",
        "`docs/judge_prompt.md`) stored in each row; this is the scoring of every accuracy in the paper. *Deterministic",
        "scorer*: `wikistate/match.py` (`--judge match` of the harness) applied to the answer stored in the row; it needs",
        "no model and no key, and its agreement with the archived judge is reported in `wikistate/README.md`",
        "(*Deterministic scorer*). The two are not interchangeable: report which one was used.",
        "",
        "**Intervals.** 95% percentile bootstrap over the histories of a file (each history keeps its four questions;",
        f"{B:,} resamples, seeded per file). They are descriptive: no comparison in this file was pre-specified, and",
        "two rows of the table are not compared here (use `--baseline` of the harness or `systems_reference/stats.py`",
        "for paired comparisons).",
        "",
        "**Which rows.** Every row file of the package: the reference design QVF (two reads per volume), Claude Haiku 4.5",
        "reading the full history with the plain prompt, the same reader on the text selected by three question-blind",
        "rules, the thirteen memory systems at 104K (first run and the rerun with the fixed adapters, in the readings",
        "of `outputs/index.json`), and the held-out set; and the row files added after `outputs/index.json` was frozen",
        "(`outputs/index_additions.json`): reference rows on the long extension and further rows on the held-out set,",
        "the value-on-date questions, the hard-negative comparison, the clean variant of the core set, and rows of runs",
        "that the paper reports (GPT-5-mini and Claude Sonnet 5 on the complete history, seven memory systems at 14K and",
        "42K, a variant of the reference design whose ledger keeps only the newest value). The core set is the same 30",
        "histories and 120 questions at each length; the held-out set is 30 other histories at 104K (120 questions); the",
        "long extension is 84 further histories at 104K (336 questions). Read *How to evaluate a system on WikiState* in",
        "`README.md` before comparing a new result with these rows.",
        "",
        "## Accuracy of every shipped row file",
        "",
        "| Set | System or reader | Row file | Rows | Archived judge: correct (accuracy) [95% interval] "
        "| Deterministic scorer: correct (accuracy) [95% interval] |",
        "|---|---|---|---|---|---|",
    ]
    for rel, st, name, r in res:
        L.append(f"| {st} | {name} | `{rel}` | {r['rows']} "
                 f"| {_cell(r['judge'], r['rows'], r['ci_judge'], 'no archived verdict')} "
                 f"| {_cell(r['scorer'], r['rows'], r['ci_scorer'], 'not scored: question type not covered by match.py')} |")
    L += [""] + textwrap.wrap(
        f"{len(res)} row files; over the {len(both)} files with both scorings ({tot_n:,} rows) the archived judge counts "
        f"{tot_j:,} correct answers and the deterministic scorer {tot_s:,}; the two give the same number of correct "
        f"answers in {agree_files} of these files.", width=110, break_long_words=False, break_on_hyphens=False)
    L += _render_summaries(root, scored)
    L += [
        "",
        "## Answer priors (no history read, no model)",
        "",
        "What an answer that ignores the history would score, against the reference golds by equality. For",
        "`change_count` and `count_before` the answer is a constant, the most frequent gold of the type; for",
        "`longest_tenure` it is the chain's first value, which needs the chain (it is what a system that keeps only the",
        "first state would answer), not the history; no constant answers `first_vs_last`, whose two gold values always",
        "differ. A constant taken on the questions it is scored on is an optimistic ceiling. Compare accuracy per",
        "question type with these lines (the harness prints accuracy per type).",
        "",
        "| Questions | `change_count` | `count_before` | `longest_tenure` (first value) | `first_vs_last` "
        "| All four | Constant counts only (no chain needed) |",
        "|---|---|---|---|---|---|---|",
    ]
    for label, pr in priors(root):
        bt = pr["by_type"]
        cells = []
        for t in QTYPES:
            k, n = bt[t]
            extra = f" (answer {pr['modes'][t]})" if t in pr["modes"] else ""
            cells.append(f"{k}/{n} ({_p(k, n)}%){extra}")
        k_all = sum(k for k, _ in bt.values())
        n_all = sum(n for _, n in bt.values())
        k_c = bt["change_count"][0] + bt["count_before"][0]
        L.append(f"| {label} | " + " | ".join(cells) + f" | {k_all}/{n_all} ({_p(k_all, n_all)}%) "
                 f"| {k_c}/{n_all} ({_p(k_c, n_all)}%) |")
    L += [
        "",
        "To report a result of your own and compare it with these rows, see `SUBMITTING_RESULTS.md`.",
        "",
    ]
    return "\n".join(L)


def _pc(k: int, n: int) -> str:
    return f"{_p(k, n)}%"


def _render_summaries(root: Path, scored: dict) -> list:
    L = []
    s576 = summary_576(root, scored)
    if s576:
        L += ["", "## All 576 questions at 104K", ""]
        L += textwrap.wrap(
            "The core set (30 histories, 120 questions), the long extension (84, 336) and the held-out set (30, 120) "
            "together: every line with shipped rows on all three sets. The sets were read on different days (the rows of "
            "the reference design, the plain reader, rule 3 and GPT-5-mini on the long extension and those of GPT-5-mini "
            "and Claude Sonnet 5 on the core set and of GPT-5-mini on the held-out set in 2026-10, the BM25 and txtai rows "
            "of the long extension and the held-out set and the rule 3 rows of the held-out set on 2026-12-17); the long "
            "extension holds the development chains of the reference design, so only the "
            "held-out column is a held-out result. BM25 and txtai give the reader ten whole sessions with a chat prompt and an "
            "output cap of 300 tokens; on the core set the BM25 line uses the uncut reading of the rerun with the fixed "
            "adapters and the txtai line the uncut reading of the first run (`outputs/index.json`). At 104K Claude "
            "Haiku 4.5 read the last 400,000 characters of each history (every 104K history is longer); GPT-5-mini "
            "read the complete histories (default reasoning, at most 8,000 output tokens), and Claude Sonnet 5 those of "
            "the core set (extended thinking disabled, at most 800 output tokens). The archived "
            "judge column counts a judged-correct answer as correct even when the answer declines (the pre-specified reading of "
            "the 2026-12-17 runs also counted such answers of the two count types as wrong: the field `correct_main` of "
            "those rows).", width=110, break_long_words=False, break_on_hyphens=False)
        L += ["", "| Line | Rows | Archived judge: correct (accuracy) [95% interval] | Deterministic scorer: correct (accuracy) "
                  "[95% interval] | Archived judge by set: core / long extension / held-out |", "|---|---|---|---|---|"]
        for label, a, parts, _, _ in s576:
            by_set = " / ".join(f"{p['judge']}/{p['rows']} ({_pc(p['judge'], p['rows'])})" for p in parts)
            L.append(f"| {shown(label)} | {a['rows']} | {_cell(a['judge'], a['rows'], a['ci_judge'], '')} "
                     f"| {_cell(a['scorer'], a['rows'], a['ci_scorer'], '')} | {by_set} |")
        if any(x[3] for x in s576):
            mix = recent_mix(root)
            nin, nout = sum(mix["in"].values()), sum(mix["out"].values())
            fmt = lambda c: ", ".join(f"{k} {c[k]}" for k in ("employer", "team", "position", "residence"))  # noqa: E731
            L += ["", "## Recent-dates subset (104K)", ""]
            L += textwrap.wrap(
                f"The {nin} histories of `data/reference/recent_subset_104K.json` (every session dated on or after "
                f"1990-01-01; {4 * nin} questions) and the other {nout} histories ({4 * nout} questions), for the lines of the "
                "previous table. The subset was defined after the reported runs, from session dates only; it is descriptive, "
                f"and no comparison in it was pre-specified. It changes the mix of slots ({fmt(mix['in'])} histories in the "
                f"subset; {fmt(mix['out'])} in the other {nout}), so a difference between the two columns is not a "
                "difference made by the dates alone.", width=110, break_long_words=False, break_on_hyphens=False)
            L += ["", "| Line | Recent-dates subset: archived judge [95% interval] | Recent-dates subset: deterministic scorer "
                      "[95% interval] | Other histories: archived judge [95% interval] | Other histories: deterministic scorer "
                      "[95% interval] |", "|---|---|---|---|---|"]
            for label, _, _, rec, oth in s576:
                L.append(f"| {shown(label)} | {_cell(rec['judge'], rec['rows'], rec['ci_judge'], '')} "
                         f"| {_cell(rec['scorer'], rec['rows'], rec['ci_scorer'], '')} "
                         f"| {_cell(oth['judge'], oth['rows'], oth['ci_judge'], '')} "
                         f"| {_cell(oth['scorer'], oth['rows'], oth['ci_scorer'], '')} |")
    vod = [(rel, st, name) for rel, st, name in row_files(root) if "value-on-date" in st]
    if vod:
        L += ["", "## Value-on-date questions", ""]
        L += textwrap.wrap(
            "The questions of `data/value_on_date/` (\"What <slot> did I have on <date>?\", one per chain state: 120 on the "
            "core set, 150 on the held-out set; `data/value_on_date/README.md`). The rows of the core set at 14K and 42K "
            "answer the same 120 questions on the shorter histories. The BM25 lines and the line of rule 3 on the held-out set "
            "are the reference lines of `outputs/value_on_date/reference_lines/` (descriptive). Agreement: rows on which the "
            "deterministic scorer and the archived judge give the same verdict.", width=110, break_long_words=False, break_on_hyphens=False)
        L += ["", "| Set | System or reader | Rows | Archived judge: correct (accuracy) [95% interval] | Deterministic scorer: "
                  "correct (accuracy) [95% interval] | Agreement |", "|---|---|---|---|---|---|"]
        mech = loader.import_script("mech_consistency_check").mech_extract
        chains = chain_values(root)
        for rel, st, name in vod:
            r = scored[rel]
            agree = 0
            for row in _jsonl(root / rel):
                j = bool(row.get("judge_correct")) and not row.get("judge_fallback") and not row.get("reader_error")
                s_ = bool(match.score(row["question_type"], row["gold_answer"], row.get("answer") or "", chains.get(row["uid"], []), mech)[0])
                agree += j == s_
            L.append(f"| {st} | {name} | {r['rows']} | {_cell(r['judge'], r['rows'], r['ci_judge'], '')} "
                     f"| {_cell(r['scorer'], r['rows'], r['ci_scorer'], '')} | {agree}/{r['rows']} |")
    L += _render_clean_variant(root, scored)
    return L


# ---------------------------------------------------------------------------------------------------- clean variant
CLEAN_VARIANT = "data/clean_variant/"
VARIANT_LINES = [   # label, row file on the core set at 104K as shipped, row file on the clean variant
    ("reference design of the paper (QVF), first read", "outputs/qvf/rows/qvf_104K_run1.jsonl",
     "outputs/clean_variant/rows/qvf_104K_clean_variant_run1.jsonl"),
    ("reference design of the paper (QVF), second read", "outputs/qvf/rows/qvf_104K_run2.jsonl",
     "outputs/clean_variant/rows/qvf_104K_clean_variant_run2.jsonl"),
    ("Claude Haiku 4.5 on the full history (last 400,000 characters), plain prompt", "outputs/readers/haiku_full_history_104K.jsonl",
     "outputs/clean_variant/rows/haiku_full_history_104K_clean_variant.jsonl"),
    ("question-blind rule 3 + Claude Haiku 4.5", "outputs/readers/question_blind_rule3_104K.jsonl",
     "outputs/clean_variant/rows/question_blind_rule3_104K_clean_variant.jsonl"),
    ("BM25 (ten whole sessions) + Claude Haiku 4.5", "outputs/systems/rerun/bm25_uncut.jsonl",
     "outputs/clean_variant/rows/bm25_104K_clean_variant.jsonl"),
]


def _judged(root: Path, rel: str) -> dict:
    return {r["question_id"]: bool(r.get("judge_correct")) and not r.get("judge_fallback") and not r.get("reader_error")
            for r in _jsonl(root / rel)}


def variant_lines(root: Path, scored: dict) -> list:
    """[(label, core set as shipped, clean variant, right only on the variant, right only on the core set)] of the lines
    whose two row files are shipped and listed."""
    out = []
    for label, core, var in VARIANT_LINES:
        if core not in scored or var not in scored:
            continue
        a, b = _judged(root, core), _judged(root, var)
        if set(a) != set(b):
            raise SystemExit(f"{var} and {core} do not answer the same questions")
        out.append((label, scored[core], scored[var], sum(b[q] and not a[q] for q in a), sum(a[q] and not b[q] for q in a)))
    return out


def _render_clean_variant(root: Path, scored: dict) -> list:
    lines = variant_lines(root, scored)
    if not lines:
        return []
    L = ["", "## Clean variant of the core set (104K)", ""]
    L += textwrap.wrap(
        "The 30 histories and 120 questions of the core set at 104K in the variant of `data/clean_variant/` (version 2): 830 "
        "filler statements flagged by a model-assisted audit were removed, and after 117 of the 120 announcing turns an "
        "assistant reply written by Claude Opus 5 acknowledges the new value (`data/clean_variant/README.md`). It is a "
        "variant, not the primary set; every number on it is descriptive, and no comparison in this table was "
        "pre-specified. The pre-specified verdict of the pilot on acknowledged replies stands: refuted (`docs/DATASHEET.md`, "
        "section 6.2). The variant rows were read on 2026-12-17, the rows of the core set earlier (the runs of the paper). The "
        "reference design built its ledgers anew on the variant histories, so its two columns differ in the histories and "
        "in the ledgers. The BM25 line of the core set is the uncut reading of the rerun. Rule 3 selected its turns on the "
        "variant histories (20% of the characters). Right only on one side: questions that the archived judge accepts in "
        "one of the two row files of the line and not in the other.", width=110, break_long_words=False, break_on_hyphens=False)
    L += ["", "| Line | Core set as shipped: archived judge [95% interval] | Clean variant: archived judge [95% interval] "
              "| Clean variant: deterministic scorer [95% interval] | Right only on the variant / only on the core set |",
          "|---|---|---|---|---|"]
    for label, c, v, only_v, only_c in lines:
        L.append(f"| {label} | {_cell(c['judge'], c['rows'], c['ci_judge'], '')} | {_cell(v['judge'], v['rows'], v['ci_judge'], '')} "
                 f"| {_cell(v['scorer'], v['rows'], v['ci_scorer'], '')} | {only_v} / {only_c} |")
    return L


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--write", action="store_true", help="write RESULTS.md in the package root")
    g.add_argument("--check", action="store_true", help="exit 1 if RESULTS.md differs from what this module writes")
    a = ap.parse_args(argv)
    text = render(ROOT)
    if a.write:
        (ROOT / RESULTS).write_bytes(text.encode("utf-8"))
        return 0
    if a.check:
        same = (ROOT / RESULTS).is_file() and (ROOT / RESULTS).read_bytes() == text.encode("utf-8")
        print("RESULTS.md is up to date" if same else "RESULTS.md differs from the shipped rows")
        return 0 if same else 1
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
