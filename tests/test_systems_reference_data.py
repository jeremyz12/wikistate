# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""The shipped reader inputs, store exports and audit steps of the thirteen systems, recomputed (no model, no network).

    PYTHONDONTWRITEBYTECODE=1 python -m pytest tests/test_systems_reference_data.py -q -p no:cacheprovider

The tests read data/reference/ and outputs/systems/ of the package and are skipped when these files are absent.
(SYSREF_TEST_EXTRA_ROOTS, a path list, adds roots that are searched after the package root; it serves to run the tests
on a package assembled in parts.)
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from systems_reference import verify  # noqa: E402
from systems_reference.audit import steps  # noqa: E402

EXTRA = [p for p in os.environ.get("SYSREF_TEST_EXTRA_ROOTS", "").split(os.pathsep) if p]
P = steps.resolver(ROOT, EXTRA)
NEEDED = ["data/reference/corpus_104K.json", "data/reference/questions_104K.jsonl", "outputs/systems/inputs/index.json",
          "outputs/systems/stores/index.json", "outputs/systems/audit/steps_main.jsonl", "outputs/systems/first_run/bm25_uncut.jsonl"]
pytestmark = pytest.mark.skipif(not all(P(x).exists() for x in NEEDED), reason="shipped system data not present")


@pytest.mark.parametrize("name", [n for n in verify.CHECKS])
def test_verify_check(name):
    r = verify.run(ROOT, only=[name], audit=False, fallback=EXTRA)[name]
    assert r["ok"], {k: v for k, v in r.items() if k != "ok"}


def test_masked_records_carry_the_hash_of_the_shipped_text():
    import hashlib
    import json
    index = json.loads(P("outputs/systems/inputs/index.json").read_text(encoding="utf-8"))
    masked = []
    for e in index["files"]:
        recs = [json.loads(x) for x in P(e["path"]).read_text(encoding="utf-8").splitlines() if x.strip()]
        masked += [(e["path"], r["question_id"]) for r in recs if r.get("masked")]
        assert e.get("records_masked", 0) == sum(1 for r in recs if r.get("masked")), e["path"]
        for r in recs:
            assert hashlib.sha256(r["memtext"].encode("utf-8")).hexdigest() == r["memtext_sha256"], (e["path"], r["question_id"])
            assert len(r["memtext"]) == r["memtext_chars"], (e["path"], r["question_id"])
    assert sorted(masked) == [("outputs/systems/inputs/first_run/engram_bt_as_configured.jsonl", "wikiP39034_v30bcc"),
                              ("outputs/systems/inputs/rerun/engram_bt_as_configured.jsonl", "wikiP39034_v30bcc")]


@pytest.mark.parametrize("reading,total", [("main", (1362, 204, 854, 138, 166)), ("as_configured", (1402, 204, 900, 132, 166))])
def test_store_audit_reproduces_every_wrong_answer(reading, total):
    res = steps.audit_reading(ROOT, reading, fallback=EXTRA)
    assert not res["problems"], res["problems"][:5]
    rows = steps.per_system_rows(res["three_step"], [s for s in steps.OA.SYSTEMS])
    assert rows[-1][1:] == total
    import json
    exp = {(r["system"], r["question_id"]): (r["step"], r["audit_category"])
           for r in map(json.loads, P(f"outputs/systems/audit/steps_{reading}.jsonl").read_text(encoding="utf-8").splitlines())}
    got = {(x["system"], x["qid"]): (x["step"], x["audit_category"]) for x in res["three_step"]["per_question"]}
    assert got == exp


PRINTED_HOLM = {"timeline": "1.2e-06", "letta_fs": "2.1e-07", "atma_style": "4.1e-10", "graphiti_kuzu": "1.4e-18", "hipporag2": "1.1e-15",
                "lgstore": "2.6e-18", "amem": "2.8e-19", "engram_bt": "2.2e-20", "txtai": "2.2e-20", "convmemory_v3": "1.6e-19",
                "memorybank_style": "1.2e-20", "mem0": "4.8e-20", "bm25": "6.8e-21"}
PRINTED_ACC = {"timeline": 39.2, "letta_fs": 30.8, "atma_style": 26.7, "graphiti_kuzu": 11.7, "hipporag2": 11.7, "lgstore": 7.5, "amem": 6.7,
               "engram_bt": 5.8, "txtai": 5.8, "convmemory_v3": 5.8, "memorybank_style": 5.0, "mem0": 4.2, "bm25": 4.2}
PRINTED_NEUTRAL = {"timeline": 45.8, "atma_style": 39.2, "graphiti_kuzu": 12.5, "hipporag2": 13.3, "lgstore": 10.8, "amem": 10.8,
                   "engram_bt": 9.2, "txtai": 10.8, "convmemory_v3": 8.3, "memorybank_style": 5.8, "mem0": 5.0, "bm25": 8.3}


def test_stats_reproduce_the_printed_system_comparisons():
    from systems_reference import stats
    if not all(P(v).exists() for v in stats.REFS.values()):
        pytest.skip("reference rows not present")
    c = stats.comparisons(ROOT, EXTRA)
    t = c["reference_minus_system_Q_r1"]
    assert {x: f"{v['holm_p']:.1e}" for x, v in t.items()} == PRINTED_HOLM
    assert {x: round(v["system_acc"], 1) for x, v in t.items()} == PRINTED_ACC
    assert {x: round(67.5 - v["system_acc"], 1) for x, v in t.items()} == {x: round(v["diff"], 1) for x, v in t.items()}
    assert f"{c['all_Q_r1']['holm_max']:.1e}" == "1.2e-06" and c["all_Q_r1"]["n_qvf_higher"] == 13
    assert f"{c['reference_minus_neutral_Q_r1_holm_max']:.1e}" == "5.4e-04"
    assert {x: round(v["neutral_acc"], 1) for x, v in c["neutral_minus_main"].items()} == PRINTED_NEUTRAL
    a = c["neutral_minus_main"]["atma_style"]
    assert (round(a["diff"], 1), a["wins"], a["losses"], f"{a['p']:.2g}", [round(x, 1) for x in a["ci"]]) == (12.5, 19, 4, "0.0026", [4.2, 20.8])
    assert round(c["neutral_minus_main_median"], 1) == 3.3 and sorted(c["neutral_minus_main_counts"].values()) == [1, 5, 6]
    h = c["uncut_minus_as_configured"]["hipporag2"]
    assert (round(h["diff"], 1), h["wins"], h["losses"]) == (8.3, 11, 1) and h["verdict"] == stats.H2_YES
    assert round(c["uncut_minus_as_configured_median"], 1) == 4.2
    assert {x for x, v in c["uncut_minus_as_configured"].items() if v["verdict"] == stats.H2_NONE} == {"bm25", "amem", "memorybank_style"}
    r = c["system_minus_F3"]["timeline|neutral"]
    assert (r["k"], r["k_ref"], r["wins"], r["losses"], round(r["p"], 2)) == (55, 53, 20, 18, 0.87)
    assert max(v["k"] for k, v in c["system_minus_F3"].items() if "|" not in k) == 47
    m = {x: v["p"] for x, v in c["system_minus_M1"].items() if "|" not in x}
    top3 = sorted(m, key=m.get)[:3]
    assert set(top3) == {"letta_fs", "timeline", "atma_style"} and f"{max(m[x] for x in top3):.1e}" == "1.9e-04"
    assert round(min(v for x, v in m.items() if x not in ("letta_fs", "timeline", "atma_style")), 2) == 0.33
