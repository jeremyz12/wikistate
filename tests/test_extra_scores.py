# -*- coding: utf-8 -*-
"""Zero-cost tests of wikistate/extra_scores.py and RESULTS_extra.md (offline, no model, no key)."""
from __future__ import annotations

import itertools
import json
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from wikistate import extra_scores as xs  # noqa: E402
from wikistate import loader  # noqa: E402
from wikistate import results_table as rt  # noqa: E402


@pytest.fixture(scope="module")
def qsets():
    return xs.question_sets(ROOT)


@pytest.fixture(scope="module")
def scored():
    mech = loader.import_script("mech_consistency_check").mech_extract
    chains = rt.chain_values(ROOT)
    return {rel: xs.score_rows(ROOT, rel, chains, mech) for rel, _, _ in rt.row_files(ROOT)}


# ---------------------------------------------------------------------------------------------- the generated file
def test_results_extra_is_up_to_date():
    text = xs.render(ROOT)
    assert (ROOT / xs.OUTPUT).read_bytes() == text.encode("utf-8")
    assert xs.render(ROOT) == text                       # deterministic
    for rel, _, _ in rt.row_files(ROOT):
        assert f"`{rel}`" in text, rel


def test_check_mode(capsys):
    assert xs.main(["--check"]) == 0
    assert "up to date" in capsys.readouterr().out


# ---------------------------------------------------------------------------------------------- day dependence
def test_day_dependence_counts_of_the_datasheet(qsets):
    """docs/DATASHEET.md, section 6.6: 102 of the 576 golds of the 14K volume (21 of the 120 long-volume golds) depend
    on the synthetic day; by type 30 / 32 / 24 / 16; 125 (26) if 1 January dates are taken as years."""
    v14 = qsets["14K volume (144 histories)"]
    dep = [q for q in v14 if q["depends"]]
    assert len(v14) == 576 and len(dep) == 102
    by = {t: sum(q["qtype"] == t for q in dep) for t in xs.QTYPES}
    assert by == {"change_count": 30, "count_before": 32, "longest_tenure": 24, "first_vs_last": 16}
    assert sum(q["depends_jan1"] for q in v14) == 125
    core = qsets["core set (30 histories)"]
    assert (sum(q["depends"] for q in core), sum(q["depends_jan1"] for q in core)) == (21, 26)
    # the core set and the long extension are the same questions as in the 14K volume
    d14 = {q["qid"]: q["depends"] for q in v14}
    for label in ("core set (30 histories)", "long extension (84 histories)"):
        assert all(d14[q["qid"]] == q["depends"] for q in qsets[label])


def test_value_on_date_dependence_against_the_shipped_label(qsets):
    core = qsets["value-on-date, core set"]
    assert sum(q["depends"] for q in core) == sum(bool(q["synthetic_day_risk"]) for q in core) == 9
    assert all(q["depends"] == bool(q["synthetic_day_risk"]) for q in core)
    ho = qsets["value-on-date, held-out set"]
    assert sum(bool(q["synthetic_day_risk"]) for q in ho) == 13          # data/value_on_date/README.md
    assert sum(q["depends"] for q in ho) == 10


def test_possible_k():
    iv = [(date(2000, 1, 1), date(2000, 12, 31)), (date(2001, 3, 1), date(2001, 3, 1))]
    e, l = xs.earliest_latest(iv)
    assert xs.possible_k(e, l, date(2000, 6, 1)) == [0, 1]
    assert xs.possible_k(e, l, date(2001, 3, 1)) == [2]
    assert xs.possible_k(e, l, date(1999, 12, 31)) == [0]


def _brute_lt(chain, coarse, T):
    """Every unique longest tenure over all strictly increasing assignments of the coarse days (small cases only)."""
    g = loader.gen_wsc()
    iv = xs.intervals(chain, coarse, False)
    days = [[iv[i][0] + timedelta(days=k) for k in range((iv[i][1] - iv[i][0]).days + 1)] for i in range(len(chain))]
    out = set()
    for combo in itertools.product(*days):
        if all(a < b for a, b in zip(combo, combo[1:])):
            v, u = g.tenure_gold([{"value": c["value"], "date": x.isoformat()} for c, x in zip(chain, combo)], T)
            if u:
                out.add(v)
    return out


@pytest.mark.parametrize("chain,coarse,today", [
    ([("A", "2000-03-15"), ("B", "2000-05-10"), ("C", "2000-07-02")], {0: "month", 1: "month", 2: "month"}, "2000-08-20"),
    ([("A", "2000-03-15"), ("B", "2000-04-02"), ("C", "2000-05-30")], {1: "month"}, "2000-07-01"),
    ([("A", "2000-01-20"), ("B", "2000-02-15"), ("C", "2000-03-10")], {0: "month", 2: "month"}, "2000-03-12"),
    ([("A", "2000-01-05"), ("B", "2000-01-25"), ("C", "2000-02-20")], {1: "month", 2: "month"}, "2000-02-10"),
])
def test_longest_tenure_against_brute_force(chain, coarse, today):
    ch = [{"value": v, "date": d} for v, d in chain]
    T = date.fromisoformat(today)
    q = f"(Today is {today}.) Which employer did I hold the longest?"
    _, got = xs.possible_answers(ch, coarse, "longest_tenure", q, False)
    assert {x for x in got if x is not None} == _brute_lt(ch, coarse, T)


