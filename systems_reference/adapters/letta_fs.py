# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""Letta-FS-style file agent (authors' re-implementation of the 'filesystem' blog post, not Letta code).

Writing: no model; one file per session, s<NNN>__<date>.md, holding the session text (``materialize``).
Reading: Claude Haiku 4.5 (temperature 0) with three tools (list_files, grep_files, read_file), at most MAX_ROUNDS rounds;
the last round offers no tools.  First run: ``run_agent`` (700 output tokens per round, nothing tells the model that the
last round has come).  Rerun: ``run_agent_final_note`` (LETTA_MAX_TOKENS per round; in the last round ``final_note`` appends
LETTA_FINAL_NOTE to the last message).  The recorded reader input of an answer is ``full_input`` of the messages of its
last call.
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

from ..common import READER_MODEL

MAX_ROUNDS = 12
MAX_GREP_HITS = 60

AGENT_SYS = (
    "You are the user's personal AI assistant. Your long-term memory of this "
    "user is stored as a FILESYSTEM: one file per past chat session, named "
    "s<NNN>__<session date>.md and listed in chronological order. You have no "
    'other memory \u2014 you must use the tools to look things up before you '
    "answer.\n\n"
    "Tools: list_files() shows every session file; grep_files(pattern) runs a "
    "case-insensitive regular-expression search across all files and returns "
    "matching lines with their file names; read_file(name) returns one whole "
    "session file.\n\n"
    "Work by searching and reading until you have the evidence you need, then "
    "answer the user's message directly in 1-3 sentences. Pay attention to "
    "session dates when the question is about ordering, counting or timing."
)

TOOLS = [
    {
        "name": "list_files",
        "description": "List every session file in the user's memory "
                       "filesystem, oldest first, with its byte size.",
        "input_schema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "grep_files",
        "description": "Case-insensitive regular-expression search across all "
                       "session files. Returns up to 60 matching lines as "
                       "'<file>:<line no>: <line>'.",
        "input_schema": {
            "type": "object",
            "properties": {
                "pattern": {"type": "string",
                            "description": "Python regular expression."},
            },
            "required": ["pattern"],
        },
    },
    {
        "name": "read_file",
        "description": "Read one whole session file by name.",
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string",
                         "description": "File name as shown by list_files."},
            },
            "required": ["name"],
        },
    },
]

# fixes of the rerun
LETTA_FINAL_NOTE = "You can no longer use the tools. Please answer directly, based on what you have already read."
LETTA_MAX_TOKENS = 2000                   # per-round output cap of the fixed agent (700 in the first run)
UNFINISHED_RULE = r"(?i)\blet me\b[^.!?]*:\s*$"      # an answer that ends in 'let me ...:' is unfinished
UNF = re.compile(UNFINISHED_RULE)


def sess_text(s: dict) -> str:
    """Session text written into each session file (as in the harness of A-MEM, BM25, lgstore and txtai)."""
    turns = s.get("turns", [])[:6]
    return f"(session date: {s.get('date','undated')})\n" + \
        "\n".join(str(t)[:400] for t in turns)


def materialize(uid: str, sessions: list, corpus_root: Path) -> Path:
    """Writes one file per session, s<NNN>__<date>.md, into corpus_root / uid."""
    d = corpus_root / uid
    d.mkdir(parents=True, exist_ok=True)
    for i, s in enumerate(sessions):
        date = str(s.get("date", "undated"))
        p = d / f"s{i:03d}__{date}.md"
        p.write_text(sess_text(s), encoding="utf-8")
    return d


class FsTools:
    def __init__(self, d: Path):
        self.dir = d
        self.files = sorted(p.name for p in d.glob("*.md"))
        self.reads = 0
        self.greps = 0
        self.lists = 0

    def list_files(self) -> str:
        self.lists += 1
        return "\n".join(
            f"{n}  ({(self.dir / n).stat().st_size} bytes)" for n in self.files
        )

    def grep_files(self, pattern: str) -> str:
        self.greps += 1
        try:
            rx = re.compile(pattern, re.IGNORECASE)
        except re.error as e:
            return f"invalid regular expression: {e}"
        hits = []
        for n in self.files:
            for ln, line in enumerate(
                    (self.dir / n).read_text(encoding="utf-8").splitlines(), 1):
                if rx.search(line):
                    hits.append(f"{n}:{ln}: {line.strip()[:300]}")
                    if len(hits) >= MAX_GREP_HITS:
                        return "\n".join(hits) + \
                            f"\n[truncated at {MAX_GREP_HITS} hits]"
        return "\n".join(hits) if hits else "(no matches)"

    def read_file(self, name: str) -> str:
        self.reads += 1
        p = self.dir / Path(name).name
        if not p.exists():
            return f"no such file: {name}. Use list_files() to see the names."
        return p.read_text(encoding="utf-8")

    def call(self, tool: str, args: dict) -> str:
        if tool == "list_files":
            return self.list_files()
        if tool == "grep_files":
            return self.grep_files(str(args.get("pattern", "")))
        if tool == "read_file":
            return self.read_file(str(args.get("name", "")))
        return f"unknown tool {tool}"


