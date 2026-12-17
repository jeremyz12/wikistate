# WikiState v3.0c — fields, gold formulas, tools

## Entry fields

`data/reference/corpus_<V>.json` is a list of entries:

| field | meaning |
|---|---|
| `uid` | `wiki<Pnnn><index>`; the property (P108 employer / P39 position / P54 team / P551 residence) is derived from it by `wikistate.loader.property_of`. No Wikidata item id. |
| `type` | `"WIKISTATE"` |
| `slot` | `employer` / `position` / `team` / `residence` |
| `chain` | **gold**: ordered states `{value, date, state_span}`; `date` is a day (`YYYY-MM-DD`); `state_span` is the anchor sentence, verbatim inside the session that announces the state. Three to eight states, no value twice: a filtered subsequence of the person's Wikidata statements (see *What a chain is*) |
| `sessions` | `{date, turns, chain_index}`, sorted by date; `chain_index` = index of the state this session announces, `null` otherwise (**evidence position; not in the eval file**) |
| `sessions[*].turns` | five turns per session, each the text of a Python dict literal `"{'role': 'user', 'content': '…'}"`; decode with `wikistate.loader.iter_turns` (or `ast.literal_eval`) |
| `attribution` | licence sentence (`[QID withheld]`, property id) |
| `v30_build` | one-line build lineage (v3.0b → v3.0c); internal work-package labels were removed from the script names it mentions |

`data/eval/corpus_<V>.eval.json` keeps `uid`, `type`, `slot`, `attribution` and `sessions[*].{date, turns}`.

`data/reference/questions_<V>.jsonl`: one question per line, `{uid, qid, qtype, question, gold}`;
`data/eval/questions_<V>.eval.jsonl` is the same without `gold`. `qid = <uid>_v30b<cc|cb|lt|fl>`
(the question set was generated for v3.0b and is unchanged in v3.0c).

## What a chain is

A chain is **not** the person's full record in Wikidata. A statement entered a chain only if it has a start
and an end date; a value is kept once, at its earliest start; a statement is left out if it starts before the
previously kept one ends, if its recorded start is not earlier than its recorded end, or if its value has no
English label; and only the first eight states are kept. These rules leave out 88 of the 630 statements
recorded at collection, in 55 of the 144 chains (`docs/DATASHEET.md`, section 4.1). The history announces
exactly the states of the chain, so the gold answers the history, not the person's record. A `date` that
Wikidata gives only to the year or month carries a drawn day (`data/reference/chain_date_precision.json`);
102 of the 576 golds depend on it (`docs/DATASHEET.md`, section 6.6). Two of the 144 chains
(`wikiP551004`, `wikiP551005`, 14K volume only) are characters of a novel, not persons; their gold is
computed like any other.
"14K volume only" is said of the three volumes: both chains are also among the further histories
(`data/further_histories/`).
The 30 chains of the held-out histories (`data/held_out_histories/`) are not among the 144; the counts of this
section were not made for them, and their entries and question rows have the fields described above.
The statement rules are also shipped as code: `wikistate/chain_rules.py` (collection, building and the cut at
eight states, in the order in which they were applied), with a test on invented statements
(`tests/test_chain_rules.py`). The scripts that collected and built the chains are not in this package.

## Sessions

* A **state session** (`chain_index` not null) is a borrowed chat session with one user turn in which the
  state line (anchor sentence plus opener and reaction) replaces a run of middle sentences.
* A **companion session** carries a companion line of the same day (a non-state remark from the original
  rendering) embedded the same way; its `chain_index` is null.
* **Filler sessions** are borrowed chat sessions (STALE, CC BY 4.0), each used once per volume. Some carry
  **hard negatives**: embedded lines that look like state lines but describe someone else's change of the same
  slot, or a first-person change of something that is not the slot. Some carry one or two sentences moved
  from another filler session of the same entry (so that "embedded" text is not only evidence).

## The four question types (gold computed by code, no annotation)

