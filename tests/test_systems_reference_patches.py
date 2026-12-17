# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""The fixed and uncut methods of systems_reference are their base method with the published substitutions, nothing else.

    PYTHONDONTWRITEBYTECODE=1 python -m pytest tests/test_systems_reference_patches.py -q -p no:cacheprovider

For every patch of EQUIVALENCE_MAP.json the substitution literals (with the injected helper names renamed as published)
are applied once each to the source of the released base method; the result, renamed, must have the syntax tree of the
released patched method (docstrings aside).  The base methods themselves are compared with the code that ran by the
equivalence check of the build.
"""
from __future__ import annotations

import ast
import importlib
import inspect
import json
import sys
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

PATCHES = json.loads((ROOT / "systems_reference" / "EQUIVALENCE_MAP.json").read_text(encoding="utf-8"))["patches"]


def _strip_docs(node):
    for n in ast.walk(node):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr) \
                and isinstance(getattr(n.body[0], "value", None), ast.Constant) and isinstance(n.body[0].value.value, str):
            n.body = n.body[1:] or [ast.Pass()]
    return ast.dump(node)


@pytest.mark.parametrize("p", PATCHES, ids=[f"{p['package'].rsplit('.', 1)[-1]}.{p['name']}" for p in PATCHES])
def test_patched_method_is_its_base_method_with_the_listed_substitutions(p):
    mod = importlib.import_module(p["package"])
    owner_name, _, meth = p["target"].split(":", 1)[1].rpartition(".")
    owner = getattr(mod, owner_name) if owner_name else mod
    base = owner.__dict__[meth] if owner_name else getattr(mod, meth)
    src = textwrap.dedent(inspect.getsource(base))
    injected = {k: v for k, v in p["renames"].items() if k != meth}
    for s in p["substitutions"]:
        old, new = s["old"], s["new"]
        for k, v in injected.items():
            old, new = old.replace(k, v), new.replace(k, v)
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    new_name = p["renames"][meth]
    assert src.count(f"def {meth}(") == 1
    src = src.replace(f"def {meth}(", f"def {new_name}(")
    patched = owner.__dict__[new_name] if owner_name else getattr(mod, new_name)
    want = _strip_docs(ast.parse(textwrap.dedent(inspect.getsource(patched))).body[0])
    assert _strip_docs(ast.parse(src).body[0]) == want
