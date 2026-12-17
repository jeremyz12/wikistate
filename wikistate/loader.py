# -*- coding: utf-8 -*-
"""WikiState v3.0c loader / verifier (zero API).

Files (paths relative to the release root)::

    data/eval/corpus_<V>.eval.json          what a system under test may read
    data/eval/questions_<V>.eval.jsonl      questions without gold
    data/reference/corpus_<V>.json          + chain (gold) and sessions[*].chain_index
    data/reference/questions_<V>.jsonl      + gold

with ``<V>`` in ``14K`` / ``42K`` / ``104K``.  The eval corpus is the reference
corpus with ``chain`` removed and ``chain_index`` removed from every session;
sessions, dates and turns are identical and in the same order.

* ``load_corpus`` / ``load_eval_corpus`` / ``load_questions`` / ``load_eval_questions``.
* ``iter_turns`` / ``iter_entry_turns``: every v3.0c turn is stored as the text of a
  Python dict literal ``"{'role': ..., 'content': ...}"``; ``decode_turn`` parses it
  with ``ast.literal_eval`` (no truncated turn is left in v3.0c).  ``unwrap_turn`` is
  the older regex reader kept for the shapes of earlier WikiState versions.
* ``property_of(uid)``: Wikidata property from the uid (``wikiP108000`` -> ``P108``).
* ``recompute_gold``: the four question-type formulas, calling ``d`` / ``tenure_gold``
  of ``scripts/gen_wsc_v2.py`` (shipped).  v3.0c dates are all day-precise.
* ``verify``: sha256 against ``RELEASE_MANIFEST.json``, counts, anchor sentences,
  golds recomputed, eval / reference alignment, no gold or position field in eval files.
"""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import re
from collections import Counter
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Iterable, Iterator, Optional

ROOT = Path(__file__).resolve().parent.parent
VERSION = "wikistate_v30c"

VOLUMES = {
    v: {
        "corpus": f"data/reference/corpus_{v}.json",
        "questions": f"data/reference/questions_{v}.jsonl",
        "eval_corpus": f"data/eval/corpus_{v}.eval.json",
        "eval_questions": f"data/eval/questions_{v}.eval.jsonl",
    }
    for v in ("14K", "42K", "104K")
}
# Sizes of the three volumes (entries, sessions, anchor states, turns, questions).
EXPECTED = {
    "14K": {"entries": 144, "sessions": 5526, "anchors": 542, "turns": 27630, "questions": 576},
    "42K": {"entries": 30, "sessions": 3710, "anchors": 120, "turns": 18550, "questions": 120},
    "104K": {"entries": 30, "sessions": 10228, "anchors": 120, "turns": 51140, "questions": 120},
}
DEFAULT_VOLUME = "14K"
DEFAULT_CORPUS = ROOT / VOLUMES[DEFAULT_VOLUME]["corpus"]
DEFAULT_QUESTIONS = ROOT / VOLUMES[DEFAULT_VOLUME]["questions"]

EVAL_ENTRY_KEYS = {"uid", "type", "slot", "attribution", "sessions"}
EVAL_SESSION_KEYS = {"date", "turns"}
EVAL_QUESTION_KEYS = {"uid", "qid", "qtype", "question"}
GOLD_KEYS = ("chain",)

PROP_RE = re.compile(r"wiki(P(?:108|39|54|551))")
PROP_SLOT = {"P108": "employer", "P39": "position", "P54": "team", "P551": "residence"}
SLOTS = tuple(PROP_SLOT.values())
QTYPES = ("change_count", "count_before", "longest_tenure", "first_vs_last")
QTYPE_SUFFIX = {"cc": "change_count", "cb": "count_before", "lt": "longest_tenure", "fl": "first_vs_last"}

_STRDICT_RE = re.compile(r"^(\{'role':\s*'([a-z]+)',\s*'content':\s*)([\"'])(.*)$", re.S)
_TODAY_RE = re.compile(r"Today is (\d{4}-\d{2}-\d{2})")
_BEFORE_RE = re.compile(r"before (\d{4}-\d{2}-\d{2})")


# ----------------------------------------------------------------------------- helpers
def import_script(name: str):
    """Import ``scripts/<name>.py`` read-only (the scripts/ folder is not a package)."""
    path = ROOT / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"_wikistate_script_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


_gen = None


