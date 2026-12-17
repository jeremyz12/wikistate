# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""Reader requests of the system runs (Claude Haiku 4.5, temperature 0).

Chat prompt, first run   ``read_chat``: READER_SYS as system prompt, user message "MEMORIES:\\n<items>\\n\\nUSER'S NEW MESSAGE:
                         <question>", max_tokens 300, three attempts 3 s apart.  The statements are those of the reader loop
                         of the harnesses (lifted out of their main()).
Chat prompt, rerun       ``read_rerun``: the same system prompt and template (``orig_user``), max_tokens 300; the rows record
                         ``input_sha`` = sha256(READER_SYS + NUL + user message) (``rerun_input_sha``).
Neutral prompt           ``plain_request`` + ``neutral_request``: system "You are a helpful assistant.", the retrieved block in
                         place of the full history of PLAINCTX_USER, max_tokens 800; the user text is sent as two text blocks,
                         the first with a cache_control mark; the rows record ``input_sha1`` = sha1(system + NUL + user text).
Letta-FS                 the agent loop of adapters.letta_fs (its own system prompt and three file tools).

Nothing here calls a model unless a client is passed in.  ``live_client(live=True)`` builds the Anthropic SDK client; the SDK
reads its key from the environment variable ANTHROPIC_API_KEY.  ``python -m systems_reference.readers`` prints the exact
request of one shipped reader input (no call).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

from .common import READER_MODEL, READER_SYS

NO_MEM = "(no memories retrieved)"
ORIG_MAXTOK, NEU_MAXTOK, READER_TEMPERATURE = 300, 800, 0.0
READER_ATTEMPTS = 3                       # = range(3) of the reader loop of every harness
RETRY_SLEEP_S = {"orig": 3.0, "neu": 4.0}  # chat prompt: 3 s as in the harnesses; neutral prompt: 4 s
ORIG_PREFIX, ORIG_SEP = "MEMORIES:\n", "\n\nUSER'S NEW MESSAGE: "      # user-message template of the chat prompt

# neutral prompt
PLAINCTX_SYSTEM = "You are a helpful assistant."
PLAINCTX_USER = ("Below is the complete record of my past conversations with "
                 "you, in chronological order.\n\n{transcript}\n\n"
                 "Question: {question}")

READER_MAX_TOKENS = 800  # output cap of the neutral prompt

_SPLIT_AT = PLAINCTX_USER.index("{transcript}") + len("{transcript}")
_PREFIX_T, _SUFFIX_T = PLAINCTX_USER[:_SPLIT_AT], PLAINCTX_USER[_SPLIT_AT:]


def sha256_text(s: str) -> str:
    """sha256 of the UTF-8 text."""
    return hashlib.sha256(str(s).encode("utf-8")).hexdigest()


def sha1_text(s: str) -> str:
    """sha1 of the UTF-8 text."""
    return hashlib.sha1(s.encode("utf-8")).hexdigest()


def sorted_sessions(entry: dict) -> list:
    """Sessions of a history in date order (the session sort of every harness)."""
    return sorted(entry.get("sessions", []), key=lambda s: s.get("date", ""))


def memories_text(mems):
    """MEMORIES block of the first run: the items joined by newlines, or the empty-store sentence."""
    memtext = "\n".join(mems) if mems else "(no memories retrieved)"
    return memtext


def memtext_of(mems) -> str:
    """MEMORIES block of the rerun: the items joined by newlines, or the empty-store sentence."""
    return "\n".join(str(m) for m in mems) if mems else NO_MEM


def read_chat(client, memtext, q):
    """One reader call of the first run (chat prompt); q needs 'question'.  Returns (answer, input tokens, output tokens)."""
    ans, ti, to = "", 0, 0
    for attempt in range(3):
        try:
            r = client.messages.create(
                model=READER_MODEL, max_tokens=300, temperature=0.0,
                system=READER_SYS,
                messages=[{"role": "user", "content":
                           f"MEMORIES:\n{memtext}\n\n"
                           f"USER'S NEW MESSAGE: {q['question']}"}])
            ans = "".join(b.text for b in r.content if b.type == "text")
            ti, to = r.usage.input_tokens, r.usage.output_tokens
            break
        except Exception:  # noqa: BLE001
            time.sleep(3)
    return ans, ti, to


def orig_user(memtext: str, question: str) -> str:
    """User message of the chat prompt (the MEMORIES template, identical in every harness)."""
    return ORIG_PREFIX + memtext + ORIG_SEP + question


def read_rerun(client, memtext, q):
    """One reader call of the rerun (chat prompt).  Returns (response, input_sha).  The runner retried a failed call
    READER_ATTEMPTS times, RETRY_SLEEP_S['orig'] seconds apart."""
    user = orig_user(memtext, q["question"])
    r = client.messages.create(model=READER_MODEL, max_tokens=ORIG_MAXTOK, temperature=0.0, system=READER_SYS,
                               messages=[{"role": "user", "content": user}])
    input_sha = sha256_text(READER_SYS + "\x00" + user)
    return r, input_sha


