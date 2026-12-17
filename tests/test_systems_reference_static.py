# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""Static checks of systems_reference: imports without any SDK, clean ASCII sources, the published equivalence map.

    PYTHONDONTWRITEBYTECODE=1 python -m pytest tests/test_systems_reference_static.py -q -p no:cacheprovider

No model is called and no network is used.
"""
from __future__ import annotations

import ast
import importlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

PKG = ROOT / "systems_reference"
MODULES = ["systems_reference", "systems_reference.config", "systems_reference.common", "systems_reference.readers",
           "systems_reference.verify", "systems_reference.stats", "systems_reference.adapters", "systems_reference.audit", "systems_reference.audit.match",
           "systems_reference.audit.store_audit", "systems_reference.audit.steps"] + \
          [f"systems_reference.adapters.{m}" for m in ("mem0", "graphiti", "engram", "hipporag2", "amem", "lgstore", "txtai", "bm25",
                                                       "convmemory_v3", "memorybank_style", "atma_style", "timeline", "letta_fs")]
BLOCKED = ["anthropic", "openai", "mem0", "graphiti_core", "kuzu", "hipporag", "convmemory", "engram", "txtai", "langgraph",
           "langchain_openai", "agentic_memory", "rank_bm25", "numpy", "qvf", "dot" + "env", "litellm", "qdrant_client"]


def _emap():
    return json.loads((PKG / "EQUIVALENCE_MAP.json").read_text(encoding="utf-8"))


def test_every_module_imports_without_any_sdk_or_network():
    code = ("import sys, socket\n"
            "def refuse(*a, **k):\n    raise OSError('network refused')\n"
            "socket.socket.connect = refuse\nsocket.create_connection = refuse\n"
            f"BLOCKED = {BLOCKED!r}\n"
            "class Block:\n"
            "    def find_spec(self, name, path=None, target=None):\n"
            "        if name.split('.')[0] in BLOCKED:\n"
            "            raise ImportError('blocked in this test: ' + name)\n"
            "        return None\n"
            "sys.meta_path.insert(0, Block())\n"
            f"sys.path.insert(0, {str(ROOT)!r})\n"
            "import importlib\n"
            f"for m in {MODULES!r}:\n    importlib.import_module(m)\n"
            "print('imported', len(sys.modules))\n")
    env = {k: v for k, v in os.environ.items() if not re.search(r"KEY|TOKEN|SECRET", k, re.I)}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    r = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, env=env, timeout=300)
    assert r.returncode == 0, r.stderr[-2000:]


def test_sources_are_ascii_and_free_of_key_loading_and_local_paths():
    bad = []
    for p in sorted(PKG.rglob("*")):
        if p.is_dir():
            assert p.name != "__pycache__", p
            continue
        b = p.read_bytes()
        t = b.decode("ascii", "strict")      # raises on any non-ASCII byte
        for rx in ("dot" + "env", r"^\s*(?:import qvf|from qvf)", r"[A-Za-z]:[\\/]+(?:Users|Windows)", "App" + "Data", r"wikiP\d+-Q\d+"):
            if re.search(rx, t, re.M):
                bad.append((p.name, rx))
        if p.suffix == ".py":
            ast.parse(t)
    assert not bad, bad


def test_every_unit_patch_and_fragment_of_the_map_exists_in_the_package():
    e = _emap()
    missing = []
    for u in e["units"]:
        mod = importlib.import_module(u["package"])
        if not hasattr(mod, u["name"]):
            missing.append(f"{u['package']}.{u['name']}")
    for p in e["patches"]:
        mod = importlib.import_module(p["package"])
        obj = mod
        for part in p["name"].split("."):
            obj = getattr(obj, part, None)
        if obj is None:
            missing.append(f"{p['package']}.{p['name']}")
    for f in e["fragments"]:
        mod_name, name = f["package"].rsplit(".", 1)
        if not hasattr(importlib.import_module(mod_name), name):
            missing.append(f["package"])
    assert not missing, missing
    assert len(e["units"]) == 159 and len(e["patches"]) == 17 and len(e["fragments"]) == 7


def _module_of(p: Path) -> str:
    rel = p.relative_to(PKG).with_suffix("").as_posix().replace("/", ".")
    rel = rel[:-len("__init__")].rstrip(".") if rel.endswith("__init__") else rel
    return "systems_reference" + ("." + rel if rel else "")


def _target_names(t):
    if isinstance(t, ast.Name):
        return [t.id]
    if isinstance(t, (ast.Tuple, ast.List)):
        out = []
        for x in t.elts:
            n = _target_names(x)
            if n is None:
                return None
            out += n
        return out
    return None


def _first_binding(tree, name):
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name == name:
            return node
        if isinstance(node, ast.Assign) and any(name in (_target_names(t) or []) for t in node.targets):
            return node
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == name:
            return node
    return None


def test_every_module_level_statement_is_an_import_a_docstring_a_listed_definition_or_a_command_line_guard():
    """Every top-level statement of the package is the module docstring, an import, the definition of a name or an
    assignment to plain names that the map lists (a unit, a patched function, a fragment, a descriptive constant, or new
    code only), or `if __name__ == "__main__": sys.exit(main())`; no name is bound by two top-level statements unless both
    are listed units, and no class body binds a name twice.  So no other statement runs when a module is imported, and no
    listed name or method is replaced after its definition."""
    from collections import Counter
    e = _emap()
    listed = {}
    for u in e["units"]:
        listed.setdefault(u["package"], set()).add(u["name"])
    for p in e["patches"]:
        if "." not in p["name"]:
            listed.setdefault(p["package"], set()).add(p["name"])
    for f in e["fragments"]:
        mod, name = f["package"].rsplit(".", 1)
        listed.setdefault(mod, set()).add(name)
    for d in e["descriptive_constants"]:
        listed.setdefault(d["package"], set()).add(d["name"])
    new = set(e["new_code"])
    guard = ast.dump(ast.parse('if __name__ == "__main__":\n    sys.exit(main())\n').body[0])
    bad = []
    for p in sorted(PKG.rglob("*.py")):
        mod = _module_of(p)
        tree = ast.parse(p.read_text(encoding="utf-8"))
        nodes = {id(_first_binding(tree, n)) for n in listed.get(mod, ())} - {id(None)}
        bound = {}
        for i, node in enumerate(tree.body):
            where = f"{p.relative_to(PKG).as_posix()}:{node.lineno}"
            if i == 0 and isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                continue
            if isinstance(node, (ast.Import, ast.ImportFrom)) and not any(a.name == "*" for a in node.names):
                for a in node.names:
                    bound.setdefault(a.asname or a.name.split(".")[0], []).append(False)
                continue
            if ast.dump(node) == guard:
                continue
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                names = [node.name]
            elif isinstance(node, ast.Assign) and all(_target_names(t) is not None for t in node.targets):
                names = [n for t in node.targets for n in _target_names(t)]
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                names = [node.target.id]
            else:
                bad.append(f"{where}: {type(node).__name__} statement at module level")
                continue
            for n in names:
                bound.setdefault(n, []).append(id(node) in nodes)
            if id(node) not in nodes and not all(f"{mod}.{n}" in new or f"{mod}.*" in new or n == "__version__" for n in names):
                bad.append(f"{where}: binds {names}, which the map does not list for this statement")
        bad += [f"{p.relative_to(PKG).as_posix()}: {n} bound {len(v)} times" for n, v in bound.items() if len(v) > 1 and not all(v)]
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                seen = Counter(b.name for b in node.body if isinstance(b, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)))
                seen.update(x.id for b in node.body if isinstance(b, ast.Assign) for t in b.targets for x in ast.walk(t) if isinstance(x, ast.Name))
                bad += [f"{p.relative_to(PKG).as_posix()}: class {node.name} binds {n} {k} times" for n, k in seen.items() if k > 1]
    assert not bad, bad


def test_recorded_patch_hashes_and_label_map():
    e = _emap()
    rec = [p for p in e["patches"] if p["recorded_patched_source_sha256"]]
    assert len(rec) == 13
    assert all(p["recorded_patched_source_sha256"] == p["patched_source_sha256"] for p in rec)
    eng = [x["english"] for x in e["label_map"]]
    assert len(eng) == len(set(eng)) == 89
    # an origin label is printed or marked 'not printed'; no hash of it is published
    assert all(x["origin"] == {"note": "not printed"} or set(x["origin"]) == {"source"} for x in e["label_map"])
    assert {"lost_at_writing", "lost_at_retrieval", "lost_at_reading", "writing", "retrieval", "reading", "not_separable"} <= set(eng)


def test_config_lists_the_thirteen_systems_with_their_readings():
    from systems_reference import config
    assert len(config.SYSTEMS) == 13 and set(config.SYSTEMS) == set(config.READINGS) == set(config.MAIN_READING)
    for s, (run, reading) in config.MAIN_READING.items():
        assert reading in config.READINGS[s][run], (s, run, reading)
    assert config.RUN_ENV["SEMAPHORE_LIMIT"] == "8"
    assert config.READER["chat_prompt_max_tokens"] == 300 and config.READER["neutral_prompt_max_tokens"] == 800
