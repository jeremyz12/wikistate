# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""Model clients for the QVF reference design.

* ``StubClient``     no network, no key, no SDK import: fixed rules produce valid outputs for the
                     three model steps, so that the whole pipeline can be run and tested at no
                     cost.  Its outputs are NOT results; every row written from it says ``stub``.
* ``live_client()``  the Anthropic Python SDK client.  The SDK is imported only here and only
                     when this function is called.  The key is read from the environment variable
                     ``ANTHROPIC_API_KEY`` by the SDK; this package reads no file for it.
* ``MeteredClient``  wraps either client: counts calls and tokens, computes the cost from the
                     returned usage, and stops (``BudgetStop``) before a call when the money spent
                     plus the cost of the last call would reach the budget.  A call that raises
                     returns no usage, but the API may have billed it (for example an answer cut
                     at the output limit, which cannot be parsed).  The meter charges such a call
                     an upper bound: its input at 2.8 characters per token and ``max_tokens``
                     of output.  The bound counts towards the budget and is reported separately.

Not part of the method: the registered runs used an internal cost ledger in place of the meter,
and that ledger recorded a call that raised at zero.
"""
from __future__ import annotations

import json
import os
import re
import threading
from types import SimpleNamespace

# USD per million tokens (input, output): the list prices used in the cost records of the registered runs
PRICES = {"claude-haiku-4-5": (1.0, 5.0)}
CACHE_WRITE_MULT, CACHE_READ_MULT = 1.25, 0.10


def usd_of(model: str, tin: int, tout: int, cache_write: int = 0, cache_read: int = 0) -> float:
    pin, pout = PRICES.get(model, PRICES["claude-haiku-4-5"])
    return (tin * pin + cache_write * pin * CACHE_WRITE_MULT + cache_read * pin * CACHE_READ_MULT + tout * pout) / 1e6


class BudgetStop(BaseException):
    """Raised before a call that could pass the budget.  Not an ``Exception``, so the retry and
    halving code of the pipeline does not swallow it."""


class _MeteredMessages:
    def __init__(self, owner):
        self._o = owner

    def parse(self, **kw):
        return self._o._call("parse", kw)

    def create(self, **kw):
        return self._o._call("create", kw)


CHARS_PER_TOKEN_LOW = 2.8        # the extraction requests of the registered runs had 2.97 to 3.13 characters per input token


def failed_call_upper_usd(kw: dict) -> float:
    """What a call that raised may have cost at most: the request text at 2.8 characters per token
    as input, and ``max_tokens`` of output."""
    chars = len(json.dumps([kw.get("system"), kw.get("messages")], ensure_ascii=False, default=str))
    return usd_of(kw.get("model", ""), chars / CHARS_PER_TOKEN_LOW, int(kw.get("max_tokens") or 0))


class MeteredClient:
    """Counts usage of ``client`` and enforces ``budget_usd`` (None = no limit)."""

    def __init__(self, client, budget_usd=None):
        self._client = client
        self.is_stub = bool(getattr(client, "is_stub", False))
        self.budget = budget_usd
        self.calls = self.failed_calls = 0
        self.tin = self.tout = self.cache_write = self.cache_read = 0
        self.spent = self.last_cost = self.failed_upper = 0.0
        self._lock = threading.Lock()
        self.messages = _MeteredMessages(self)

    def _call(self, kind, kw):
        with self._lock:
            if self.budget is not None and self.spent + self.failed_upper + self.last_cost >= self.budget:
                raise BudgetStop(f"budget of {self.budget:.2f} USD reached after {self.calls} calls ({self.spent:.4f} USD metered, "
                                 f"up to {self.failed_upper:.4f} USD for {self.failed_calls} failed calls)")
        try:
            resp = getattr(self._client.messages, kind)(**kw)
        except Exception:
            with self._lock:
                self.failed_calls += 1
                self.failed_upper += 0.0 if self.is_stub else failed_call_upper_usd(kw)
            raise
        u = resp.usage
        tin, tout = int(u.input_tokens or 0), int(u.output_tokens or 0)
        cw = int(getattr(u, "cache_creation_input_tokens", 0) or 0)
        cr = int(getattr(u, "cache_read_input_tokens", 0) or 0)
        cost = 0.0 if self.is_stub else usd_of(kw.get("model", ""), tin, tout, cw, cr)
        with self._lock:
            self.calls += 1
            self.tin += tin
            self.tout += tout
            self.cache_write += cw
            self.cache_read += cr
            self.spent += cost
            self.last_cost = cost
        return resp

    def snapshot(self) -> dict:
        return {"calls": self.calls, "failed_calls": self.failed_calls, "input_tokens": self.tin,
                "output_tokens": self.tout, "cache_write_tokens": self.cache_write,
                "cache_read_tokens": self.cache_read, "usd": round(self.spent, 6),
                "failed_calls_upper_usd": round(self.failed_upper, 6), "stub": self.is_stub}


def live_client():
    """The paid client.  Requires the SDK (``pip install -r requirements-qvf.txt``) and a key in the
    environment variable ``ANTHROPIC_API_KEY``."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise SystemExit("--live needs a key in the environment variable ANTHROPIC_API_KEY "
                         "(this package reads no key file)")
    import anthropic
    return anthropic.Anthropic()