def rerun_input_sha(memtext, question):
    """input_sha of a rerun row: sha256(READER_SYS + NUL + user message)."""
    return sha256_text(READER_SYS + "\x00" + orig_user(memtext, question))


def build_user(transcript: str, question: str):
    """Returns (whole user text, prefix block, suffix block) of the neutral prompt; the split is checked byte for byte."""
    whole = PLAINCTX_USER.format(transcript=transcript, question=question)
    # str.format fills {transcript} and {question} once each; the prefix holds no question.
    prefix = _PREFIX_T.format(transcript=transcript)
    suffix = _SUFFIX_T.format(question=question)
    assert prefix + suffix == whole, "cache split changed the user text"
    assert (prefix + suffix).encode("utf-8") == whole.encode("utf-8")
    return whole, prefix, suffix


def plain_request(ctx_text: str, question: str) -> tuple:
    """Neutral prompt for a block of retrieved items: (system, whole user text, prefix, suffix, sha1 of system + NUL + user text)."""
    whole, prefix, suffix = build_user(ctx_text, question)
    assert whole == PLAINCTX_USER.format(transcript=ctx_text, question=question)
    system = PLAINCTX_SYSTEM
    return system, whole, prefix, suffix, sha1_text(system + "\x00" + whole)


def neutral_request(model, system, prefix, suffix, max_tokens):
    """Keyword arguments of messages.create for the neutral prompt (the request part of the cached reader call)."""
    kw = dict(model=model, max_tokens=max_tokens, system=system,
              messages=[{"role": "user", "content": [
                  {"type": "text", "text": prefix,
                   "cache_control": {"type": "ephemeral"}},
                  {"type": "text", "text": suffix}]}])
    if model.startswith("claude-haiku"):
        kw["temperature"] = 0.0
    return kw


def neutral_input_sha1(memtext, question):
    """input_sha1 of a neutral-prompt row: sha1(system + NUL + whole user text)."""
    return plain_request(memtext, question)[4]


def chat_request(memtext, question):
    """Keyword arguments of messages.create for the chat prompt (first run and rerun send the same request)."""
    return dict(model=READER_MODEL, max_tokens=ORIG_MAXTOK, temperature=0.0, system=READER_SYS,
                messages=[{"role": "user", "content": orig_user(memtext, question)}])


def live_client(live: bool = False):
    """The Anthropic SDK client, only with live=True.  The SDK reads ANTHROPIC_API_KEY from the environment."""
    if not live:
        raise SystemExit("refusing: a model call needs --live (and ANTHROPIC_API_KEY in the environment)")
    import anthropic  # noqa: PLC0415
    return anthropic.Anthropic()


def _input_text(row: dict):
    for k in ("memtext", "memtext_full", "reader_input"):
        if isinstance(row.get(k), str):
            return row[k]
    if isinstance(row.get("items"), list):
        return memtext_of(row["items"])
    return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m systems_reference.readers",
                                 description="print (default) or send (--live) the reader request of one shipped reader input")
    ap.add_argument("--inputs", required=True, help="a reader-input file of outputs/systems/inputs/")
    ap.add_argument("--question-id", required=True)
    ap.add_argument("--prompt", choices=["chat", "neutral"], default="chat")
    ap.add_argument("--questions", default="data/reference/questions_104K.jsonl")
    ap.add_argument("--live", action="store_true", help="send the request (costs money; needs ANTHROPIC_API_KEY)")
    a = ap.parse_args(argv)
    rows = [json.loads(ln) for ln in Path(a.inputs).read_text(encoding="utf-8").splitlines() if ln.strip()]
    row = next((r for r in rows if r.get("question_id") == a.question_id), None)
    if row is None:
        raise SystemExit(f"no input row {a.question_id} in {a.inputs}")
    memtext = _input_text(row)
    if memtext is None:
        raise SystemExit("this input row holds no MEMORIES text (a Letta-FS input is the full agent input, not a request)")
    qs = {}
    for ln in Path(a.questions).read_text(encoding="utf-8").splitlines():
        if ln.strip():
            q = json.loads(ln)
            qs[q.get("qid") or q.get("question_id")] = q
    q = qs.get(a.question_id) or {"question": row.get("question")}
    if not q.get("question"):
        raise SystemExit("question text not found")
    if a.prompt == "chat":
        kw = chat_request(memtext, q["question"])
        meta = {"input_sha": rerun_input_sha(memtext, q["question"])}
    else:
        system, whole, prefix, suffix, isha = plain_request(memtext, q["question"])
        kw = neutral_request(READER_MODEL, system, prefix, suffix, READER_MAX_TOKENS)
        meta = {"input_sha1": isha}
    if not a.live:
        print(json.dumps({"request": kw, **meta}, ensure_ascii=False, indent=1))
        return 0
    r = live_client(True).messages.create(**kw)
    print("".join(b.text for b in r.content if b.type == "text"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
