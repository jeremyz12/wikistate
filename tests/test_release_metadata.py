# -*- coding: utf-8 -*-
"""Zero-cost tests of the machine-readable metadata and of the release identifier: croissant.json can be read as JSON
and names files of the package with their sha256; CITATION.cff can be read as YAML (with PyYAML if it is installed) and agrees with it;
one release identifier stands in README.md, the manifest, the metadata files and the version strings; the names of
earlier builds stand only in CHANGELOG.md and in the revision records of the manifest."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from wikistate import loader  # noqa: E402

OLD_NAME_RE = re.compile(r"wikistate_v30c_r\d+(?:[a-z]|_public_draft|_public)?(?![A-Za-z0-9_])")


def _rid() -> str:
    return loader.manifest()["release_name"]


def _croissant() -> dict:
    return json.loads((ROOT / "croissant.json").read_text(encoding="utf-8"))


def test_croissant_names_files_of_the_package():
    c = _croissant()
    assert c["@type"] == "sc:Dataset" and c["conformsTo"] == "http://mlcommons.org/croissant/1.0"
    assert c["version"] == _rid()
    m = loader.manifest()["files"]
    ids = set()
    for f in c["distribution"]:
        assert f["@type"] == "cr:FileObject" and f["contentUrl"] in m, f["contentUrl"]
        assert f["sha256"] == m[f["contentUrl"]]["sha256"] == loader.sha256_file(ROOT / f["contentUrl"])
        ids.add(f["@id"])
    names = [r["name"] for r in c["recordSet"]]
    assert len(names) == len(set(names))
    for want in ("volume_104K_histories", "volume_104K_questions", "volume_104K_reference_questions",
                 "long_extension_p1_histories", "held_out_questions", "evidence_only_items"):
        assert want in names
    for r in c["recordSet"]:
        for fl in r["field"]:
            assert fl["source"]["fileObject"]["@id"] in ids


def _cff_text() -> str:
    return (ROOT / "CITATION.cff").read_text(encoding="utf-8")


def test_citation_cff_without_a_yaml_library():
    t = _cff_text()
    assert t.startswith("# ") and "\ncff-version: 1.2.0\n" in t
    assert f'\nversion: "{_rid()}"\n' in t
    names = re.findall(r'^  - given-names: "([^"]+)"\n    family-names: "([^"]+)"$', t, flags=re.M)
    assert [f"{g} {f}" for g, f in names] == [p["name"] for p in _croissant()["creator"]]


def test_citation_cff_parses_as_yaml():
    yaml = pytest.importorskip("yaml")
    d = yaml.safe_load(_cff_text())
    assert d["cff-version"] == "1.2.0" and d["version"] == _rid() and d["type"] == "dataset"
    assert [a["given-names"] + " " + a["family-names"] for a in d["authors"]] == [p["name"] for p in _croissant()["creator"]]
    assert d["license"] == ["CC-BY-4.0", "MIT", "CC0-1.0", "Apache-2.0"]


def test_one_release_identifier():
    rid = _rid()
    assert (ROOT / "README.md").read_text(encoding="utf-8").split("\n", 1)[0] == f"# WikiState v3.0c — release {rid}"
    for rel in ("qvf_reference/__init__.py", "systems_reference/__init__.py"):
        assert f'__version__ = "{rid}"' in (ROOT / rel).read_text(encoding="utf-8"), rel
    assert f"release {rid} (data of release r3)" in (ROOT / "wikistate" / "README.md").read_text(encoding="utf-8")
    for rel in ("README.md", "docs/DATASHEET.md", "SUBMITTING_RESULTS.md"):
        assert rid in (ROOT / rel).read_text(encoding="utf-8"), rel


def test_earlier_build_names_only_in_the_changelog_and_the_manifest():
    rid = _rid()
    for p in sorted(ROOT.rglob("*")):
        rel = p.relative_to(ROOT).as_posix()
        if (not p.is_file() or ".git" in p.relative_to(ROOT).parts or "__pycache__" in p.parts or p.suffix == ".pyc"
                or rel in ("CHANGELOG.md", "RELEASE_MANIFEST.json") or rel.startswith(("data/", "outputs/"))):
            continue
        hits = {h for h in OLD_NAME_RE.findall(p.read_text(encoding="utf-8", errors="ignore")) if h != rid}
        assert not hits, (rel, sorted(hits))
