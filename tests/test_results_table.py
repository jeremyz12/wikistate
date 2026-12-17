# -*- coding: utf-8 -*-
"""Zero-cost tests of RESULTS.md: it equals what wikistate/results_table.py writes from the shipped rows, its counts
under the archived judge equal outputs/index.json, and the answer priors are those that the documents state."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from wikistate import loader  # noqa: E402
from wikistate import results_table as rt  # noqa: E402


@pytest.fixture(scope="module")
def text():
    return rt.render(ROOT)


def test_results_md_is_up_to_date(text):
    assert (ROOT / "RESULTS.md").read_bytes() == text.encode("utf-8")


def test_every_shipped_row_file_is_in_the_table(text):
    files = rt.row_files(ROOT)
    assert len(files) == len({f for f, _, _ in files}) >= 63
    for rel, _, _ in files:
        assert f"| `{rel}` |" in text, rel


def test_archived_counts_equal_the_index():
    ix = json.loads((ROOT / "outputs" / "index.json").read_text(encoding="utf-8"))
    mech = loader.import_script("mech_consistency_check").mech_extract
    chains = rt.chain_values(ROOT)
    for f in ix["files"][:6] + ix["held_out_histories"]["files"]:
        r = rt.score_file(ROOT, f["path"], chains, mech)
        assert (r["rows"], r["judge"]) == (f["rows"], f["correct"]), f["path"]


def test_reference_design_at_104K():
    mech = loader.import_script("mech_consistency_check").mech_extract
    r = rt.score_file(ROOT, "outputs/qvf/rows/qvf_104K_run1.jsonl", rt.chain_values(ROOT), mech)
    assert (r["judge"], r["scorer"]) == (81, 79)          # README.md, Quick start; wikistate/README.md
    lo, hi = r["ci_judge"]
    assert lo < 67.5 < hi


def test_answer_priors():
    got = {label.split(" (")[0] + ("" if "same questions" in label or "(" not in label else " oos"):
           (sum(k for k, _ in p["by_type"].values()), sum(n for _, n in p["by_type"].values()),
            p["by_type"]["longest_tenure"][0])
           for label, p in rt.priors(ROOT)}
    assert got == {"core set, 104K": (47, 120, 24), "core set, 104K oos": (44, 120, 24),
                   "14K volume, 144 histories": (223, 576, 126), "held-out set, 104K": (40, 120, 22)}
