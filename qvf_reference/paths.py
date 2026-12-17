# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""Where the QVF reference design finds the release files.  All paths are relative to the
package root (the folder that holds ``qvf_reference/`` and ``data/``); nothing else is read.

The ledgers and per-question rows of the registered runs are optional inputs: ``verify`` and
``read`` use them when they are present and say so when they are not.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VOLUMES = ("14K", "42K", "104K")
RUNS = (1, 2)

EVAL_CORPUS = "data/eval/corpus_{volume}.eval.json"
EVAL_QUESTIONS = "data/eval/questions_{volume}.eval.jsonl"
# registered QVF outputs (one ledger file per history; one row file per volume and run)
LEDGER_DIR = "outputs/qvf/ledgers/{volume}"
ROWS_FILE = "outputs/qvf/rows/qvf_{volume}_run{run}.jsonl"
PROMPT_DIR = "qvf_reference/prompts"


def eval_corpus_path(volume: str, root: Path = ROOT) -> Path:
    return Path(root) / EVAL_CORPUS.format(volume=volume)


def eval_questions_path(volume: str, root: Path = ROOT) -> Path:
    return Path(root) / EVAL_QUESTIONS.format(volume=volume)


def ledger_dir(volume: str, root: Path = ROOT) -> Path:
    return Path(root) / LEDGER_DIR.format(volume=volume)


def rows_path(volume: str, run: int, root: Path = ROOT) -> Path:
    return Path(root) / ROWS_FILE.format(volume=volume, run=run)


def read_jsonl(p) -> list:
    return [json.loads(ln) for ln in Path(p).read_text(encoding="utf-8").splitlines() if ln.strip()]


def load_history(volume: str, uid: str, corpus=None) -> dict:
    """One history (entry) of a volume, by uid.  ``corpus`` overrides the corpus file."""
    p = Path(corpus) if corpus else eval_corpus_path(volume)
    for e in json.loads(p.read_text(encoding="utf-8")):
        if e.get("uid") == uid:
            return e
    raise SystemExit(f"uid {uid!r} is not in {p.name}")


def load_histories(volume: str, corpus=None) -> dict:
    p = Path(corpus) if corpus else eval_corpus_path(volume)
    return {e["uid"]: e for e in json.loads(p.read_text(encoding="utf-8"))}


def load_questions(volume: str, uid=None, questions=None) -> list:
    """Questions of a volume (rows with ``uid``, ``qid``, ``qtype``, ``question``), optionally of one uid."""
    p = Path(questions) if questions else eval_questions_path(volume)
    qs = read_jsonl(p)
    return [q for q in qs if uid is None or q.get("uid") == uid]


def load_ledger(path) -> dict:
    """A card store as written by Steps 1-4: ``{"uid", "records", ...}``."""
    return json.loads(Path(path).read_text(encoding="utf-8"))