Let `chain = [(v_i, t_i)]` in order and `T` the reference date in the prompt.

| qtype | prompt | gold |
|---|---|---|
| `change_count` | "(Today is T.) How many times did I change my X?" + CC_NOTE | `#{i : t_i ≤ T} − 1` (may be 0) |
| `count_before` | "How many different X values did I have before T? (strictly before that date)" | `|{v_i : t_i < T}|` |
| `longest_tenure` | "(Today is T.) Which X did I hold the longest?" + LT_NOTE | per-value days summed over segments `[t_i, min(t_{i+1}, T))`, the current segment runs to T; unique maximum |
| `first_vs_last` | "(Today is T.) What was my first X, and what is my most recent one?" | `first: v_0; most recent: v_last` |

CC_NOTE = " (Count only transitions between different values; the initial value does not count as a change.)"
LT_NOTE = " (The segment you currently hold counts up to today.)"

**Tenure convention.** The chain records announced starts only; a state stays current until the next
announcement, and the last one until T. Real end dates are not modelled: the memory log never contains them.

**Reference dates** (v3.0): for `first_vs_last`, T = last start + 30 to 720 days; for the other three,
T is drawn near a change (±30 days, 30%), inside the chain (45%) or after the last start (25%), redrawn until
the question is valid; `longest_tenure` (and `count_before` on entries where `longest_tenure` cannot depend on
T) rejects dates at which ignoring T would give the same gold. Per-question draws are in
`data/reference/questions_<V>.meta.json`.

`python -m wikistate.loader` recomputes every gold with `d` / `tenure_gold` of `scripts/gen_wsc_v2.py`;
`tests/test_wikistate_v30c_release.py` recomputes them again with an independent implementation;
`tests/test_wikistate_v30c_r2_additions.py` checks the corpus revision, the licence files, the datasheet
and the evidence-only set.

## Loader

```python
from wikistate import loader
ev = loader.load_eval_corpus("104K")            # what the system reads
qs = loader.load_eval_questions("104K")         # no gold
ref = loader.load_corpus(volume="104K")          # gold side
for si, t in loader.iter_entry_turns(ev[0]):     # t.role, t.content (decoded), t.shape
    ...
ev_d = loader.load_eval_corpus_decoded("104K")   # the same, every turn a {"role", "content"} dict
loader.verify()                                  # all three volumes; exit code of `python -m wikistate.loader`
```

## Evaluation harness

```
python -m wikistate.eval_wikistate --volume 14K --pred preds.jsonl --judge none     # word-set containment lower bound
python -m wikistate.eval_wikistate --volume 14K --pred preds.jsonl --judge mech     # change_count / count_before
python -m wikistate.eval_wikistate --volume 14K --pred preds.jsonl --judge match    # all four types, no model, no key
python -m wikistate.eval_wikistate --volume 14K --pred preds.jsonl --judge claude --budget-usd 1.0
python -m wikistate.eval_wikistate --volume 14K --pred a.jsonl --baseline b.jsonl --judge claude   # paired McNemar
python -m wikistate.eval_wikistate --volume 14K --pred preds.jsonl --judge claude --sample 20 --seed 71
```

`--limit N` takes the first N prediction rows in file order (not a sample); `--sample N --seed S` draws N
questions round-robin over the 16 qtype × property cells. Rows whose Claude verdict fell back to the
containment heuristic after an API failure are left unjudged and counted separately. Optional prediction
fields `usage_input_tokens`, `usage_output_tokens`, `latency_s` fill the cost columns.

`--judge claude` uses `qvf/judge.py` (default model `claude-opus-5`, `QVF_JUDGE_MODEL` to change,
`ANTHROPIC_API_KEY` from the environment or a local `.env`); `QVF_MOCK=1` is a dry run without a key.
`--judge mech` is the rule-v2 mechanical extractor of `scripts/mech_consistency_check.py` (first integer or
number word after stripping dates, ordinals and years).