def run_agent(client, tools: FsTools, question: str) -> dict:
    msgs = [{"role": "user", "content": question}]
    tin = tout = 0
    rounds = 0
    answer = ""
    for rounds in range(1, MAX_ROUNDS + 1):
        last = rounds == MAX_ROUNDS
        kw = dict(model=READER_MODEL, max_tokens=700, temperature=0.0,
                  system=AGENT_SYS, messages=msgs)
        if not last:
            kw["tools"] = TOOLS
        r = None
        for attempt in range(4):
            try:
                r = client.messages.create(**kw)
                break
            except Exception as e:  # noqa: BLE001
                print(f"  api retry {attempt}: {type(e).__name__}: "
                      f"{str(e)[:100]}", flush=True)
                time.sleep(3 * (attempt + 1))
        if r is None:
            break
        tin += r.usage.input_tokens
        tout += r.usage.output_tokens
        text = "".join(b.text for b in r.content if b.type == "text").strip()
        if text:
            answer = text
        if r.stop_reason != "tool_use":
            break
        msgs.append({"role": "assistant", "content": [b.model_dump()
                                                      for b in r.content]})
        results = []
        for b in r.content:
            if b.type == "tool_use":
                out = tools.call(b.name, b.input or {})
                results.append({"type": "tool_result", "tool_use_id": b.id,
                                "content": out[:20000]})
        msgs.append({"role": "user", "content": results})
    return {"answer": answer, "usage_input_tokens": tin,
            "usage_output_tokens": tout, "agent_rounds": rounds,
            "tool_list": tools.lists, "tool_grep": tools.greps,
            "tool_read": tools.reads}


def run_agent_final_note(client, tools: FsTools, question: str) -> dict:
    msgs = [{"role": "user", "content": question}]
    tin = tout = 0
    rounds = 0
    answer = ""
    for rounds in range(1, MAX_ROUNDS + 1):
        last = rounds == MAX_ROUNDS
        kw = dict(model=READER_MODEL, max_tokens=LETTA_MAX_TOKENS, temperature=0.0,
                  system=AGENT_SYS, messages=msgs)
        if not last:
            kw["tools"] = TOOLS
        else:
            final_note(msgs)
        r = None
        for attempt in range(4):
            try:
                r = client.messages.create(**kw)
                break
            except Exception as e:  # noqa: BLE001
                print(f"  api retry {attempt}: {type(e).__name__}: "
                      f"{str(e)[:100]}", flush=True)
                time.sleep(3 * (attempt + 1))
        if r is None:
            break
        tin += r.usage.input_tokens
        tout += r.usage.output_tokens
        text = "".join(b.text for b in r.content if b.type == "text").strip()
        if text:
            answer = text
        if r.stop_reason != "tool_use":
            break
        msgs.append({"role": "assistant", "content": [b.model_dump()
                                                      for b in r.content]})
        results = []
        for b in r.content:
            if b.type == "tool_use":
                out = tools.call(b.name, b.input or {})
                results.append({"type": "tool_result", "tool_use_id": b.id,
                                "content": out[:20000]})
        msgs.append({"role": "user", "content": results})
    return {"answer": answer, "usage_input_tokens": tin,
            "usage_output_tokens": tout, "agent_rounds": rounds,
            "tool_list": tools.lists, "tool_grep": tools.greps,
            "tool_read": tools.reads}


def final_note(msgs: list) -> None:
    """Appends the final-round note to the last message (a list of tool results; a string is extended)."""
    last = msgs[-1]
    c = last.get("content")
    if isinstance(c, str):
        last["content"] = c + "\n\n" + LETTA_FINAL_NOTE
    else:
        last["content"] = list(c or []) + [{"type": "text", "text": LETTA_FINAL_NOTE}]


def unfinished(answer: str) -> bool:
    """True when an answer ends in an unfinished 'let me ...:' sentence."""
    return bool(UNF.search(str(answer or "").strip()))


def content_text(c):
    """Text of a message content (string, or a list of text / tool_use / tool_result blocks)."""
    if isinstance(c, str):
        return c
    parts = []
    for b in (c or []):
        if isinstance(b, dict):
            if b.get("type") == "text":
                parts.append(str(b.get("text", "")))
            elif b.get("type") == "tool_result":
                parts.append("[tool_result] " + content_text(b.get("content")))
            elif b.get("type") == "tool_use":
                parts.append("[tool_use] " + json.dumps(b.get("input"), ensure_ascii=False))
        else:
            t = getattr(b, "type", "")
            if t == "text":
                parts.append(str(getattr(b, "text", "")))
            elif t == "tool_use":
                parts.append("[tool_use] " + json.dumps(getattr(b, "input", None), ensure_ascii=False, default=str))
    return "\n".join(parts)


def full_input(messages: list) -> str:
    """Full reader input of one agent call as recorded for the agent: the messages joined with their roles."""
    first = content_text(messages[0].get("content") if isinstance(messages[0], dict) else "")
    return first if len(messages) == 1 else "\n\n".join(f"<{m.get('role')}>\n{content_text(m.get('content'))}" for m in messages if isinstance(m, dict))
