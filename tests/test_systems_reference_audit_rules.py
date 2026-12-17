# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""Rules of the store audit on small synthetic cases (no data files, no model, no network).

    PYTHONDONTWRITEBYTECODE=1 python -m pytest tests/test_systems_reference_audit_rules.py -q -p no:cacheprovider
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from systems_reference.audit import match, steps, store_audit  # noqa: E402

ENTRY = {"uid": "u1", "slot": "employer",
         "chain": [{"value": "Paris Cit\u00e9 University", "date": "1990-03-01", "state_span": "I joined Paris Cit\u00e9 last week."},
                   {"value": "University of Bonn", "date": "1995-07-01", "state_span": "I now work at the University of Bonn."},
                   {"value": "Duke University", "date": "2001-02-01", "state_span": "I moved to Duke."}],
         "sessions": [{"date": "1990-03-05", "turns": ["I joined Paris Cit\u00e9 last week."]},
                      {"date": "1995-07-02", "turns": ["I now work at the University of Bonn."]},
                      {"date": "2001-02-03", "turns": ["I moved to Duke."]}]}


def test_norm_folds_accents_articles_and_ordinals():
    assert match.norm("The Paris Cit\u00e9 University") == " paris cite university "
    assert match.norm("member of the Third Parliament") == " member of 3rd parliament "
    assert match.norm("St. Mary\u2019s - North") == " st marys north "


def test_chain_forms_and_question_spec():
    ch = match.Chain(ENTRY)
    assert ch.find("Paris Cit\u00e9 University", match.norm("we met at paris cite in 1990")) >= 0
    spec = match.qspec(ch, "change_count", "(Today is 1999-01-01.) How many times did I change my employer?", 1)
    assert spec["required"] == ["Paris Cit\u00e9 University", "University of Bonn"] and spec["gold_ok"]
    assert spec["need"] == "all values"
    spec = match.qspec(ch, "longest_tenure", "(Today is 2002-01-01.) Where did I stay longest?", "University of Bonn")
    assert spec["required"] == ["University of Bonn", "Duke University"] and spec["need"] == "needs a middle value"
    assert match.pos_label("Duke University", spec) == "latest value"


def test_arrival_and_categories():
    ch = match.Chain(ENTRY)
    spec = match.qspec(ch, "change_count", "(Today is 1999-01-01.) How many times did I change my employer?", 1)
    a = match.arrival(spec, ch, "- (session date: 1995-07-02) I now work at the University of Bonn.", False)
    assert a["state"] == "not arrived" and a["missing"] == ["Paris Cit\u00e9 University"]
    vstat = {"Paris Cit\u00e9 University": {"present": False, "year_ok": False}, "University of Bonn": {"present": True, "year_ok": True}}
    assert store_audit.categorize(False, a, vstat)[0] == store_audit.CAT_W == "lost_at_writing"
    vstat["Paris Cit\u00e9 University"] = {"present": True, "year_ok": True}
    assert store_audit.categorize(False, a, vstat)[0] == "lost_at_retrieval"
    assert store_audit.categorize(False, a, None)[0] == "value_not_in_reader_input_store_unreadable"
    a2 = match.arrival(spec, ch, "1990 Paris Cite University; 1995 University of Bonn", False)
    assert a2["dated_state"] == "values and years arrived"
    assert store_audit.categorize(False, a2, vstat)[0] == "lost_at_reading"
    assert store_audit.categorize(True, a2, vstat)[0] == "correct"


def test_store_view_and_three_step_rule():
    M = store_audit.Matcher(ENTRY)
    store = store_audit.rebuild_verbatim(ENTRY)
    vrows = store_audit.audit_values("bm25", "u1", M, store)
    assert [r["present"] for r in vrows] == [True, True, True] and [r["year_ok"] for r in vrows] == [True, True, True]
    assert store_audit.audit_values("bm25", "u1", M, {"items": [{"t": "I joined Paris Cite.", "dstart": []}]})[0]["year_ok"] is False
    x = {"correct": False, "category": "lost_at_retrieval", "required": ["University of Bonn"],
         "store": {"University of Bonn": {"present": True, "year_ok": False}}, "input": {"all_values_and_years": False,
                                                                                     "missing": ["University of Bonn"], "values_without_year_nearby": []}}
    assert steps.step_wide(x) == "writing" and steps.step_narrow(x) == "writing"
    x["store"]["University of Bonn"]["year_ok"] = True
    assert steps.step_wide(x) == "retrieval"
    assert steps.step_wide({"correct": False, "category": "lost_at_reading"}) == "reading"
    assert steps.step_wide({"correct": False, "category": "value_not_in_reader_input_store_unreadable"}) == "not_separable"
    t = steps.tally({"s": [x, {"correct": True}]}, ["s"], steps.step_wide)
    assert t["n_wrong"] == 1 and t["retrieval"] == 1 and t["retrieval_pct"] == 100.0


def test_split_items_and_join_rows():
    mt = "- (session date: 2000-01-01)\nline a\n- (session date: 2001-01-01)\nline b"
    assert store_audit.split_items(mt) == ["(session date: 2000-01-01)\nline a", "(session date: 2001-01-01)\nline b"]
    assert store_audit.split_items("(no memories retrieved)") == []
    rows = [{"question_id": "q", "uid": "u", "answer": "A", "judge_correct": False, "judge_fallback": False, "judge_model": "j",
             "memories_n": 2, "reader_error": None}]
    unit, merged, judged = steps.shipped_join_inputs(rows, [{"question_id": "q", "memtext": mt}], "bm25")
    j = steps.join_rows("u", ["q"], unit, merged, judged)
    assert j["scored"]["q"]["judge_correct"] is False and j["rows_all"][0]["memtext_full"] == mt and not j["problems"]
    rows[0]["reader_error"] = "timeout"
    unit, merged, judged = steps.shipped_join_inputs(rows, [{"question_id": "q", "memtext": mt}], "bm25")
    assert steps.join_rows("u", ["q"], unit, merged, judged)["flags"]["q"]["reader_error"] is True


def test_sources_of_the_audit_table():
    main, cfg = steps.sources("main"), steps.sources("as_configured")
    assert main["bm25"] == ("rerun", "uncut") and main["hipporag2"] == ("first_run", "uncut") and main["mem0"] == ("rerun", "as_configured")
    assert main["timeline"] == ("first_run", "as_configured") and cfg["bm25"] == ("rerun", "as_configured")
    assert cfg["txtai"] == ("first_run", "as_configured")
    assert len(main) == len(cfg) == 13


def test_paired_statistics():
    from systems_reference import stats
    assert stats.mcnemar_exact(0, 0) == 1.0 and abs(stats.mcnemar_exact(11, 1) - 0.00634765625) < 1e-12
    assert stats.holm([0.01, 0.04, 0.03]) == [0.03, 0.06, 0.06]
    a = {f"u{i}_q{j}": (i + j) % 3 != 0 for i in range(6) for j in range(4)}
    b = {q: not v for q, v in a.items()}
    uid_of = {q: q.split("_")[0] for q in a}
    p1 = stats.paired(a, b, list(a), uid_of, "k", 200)
    p2 = stats.paired(a, b, list(a), uid_of, "k", 200)
    assert p1 == p2 and p1["wins"] == 16 and p1["losses"] == 8 and p1["clusters"] == 6
    assert stats.verdict_h1({"diff": 9.0, "p": 0.01, "cluster_ci": [1, 2]}) == stats.V_QVF
    assert stats.verdict_neu1({"diff": 1.0, "p": 0.5, "cluster_ci": [-3.0, 4.0]}) == stats.V1_NONE