def gen_wsc():
    """Lazy handle on ``scripts/gen_wsc_v2.py`` (source of ``d`` and ``tenure_gold``)."""
    global _gen
    if _gen is None:
        _gen = import_script("gen_wsc_v2")
    return _gen


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def property_of(uid: str) -> Optional[str]:
    """Wikidata property id from the uid (``wikiP108000`` -> ``P108``)."""
    m = PROP_RE.search(uid or "")
    return m.group(1) if m else None


def slot_of(uid: str) -> Optional[str]:
    p = property_of(uid)
    return PROP_SLOT.get(p) if p else None


def qtype_of(qid: str) -> Optional[str]:
    m = re.search(r"_v(?:2|30b?)(cc|cb|lt|fl)$", qid or "")
    return QTYPE_SUFFIX[m.group(1)] if m else None


def volume_path(volume: str, kind: str) -> Path:
    if volume not in VOLUMES:
        raise ValueError(f"unknown volume {volume!r}; one of {sorted(VOLUMES)}")
    return ROOT / VOLUMES[volume][kind]


def questions_path(volume: Optional[str] = None) -> Path:
    return volume_path(volume or DEFAULT_VOLUME, "questions")


# ----------------------------------------------------------------------------- loading
def _read_json(path) -> list:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _read_jsonl(path) -> list:
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def load_corpus(path=None, strip_gold: bool = False, volume: Optional[str] = None) -> list:
    """Reference corpus (with ``chain`` and ``chain_index``).

    ``strip_gold=True`` returns the same projection as the eval file: ``chain``
    removed and ``chain_index`` removed from every session.
    """
    path = Path(path) if path else volume_path(volume or DEFAULT_VOLUME, "corpus")
    data = _read_json(path)
    if strip_gold:
        data = [eval_projection(e) for e in data]
    return data


def load_eval_corpus(volume: Optional[str] = None, path=None) -> list:
    return _read_json(Path(path) if path else volume_path(volume or DEFAULT_VOLUME, "eval_corpus"))


def load_questions(path=None, volume: Optional[str] = None) -> list:
    return _read_jsonl(Path(path) if path else volume_path(volume or DEFAULT_VOLUME, "questions"))


def load_eval_questions(volume: Optional[str] = None, path=None) -> list:
    return _read_jsonl(Path(path) if path else volume_path(volume or DEFAULT_VOLUME, "eval_questions"))


def eval_projection(entry: dict) -> dict:
    """What the eval file keeps of a reference entry (same key order, same session order)."""
    out = {k: v for k, v in entry.items() if k in EVAL_ENTRY_KEYS and k != "sessions"}
    out["sessions"] = [{k: s[k] for k in ("date", "turns")} for s in entry.get("sessions", [])]
    return out


# ----------------------------------------------------------------------------- turns
@dataclass
class Turn:
    role: str
    content: str
    shape: str          # "strdict" (every v3.0c turn) | "dict" | "bare"
    truncated: bool     # a str-dict literal without its closing quote+brace
    index: int


def unwrap_turn(t) -> tuple:
    """(role, raw content, shape, truncated) by regex, escapes NOT decoded
    (reader of the earlier WikiState versions, kept for comparison)."""
    if isinstance(t, dict):
        return str(t.get("role", "user")), str(t.get("content") or ""), "dict", False
    s = str(t)
    m = _STRDICT_RE.match(s)
    if m:
        role, q, rest = m.group(2), m.group(3), m.group(4)
        closed = rest.endswith(q + "}")
        body = rest[:-2] if closed else rest
        return role, body, "strdict", not closed
    return "user", s, "bare", False


def decode_turn(t) -> tuple:
    """(role, content, shape, truncated) with the dict literal parsed by ``ast.literal_eval``
    (escapes decoded); falls back to ``unwrap_turn`` for anything that is not a closed literal."""
    if isinstance(t, str) and t.startswith("{'role'"):
        try:
            d = ast.literal_eval(t)
            if isinstance(d, dict) and "role" in d and "content" in d:
                return str(d["role"]), str(d["content"]), "strdict", False
        except (ValueError, SyntaxError):
            pass
    return unwrap_turn(t)


def iter_turns(session: dict) -> Iterator[Turn]:
    for i, t in enumerate(session.get("turns", [])):
        role, content, shape, trunc = decode_turn(t)
        yield Turn(role, content, shape, trunc, i)


