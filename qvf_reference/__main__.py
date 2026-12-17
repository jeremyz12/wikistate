# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""Command line of the QVF reference design (run from the package root).

    python -m qvf_reference run --volume 14K --uid <uid> --out out_dir            six steps, stub model, no network
    python -m qvf_reference run --volume 14K --uid <uid> --out out_dir --live --budget-usd 0.50
    python -m qvf_reference ledger --volume 104K --uid <uid>                       Step 5 text of a registered ledger
    python -m qvf_reference read --volume 104K --uid <uid> --out out_dir [--live]  Steps 5-6 on a registered ledger
    python -m qvf_reference verify                                                 replay of the registered rows, no model

The stub is the default.  A paid call needs ``--live`` and a key in the environment variable
``ANTHROPIC_API_KEY``.  A live run stops before the next call once the money spent plus the cost
of the last call reaches ``--budget-usd`` (default 1.00); with a budget above zero the first call always runs, and one
call can exceed the budget.  Without ``--out`` the files
go to ``qvf_out/<command>_<volume>_<uid>/`` under the current folder.  Output files are never
overwritten.  Files written from the stub carry ``stub`` in their name and in every row: they
are not results.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from . import paths, verify
from .llm import BudgetStop, MeteredClient, StubClient, live_client, usd_of
from .read import READER_MAXTOK, READER_MODEL, ReaderFailed, build_request, call_reader, parse_answer, render_card_ledger, request_sha1, sha1
from .write import MODEL, audit_cards, audit_errors, dump_store, extract_cards, keep_by_type

# cost of the registered runs, USD (30 histories and 120 questions per volume; docs/QVF_REFERENCE.md, section 4):
# write cost per history as recorded, and the upper estimate with the failed extraction calls billed
REGISTERED_WRITE_USD_PER_HISTORY = {"14K": (0.074, 0.074), "42K": (0.205, 0.31), "104K": (0.596, 1.11)}
REGISTERED_READ_USD_PER_QUESTION = {"14K": 0.0048, "42K": 0.0092, "104K": 0.0213}


def _new_file(p: Path) -> Path:
    """Refuse an existing output file; nothing is created here."""
    if p.exists():
        raise SystemExit(f"refusing to overwrite {p}")
    return p