The row files in `outputs/` carry the judge verdict recorded in the reported runs (`judge_correct`). `--judge archived` scores them without any call, and `--baseline` adds the paired test against a second file:

```
python -m wikistate.eval_wikistate --volume 104K --pred outputs/qvf/rows/qvf_104K_run1.jsonl --judge archived
python -m wikistate.eval_wikistate --volume 104K --pred outputs/qvf/rows/qvf_104K_run1.jsonl --baseline outputs/systems/first_run/timeline_as_configured.jsonl --judge archived
```

The row files of `outputs/held_out/` belong to the held-out histories, which are not a volume; give their
reference question file in place of `--volume`:

```
python -m wikistate.eval_wikistate --questions data/held_out_histories/reference/questions_104K_held_out.jsonl --pred outputs/held_out/qvf/rows/qvf_104K_held_out_run1.jsonl --baseline outputs/held_out/readers/haiku_full_history_104K_held_out.jsonl --judge archived
```

### Deterministic scorer (`--judge match`)

`wikistate/match.py` scores all four question types without a model and without a key. It first keeps the part
of the answer after the last self-correction word (`wait`, `actually`, `let me correct` and the like) and
after the last answer marker (`Answer:`, `Final answer:`, a heading `# Answer`), then normalises gold, chain
values and answer (accents removed, lower case, `&` read as `and`, punctuation to spaces, the articles `the`,
`a`, `an` removed, white space collapsed) and matches values as whole token sequences.

* `change_count`, `count_before`: rule v2 of `scripts/mech_consistency_check.py` (the first integer or number
  word after stripping dates, ordinals and years), applied first to the bold spans of the answer and then to
  the whole answer; no number counts as wrong.
* `longest_tenure`: correct if the answer names the gold value and names no other value of the same chain
  before it, and does not decline or hedge (`cannot determine`, `don't have ... information` and the like).
* `first_vs_last`: correct if the answer names both gold values in their roles: each role word (`first`,
  `earliest`, ...; `most recent`, `latest`, `current`, ...) takes the value named right after it; without role
  words, the first value named must be the first value of the gold and the last one named its most recent
  value. An answer that declines or hedges is wrong.
* `value_on_date` (the questions of `data/value_on_date/`, added after the four types): the answer is the
  value named in the last bold span that names a value of the chain; without such a span, an answer that
  declines or hedges (also `not stated`, `not mentioned`) is wrong, and otherwise the answer is the last value
  named. Correct if that value is the gold value.

The values of the chain come from the reference corpus beside the question file (`--corpus` names another
one). The model judge of the paper (`--judge claude`) stays available and is the judge of every accuracy the
paper reports.

**Agreement with the archived judge.** The 63 row files of `outputs/` (QVF, plain reading, question-blind
rules, the thirteen systems, the held-out set; 7,560 rows, no judge fallback) carry the verdict of the paper's
judge, Claude Opus 5. The rules above were written while looking only at the rows of 30 of the 60 histories
(drawn by history, seed 20261216); the other half, the evaluation half, was scored once after the rules were
frozen. A false accept is a row that the scorer counts as correct and the judge did not; a false reject the
reverse.

| Question type | Rows | Agreement | False accepts | False rejects | Evaluation half | FA | FR |
|---|---|---|---|---|---|---|---|
| `change_count` | 1,890 | 1,755 (92.9%) | 64 | 71 | 864 of 945 (91.4%) | 36 | 45 |
| `count_before` | 1,890 | 1,855 (98.1%) | 20 | 15 | 934 of 945 (98.8%) | 6 | 5 |
| `longest_tenure` | 1,890 | 1,800 (95.2%) | 19 | 71 | 901 of 945 (95.3%) | 7 | 37 |
| `first_vs_last` | 1,890 | 1,854 (98.1%) | 2 | 34 | 929 of 945 (98.3%) | 0 | 16 |
| all four | 7,560 | 7,264 (96.1%) | 105 | 191 | 3,628 of 3,780 (96.0%) | 49 | 103 |