def test_a_question_without_coarse_dates_never_depends():
    ch = [{"value": "A", "date": "2000-01-10"}, {"value": "B", "date": "2003-05-01"}, {"value": "C", "date": "2009-02-02"}]
    for qt, q in (("change_count", "(Today is 2004-01-01.) How many times"), ("count_before", "before 2003-05-01?"),
                  ("longest_tenure", "(Today is 2010-01-01.) Which"), ("first_vs_last", "(Today is 2010-01-01.) What")):
        released, possible = xs.possible_answers(ch, {}, qt, q, False)
        assert possible == {released}


# ---------------------------------------------------------------------------------------------- scores
def test_fixed_answers_are_those_of_the_priors(qsets):
    pri = {label.split(" (")[0]: p["modes"] for label, p in rt.priors(ROOT) if "other 114" not in label}
    assert xs.fixed_answers(qsets["core set (30 histories)"]) == pri["core set, 104K"] == {"change_count": 1, "count_before": 2}
    assert xs.fixed_answers(qsets["held-out set (30 histories)"]) == pri["held-out set, 104K"]
    core = qsets["core set (30 histories)"]
    fx = xs.fixed_answers(core)
    lt_off = sum(xs.off_prior(q, fx) for q in core if q["qtype"] == "longest_tenure")
    assert lt_off == 30 - 24                                 # first value is the gold of 24 of 30 (RESULTS.md priors)


def test_intervals_use_the_resamples_of_results_md(scored):
    mech = loader.import_script("mech_consistency_check").mech_extract
    rel = "outputs/qvf/rows/qvf_104K_run1.jsonl"
    r = rt.score_file(ROOT, rel, rt.chain_values(ROOT), mech)
    s = xs.subset_stats(scored[rel]["rows"], lambda row: True, rel)
    assert (s["judge"], s["scorer"], s["n"]) == (r["judge"], r["scorer"], r["rows"]) == (81, 79, 120)
    assert s["ci_judge"] == r["ci_judge"] and s["ci_scorer"] == r["ci_scorer"]


def test_margin_of_the_reference_design_over_rule_3(scored):
    m = xs.paired_margin(scored["outputs/qvf/rows/qvf_104K_run1.jsonl"]["rows"],
                         scored["outputs/readers/question_blind_rule3_104K.jsonl"]["rows"],
                         "outputs/qvf/rows/qvf_104K_run1.jsonl")
    assert round(m["judge"], 1) == 23.3                      # 81 - 53 of 120 (RESULTS.md; docs/DATASHEET.md section 7)
    assert m["ci_judge"][0] < 23.3 < m["ci_judge"][1]
    assert m["higher"] + m["lower"] + m["equal"] == 30
    with pytest.raises(ValueError):
        xs.paired_margin(scored["outputs/qvf/rows/qvf_104K_run1.jsonl"]["rows"],
                         scored["outputs/held_out/qvf/rows/qvf_104K_held_out_run1.jsonl"]["rows"], "x")


def test_value_on_date_error_kinds():
    vals = ["Alpha University", "Beta Institute"]
    assert xs.vod_error_kind("**Answer: not stated**", "Alpha University", vals, False) == xs.ERROR_KINDS[0]
    assert xs.vod_error_kind("I cannot determine your employer on that date.", "Alpha University", vals, False) == xs.ERROR_KINDS[0]
    assert xs.vod_error_kind("Gamma Corp", "Alpha University", vals, False) == xs.ERROR_KINDS[1]
    assert xs.vod_error_kind("**Beta Institute**", "Alpha University", vals, False) == xs.ERROR_KINDS[2]
    assert xs.vod_error_kind("", "Alpha University", vals, False) == xs.ERROR_KINDS[3]
    assert xs.vod_error_kind("**Alpha University**", "Alpha University", vals, False) == "names the gold value"


def test_value_on_date_wrong_answers_are_classified(scored):
    chains = rt.chain_values(ROOT)
    rel = "outputs/value_on_date/rows/haiku_full_history_104K_value_on_date.jsonl"
    rows = scored[rel]["rows"]
    kinds = [xs.vod_error_kind(r["answer"], r["gold"], chains[r["uid"]], r["reader_error"]) for r in rows if not r["judge"]]
    assert len(kinds) == 120 - 17                            # RESULTS.md, value-on-date table
    assert all(k in xs.ERROR_KINDS or k == "names the gold value" for k in kinds)
