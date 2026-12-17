# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""QVF reference design, read side: Steps 5-6 (once per question).

    Step 5  ledger, one line per card   _mem_dates, render_card_ledger        (code)
    Step 6  reader, two-section prompt  build_request, request_sha1,
                                        call_reader, parse_answer             (model + code)

Nothing is selected by the question: the reader gets every kept card of the history.
The function bodies are those of the code that produced the registered runs on WikiState
v3.0c, reduced to the configuration of those runs.  Standard library only.
"""
from __future__ import annotations

import hashlib
import json
import time
from typing import List

from .prompts import READER_PROMPT

READER_MODEL = "claude-haiku-4-5"
READER_MAXTOK = 800


# ---------------------------------------------------------------------------- Step 5
def _mem_dates(entry: dict) -> dict:
    md = {}
    for si, sess in enumerate(entry.get("sessions", [])):
        for ri, _ in enumerate(sess.get("turns", [])):
            md[f"{entry['uid']}/s{si}#r{ri}"] = sess.get("date", "")
    return md


def render_card_ledger(entry: dict, recs: List[dict]) -> str:
    """The ledger: one line per card, sorted by date (a stable sort on the date string).

    The date of a card is its ``stated_date``; if that is empty, the date of the session of the
    turn it cites; if that is unknown too, the card is listed last as "undated".  ``recs`` are the
    cards kept by Step 4, in store order.  A line shows the first 120 characters of the span.
    """
    md = _mem_dates(entry)
    rows = []
    for r in recs:
        d = r.get("stated_date") or md.get(r.get("source_memory_id", ""), "")
        rows.append((d or "9999", r))
    rows.sort(key=lambda x: x[0])
    lines = []
    for n, (d, r) in enumerate(rows, 1):
        span = (r.get("source_span") or "")[:120]
        lines.append(f'[entry {n}] {d if d != "9999" else "undated"} | '
                     f'{r.get("slot", "?")}: {str(r.get("value", "?"))} \u2014 "{span}"')
    return "\n".join(lines)


# ---------------------------------------------------------------------------- Step 6
def build_request(question: str, context: str) -> dict:
    """The reader request: one user message, no system prompt."""
    return {"system": None, "user": READER_PROMPT.format(question=question, transcript=context)}


def sha1(s: str) -> str:
    return hashlib.sha1(s.encode("utf-8")).hexdigest()


def request_sha1(req: dict) -> str:
    """Hash of the whole reader request; the registered rows store it as ``input_sha1``."""
    return sha1(json.dumps({"model": READER_MODEL, "max_tokens": READER_MAXTOK, "temperature": 0.0,
                            "system": req["system"], "user": req["user"]}, ensure_ascii=False, sort_keys=True))


class ReaderFailed(Exception):
    pass


def call_reader(client, req: dict):
    """One reader call, up to four attempts.  Returns (text, input tokens, output tokens, seconds,
    stop reason)."""
    kw = dict(model=READER_MODEL, max_tokens=READER_MAXTOK, temperature=0.0,
              messages=[{"role": "user", "content": req["user"]}])
    if req["system"] is not None:
        kw["system"] = req["system"]
    last = None
    for attempt in range(4):
        try:
            t0 = time.time()
            r = client.messages.create(**kw)
            dt = time.time() - t0
            raw = "".join(b.text for b in r.content if b.type == "text")
            return raw, r.usage.input_tokens, r.usage.output_tokens, dt, r.stop_reason
        except Exception as e:  # noqa: BLE001
            last = e
            print(f"reader retry {attempt}: {type(e).__name__}: {str(e)[:100]}", flush=True)
            time.sleep(4 * (2 ** attempt))
    raise ReaderFailed(f"{type(last).__name__}: {str(last)[:200]}")


def parse_answer(raw: str):
    """The answer is the text after "ANSWER:" on the last line that starts with it.  Without such a
    line the last non-empty line is taken and the second value is True (protocol deviation).
    Only this answer line is given to the judge."""
    ans_lines = [l for l in raw.splitlines() if l.strip().upper().startswith("ANSWER:")]
    if ans_lines:
        return ans_lines[-1].split(":", 1)[1].strip(), False
    tail = [l.strip() for l in raw.splitlines() if l.strip()]
    return (tail[-1] if tail else ""), True