# ---------------------------------------------------------------------------- stub (no model)
_STUB_TRIGGERS = (
    ("employer", ("joined ", "work at ", "working at ", "employed by ")),
    ("position", ("appointed ", "elected ", "sworn in as ", "took office as ")),
    ("team", ("signed with ", "signed for ", "play for ", "playing for ")),
    ("residence", ("moved to ", "living in ", "live in ")),
    ("purchase", ("i bought ", "i ordered ")),
    ("plan", ("i'm planning ", "i am planning ")),
)
_STUB_PLAN_WORDS = ("hoping to", "applying", "nominated", "will start")
_DATE_RE = re.compile(r"\b(\d{4}(?:-\d{2}(?:-\d{2})?)?)\b")
_SENT_RE = re.compile(r"[^.!?\n]*[.!?]?")


def _stub_usage(n_in_chars: int, n_out_chars: int):
    # rough stand-in for token counts (characters / 4); stub usage is never a measured cost
    return SimpleNamespace(input_tokens=n_in_chars // 4, output_tokens=n_out_chars // 4)


def _stub_content(text: str):
    """(role, content) of a stored turn; ('', text) when it is not a dict literal."""
    import ast
    try:
        d = ast.literal_eval(text)
        if isinstance(d, dict):
            return str(d.get("role", "")), str(d.get("content", ""))
    except Exception:  # noqa: BLE001
        pass
    return "", text


def stub_cards(batch) -> list:
    """Fixed keyword rule standing in for Step 2: at most one card per user turn.  When no turn of
    the batch matches, one card is made from the first turn, because the pipeline treats an empty
    answer on a batch of more than eight turns as a failed call."""
    out = []
    for p in batch:
        role, content = _stub_content(str(p.get("text", "")))
        if role == "assistant":
            continue
        low = content.lower()
        hit = None
        for slot, triggers in _STUB_TRIGGERS:
            for tg in triggers:
                i = low.find(tg)
                if i >= 0 and (hit is None or i < hit[1]):
                    hit = (slot, i, tg)
        if hit is None:
            continue
        slot, i, tg = hit
        start = max(content.rfind(".", 0, i), content.rfind("!", 0, i), content.rfind("?", 0, i), content.rfind("\n", 0, i)) + 1
        m = _SENT_RE.match(content, start)
        span = (m.group(0) if m else content[start:]).strip()[:200]
        value = re.split(r"[,.;!?\n]| and | as | in \d", content[i + len(tg):], maxsplit=1)[0].strip()[:80]
        if not span or not value:
            continue
        dm = _DATE_RE.search(span)
        out.append({"record_id": f"r{len(out) + 1}", "source_memory_id": p.get("memory_id", ""), "source_span": span,
                    "entity": "user", "slot": slot, "value": value, "condition": "",
                    "stated_date": dm.group(1) if dm else "", "owner": "user", "slot_class": slot})
    if not out and batch:
        _role, content = _stub_content(str(batch[0].get("text", "")))
        words = content.split()
        out.append({"record_id": "r1", "source_memory_id": batch[0].get("memory_id", ""), "source_span": " ".join(words[:12]),
                    "entity": "user", "slot": "note", "value": " ".join(words[:4]) or "none", "condition": "", "stated_date": "",
                    "owner": "user", "slot_class": "other:note"})
    return out


class _StubMessages:
    def parse(self, **kw):
        fmt = kw["output_format"]
        user = kw["messages"][0]["content"]
        if fmt.__name__ == "CatalogExtractionLean":
            batch = json.loads(user.split("MEMORY ROUNDS (JSON):\n", 1)[1])
            parsed = fmt(records=stub_cards(batch))
        elif fmt.__name__ == "Verdict":
            source = user.split("\n\nCARD:\n", 1)[0].lower()
            kind = "plan" if any(w in source for w in _STUB_PLAN_WORDS) else "start"
            parsed = fmt(assertion_type=kind, entailed=(kind == "start"), reason="stub client: fixed rule, no model was called")
        else:
            raise TypeError("the stub knows the two schemas of qvf_reference.schema only")
        return SimpleNamespace(parsed_output=parsed, usage=_stub_usage(len(user), len(parsed.model_dump_json())))

    def create(self, **kw):
        user = kw["messages"][0]["content"]
        ledger = user.split("## Conversation transcript: ", 1)[-1].split("\n\nWork in TWO sections", 1)[0]
        n = sum(1 for ln in ledger.split("\n") if ln.startswith("[entry "))
        text = ("## Section 1 -- State trace:\n"
                f"(stub client: no model was called; the ledger in the request has {n} entries)\n\n"
                "## Section 2 -- Resolution and answer:\n"
                f"ANSWER: STUB-NO-MODEL ({n} ledger entries)")
        return SimpleNamespace(content=[SimpleNamespace(type="text", text=text)],
                               usage=_stub_usage(len(user), len(text)), stop_reason="end_turn")


class StubClient:
    """Deterministic stand-in for the model.  Same inputs give the same outputs; nothing is sent anywhere."""
    is_stub = True

    def __init__(self):
        self.messages = _StubMessages()
