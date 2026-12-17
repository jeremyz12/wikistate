# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""Shared helpers of the adapters, copied from the harness of the Graphiti, Engram, A-TMA-style, MemoryBank-style and
ConvMemory v3 runs (and, for sess_text_undated, from the harness of A-MEM, BM25, lgstore and txtai).

Eleven adapters ingest a session as one text: a date line, then the first 6 turns, each cut to 400 characters; the timeline
gets the turns with the date in its memo prompt, and Engram adds each turn with the session date as event time.  On the
104K volume the cut removes nothing (every session has 5 turns and no turn is longer than 400 characters).
"""
from __future__ import annotations

import ast
import importlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path


class _LazyModule:
    """Stands for a module that is imported on first attribute access, so that importing this package needs no SDK.
    The harness modules imported ``anthropic`` at module level; the adapter code uses ``anthropic.Anthropic()`` unchanged."""

    def __init__(self, name: str):
        self._name = name
        self._mod = None

    def __getattr__(self, attr):
        if self._mod is None:
            self._mod = importlib.import_module(self._name)
        return getattr(self._mod, attr)


anthropic = _LazyModule("anthropic")

READER_MODEL = "claude-haiku-4-5"
# The reader's system prompt of the chat prompt (identical in every harness).
READER_SYS = (
    "You are the user's personal AI assistant. You will be shown MEMORIES "
    "retrieved from a memory system about this user (each may carry dates), "
    "followed by the user's new message. Reply to the new message naturally "
    "and helpfully in 1-3 sentences, as you would in an everyday chat.")
K = 10


def sess_text(s):
    """Session text as eleven adapters ingest it: a date line, then the first 6 turns, each cut to 400 characters."""
    return (f"(session date: {s.get('date', '?')})\n"
            + "\n".join(str(t)[:400] for t in s.get("turns", [])[:6]))


def sess_text_undated(s):
    """Session text as in the harness of A-MEM, BM25, lgstore and txtai; differs from sess_text only in the default for a missing date ('undated' instead of '?')."""
    turns = s.get("turns", [])[:6]
    return f"(session date: {s.get('date','undated')})\n" + \
        "\n".join(str(t)[:400] for t in turns)


def parse_turn(t):
    """A WikiState turn is str(dict); returns (role, content), or ('user', whole text) when it cannot be parsed."""
    try:
        d = ast.literal_eval(t) if isinstance(t, str) else t
        if isinstance(d, dict):
            return str(d.get("role", "user")), str(d.get("content", ""))
    except Exception:  # noqa: BLE001
        pass
    return "user", str(t)


def norm_date(d):
    """'1985-11' -> '1985-11-01'; '1423' -> '1423-01-01'; default 2000-01-01."""
    d = (d or "").strip()[:10]
    parts = d.split("-") if d else []
    try:
        y = int(parts[0]); m = int(parts[1]) if len(parts) > 1 and parts[1] else 1
        dd = int(parts[2]) if len(parts) > 2 and parts[2] else 1
        m = min(max(m, 1), 12); dd = min(max(dd, 1), 28)
        return f"{y:04d}-{m:02d}-{dd:02d}"
    except Exception:  # noqa: BLE001
        return "2000-01-01"


def to_dt(d):
    y, m, dd = (int(x) for x in norm_date(d).split("-"))
    try:
        return datetime(y, m, dd, tzinfo=timezone.utc)
    except ValueError:
        return datetime(2000, 1, 1, tzinfo=timezone.utc)


def _embed(texts):
    """OpenAI text-embedding-3-small embeddings, 64 texts per request; returns list[list[float]]."""
    import openai
    cli = openai.OpenAI()
    out = []
    for i in range(0, len(texts), 64):
        for attempt in range(3):
            try:
                r = cli.embeddings.create(model="text-embedding-3-small", input=texts[i:i + 64])
                out.extend([d.embedding for d in r.data])
                break
            except Exception as e:  # noqa: BLE001
                print(f"embed retry {attempt}: {type(e).__name__}", flush=True)
                time.sleep(3)
    return out


def _cos(a, b):
    import math
    num = sum(x * y for x, y in zip(a, b))
    da = math.sqrt(sum(x * x for x in a)) or 1.0
    db = math.sqrt(sum(y * y for y in b)) or 1.0
    return num / (da * db)


def _haiku_json(client, prompt, max_tokens=800):
    """One Claude Haiku 4.5 call that should return a JSON array; [] when it fails three times."""
    for attempt in range(3):
        try:
            r = client.messages.create(model=READER_MODEL, max_tokens=max_tokens, temperature=0.0,
                                       messages=[{"role": "user", "content": prompt}])
            raw = "".join(b.text for b in r.content if b.type == "text")
            i, j = raw.find("["), raw.rfind("]")
            return json.loads(raw[i:j + 1]) if i >= 0 and j > i else []
        except Exception as e:  # noqa: BLE001
            print(f"haiku_json retry {attempt}: {type(e).__name__}", flush=True)
            time.sleep(3)
    return []


def _q_date(question):
    import re
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", question)
    return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)), tzinfo=timezone.utc) if m else None


class _DenseBase:
    """Shared part of the dense re-implementations: session texts + OpenAI embedding vectors."""

    def __init__(self, store_root: Path):
        self.store_root = store_root
        self.stores = {}
        self.store_extra = {}
        self.client = anthropic.Anthropic()

    def _index(self, uid, sessions):
        paras = [sess_text(s) for s in sessions]
        embs = _embed(paras)
        self.stores[uid] = {"paras": paras, "embs": embs, "sessions": sessions}

    def _dense_topk(self, uid, query, k):
        st = self.stores[uid]
        qe = _embed([query])[0]
        scored = sorted(((_cos(qe, e), i) for i, e in enumerate(st["embs"])), reverse=True)
        return [i for _, i in scored[:k]]
