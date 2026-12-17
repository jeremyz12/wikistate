# -*- coding: utf-8 -*-
"""Zero-cost tests added for the r2 release package: corpus revision, licence files, datasheet, package
hygiene (English only, no open-decision marker, no internal label) and the evidence-only set.

    PYTHONDONTWRITEBYTECODE=1 python -m pytest tests -q -p no:cacheprovider
"""
from __future__ import annotations

import ast
import bisect
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from wikistate import loader  # noqa: E402

# sha256 of the r2 source corpora (before the release transformations) and of the unchanged question sets
R2_SOURCE_SHA256 = {
    "14K": "2bddc087ae381a0ce4490355c82186e207747e6595c162d10fca195d521ad150",
    "42K": "968afb6bd46ac5b6f35b33103a5d54ddd8f795bbbc674ea6279643f1641530f9",
    "104K": "d1cadc851b958ba464a607991e2b63633d28951431bf7c9ed23b2fc1c910f189",
}
QUESTION_SHA256 = {
    "14K": "4745f5e37a29d6af534fe83485738c60c8a16a137dfe54eb1ec7d7303dea5c23",
    "42K": "b32e717e58b2cfbb1f16232ef7d8156b556c42a8c68e90b59c356be7047000fd",
    "104K": "fadfcce1da79cb9d4814cb7b6ed8900212a4bf365623d433d99e57fdf500f4e6",
}
OPEN_MARKER = "TO" + "DO"                      # written in two parts so that this file does not contain it
# Han ideographs, CJK punctuation and full-width forms, given as code points so that this file stays ASCII
_HAN_RANGES = ((0x2E80, 0x2FDF), (0x3000, 0x303F), (0x3400, 0x4DBF), (0x4E00, 0x9FFF), (0xF900, 0xFAFF), (0xFF00, 0xFFEF))
HAN_RE = re.compile("[" + "".join(chr(a) + "-" + chr(b) for a, b in _HAN_RANGES) + "]")
LABEL_RE = re.compile(r"(?<![A-Za-z0-9])b\d{2,3}(?![A-Za-z0-9])")
HELD_OUT_CORPUS_FILES = ("data/held_out_histories/reference/corpus_104K_held_out.json", "data/held_out_histories/eval/corpus_104K_held_out.eval.json")
GE = ROOT / "data" / "evidence_only"
GE_FILES = {"items": ("reference/items.jsonl", "eval/items.eval.jsonl", 21682),
            "ablation": ("reference/items_ablation.jsonl", "eval/items_ablation.eval.jsonl", 3456)}
GE_EVAL_KEYS = ["id", "uid", "slot", "question", "packet"]


def _text_files():
    for p in sorted((_p for _p in ROOT.rglob("*") if ".git" not in _p.relative_to(ROOT).parts)):
        if p.is_file() and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts and p.suffix != ".pyc":
            yield p


def _is_dialogue_file(rel: str) -> bool:
    return (rel.startswith("data/eval/") or rel.startswith("data/reference/corpus_")
            or (rel.startswith("data/reference/questions_") and rel.endswith(".jsonl"))
            or (rel.startswith("data/evidence_only/") and rel.endswith(".jsonl")))


def _jsonl(p: Path) -> list:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def test_built_from_r2_corpora():
    m = loader.manifest()
    assert m["release"] == "r3" and m["corpus_revision"] == "r2"       # release r3 ships the r2 corpora
    for v in loader.VOLUMES:
        for rel in (f"data/reference/corpus_{v}.json", f"data/eval/corpus_{v}.eval.json"):
            assert m["files"][rel]["source_sha256"] == R2_SOURCE_SHA256[v], rel
        for rel in (f"data/reference/questions_{v}.jsonl", f"data/eval/questions_{v}.eval.jsonl"):
            assert m["files"][rel]["source_sha256"] == QUESTION_SHA256[v], rel


