# -*- coding: utf-8 -*-
"""WikiState v3.0c release package.

Zero-API by default. A system under test reads only ``data/eval/``; the scorer
reads ``data/reference/`` (gold chains, anchor positions, gold answers).

Public surface::

    from wikistate import loader
    docs = loader.load_eval_corpus("104K")      # data/eval/corpus_104K.eval.json
    qs = loader.load_eval_questions("104K")      # data/eval/questions_104K.eval.jsonl (no gold)
    for si, turn in loader.iter_entry_turns(docs[0]): ...
    loader.property_of("wikiP108000")            # -> "P108"
    loader.verify()                              # sha256 / counts / anchors / golds / eval alignment

Command line::

    python -m wikistate.loader
    python -m wikistate.eval_wikistate --volume 104K --pred preds.jsonl --judge mech
"""
from __future__ import annotations

__version__ = "3.0c"
__all__ = ["__version__"]
