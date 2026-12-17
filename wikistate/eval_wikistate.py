# -*- coding: utf-8 -*-
"""Score a prediction file on WikiState v3.0c (14K volume, 576 questions, by default;
``--volume 42K`` / ``--volume 104K`` for the long volumes; ``--questions`` for any other file).

Prediction file: jsonl, one row per question, ``{"qid": ..., "answer": ...}``.
Optional per-row fields are carried into the tables when present:
``usage_input_tokens``, ``usage_output_tokens``, ``latency_s``.  Archived
result files of this repository (``question_id`` / ``answer`` /
``judge_correct`` ...) are accepted as-is; their ``judge_correct`` is kept as
``archived_judge_correct`` and never used as the verdict unless
``--judge archived`` is chosen.

Judges
  claude   qvf.judge.ClaudeJudge (LongMemEval-style protocol; model from
           QVF_JUDGE_MODEL, default claude-opus-5); ``--budget-usd`` is a hard
           stop computed from returned usage; ``QVF_MOCK=1`` runs the mock.
  mech     rule v2 of scripts/mech_consistency_check.py (imported, not copied):
           change_count / count_before only, first integer / number word after
           stripping dates, ordinals and 1800-2100 years; other types unjudged.
  match    deterministic scorer of all four types (wikistate/match.py): rule v2
           above for the two count types, the gold value(s) in the answer for
           longest_tenure / first_vs_last (the values of the chain come from the
           reference corpus beside the question file, or ``--corpus``); no model
           call; agreement with the archived judge in wikistate/README.md.
  none     lower bound: every word of the (article-stripped) gold appears in
           the answer.
  archived use the ``judge_correct`` already stored in the prediction rows.

``--baseline other.jsonl`` scores a second file with the same judge (its
archived verdicts are reused for ``--judge claude`` unless
``--rejudge-baseline``) and reports a paired exact McNemar test
(wins / losses / two-sided binomial p) on the common qids.

Examples::

    python -m wikistate.eval_wikistate --pred preds.jsonl --judge mech
    python -m wikistate.eval_wikistate --pred preds.jsonl --judge match
    python -m wikistate.eval_wikistate --pred preds.jsonl --judge claude --limit 20 --budget-usd 0.10
    python -m wikistate.eval_wikistate --pred a.jsonl --baseline b.jsonl --judge none
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from math import comb
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from wikistate import loader  # noqa: E402
from wikistate import match as match_scorer  # noqa: E402

# $/1M tokens (input, output), Anthropic first-party list prices 2026-06.
PRICES = {
    "claude-haiku-4-5": (1.0, 5.0),
    "claude-sonnet-5": (2.0, 10.0),
    "claude-sonnet-4-6": (3.0, 15.0),
    "claude-opus-5": (5.0, 25.0),
    "claude-opus-4-8": (5.0, 25.0),
    "claude-opus-4-7": (5.0, 25.0),
    "claude-opus-4-6": (5.0, 25.0),
    "gpt-5-mini": (0.25, 2.0),
    "gemini-3.6-flash": (0.75, 3.75),
}
DEFAULT_PRICE = (3.0, 15.0)
_ART = re.compile(r"\b(the|a|an)\b")
_WORDNUM = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
    "fifteen sixteen seventeen eighteen nineteen twenty".split())}
_WORDNUM.update(once=1, twice=2)


def price_of(model: str):
    for k, v in PRICES.items():
        if (model or "").startswith(k):
            return v
    return DEFAULT_PRICE


def cost_of(model: str, tin, tout) -> float:
    pin, pout = price_of(model)
    return (tin or 0) / 1e6 * pin + (tout or 0) / 1e6 * pout


# ----------------------------------------------------------------------------- predictions
def load_preds(path) -> dict:
    """qid -> row. Accepts {qid, answer} or archived {question_id, answer, judge_correct}."""
    out = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        if "FALLBACK" in str(r.get("judge_reason") or ""):
            continue  # bad row convention of the archived runs
        qid = r.get("qid") or r.get("question_id")
        if not qid or qid in out:
            continue
        row = {"qid": qid, "answer": "" if r.get("answer") is None else str(r["answer"])}
        for k in ("usage_input_tokens", "usage_output_tokens", "latency_s"):
            if r.get(k) is not None:
                row[k] = r[k]
        if "judge_correct" in r:
            row["archived_judge_correct"] = r["judge_correct"] in (True, "True", 1, "true")
        elif "archived_judge_correct" in r:  # round-trip of convert_results output
            row["archived_judge_correct"] = bool(r["archived_judge_correct"])
        out[qid] = row
    return out


def convert_results(src, dst) -> int:
    """Convert an archived results jsonl into the {qid, answer} prediction format."""
    rows = load_preds(src)
    with open(dst, "w", encoding="utf-8") as f:
        for r in rows.values():
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return len(rows)


# ----------------------------------------------------------------------------- judges
def _norm_tokens(s: str) -> set:
    s = _ART.sub(" ", re.sub(r"[^\w\s]", " ", str(s).lower()))
    return {t for t in s.split() if t}


def judge_none(gold, answer: str) -> bool:
    """Word-set containment lower bound (int golds also accept number words)."""
    ans = _norm_tokens(answer)
    if isinstance(gold, int):
        return str(gold) in ans or any(w in ans for w, v in _WORDNUM.items() if v == gold)
    need = _norm_tokens(gold)
    return bool(need) and need <= ans


_mech = None


def judge_mech(gold, answer: str, qtype: str) -> Optional[bool]:
    """Rule v2 of scripts/mech_consistency_check.py; None = not applicable / no candidate."""
    global _mech
    if qtype not in ("change_count", "count_before"):
        return None
    if _mech is None:
        _mech = loader.import_script("mech_consistency_check")
    try:
        g = int(str(gold).strip())
    except ValueError:
        return None
    m = _mech.mech_extract(answer or "")
    return None if m is None else (m == g)


def load_chain_values(questions: Optional[str], volume: str, corpus: Optional[str] = None) -> dict:
    """uid -> the values of its chain, from ``corpus`` or from the reference corpus beside the question file
    (``questions_<X>.jsonl`` -> ``corpus_<X>.json``; the corpus of ``volume`` without ``questions``); {} if there
    is none (the scorer then looks for the gold values only)."""
    if corpus:
        p = Path(corpus)
    elif questions:
        q = Path(questions)
        p = q.with_name(q.name.replace("questions_", "corpus_", 1)).with_suffix(".json")
    else:
        p = loader.volume_path(volume, "corpus")
    if not p.is_file():
        return {}
    return {e["uid"]: [s["value"] for s in e.get("chain") or []] for e in loader.load_corpus(p)}


def judge_match(gold, answer: str, qtype: str, chain_values) -> tuple:
    """(correct, reason) of ``wikistate.match.score``, with rule v2 of scripts/mech_consistency_check.py for the
    two count types."""
    global _mech
    if _mech is None:
        _mech = loader.import_script("mech_consistency_check")
    return match_scorer.score(qtype, gold, answer or "", chain_values, _mech.mech_extract)


class ClaudeJudgeRunner:
    def __init__(self, model: Optional[str], budget_usd: float):
        from qvf.judge import ClaudeJudge  # loads .env via qvf.config
        self.j = ClaudeJudge(model=model)
        self.model = self.j.model
        self.budget = budget_usd
        self.spent = 0.0
        self.calls = 0
        self.fallbacks = 0
        self.last_cost = 0.0
        self.stopped = False

    def __call__(self, question: str, gold, answer: str, qtype: str):
        # The cap is checked *before* the call against spent + the previous call's
        # cost (the best per-call estimate available), so it cannot be overshot by
        # more than the variance of one call.
        if self.stopped or self.spent + self.last_cost >= self.budget:
            self.stopped = True
            return None, "BUDGET_STOP"
        res = self.j.judge(question, str(gold), answer, question_type=qtype)
        self.calls += 1
        self.last_cost = cost_of(self.model, res.usage_input_tokens, res.usage_output_tokens)
        self.spent += self.last_cost
        if "FALLBACK" in str(res.reason or ""):
            # qvf.judge.ClaudeJudge falls back to a containment heuristic after API
            # failure; prereg bad-row rule: such rows are unjudged and must be re-run.
            self.fallbacks += 1
            return None, res.reason
        return bool(res.correct), res.reason


# ----------------------------------------------------------------------------- scoring
def judge_rows(rows: dict, questions: dict, mode: str, judge=None, limit: Optional[int] = None,
               qids: Optional[set] = None, chains: Optional[dict] = None) -> dict:
    """Attach ``judge_correct`` (True/False/None) + ``judge_reason`` to each row (copy)."""
    out = {}
    n = 0
    for qid, r in rows.items():
        if qids is not None and qid not in qids:
            continue
        q = questions.get(qid)
        if q is None:
            continue
        if limit is not None and n >= limit:
            break
        n += 1
        r = dict(r)
        r["qtype"] = q["qtype"]
        gold, ans = q["gold"], r["answer"]
        if mode == "none":
            r["judge_correct"], r["judge_reason"] = judge_none(gold, ans), "word-set containment"
        elif mode == "mech":
            v = judge_mech(gold, ans, q["qtype"])
            r["judge_correct"], r["judge_reason"] = v, "mech rule v2" if v is not None else "mech n/a"
        elif mode == "match":
            v, why = judge_match(gold, ans, q["qtype"], (chains or {}).get(q["uid"], []))
            r["judge_correct"], r["judge_reason"] = v, "match: " + why
        elif mode == "archived":
            r["judge_correct"], r["judge_reason"] = r.get("archived_judge_correct"), "archived"
        elif mode == "claude":
            r["judge_correct"], r["judge_reason"] = judge(q["question"], gold, ans, q["qtype"])
        else:
            raise ValueError(mode)
        out[qid] = r
    return out


def mcnemar(a: dict, b: dict) -> tuple:
    """a vs b on common judged qids: (wins, losses, two-sided exact p, n_common)."""
    common = [q for q in a if q in b and a[q].get("judge_correct") is not None
              and b[q].get("judge_correct") is not None]
    w = sum(1 for q in common if a[q]["judge_correct"] and not b[q]["judge_correct"])
    l = sum(1 for q in common if not a[q]["judge_correct"] and b[q]["judge_correct"])
    n, k = w + l, min(w, l)
    p = 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)
    return w, l, p, len(common)


def archived_agreement(rows: dict) -> tuple:
    """(n_agree, n_compared) between ``judge_correct`` and ``archived_judge_correct``
    over rows that carry both (None verdicts excluded)."""
    cmp = [r for r in rows.values() if r.get("judge_correct") is not None
           and r.get("archived_judge_correct") is not None]
    return sum(bool(r["judge_correct"]) == bool(r["archived_judge_correct"]) for r in cmp), len(cmp)


def stratified_sample(rows: dict, questions: dict, n: int, seed: int) -> set:
    """Draw ``n`` qids spread as evenly as possible over qtype x property cells
    (round-robin over shuffled cells, shuffled within cell) -- deterministic in ``seed``."""
    import random
    rng = random.Random(seed)
    cells = {}
    for qid in rows:
        q = questions.get(qid)
        if q is None:
            continue
        cells.setdefault((q["qtype"], loader.property_of(q["uid"])), []).append(qid)
    order = sorted(cells)
    rng.shuffle(order)
    for k in order:
        cells[k].sort()
        rng.shuffle(cells[k])
    picked = []
    while len(picked) < n and any(cells.values()):
        for k in order:
            if cells[k] and len(picked) < n:
                picked.append(cells[k].pop())
    return set(picked)


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else float("nan")


def _f(x, nd=1):
    return "-" if x != x else f"{x:.{nd}f}"


def table(rows: dict, reader_model: str) -> list:
    """Per-type + all: n judged, accuracy, mean tokens, $/question, mean latency."""
    lines = ["| type | n | acc % | in tok | out tok | $/q | s/q |", "|---|---|---|---|---|---|---|"]
    for t in list(loader.QTYPES) + ["all"]:
        rs = [r for r in rows.values() if (t == "all" or r["qtype"] == t) and r.get("judge_correct") is not None]
        if not rs:
            continue
        acc = 100 * sum(bool(r["judge_correct"]) for r in rs) / len(rs)
        tin, tout = _mean([r.get("usage_input_tokens") for r in rs]), _mean([r.get("usage_output_tokens") for r in rs])
        usd = cost_of(reader_model, tin, tout) if tin == tin else float("nan")
        lines.append(f"| {t} | {len(rs)} | {_f(acc)} | {_f(tin, 0)} | {_f(tout, 0)} | {_f(usd, 4)} | "
                     f"{_f(_mean([r.get('latency_s') for r in rs]), 1)} |")
    return lines


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--questions", default=None, help="reference question file with gold (default: --volume)")
    ap.add_argument("--volume", default=loader.DEFAULT_VOLUME, choices=sorted(loader.VOLUMES),
                    help="14K / 42K / 104K (reads data/reference/questions_<V>.jsonl)")
    ap.add_argument("--judge", choices=["claude", "mech", "match", "none", "archived"], default="none")
    ap.add_argument("--corpus", default=None,
                    help="reference corpus with the chains for --judge match (default: beside the question file)")
    ap.add_argument("--judge-model", default=None, help="default QVF_JUDGE_MODEL / claude-opus-5")
    ap.add_argument("--budget-usd", type=float, default=0.10, help="hard stop for --judge claude")
    ap.add_argument("--baseline", default=None, help="second prediction file for paired McNemar")
    ap.add_argument("--rejudge-baseline", action="store_true")
    ap.add_argument("--reader-model", default="claude-haiku-4-5", help="for the $/q column")
    ap.add_argument("--limit", type=int, default=None, help="first N prediction rows in file order")
    ap.add_argument("--sample", type=int, default=None,
                    help="draw N questions stratified over qtype x property (see --seed)")
    ap.add_argument("--seed", type=int, default=71)
    ap.add_argument("--qids", default=None, help="file with one qid per line to restrict scoring")
    ap.add_argument("--out", default=None, help="judged rows jsonl (refuses to overwrite)")
    ap.add_argument("--out-md", default=None, help="markdown table (refuses to overwrite)")
    a = ap.parse_args(argv)

    for p in (a.out, a.out_md):
        if p and Path(p).exists():
            raise SystemExit(f"refusing to overwrite {p}")
    questions = {q["qid"]: q for q in loader.load_questions(a.questions, volume=a.volume)}
    qids = None
    if a.qids:
        qids = {l.strip() for l in Path(a.qids).read_text(encoding="utf-8").splitlines() if l.strip()}
    preds = load_preds(a.pred)
    sample_note = ""
    if a.sample:
        pool = {q: r for q, r in preds.items() if qids is None or q in qids}
        qids = stratified_sample(pool, questions, a.sample, a.seed)
        cells = sorted({(questions[q]["qtype"], loader.property_of(questions[q]["uid"])) for q in qids})
        sample_note = f"  sample={a.sample} seed={a.seed} stratified qtype x property ({len(cells)} cells)"
    elif a.limit:
        sample_note = f"  limit={a.limit} (first rows in file order, NOT a random sample)"
    judge = ClaudeJudgeRunner(a.judge_model, a.budget_usd) if a.judge == "claude" else None
    t0 = time.time()
    chains = load_chain_values(a.questions, a.volume, a.corpus) if a.judge == "match" else None
    rows = judge_rows(preds, questions, a.judge, judge, a.limit, qids, chains)
    L = [f"# WikiState eval  pred={a.pred}  judge={a.judge}  n_pred={len(preds)}  n_q={len(questions)}{sample_note}", ""]
    L += table(rows, a.reader_model)
    if a.judge != "archived":
        ag, nc = archived_agreement(rows)
        if nc:
            L += ["", f"agreement with archived judge_correct: {ag}/{nc} = {100 * ag / nc:.1f}%"]
            for t in loader.QTYPES:
                sub = {q: r for q, r in rows.items() if r["qtype"] == t}
                ag_t, nc_t = archived_agreement(sub)
                if nc_t:
                    L.append(f"  {t}: {ag_t}/{nc_t} = {100 * ag_t / nc_t:.1f}%")
    if a.baseline:
        base = load_preds(a.baseline)
        bmode = a.judge
        if a.judge == "claude" and not a.rejudge_baseline and all("archived_judge_correct" in r for r in base.values()):
            bmode = "archived"
        brows = judge_rows(base, questions, bmode, judge, None, set(rows), chains)
        w, l, p, n = mcnemar(rows, brows)
        L += ["", f"baseline={a.baseline} (judge={bmode})", ""] + table(brows, a.reader_model)
        L += ["", f"paired exact McNemar (pred vs baseline): wins {w} / losses {l}, p={p:.3g}, n={n}"]
    if judge is not None:
        L += ["", f"judge {judge.model}: calls {judge.calls}, spent ${judge.spent:.4f} "
                  f"(cap ${judge.budget:.2f}){'  ** BUDGET STOP **' if judge.stopped else ''}, "
                  f"usage {judge.j.total_usage}, FALLBACK rows (unjudged, re-run them) {judge.fallbacks}"]
    if chains is not None:
        L.append(f"--judge match: chain values of {len(chains)} histories")
    n_unj = sum(1 for r in rows.values() if r.get("judge_correct") is None)
    L += [f"unjudged rows: {n_unj}", f"wall {time.time() - t0:.1f}s"]
    text = "\n".join(L)
    print(text)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            for r in rows.values():
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    if a.out_md:
        Path(a.out_md).write_text(text + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