def test_r2_counts():
    assert loader.EXPECTED["104K"]["sessions"] == 10228 and loader.EXPECTED["104K"]["turns"] == 51140
    assert loader.EXPECTED["14K"]["sessions"] == 5526 and loader.EXPECTED["42K"]["sessions"] == 3710


def test_licence_files():
    lic = (ROOT / "data" / "LICENSE-DATA.md").read_text(encoding="utf-8")
    for needle in ("CC0 1.0", "STALE", "creativecommons.org/licenses/by/4.0", "Changes made to the STALE material",
                   "LongMemEval", "Copyright (c) 2024 Di Wu", "Permission is hereby granted", "ShareGPT", "UltraChat",
                   "NOT licence conditions"):
        assert needle in lic, needle
    # the eight changes made to the STALE material, numbered in this order
    changes = ("Selection", "Truncation", "Sentence deletion", "Re-assembly into other histories",
               "Insertion of lines written for this dataset", "De-duplication", "Sentence moves", "Dates")
    for i, change in enumerate(changes, 1):
        assert f"\n{i}. **{change}.**" in lic, change
    # re-assembly means: sessions of different STALE histories end up in one history of an unrelated chain;
    # it must not be confused with the insertion of our own lines
    start = lic.index("**Re-assembly into other histories.**")
    item = lic[start:lic.index("**Insertion of lines written for this dataset.**")]
    for needle in ("different STALE histories", "one WikiState history", "nothing to do with"):
        assert needle in " ".join(item.split()), needle
    # the three use requests: no re-identification, no inference about real people, no training
    req = " ".join(lic[lic.index("## 6. Requests to users"):lic.index("## 7.")].split())
    for needle in ("re-identify", "infer anything about real people", "do not use the data to train models"):
        assert needle in req, needle
    assert "They are **not** conditions of any licence" in req
    notice = (ROOT / "data" / "third_party" / "LongMemEval_LICENSE").read_text(encoding="utf-8")
    assert notice.startswith("MIT License\n\nCopyright (c) 2024 Di Wu\n")
    assert "The above copyright notice and this permission notice shall be included in all" in notice
    assert notice.strip() in lic                                       # the notice inside LICENSE-DATA.md is the same text
    assert not re.search(r"\{\{[A-Z_]+\}\}", lic)                    # no unfilled template field


def test_final_package_has_no_open_decision():
    """The package is final: the three author decisions are recorded, nothing is marked as open."""
    m = loader.manifest()
    assert m["status"] == "final"
    assert set(m["author_decisions"]) >= {"D1", "D2", "D3"} and "pending_author_decisions" not in m
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert not re.search(r"\{\{[A-Z_]+\}\}", readme)
    assert (ROOT / "docs" / "DATASHEET.md").exists() and not (ROOT / "docs" / "DATASHEET_PENDING.md").exists()
    left = [p.relative_to(ROOT).as_posix() for p in _text_files()
            if not _is_dialogue_file(p.relative_to(ROOT).as_posix())
            and OPEN_MARKER in p.read_text(encoding="utf-8", errors="ignore")]
    assert left == []


def test_package_is_english_and_carries_no_internal_label():
    for p in _text_files():
        rel = p.relative_to(ROOT).as_posix()
        text = p.read_text(encoding="utf-8", errors="ignore")
        # one announcing line of the held-out histories holds two ideographs; tests/test_held_out_histories.py pins them
        assert not HAN_RE.search(text) or rel in HELD_OUT_CORPUS_FILES, rel
        assert not LABEL_RE.search(text), rel
    names = [p.name.lower() for p in _text_files()]
    assert not any("keymap" in n or "provenance" in n and n != "build_provenance.json" for n in names)