Cohen's kappa over all rows: 0.88 (from the counts above and the 1,679 rows that the judge counted as
correct). By source, over all rows:

| Source | Rows | Agreement | False accepts | False rejects |
|---|---|---|---|---|
| QVF, three volumes (6 files) | 720 | 711 (98.8%) | 0 | 9 |
| QVF, held-out set (2 files) | 240 | 234 (97.5%) | 2 | 4 |
| Claude Haiku 4.5 on the full history, three volumes (3 files) | 360 | 336 (93.3%) | 7 | 17 |
| Claude Haiku 4.5 on the full history, held-out set (1 file) | 120 | 116 (96.7%) | 1 | 3 |
| question-blind rules (3 files) | 360 | 334 (92.8%) | 9 | 17 |
| thirteen systems, first run (31 files) | 3,720 | 3,570 (96.0%) | 50 | 100 |
| thirteen systems, rerun (17 files) | 2,040 | 1,963 (96.2%) | 36 | 41 |

Per row file, the scorer and the judge differ by 1.7 points of accuracy on average and by at most 13.3 points
(`outputs/systems/first_run/timeline_as_configured.jsonl`: 31 against 47 of 120); on
`outputs/qvf/rows/qvf_104K_run1.jsonl` it gives 79 of 120 against 81. Of the 296 disagreements, 170 are on the
two count types: 84 false accepts, where the first number of the answer is the gold but the judge did not
accept the answer as a whole, and 86 false rejects, 37 of them without any number in the answer (for example a
count given only as a list of values) and 49 with another number first (for example a number that is part of a
name, `L39ION of Los Angeles`). On `longest_tenure` and `first_vs_last`, 43 and 21 false rejects are answers
that do not name the gold value in the wording of the chain ("Member of Parliament" for "member of the 56th
Parliament of the United Kingdom": the judge accepts, the scorer does not), and 21 are answers that hedge.
Accuracies from `--judge match` are therefore not interchangeable with those of the paper; report which judge
was used. `tests/test_match_scorer.py` recomputes every number of this section.

**Agreement on the value-on-date questions.** The seven row files of `outputs/value_on_date/rows/` (900 rows,
no judge fallback) carry the verdict of the same judge. The rule for this type was written while looking only
at the rows of the histories outside the evaluation half above (453 rows: 448 agreements, 0 false accepts, 5
false rejects); it was then frozen and scored once on the 447 rows of the evaluation half: 445 agreements
(99.6%), 1 false accept, 1 false reject. Over all 900 rows: 893 (99.2%), 1 false accept, 6 false rejects. The
false rejects are answers that give the value in other words ("Member of Parliament of the United Kingdom
(50th Parliament)"). `tests/test_value_on_date.py` recomputes these counts.


## Licence

See `data/LICENSE-DATA.md`. Text rendered and edited for this dataset, questions and golds: CC BY 4.0.
Code: MIT (`LICENSE`). Chains are taken from Wikidata statements (CC0). Borrowed sessions are remixed from STALE
(arXiv 2605.06527, CC BY 4.0), and part of them originates in LongMemEval (MIT; notice in
`data/third_party/LongMemEval_LICENSE`). Keep both notices. The datasheet is `docs/DATASHEET.md`; the
evidence-only set is described in `data/evidence_only/README.md`.

## How to cite

```
@misc{wikistate_release,
  title  = {WikiState: User Histories from Dated Wikidata Statements for Testing Memory of What Used to Be True},
  author = {Zhong, Zenglin and Li, Minghao and Wang, Sijin and Hao, Yu and Cao, Xin},
  year   = {2027},
  howpublished = {https://github.com/jeremyz12/wikistate},
  note   = {v3.0c, release wikistate_v30c_r9 (data of release r3); archived as https://doi.org/10.5281/zenodo.25326887}
}
```
