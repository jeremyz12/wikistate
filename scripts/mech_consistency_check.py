# -*- coding: utf-8 -*-
"""Mechanical consistency check of the judge on count questions.

Scope of the original check: count questions with a numeric gold (change_count and
count_before). Mechanical extraction rule v2 (frozen; any change needs a new version number):
  1) pre-processing: strip dates (YYYY-MM-DD, Month DD, YYYY), ordinals (18th, ...) and
     stand-alone years 1800-2100;
  2) candidates = the remaining stand-alone integers + number words (one..twenty, once=1,
     twice=2);
  3) mechanical answer = the first candidate (count answers usually state the number first);
     no candidate = the row is not counted;
  4) mechanical verdict = (mechanical answer == gold); agreement = mean(judge == mechanical).
  Rule v1 (last candidate, no number words) agreed on 92.20%; all 8 sampled disagreements were
  extraction errors (a year or a term number at the end of the sentence), not judge errors,
  hence v2.

This release imports only ``mech_extract`` from this file (``--judge mech`` of the evaluation
harness); ``main`` reads result files that are not part of the package.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARMS = ["wsc_v2_direct", "wsc_v2_filter", "wsc_v2_usability",
        "wsc_v2_compile", "wsc_v2_smw", "wsc_v2_smoc", "wsc_v2_smoc_v43",
        "wsc_v2_smoc_slot", "wsc_v2_smoc_v43_slot"]
QTYPES = {"change_count", "count_before"}
MONTHS = ("January|February|March|April|May|June|July|August|September|"
          "October|November|December")
DATE = re.compile(r"\d{4}-\d{2}(-\d{2})?|(?:%s)\s+\d{1,2}(?:,\s*\d{4})?"
                  % MONTHS)
ORD = re.compile(r"\b\d+(?:st|nd|rd|th)\b")
INT = re.compile(r"(?<![\d.])(\d+)(?![\d.])")
WORDS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve "
    "thirteen fourteen fifteen sixteen seventeen eighteen nineteen "
    "twenty".split())}
WORDS.update(once=1, twice=2)
WORDRE = re.compile(r"\b(%s)\b" % "|".join(WORDS), re.I)


def mech_extract(text: str):
    text = ORD.sub(" ", DATE.sub(" ", text or ""))
    cands = []
    for m in re.finditer(r"%s|%s" % (INT.pattern, WORDRE.pattern), text,
                         re.I):
        tok = m.group(0)
        if tok.isdigit():
            if not 1800 <= int(tok) <= 2100:
                cands.append((m.start(), int(tok)))
        else:
            cands.append((m.start(), WORDS[tok.lower()]))
    return min(cands)[1] if cands else None


def main() -> int:
    out = open(ROOT / "results/mech_consistency_20260830.jsonl", "w",
               encoding="utf-8")
    tot = agree = noext = 0
    per = {}
    for arm in ARMS:
        rows = [json.loads(l) for l in
                open(ROOT / f"results/{arm}.jsonl", encoding="utf-8")]
        a = n = 0
        for r in rows:
            if r.get("question_type") not in QTYPES:
                continue
            try:
                gold = int(str(r["gold_answer"]).strip())
            except ValueError:
                continue
            mech = mech_extract(r.get("answer", ""))
            if mech is None:
                noext += 1
                continue
            ok = (mech == gold) == bool(r["judge_correct"])
            out.write(json.dumps({
                "arm": arm, "question_id": r["question_id"], "gold": gold,
                "mech": mech, "mech_correct": mech == gold,
                "judge_correct": bool(r["judge_correct"]),
                "agree": ok}, ensure_ascii=False) + "\n")
            n += 1
            a += ok
        per[arm] = (a, n)
        tot += n
        agree += a
    for arm, (a, n) in per.items():
        print(f"{arm:24s} {a}/{n} = {a / max(1, n) * 100:.2f}%")
    print(f"TOTAL {agree}/{tot} = {agree / tot * 100:.2f}%  "
          f"(no extractable answer in {noext} rows, not counted)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