def test_no_address_and_no_clock_time():
    """No address-like string with any top-level domain; no date with a clock time outside the dialogue files
    (the manifest carries dates only)."""
    address = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}\b")
    clock = re.compile(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d")
    for p in _text_files():
        rel = p.relative_to(ROOT).as_posix()
        text = p.read_text(encoding="utf-8", errors="ignore")
        assert not address.search(text), rel
        if rel == "data/reference/wikistate_chains.jsonld":
            # xsd:dateTime values of the Wikidata qualifier pq:P580, written as the RDF of Wikidata writes
            # a date: midnight UTC, no time of day (tests/test_chains_to_jsonld.py)
            assert {m[10:] for m in clock.findall(text)} <= {"T00:00"}, rel
        elif not _is_dialogue_file(rel):
            assert not clock.search(text), rel
    m = loader.manifest()
    assert re.fullmatch(r"\d{4}-\d\d-\d\d", m["created"])


def test_readme_describes_the_reference_fields():
    """The README names every field that the reference corpus has and the eval corpus has not."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for v in loader.VOLUMES:
        ref = json.loads((ROOT / "data" / "reference" / f"corpus_{v}.json").read_text(encoding="utf-8"))
        ev = json.loads((ROOT / "data" / "eval" / f"corpus_{v}.eval.json").read_text(encoding="utf-8"))
        extra = set().union(*(set(e) for e in ref)) - set().union(*(set(e) for e in ev))
        assert extra == {"chain", "v30_build"}, (v, extra)
        for field in sorted(extra) + ["chain_index"]:
            assert f"`{field}`" in readme, field
        assert not any("probing_queries" in e for e in ref + ev)   # the field (the word stays in `v30_build`)


def test_datasheet_describes_the_r2_corpora():
    ds = (ROOT / "docs" / "DATASHEET.md").read_text(encoding="utf-8")
    assert "10,228" in ds and "51,140" in ds                   # 104K sessions / turns of r2
    assert "10,235" not in ds and "51,175" not in ds           # the superseded first construction
    flat = " ".join(ds.split())
    for needle in ("did not pass its own acceptance", "refuted", "97.6% / 99.2% / 99.2%", "93.9% / 96.7% / 97.5%",
                   "46.9% / 50.0% / 53.1%", "56.3%", "41.7% / 41.7% / 44.2%", "126 of 144", "53 remain",
                   "161 / 129 / 340", "53 / 43 / 117", "1423", "CC BY 4.0", "MIT"):
        assert needle in flat, needle
    human = " ".join(ds[ds.index("## 8. Human verification"):ds.index("## 9.")].split())
    assert "pending" not in human                              # release r3 reports the check of 60 golds
    for needle in ("60 of 60 equal the released golds", "confirmed all 14"):
        assert needle in human, needle
    for needle in ("88 of the 630", "102 of the 576", "Seven of the thirteen adapters"):
        assert needle in flat, needle


def test_manifest_lists_this_file_and_notices():
    files = loader.manifest()["files"]
    for rel in ("data/LICENSE-DATA.md", "data/third_party/LongMemEval_LICENSE", "docs/DATASHEET.md",
                "data/evidence_only/README.md", "data/evidence_only/reference/items.jsonl",
                "tests/test_wikistate_v30c_r2_additions.py", "tests/test_wikistate_v30c_release.py"):
        assert rel in files, rel
    json.dumps(files)  # serialisable


def test_shipped_code_parses():
    for rel in ("qvf/judge.py", "qvf/config.py", "scripts/gen_wsc_v2.py", "scripts/mech_consistency_check.py",
                "wikistate/loader.py", "wikistate/eval_wikistate.py"):
        ast.parse((ROOT / rel).read_text(encoding="utf-8"))


# ----------------------------------------------------------------------------- evidence-only set
def _ge_gold(row: dict, chain: list):
    real = [c["value"] for c in chain]
    vals = row.get("twin_values") or real
    dates = [date.fromisoformat(c["date"]) for c in chain]
    if row["qtype"] == "PREM":
        return "premise_holds" if row["member"] == "a_trunc" else f"premise_outdated|current={vals[-1]}"
    ref = date.fromisoformat(row["reference_date"])
    j = bisect.bisect_right(dates, ref) - 1
    if row["qtype"] == "VA":
        return "NOT_STATED" if j < 0 else vals[j]
    if row["qtype"] == "CC":
        return max(0, sum(1 for x in dates if x <= ref) - 1)
    return len({v for v, x in zip(real, dates) if x < ref})


def test_evidence_only_set():
    chains = {e["uid"]: e["chain"] for e in loader.load_corpus(volume="14K")}
    seen = set()
    for name, (ref_rel, ev_rel, n) in GE_FILES.items():
        ref, ev = _jsonl(GE / ref_rel), _jsonl(GE / ev_rel)
        assert len(ref) == len(ev) == n, name
        assert ev == [{k: r[k] for k in GE_EVAL_KEYS} for r in ref], name       # eval = reference without gold / labels
        assert {r["uid"] for r in ref} == set(chains), name                        # the 144 chains of the 14K volume
        ids = [r["id"] for r in ref]
        assert ids == sorted(ids) and len(set(ids)) == n and not (set(ids) & seen), name
        seen |= set(ids)
        assert all(re.fullmatch(r"ge-\d{6}", i) for i in ids), name
        assert all(re.fullmatch(r"gp-\d{5}", r["pair"]) for r in ref if "pair" in r), name
        for r in ref:
            assert _ge_gold(r, chains[r["uid"]]) == r["gold"], (name, r["id"])     # golds follow the shipped chains
            vals = r.get("twin_values") or [c["value"] for c in chains[r["uid"]]]
            if r["qtype"] == "PREM":
                assert r["premise"] == vals[-2] and r["current_value"] == vals[-1], r["id"]
            assert not ({"pid", "pair_id", "cf_qid", "vol", "readers"} & set(r)), r["id"]
    assert len(seen) == 21682 + 3456


def test_evidence_only_subsets_of_the_paper():
    """The subsets named in data/evidence_only/README.md, selected from the shipped fields."""
    ref = _jsonl(GE / "reference" / "items.jsonl")

    def clean(r):
        return not r.get("exclude")

    value_count = [r for r in ref if r["block"] in ("A_base_P1", "B_pairs_P1") and clean(r)]
    premise = [r for r in ref if r["block"] == "D_prem" and r["slot"] in ("employer", "team", "residence")
               and r["uid"] not in ("wikiP108029", "wikiP108035")]
    gate = [r for r in ref if r["block"] == "A_base_P1" and r.get("pos") in ("MID_FIRST", "MID_INNER", "BND_M1", "BND_0")
            and r["qtype"] in ("VA", "CC") and r.get("future") and clean(r)]
    x_pairs = [r for r in ref if r["block"] == "B_pairs_P1" and r.get("cls") == "X" and clean(r)]
    assert len(value_count) == 6619 and len(premise) == 196
    assert len(value_count) + len(premise) == 6815                      # the clean open items
    # a premise pair is the two members (a_trunc, b_full) of one chain; premise items carry no `pair` field
    assert len({r["uid"] for r in premise}) == 98 and sorted({r["member"] for r in premise}) == ["a_trunc", "b_full"]
    assert all(not r.get("exclude") for r in premise)
    assert len(gate) == 1611
    assert len(x_pairs) == 1254 and len({r["pair"] for r in x_pairs}) == 627
    assert len(gate) + len(x_pairs) + len(premise) == 3061              # the core set
    assert len(x_pairs) + len(premise) == 1450
    assert sum(r["block"] in ("A_base_P1", "B_pairs_P1", "D_prem") for r in ref) == 9384
    text = " ".join((GE / "README.md").read_text(encoding="utf-8").split())
    for needle in ("6,619", "6,815", "1,611", "1,254", "3,061", "1,450", "9,384", "11,424"):
        assert needle in text, needle
