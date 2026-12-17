# -*- coding: utf-8 -*-
"""Zero-cost tests added for release r3: the data files are those of release r2, the documents name what is
shipped, no template marker is left, and the ledgers and rows of the reference design carry release ids and
give the numbers that the datasheet states.

    PYTHONDONTWRITEBYTECODE=1 python -m pytest tests/test_wikistate_v30c_r3_additions.py -q -p no:cacheprovider
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from wikistate import loader  # noqa: E402

VOLS = tuple(loader.VOLUMES)
DATA_PREFIXES = ("data/eval/", "data/reference/", "data/evidence_only/eval/", "data/evidence_only/reference/")
# sha256 over the lines "<path> <sha256>" of the 21 data files of release r2, sorted by path
R2_DATA_FILES_DIGEST = "076f70c18243ce567fb0f78d1381011be9628270bb4fe88fc6e3cab06f4372cc"
UID_RE = re.compile(r"^wikiP(?:108|39|54|551)\d+$")
KEPT_TYPES = ("start", "unclear", "unjudged", "ended")
CARDS = {"14K": (1615, 1318), "42K": (4946, 4226), "104K": (14657, 12292)}       # extracted, kept
CORRECT = {"14K": (115, 113), "42K": (99, 98), "104K": (81, 81)}                 # first read, second read
# template markers of the documents, written in parts so that this file does not hold them
MARKERS = ("R3-" + "SLOT", "R3-" + "VARIANT", "R3-" + "END", "@@" + "INCLUDE")
PLACEHOLDER_RE = re.compile(r"\{\{[A-Z0-9_]+\}\}")


def _files():
    for p in sorted((_p for _p in ROOT.rglob("*") if ".git" not in _p.relative_to(ROOT).parts)):
        if p.is_file() and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts and p.suffix != ".pyc":
            yield p.relative_to(ROOT).as_posix(), p


def _jsonl(p: Path) -> list:
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def _flat(rel: str) -> str:
    return " ".join((ROOT / rel).read_text(encoding="utf-8").split())


def test_release_r3_ships_the_data_files_of_release_r2():
    m = loader.manifest()
    assert m["release"] == "r3" and m["corpus_revision"] == "r2" and m["status"] == "final"
    data = sorted(rel for rel in m["files"] if rel.startswith(DATA_PREFIXES)
                  and rel not in ("data/reference/recent_subset_104K.json",   # added later; tests/test_recent_subset.py
                                  "data/reference/wikidata_links.jsonl",      # added later; tests/test_wikidata_links.py
                                  "data/reference/wikistate_chains.jsonld"))  # added later; tests/test_chains_to_jsonld.py
    assert len(data) == 21
    lines = "".join(f"{rel} {m['files'][rel]['sha256']}\n" for rel in data)
    assert hashlib.sha256(lines.encode("utf-8")).hexdigest() == R2_DATA_FILES_DIGEST
    assert all(m["files"][rel].get("same_as_release_r2") is True for rel in data)
    assert m["release_r3"]["data_files_identical_to_release_r2"] == 21
    for rel in data:                                                 # the files on disk, not only the manifest
        assert loader.sha256_file(ROOT / rel) == m["files"][rel]["sha256"], rel


def test_no_template_marker_left():
    for rel, p in _files():
        if rel.startswith("data/") and not rel.endswith(".md"):
            continue                                                 # corpus and question files: borrowed text
        text = p.read_text(encoding="utf-8", errors="ignore")
        for mark in MARKERS:
            assert mark not in text, (rel, mark)
        if not rel.startswith("outputs/"):
            assert not PLACEHOLDER_RE.search(text), rel


def test_documents_name_what_is_shipped():
    m = loader.manifest()
    readme = _flat("README.md") + " " + _flat("CHANGELOG.md")      # the history of the builds moved to CHANGELOG.md
    for needle in ("`qvf_reference/`", "`outputs/qvf/`", "`docs/QVF_REFERENCE.md`", "`wikistate/chain_rules.py`",
                   "`systems_reference/`", "`docs/SYSTEMS_REFERENCE.md`", "release r3", "The data did not change"):
        assert needle in readme, needle
    # the r2 sentences that are no longer true
    assert "only its judge module is here" not in readme
    assert "reference_implementation" not in m["not_included"]
    assert "qvf_reference" in (ROOT / "qvf" / "__init__.py").read_text(encoding="utf-8")
    assert "not part of the release package" not in (ROOT / "qvf" / "__init__.py").read_text(encoding="utf-8")
    scope = " ".join((ROOT / "LICENSE").read_text(encoding="utf-8").split())
    assert "the reference design" in scope and "outputs/" in scope and "data/LICENSE-DATA.md" in scope
    lic = _flat("data/LICENSE-DATA.md")
    assert "## 9. Ledgers, per-question outputs, reader inputs and store texts of the reported runs" in lic and "`outputs/`" in lic
    for rel in ("qvf_reference/__main__.py", "qvf_reference/write.py", "qvf_reference/read.py", "wikistate/chain_rules.py",
                "docs/QVF_REFERENCE.md", "requirements-qvf.txt", "tests/test_chain_rules.py"):
        assert rel in m["files"], rel
    top = {rel.split("/")[0] for rel in m["files"] if "/" in rel}
    assert top == {"data", "docs", "outputs", "qvf", "qvf_reference", "scripts", "systems_reference", "tests", "tools",
                   "wikistate"}
    for folder in sorted(top):
        assert f"`{folder}/" in readme, folder


def test_datasheet_reports_what_r3_added():
    ds = _flat("docs/DATASHEET.md")
    for needle in ("release r3", "### 3.5 Ledgers and per-question outputs of the reported runs", "### 4.1 Chain rules and what they leave out",
                   "### 7.4 Adapters, reader inputs and the store audit",
                   "### 4.2 Selection probe", "### 6.8 Text issues of the announcing lines", "### 7.3 Seven adapter defects",
                   "88 of the 630", "in 55 of the 144 chains", "102 of the 576", "The probe removed 5 persons for certain",
                   "1,615 / 4,946 / 14,657", "1,318 / 4,226 / 12,292", "115 and 113, 99 and 98, 81 and 81",
                   "`wikistate/chain_rules.py`", "`tests/test_chain_rules.py`"):
        assert needle in ds, needle


def test_third_party_prompt_is_marked():
    """The reader prompt of Step 6 is quoted from another paper; every place that holds or lists it says so."""
    m = loader.manifest()
    lic = _flat("data/LICENSE-DATA.md")
    assert "## 10. Third-party prompt in the code of the reference design" in lic
    for needle in ("arxiv.org/abs/2608.19652", "does not cover this prompt", "were not checked"):
        assert needle in lic, needle
    scope = " ".join((ROOT / "LICENSE").read_text(encoding="utf-8").split())
    assert "Not covered by this licence: the reader prompt of Step 6" in scope and "section 10" in scope
    for rel in ("docs/QVF_REFERENCE.md", "docs/DATASHEET.md", "README.md", "qvf_reference/prompts.py"):
        text = _flat(rel)
        assert "2608.19652" in text, rel
        assert "not covered by the MIT licence" in text or "MIT licence of this package does not cover" in text, rel
    assert len(m["release_r3"]["third_party_text"]["where"]) == 3
    assert "Third-party text" in m["files"]["qvf_reference/prompts/step6_reader_user_template.txt"]["source"]


def test_line_endings_are_protected():
    lines = [line.strip() for line in (ROOT / ".gitattributes").read_text(encoding="utf-8").splitlines()]
    assert "* -text" in lines
    assert ".gitattributes" in loader.manifest()["files"]


def test_documents_name_the_two_chains_that_are_not_persons():
    uids = ("wikiP551004", "wikiP551005")
    in_volume = {v: {e["uid"] for e in loader.load_eval_corpus(v)} for v in VOLS}
    assert all(u in in_volume["14K"] and u not in in_volume["42K"] and u not in in_volume["104K"] for u in uids)
    assert sum(q["uid"] in uids for q in loader.load_questions(volume="14K")) == 8
    for rel in ("README.md", "docs/DATASHEET.md", "data/LICENSE-DATA.md", "data/evidence_only/README.md", "wikistate/README.md"):
        text = _flat(rel)
        assert all(f"`{u}`" in text for u in uids) and "characters of a novel" in text, rel
    items = _jsonl(ROOT / "data" / "evidence_only" / "reference" / "items.jsonl")
    assert sum(r["uid"] in uids for r in items) == 248 and "248 items" in _flat("docs/DATASHEET.md")


def test_documents_say_that_outputs_hold_golds():
    assert "must not read `data/reference/`, `data/evidence_only/reference/` or `outputs/`" in _flat("README.md")
    assert "it must not read `outputs/`" in _flat("docs/DATASHEET.md")


def test_added_code_parses_and_is_ascii():
    added = [rel for rel, _ in _files() if rel.endswith(".py") and (rel.startswith("qvf_reference/") or rel == "wikistate/chain_rules.py"
                                                                    or rel.startswith("tests/test_qvf_reference") or rel == "tests/test_chain_rules.py")]
    assert len(added) >= 13
    for rel in added:
        raw = (ROOT / rel).read_bytes()
        assert all(b < 128 for b in raw), rel
        ast.parse(raw.decode("ascii"))
    for rel in added:                                                # the reference design reads no key file
        if rel.startswith("qvf_reference/"):
            assert "dotenv" not in (ROOT / rel).read_text(encoding="ascii"), rel


def test_ledgers_of_the_reference_design():
    for v in VOLS:
        uids = {e["uid"] for e in loader.load_eval_corpus(v)}
        files = sorted((ROOT / "outputs" / "qvf" / "ledgers" / v).glob("*.json"))
        assert len(files) == 30, v
        cards = kept = 0
        for f in files:
            led = json.loads(f.read_text(encoding="utf-8"))
            assert led["uid"] == f.stem and UID_RE.match(led["uid"]) and led["uid"] in uids, f.name
            assert "derived_from" not in led and "src_sha256" not in led
            for r in led["records"]:
                assert r["source_memory_id"].startswith(led["uid"] + "/s"), (f.name, r["record_id"])
                cards += 1
                kept += r["assertion_type"] in KEPT_TYPES
        assert (cards, kept) == CARDS[v], v
    assert sum(c for c, _ in CARDS.values()) == 21218


def test_rows_of_the_reference_design():
    dropped = {"arm", "qset", "line", "data_file", "questions_file", "version", "started", "ended", "input_chars", "context_note"}
    for v in VOLS:
        questions = {q["qid"]: q for q in loader.load_questions(volume=v)}
        long_uids = {e["uid"] for e in loader.load_eval_corpus("104K")}
        for k in (1, 2):
            rows = _jsonl(ROOT / "outputs" / "qvf" / "rows" / f"qvf_{v}_run{k}.jsonl")
            assert len(rows) == 120 and len({r["question_id"] for r in rows}) == 120
            for r in rows:
                q = questions[r["question_id"]]
                assert r["uid"] == q["uid"] and r["uid"] in long_uids and r["question"] == q["question"]
                assert r["gold_answer"] == q["gold"] and r["question_type"] == q["qtype"]
                assert r["set"] == v and r["run"] == k and r["stub"] is False and r["judged_text_kind"] == "answer_line"
                assert not (dropped & set(r)), r["question_id"]
            assert sum(r["judge_correct"] is True for r in rows) == CORRECT[v][k - 1], (v, k)
            assert not any(r["judge_fallback"] for r in rows)


def test_outputs_carry_release_ids_only():
    internal = re.compile(r"wikiP\d+-")
    for rel, p in _files():
        if rel.startswith("outputs/"):
            assert not internal.search(rel), rel
            assert not internal.search(p.read_text(encoding="utf-8")), rel


def test_manifest_marks_what_changed_against_release_r2():
    m = loader.manifest()
    r3 = m["release_r3"]
    # a file that was unchanged since release r2 until a later build carries same_as_release_r2_until
    same = {rel for rel, meta in m["files"].items() if meta.get("same_as_release_r2") or meta.get("same_as_release_r2_until")}
    assert len(same) == r3["files_identical_to_release_r2"] and len(same) >= 21 + 9
    assert set(r3["documents_rewritten"]) == {"README.md", "docs/DATASHEET.md", "data/LICENSE-DATA.md", "data/evidence_only/README.md",
                                              "wikistate/README.md"}
    assert not (set(r3["documents_rewritten"]) | set(r3["patched_on_copy"])) & same
    for rel in r3["patched_on_copy"]:
        assert m["files"][rel].get("patched_in_r3"), rel
    assert m["file_count"] == len(m["files"]) + 1
    assert set(m["author_decisions"]) >= {"D1", "D2", "D3"}