def iter_entry_turns(entry: dict) -> Iterator[tuple]:
    """Yield ``(session_index, Turn)`` over the whole entry in order."""
    for si, s in enumerate(entry.get("sessions", [])):
        for turn in iter_turns(s):
            yield si, turn


def decoded_turns(session: dict) -> list:
    """The turns of one session as ``{"role": ..., "content": ...}`` dicts.

    Every turn is stored as the text of a Python dict literal (``repr`` of the dict); this parses it with
    ``ast.literal_eval`` through ``decode_turn``. The stored data are not changed.
    """
    return [{"role": t.role, "content": t.content} for t in iter_turns(session)]


def decoded_entry(entry: dict) -> dict:
    """A copy of a corpus entry whose ``sessions[*].turns`` are dicts; the other fields are shared, not copied."""
    out = dict(entry)
    out["sessions"] = [dict(s, turns=decoded_turns(s)) for s in entry.get("sessions", [])]
    return out


def load_eval_corpus_decoded(volume=None, path=None) -> list:
    """``load_eval_corpus`` with every turn parsed into a dict (what a system under test usually wants)."""
    return [decoded_entry(e) for e in load_eval_corpus(volume=volume, path=path)]


def session_text(session: dict) -> str:
    return " ".join(t.content for t in iter_turns(session))


# ----------------------------------------------------------------------------- gold
def today_of(question: str) -> Optional[date]:
    """Reference date of a question: ``(Today is YYYY-MM-DD.)`` or ``before YYYY-MM-DD``."""
    m = _TODAY_RE.search(question or "") or _BEFORE_RE.search(question or "")
    return date.fromisoformat(m.group(1)) if m else None


def recompute_gold(chain: list, qtype: str, today: Optional[date]):
    """Gold by the four formulas of ``scripts/gen_wsc_v2.py`` (same ``d`` / ``tenure_gold``).

    change_count   : (#states dated <= today) - 1
    count_before   : #distinct values among states dated < today
    longest_tenure : tenure_gold(chain, today)[0]  (last segment counts up to today; unique maximum)
    first_vs_last  : "first: <v0>; most recent: <v-1>"  (Today only decorates the prompt)
    """
    g = gen_wsc()
    if qtype == "first_vs_last":
        return f"first: {chain[0]['value']}; most recent: {chain[-1]['value']}"
    if today is None:
        raise ValueError(f"{qtype} needs a Today date")
    if qtype == "change_count":
        return sum(1 for c in chain if g.d(c["date"]) <= today) - 1
    if qtype == "count_before":
        return len({c["value"] for c in chain if g.d(c["date"]) < today})
    if qtype == "longest_tenure":
        v, unique = g.tenure_gold(chain, today)
        return v if unique else None
    raise ValueError(f"unknown qtype {qtype}")


def check_golds(corpus: list, questions: list) -> dict:
    """Recompute every gold from the chain + the question's reference date."""
    chains = {e["uid"]: e["chain"] for e in corpus}
    ok, bad = 0, []
    for q in questions:
        ch = chains.get(q["uid"])
        if ch is None:
            bad.append({"qid": q["qid"], "why": "uid not in corpus"})
            continue
        try:
            g = recompute_gold(ch, q["qtype"], today_of(q["question"]))
        except Exception as ex:  # noqa: BLE001
            bad.append({"qid": q["qid"], "why": repr(ex)})
            continue
        if g == q["gold"]:
            ok += 1
        else:
            bad.append({"qid": q["qid"], "file": q["gold"], "recomputed": g})
    return {"ok": ok, "total": len(questions), "mismatches": bad}


# ----------------------------------------------------------------------------- verify
def anchors_in_own_session(entry: dict) -> tuple:
    """(n_states, n_ok): state_span i appears verbatim (decoded text) in the one session
    whose chain_index is i and in no other session of the entry."""
    texts = [session_text(s) for s in entry.get("sessions", [])]
    n = ok = 0
    for i, c in enumerate(entry.get("chain", [])):
        sp = (c.get("state_span") or "").strip()
        if not sp:
            continue
        n += 1
        own = [j for j, s in enumerate(entry["sessions"]) if s.get("chain_index") == i]
        hits = [j for j, t in enumerate(texts) if sp in t]
        ok += len(own) == 1 and hits == own
    return n, ok


