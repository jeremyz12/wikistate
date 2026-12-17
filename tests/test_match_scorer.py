# -*- coding: utf-8 -*-
"""Zero-cost tests of the deterministic scorer (wikistate/match.py, ``--judge match``): its rules on invented
answers, its use in the evaluation harness, and its agreement with the archived judge verdicts of the shipped row
files, which wikistate/README.md reports."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from wikistate import eval_wikistate as ev  # noqa: E402
from wikistate import loader  # noqa: E402
from wikistate import match  # noqa: E402

MECH = loader.import_script("mech_consistency_check").mech_extract
CHAIN = ["Ohio State University", "Fermilab", "University of Zurich"]
FL_GOLD = "first: Ohio State University; most recent: University of Zurich"

# the half of the histories that was not looked at while the rules were written (drawn by history, seed 20261216)
EVALUATION_HALF = [
    "wikiP108006", "wikiP108016", "wikiP108044", "wikiP108046", "wikiP108902", "wikiP108904", "wikiP108907",
    "wikiP108908", "wikiP39002", "wikiP39014", "wikiP39019", "wikiP39022", "wikiP39027", "wikiP39034", "wikiP39043",
    "wikiP39914", "wikiP39915", "wikiP39916", "wikiP39918", "wikiP39919", "wikiP39920", "wikiP54004", "wikiP54009",
    "wikiP54012", "wikiP54030", "wikiP54923", "wikiP54925", "wikiP54926", "wikiP54928", "wikiP551930"]
# (rows, agreements, false accepts, false rejects) of wikistate/README.md, section "Deterministic scorer"
EXPECTED = {
    "all": {"all": (7560, 7264, 105, 191), "change_count": (1890, 1755, 64, 71), "count_before": (1890, 1855, 20, 15),
            "longest_tenure": (1890, 1800, 19, 71), "first_vs_last": (1890, 1854, 2, 34)},
    "evaluation_half": {"all": (3780, 3628, 49, 103), "change_count": (945, 864, 36, 45), "count_before": (945, 934, 6, 5),
                        "longest_tenure": (945, 901, 7, 37), "first_vs_last": (945, 929, 0, 16)},
}


def _s(qtype, gold, answer, chain=CHAIN):
    return match.score(qtype, gold, answer, chain, MECH)[0]


def test_normalisation():
    assert match.normalise("The  Royal London Hospital!") == ["royal", "london", "hospital"]
    assert match.normalise("Universit\u00e4t Z\u00fcrich & Co.") == ["universitat", "zurich", "and", "co"]
    assert match.normalise("Lotto Intermarch\u00e9 Ladies") == match.normalise("lotto intermarche ladies")


def test_answer_segment():
    assert match.answer_segment("Long reasoning about 3 things.\n\n**Answer: 2 changes**").strip() == "2 changes**"
    assert match.answer_segment("I count 2 values. Wait, the second is after the date, so 1 value.").strip().startswith(",")
    assert match.answer_segment("No marker here.") == "No marker here."


def test_count_types():
    assert _s("change_count", 2, "You changed your employer **2 times**.")
    assert _s("change_count", 2, "1. Ohio State\n2. Fermilab\n\nSo you changed twice.")
    assert not _s("change_count", 2, "You changed it three times.")
    assert not _s("change_count", 0, "I cannot tell from the history.")          # no number = incorrect
    assert _s("count_before", 1, "I first said 2 values. Actually, only 1 value counts before that date.")
    assert _s("count_before", 3, "Before 2001-05-01 (since 1999) you had 3 different employers.")   # dates and years skipped


def test_longest_tenure():
    assert _s("longest_tenure", "Ohio State University", "The longest was Ohio State University (2003-2008).")
    assert _s("longest_tenure", "Ohio State University", "the ohio-state university, then Fermilab for a short time")
    assert not _s("longest_tenure", "Ohio State University", "Fermilab, longer than Ohio State University.")
    assert not _s("longest_tenure", "Ohio State University", "Your longest employer was Fermilab.")
    assert not _s("longest_tenure", "Ohio State University",
                  "You mentioned Ohio State University, but I cannot determine which one you held the longest.")
    assert _s("longest_tenure", "Ohio State University", "Ohio State University", chain=[])       # no chain given


def test_first_vs_last():
    assert _s("first_vs_last", FL_GOLD, "Your first employer was Ohio State University and your most recent is the "
                                        "University of Zurich.")
    assert _s("first_vs_last", FL_GOLD, "# Your first and most recent employers\n\n**First:** Ohio State University\n\n"
                                        "**Most recent:** University of Zurich")
    assert _s("first_vs_last", FL_GOLD, "Your most recent employer is University of Zurich; the first was Ohio State "
                                        "University.")
    assert _s("first_vs_last", FL_GOLD, "Ohio State University -> Fermilab -> University of Zurich")   # order, no role words
    assert not _s("first_vs_last", FL_GOLD, "Your first employer was Fermilab and your most recent is University of Zurich "
                                            "(after Ohio State University).")
    assert not _s("first_vs_last", FL_GOLD, "Your most recent employer is University of Zurich.")
    assert not _s("first_vs_last", FL_GOLD, "Your first was Ohio State University; I don't have information about "
                                            "the most recent one.")


def test_harness_judge_match_needs_no_key(capsys):
    rc = ev.main(["--volume", "104K", "--pred", str(ROOT / "outputs" / "qvf" / "rows" / "qvf_104K_run1.jsonl"),
                  "--judge", "match"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "| all | 120 | 65.8 |" in out                                   # 79 of 120; the archived judge: 81 (67.5%)
    assert "agreement with archived judge_correct: 118/120 = 98.3%" in out
    assert "unjudged rows: 0" in out


def test_harness_finds_the_chain_of_the_held_out_histories():
    q = "data/held_out_histories/reference/questions_104K_held_out.jsonl"
    chains = ev.load_chain_values(str(ROOT / q), "104K")
    assert len(chains) == 30 and all(3 <= len(v) <= 8 for v in chains.values())
    assert ev.load_chain_values(None, "42K").keys() == {e["uid"] for e in loader.load_eval_corpus("42K")}


def _row_files():
    ix = json.loads((ROOT / "outputs" / "index.json").read_text(encoding="utf-8"))
    paths = [f["path"] for f in ix["files"]] + [f["path"] for f in ix["held_out_histories"]["files"]]
    paths += sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "outputs" / "qvf" / "rows").glob("*.jsonl"))
    return sorted(set(paths))


# by source over all rows: (rows, agreements, false accepts, false rejects)
EXPECTED_BY_SOURCE = {"qvf": (720, 711, 0, 9), "qvf_held_out": (240, 234, 2, 4), "plain": (360, 336, 7, 17),
                      "plain_held_out": (120, 116, 1, 3), "question_blind": (360, 334, 9, 17),
                      "systems_first_run": (3720, 3570, 50, 100), "systems_rerun": (2040, 1963, 36, 41)}


def _source(rel: str) -> str:
    if rel.startswith("outputs/held_out/"):
        return "qvf_held_out" if "/qvf/" in rel else "plain_held_out"
    if rel.startswith("outputs/qvf/"):
        return "qvf"
    if rel.startswith("outputs/readers/"):
        return "question_blind" if "question_blind" in rel else "plain"
    return "systems_first_run" if "/first_run/" in rel else "systems_rerun"


def test_agreement_with_the_archived_judge_as_documented():
    files = _row_files()
    assert len(files) == 63
    chains = {}
    for q in ("data/reference/questions_14K.jsonl", "data/held_out_histories/reference/questions_104K_held_out.jsonl"):
        chains.update(ev.load_chain_values(str(ROOT / q), "14K"))
    got = {k: {} for k in EXPECTED}
    by_source, per_file, reasons = {}, {}, {}
    judge_correct = 0
    half = set(EVALUATION_HALF)
    for rel in files:
        for line in (ROOT / rel).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            v = match.score(r["question_type"], r["gold_answer"], r.get("answer") or "", chains[r["uid"]], MECH)[0]
            j = bool(r["judge_correct"])
            n, a, fa, fr = by_source.get(_source(rel), (0, 0, 0, 0))
            by_source[_source(rel)] = (n + 1, a + (v == j), fa + (v and not j), fr + (j and not v))
            judge_correct += j
            if v != j:
                why = match.score(r["question_type"], r["gold_answer"], r.get("answer") or "", chains[r["uid"]], MECH)[1]
                k = (r["question_type"], "FA" if v else "FR", why.split(":")[0].split(" -> ")[0].rstrip("0123456789 "))
                reasons[k] = reasons.get(k, 0) + 1
            jc, sc = per_file.get(rel, (0, 0))
            per_file[rel] = (jc + j, sc + v)
            for part in ("all", "evaluation_half"):
                if part == "evaluation_half" and r["uid"] not in half:
                    continue
                for key in ("all", r["question_type"]):
                    n, a, fa, fr = got[part].get(key, (0, 0, 0, 0))
                    got[part][key] = (n + 1, a + (v == j), fa + (v and not j), fr + (j and not v))
    assert got == EXPECTED
    assert by_source == EXPECTED_BY_SOURCE
    assert judge_correct == 1679
    # the kinds of disagreement named in wikistate/README.md
    count_types = ("change_count", "count_before")
    assert sum(n for (t, d, _), n in reasons.items() if t in count_types) == 170
    assert sum(n for (t, d, _), n in reasons.items() if t in count_types and d == "FA") == 84
    assert sum(n for (t, d, w), n in reasons.items() if t in count_types and d == "FR" and w == "no number") == 37
    assert sum(n for (t, d, w), n in reasons.items() if t in count_types and d == "FR" and w == "number") == 49
    assert reasons[("longest_tenure", "FR", "gold value not named")] == 43
    assert reasons[("first_vs_last", "FR", "first or most recent value not named")] == 21
    assert reasons[("longest_tenure", "FR", "the answer declines or hedges")] + \
        reasons[("first_vs_last", "FR", "the answer declines or hedges")] == 21
    # per row file: |correct by the judge - correct by the scorer| sums to 132 rows over the 63 files (1.7 points of
    # accuracy on average); the largest difference is Timeline, first run, as configured: 47 against 31 of 120
    assert sum(abs(j - s) for j, s in per_file.values()) == 132
    worst = max(per_file, key=lambda f: abs(per_file[f][0] - per_file[f][1]))
    assert worst == "outputs/systems/first_run/timeline_as_configured.jsonl" and per_file[worst] == (47, 31)
    assert sorted(abs(j - s) for j, s in per_file.values())[-2] < 16
    assert per_file["outputs/qvf/rows/qvf_104K_run1.jsonl"] == (81, 79)
