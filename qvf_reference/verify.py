# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""Replay of the registered runs through the code steps (no model call, standard library only).

The ledgers of the registered runs hold the outputs of the two write-side model steps (the
cards of Step 2 and the audit labels of Step 4); the per-question rows hold the output of the
reader and two hashes of its input.  From these files and the release histories this module
recomputes, for every registered row,

    Step 3   keys and normalized value of every card, from the card as the model returned it
    Step 4   which cards the audit covers, and the filter by assertion type
    Step 5   the ledger text                    -> sha1 must equal the row's ``context_sha1``
    Step 6   the reader request                 -> sha1 must equal the row's ``input_sha1``
             the answer line of the stored trace -> must equal the row's ``answer``

The reader input itself was not stored by the runs, only these hashes; ``input_sha1`` covers
model name, max_tokens, temperature, system prompt (none) and the whole user message.
The two model steps cannot be replayed: their outputs are taken from the ledger as they are.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path

from . import paths
from .read import build_request, parse_answer, render_card_ledger, request_sha1, sha1
from .write import CHAIN, KEEP, _apply_card_keys, _apply_valnorm, history_payload, keep_by_type, split_into_batches

CARD_FIELDS = ("record_id", "source_memory_id", "source_span", "entity", "slot", "value",
               "condition", "stated_date", "owner", "slot_class")
AUDIT_FIELDS = ("assertion_type", "entailed", "entail_reason")


def model_card(card: dict) -> dict:
    """The card as Step 2 returned it, as far as the ledger keeps it: the ten fields in schema order,
    ``value`` before normalization.  The model's own ``owner`` and ``slot_class`` were overwritten by
    Step 3 and are not stored; they are left empty here (Step 3 does not read them)."""
    c = {k: card.get(k, "") for k in CARD_FIELDS}
    if "value_raw" in card:
        c["value"] = card["value_raw"]
    c["owner"] = ""
    c["slot_class"] = ""
    return c


def stored_card(card: dict) -> dict:
    """A ledger card without its audit labels (what Step 3 wrote)."""
    return {k: v for k, v in card.items() if k not in AUDIT_FIELDS}


def replay_step3(records) -> Counter:
    c = Counter()
    for card in records:
        new = _apply_card_keys([model_card(card)])
        _apply_valnorm(new)
        c["cards"] += 1
        c["cards_with_value_raw"] += "value_raw" in card
        c["step3_equal"] += list(new[0].items()) == list(stored_card(card).items())
    return c


def replay_step4(records) -> Counter:
    c = Counter()
    for card in records:
        in_chain = (card.get("slot_class") or "other").split(":")[0] in CHAIN
        c["cards_in_chain_classes"] += in_chain
        c["audit_scope_equal"] += (card["assertion_type"] == "unjudged") == (not in_chain)
        c["error_labels"] += str(card.get("entail_reason", "")).lower().startswith("error")
        c["kept"] += card["assertion_type"] in KEEP
    return c


def replay_history(entry: dict, ledger: dict, rows, questions: dict) -> dict:
    """All checks for one history.  ``rows``: registered rows of this uid; ``questions``: qid -> text
    from the release question file."""
    c = Counter()
    recs = ledger["records"]
    c.update(replay_step3(recs))
    c.update(replay_step4(recs))
    c["histories"] += 1
    if "n_batches" in ledger:
        c["histories_with_n_batches"] += 1
        c["step1_batches_equal"] += len(split_into_batches(history_payload(entry))) == ledger["n_batches"]
    kept = keep_by_type(recs)
    ctx = render_card_ledger(entry, kept)
    ctx_sha = sha1(ctx)
    mismatches = []
    for r in rows:
        qid = r.get("question_id") or r.get("qid")
        question = questions[qid]
        req = build_request(question, ctx)
        ok_ctx = ctx_sha == r.get("context_sha1")
        ok_in = request_sha1(req) == r.get("input_sha1")
        c["rows"] += 1
        c["question_text_equal"] += r.get("question", question) == question
        c["step5_context_sha1_equal"] += ok_ctx
        c["step6_input_sha1_equal"] += ok_in
        if "raw_trace" in r:
            ans, dev = parse_answer(r["raw_trace"])
            ok_ans = ans == r.get("answer") and (("protocol_deviation" not in r) or dev == bool(r["protocol_deviation"]))
            c["step6_answer_line_equal"] += ok_ans
        else:
            ok_ans = True
        if not (ok_ctx and ok_in and ok_ans):
            mismatches.append({"qid": qid, "context_sha1_equal": ok_ctx, "input_sha1_equal": ok_in, "answer_line_equal": ok_ans})
    return {"counts": c, "mismatches": mismatches}


def available(root: Path = paths.ROOT) -> dict:
    """Which registered QVF outputs are in the package."""
    out = {}
    for v in paths.VOLUMES:
        d = paths.ledger_dir(v, root)
        out[v] = {"ledgers": len(list(d.glob("*.json"))) if d.is_dir() else 0,
                  "row_files": [k for k in paths.RUNS if paths.rows_path(v, k, root).is_file()]}
    return out


def verify_all(root: Path = paths.ROOT, volumes=paths.VOLUMES) -> dict:
    """Replay every registered row that is in the package.  Returns counts per volume and run."""
    rep = {"volumes": {}, "mismatches": [], "rows": 0, "all_equal": True}
    for v in volumes:
        d = paths.ledger_dir(v, root)
        runs = [k for k in paths.RUNS if paths.rows_path(v, k, root).is_file()]
        if not d.is_dir() or not runs:
            continue
        hist = paths.load_histories(v, paths.eval_corpus_path(v, root))
        questions = {q["qid"]: q["question"] for q in paths.read_jsonl(paths.eval_questions_path(v, root))}
        ledgers = {}
        for f in sorted(d.glob("*.json")):
            j = paths.load_ledger(f)
            ledgers[j["uid"]] = j
        vol = {}
        for k in runs:
            rows = paths.read_jsonl(paths.rows_path(v, k, root))
            by_uid = {}
            for r in rows:
                by_uid.setdefault(r["uid"], []).append(r)
            c = Counter()
            for uid, rs in by_uid.items():
                res = replay_history(hist[uid], ledgers[uid], rs, questions)
                c.update(res["counts"])
                rep["mismatches"] += [{"volume": v, "run": k, **m} for m in res["mismatches"]]
            c["correct_archived"] = sum(1 for r in rows if r.get("judge_correct") in (True, "True", 1, "true"))
            vol[f"run{k}"] = dict(c)
            rep["rows"] += c["rows"]
            for key in ("step3_equal",):
                rep["all_equal"] &= c[key] == c["cards"]
            rep["all_equal"] &= c["audit_scope_equal"] == c["cards"] and c["error_labels"] == 0
            rep["all_equal"] &= c["step1_batches_equal"] == c["histories_with_n_batches"]
            for key in ("question_text_equal", "step5_context_sha1_equal", "step6_input_sha1_equal"):
                rep["all_equal"] &= c[key] == c["rows"]
            if "step6_answer_line_equal" in c:
                rep["all_equal"] &= c["step6_answer_line_equal"] == c["rows"]
        rep["volumes"][v] = vol
    rep["all_equal"] = bool(rep["all_equal"] and rep["rows"] > 0)
    return rep