def manifest() -> dict:
    p = ROOT / "RELEASE_MANIFEST.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def verify_volume(volume: str, check_sha: bool = True) -> dict:
    problems = []
    paths = {k: volume_path(volume, k) for k in VOLUMES[volume]}
    rep = {"volume": volume, "files": {k: str(p.relative_to(ROOT)).replace("\\", "/") for k, p in paths.items()}}
    if check_sha:
        files = manifest().get("files", {})
        sha_ok = {}
        for k, p in paths.items():
            rel = rep["files"][k]
            exp = files.get(rel, {}).get("sha256")
            sha_ok[rel] = None if exp is None else sha256_file(p) == exp
            if sha_ok[rel] is False:
                problems.append(f"sha256 mismatch {rel}")
        rep["sha256_matches_manifest"] = sha_ok
    corpus = load_corpus(paths["corpus"])
    ev = load_eval_corpus(path=paths["eval_corpus"])
    qs = load_questions(paths["questions"])
    eq = load_eval_questions(path=paths["eval_questions"])
    shapes, n_trunc = Counter(), 0
    n_sessions = n_turns = n_anchor = n_anchor_ok = 0
    for e in corpus:
        for s in e["sessions"]:
            n_sessions += 1
            for t in iter_turns(s):
                n_turns += 1
                shapes[t.shape] += 1
                n_trunc += t.truncated
        a, f = anchors_in_own_session(e)
        n_anchor += a
        n_anchor_ok += f
    counts = {"entries": len(corpus), "sessions": n_sessions, "anchors": n_anchor, "turns": n_turns,
              "questions": len(qs)}
    rep.update({"counts": counts, "turn_shapes": dict(shapes), "truncated_turns": n_trunc,
                "anchors_in_own_session": n_anchor_ok})
    for k, v in EXPECTED[volume].items():
        if counts[k] != v:
            problems.append(f"{k} {counts[k]} != {v}")
    if n_anchor_ok != n_anchor:
        problems.append(f"anchors in own session {n_anchor_ok}/{n_anchor}")
    g = check_golds(corpus, qs)
    rep["golds_recomputed_ok"] = g["ok"]
    rep["gold_mismatches"] = g["mismatches"][:20]
    if g["ok"] != g["total"]:
        problems.append(f"golds recomputed {g['ok']}/{g['total']}")
    # eval files: same content minus gold / position fields
    align = len(ev) == len(corpus) and all(eval_projection(a) == b for a, b in zip(corpus, ev))
    rep["eval_corpus_equals_reference_projection"] = align
    if not align:
        problems.append("eval corpus differs from the reference projection")
    bad_keys = sorted({k for e in ev for k in e if k not in EVAL_ENTRY_KEYS}
                      | {"sessions." + k for e in ev for s in e["sessions"] for k in s if k not in EVAL_SESSION_KEYS})
    rep["eval_corpus_extra_keys"] = bad_keys
    if bad_keys:
        problems.append(f"eval corpus carries {bad_keys}")
    q_align = [{k: q[k] for k in ("uid", "qid", "qtype", "question")} for q in qs] == eq
    rep["eval_questions_equal_reference_without_gold"] = q_align
    if not q_align or any(set(q) != EVAL_QUESTION_KEYS for q in eq):
        problems.append("eval questions differ from reference questions without gold")
    rep["problems"] = problems
    rep["ok"] = not problems
    return rep


def verify(volume: str = "all", check_sha: bool = True) -> dict:
    vols = list(VOLUMES) if volume == "all" else [volume]
    reps = {v: verify_volume(v, check_sha) for v in vols}
    return {"version": VERSION, "volumes": reps, "ok": all(r["ok"] for r in reps.values()),
            "problems": [f"{v}: {p}" for v, r in reps.items() for p in r["problems"]]}


def main(argv: Optional[Iterable[str]] = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Verify the WikiState v3.0c release (zero API).")
    ap.add_argument("--volume", default="all", choices=["all"] + list(VOLUMES))
    ap.add_argument("--no-sha", action="store_true", help="skip the sha256 check against RELEASE_MANIFEST.json")
    a = ap.parse_args(list(argv) if argv is not None else None)
    rep = verify(a.volume, not a.no_sha)
    print(json.dumps(rep, ensure_ascii=False, indent=1, default=str))
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