def _write(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8", newline="\n")


def _client(a) -> MeteredClient:
    if a.live:
        lo, hi = REGISTERED_WRITE_USD_PER_HISTORY[a.volume]
        print(f"LIVE: paid calls to {MODEL}; no further call once the spend plus the cost of the last call reaches "
              f"{a.budget_usd:.2f} USD (with a budget above zero the first call always runs; one call can exceed the budget) "
              f"(registered runs: {lo:.3f} USD recorded to write one {a.volume} history, up to {hi:.3f} with failed calls billed; "
              f"{REGISTERED_READ_USD_PER_QUESTION[a.volume]:.4f} USD per question to read)", flush=True)
        return MeteredClient(live_client(), a.budget_usd)
    print("STUB: no model is called, nothing is sent anywhere; the outputs are not results", flush=True)
    return MeteredClient(StubClient(), None)


def _read_questions(client, a, entry, kept, qs, out: Path, tag: str) -> int:
    """Steps 5-6 for the questions of one history; writes the ledger text, rows and answers."""
    ctx = render_card_ledger(entry, kept)
    rows_f, ans_f = _new_file(out / f"rows{tag}.jsonl"), _new_file(out / f"answers{tag}.jsonl")
    _write(_new_file(out / f"{entry['uid']}.ledger{tag}.txt"), ctx)
    print(f"Step 5  ledger: {len(kept)} lines, {len(ctx)} characters, sha1 {sha1(ctx)}", flush=True)
    n = 0
    with open(rows_f, "w", encoding="utf-8", newline="\n") as fr, open(ans_f, "w", encoding="utf-8", newline="\n") as fa:
        for q in qs:
            req = build_request(q["question"], ctx)
            try:
                raw, tin, tout, dt, stop = call_reader(client, req)
            except ReaderFailed as e:
                print(f"Step 6  {q['qid']}: reader failed ({e}); no row written", flush=True)
                continue
            ans, dev = parse_answer(raw)
            row = {"qid": q["qid"], "uid": q["uid"], "qtype": q.get("qtype"), "question": q["question"], "volume": a.volume,
                   "reader_model": READER_MODEL, "reader_max_tokens": READER_MAXTOK, "input_sha1": request_sha1(req),
                   "context_sha1": sha1(ctx), "answer": ans, "raw_trace": raw, "protocol_deviation": dev, "stop_reason": stop,
                   "usage_input_tokens": tin, "usage_output_tokens": tout,
                   "reader_paid_usd": 0.0 if client.is_stub else round(usd_of(READER_MODEL, tin, tout), 6),
                   "latency_s": round(dt, 2), "stub": client.is_stub}
            fr.write(json.dumps(row, ensure_ascii=False) + "\n")
            fa.write(json.dumps({"qid": q["qid"], "answer": ans}, ensure_ascii=False) + "\n")
            n += 1
            print(f"Step 6  {q['qid']}: ANSWER: {ans[:100]}", flush=True)
    print(f"wrote {rows_f} and {ans_f} ({n} of {len(qs)} questions)", flush=True)
    return n


def _out_dir(a) -> Path:
    return Path(a.out) if a.out else Path("qvf_out") / f"{a.cmd}_{a.volume}_{a.uid}"


def cmd_run(a) -> int:
    entry = paths.load_history(a.volume, a.uid, a.corpus)
    qs = paths.load_questions(a.volume, a.uid, a.questions)
    out = _out_dir(a)
    tag = "" if a.live else ".stub"
    raw_f = _new_file(out / f"{a.uid}.cards_before_audit{tag}.json")
    ledger_f = _new_file(out / f"{a.uid}.cards{tag}.json")
    client = _client(a)
    t0 = time.time()
    try:
        store = extract_cards(client, entry)
        if client.is_stub:
            store["stub"] = True
        _write(raw_f, dump_store(store))
        after_write = client.snapshot()
        print(f"Steps 1-3  {store['n_batches']} batch(es), {after_write['calls']} extraction call(s), "
              f"{len(store['records'])} cards, tokens in / out {store['usage_in']} / {store['usage_out']}; wrote {raw_f}", flush=True)
        audit_cards(client, entry, store["records"], workers=a.workers)
        store["entail_model"] = MODEL
        _write(ledger_f, dump_store(store))
        n_err = audit_errors(store["records"])
        kept = keep_by_type(store["records"])
        after_audit = client.snapshot()
        print(f"Step 4  {after_audit['calls'] - after_write['calls']} audit call(s), {len(kept)} of {len(store['records'])} "
              f"cards kept; wrote {ledger_f}", flush=True)
        if n_err:
            print(f"Step 4  {n_err} audit call(s) failed; the registered runs did not accept such a history. Stopping.", flush=True)
            return 3
        n = _read_questions(client, a, entry, kept, qs, out, tag)
    except BudgetStop as e:
        print(f"STOPPED: {e}", flush=True)
        return 3
    finally:
        print("usage: " + json.dumps(client.snapshot()) + f"; {time.time() - t0:.0f} s", flush=True)
    return 0 if n == len(qs) else 2


def _registered_ledger(a) -> dict:
    p = Path(a.ledger) if a.ledger else paths.ledger_dir(a.volume) / f"{a.uid}.json"
    if not p.is_file():
        raise SystemExit(f"no ledger file {p}; give one with --ledger (a file written by `run`, or a registered ledger)")
    return paths.load_ledger(p)


def cmd_ledger(a) -> int:
    entry = paths.load_history(a.volume, a.uid, a.corpus)
    ctx = render_card_ledger(entry, keep_by_type(_registered_ledger(a)["records"]))
    sys.stdout.write(ctx + "\n")
    print(f"# {ctx.count(chr(10)) + 1 if ctx else 0} lines, {len(ctx)} characters, sha1 {sha1(ctx)}", file=sys.stderr)
    return 0


def cmd_read(a) -> int:
    entry = paths.load_history(a.volume, a.uid, a.corpus)
    qs = paths.load_questions(a.volume, a.uid, a.questions)
    kept = keep_by_type(_registered_ledger(a)["records"])
    client = _client(a)
    try:
        n = _read_questions(client, a, entry, kept, qs, _out_dir(a), "" if a.live else ".stub")
    except BudgetStop as e:
        print(f"STOPPED: {e}", flush=True)
        return 3
    finally:
        print("usage: " + json.dumps(client.snapshot()), flush=True)
    return 0 if n == len(qs) else 2


def cmd_verify(a) -> int:
    have = verify.available()
    if not any(v["ledgers"] and v["row_files"] for v in have.values()):
        print("the registered QVF ledgers and rows are not in this package "
              f"(looked for {paths.LEDGER_DIR} and {paths.ROWS_FILE}); nothing to verify")
        return 2
    rep = verify.verify_all()
    for v, runs in rep["volumes"].items():
        for k, c in runs.items():
            print(f"{v} {k}: histories {c['histories']}, cards {c['cards']} (Step 3 equal {c['step3_equal']}, "
                  f"audit scope equal {c['audit_scope_equal']}, kept {c['kept']}), batches equal {c.get('step1_batches_equal', 0)}, "
                  f"rows {c['rows']}: ledger sha1 equal {c['step5_context_sha1_equal']}, request sha1 equal "
                  f"{c['step6_input_sha1_equal']}, answer line equal {c.get('step6_answer_line_equal', 'n/a')}, "
                  f"archived judge: {c['correct_archived']} correct")
    for m in rep["mismatches"][:20]:
        print("MISMATCH " + json.dumps(m))
    print(f"{rep['rows']} rows replayed; " + ("all equal" if rep["all_equal"] else "NOT all equal"))
    return 0 if rep["all_equal"] else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m qvf_reference", description="QVF reference design (six steps)")
    sp = ap.add_subparsers(dest="cmd", required=True)

    def common(p, out_required):
        p.add_argument("--volume", required=True, choices=paths.VOLUMES)
        p.add_argument("--uid", required=True, help="a uid of that volume, e.g. the first one in data/eval/corpus_<V>.eval.json")
        p.add_argument("--corpus", default=None, help="another corpus file in the format of data/eval/corpus_<V>.eval.json")
        p.add_argument("--questions", default=None, help="another question file in the format of data/eval/questions_<V>.eval.jsonl")
        if out_required is not None:
            p.add_argument("--out", default=None, help="output folder (default qvf_out/<command>_<volume>_<uid>; "
                                                       "existing files are never overwritten)")
            p.add_argument("--live", action="store_true", help="call the model (paid); default is the stub")
            p.add_argument("--budget-usd", type=float, default=1.00, help="budget of a --live run, from returned usage: no further call once the spend plus "
                                                                                    "the cost of the last call reaches it (one call can exceed it)")

    p = sp.add_parser("run", help="Steps 1-6 on one history")
    common(p, True)
    p.add_argument("--workers", type=int, default=8, help="parallel audit calls in Step 4 (registered runs: 8)")
    p = sp.add_parser("read", help="Steps 5-6 on an existing ledger")
    common(p, True)
    p.add_argument("--ledger", default=None, help="card file (default: the registered ledger of this uid, if shipped)")
    p = sp.add_parser("ledger", help="print the Step 5 text of an existing ledger (no model)")
    common(p, None)
    p.add_argument("--ledger", default=None)
    sp.add_parser("verify", help="replay the registered rows through the code steps (no model)")
    a = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):        # ledger lines and traces are UTF-8 text
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    return {"run": cmd_run, "read": cmd_read, "ledger": cmd_ledger, "verify": cmd_verify}[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(main())
