# -*- coding: utf-8 -*-
"""Zero-cost tests of the decoded-turn helpers of the loader: every stored turn is the repr of a two-key dict,
the helpers return that dict, and the stored entry is left unchanged.

    PYTHONDONTWRITEBYTECODE=1 python -m pytest tests/test_decoded_turns.py -q -p no:cacheprovider
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from wikistate import loader  # noqa: E402


def test_decoded_turns_round_trip_on_every_volume():
    for volume in loader.VOLUMES:
        for entry in loader.load_eval_corpus(volume):
            for session in entry["sessions"]:
                turns = loader.decoded_turns(session)
                assert len(turns) == len(session["turns"])
                for stored, d in zip(session["turns"], turns):
                    assert isinstance(stored, str)
                    assert list(d) == ["role", "content"] and d["role"] in ("user", "assistant")
                    assert repr(d) == stored


def test_decoded_entry_leaves_the_stored_entry_unchanged():
    entry = loader.load_eval_corpus("42K")[0]
    before = copy.deepcopy(entry)
    out = loader.decoded_entry(entry)
    assert entry == before
    assert out["uid"] == entry["uid"] and len(out["sessions"]) == len(entry["sessions"])
    assert all(isinstance(t, dict) for s in out["sessions"] for t in s["turns"])
    assert [s["date"] for s in out["sessions"]] == [s["date"] for s in entry["sessions"]]


def test_load_eval_corpus_decoded_matches_iter_turns():
    decoded = loader.load_eval_corpus_decoded("104K")
    raw = loader.load_eval_corpus("104K")
    assert len(decoded) == len(raw) == loader.EXPECTED["104K"]["entries"]
    n = 0
    for d_entry, r_entry in zip(decoded, raw):
        for si, turn in loader.iter_entry_turns(r_entry):
            d = d_entry["sessions"][si]["turns"][turn.index]
            assert (d["role"], d["content"]) == (turn.role, turn.content)
            n += 1
    assert n == loader.EXPECTED["104K"]["turns"]
