# Value-on-date questions

"What <slot> did I have on <date>?": one question per state of a chain, asked at a date inside that state's
period (or after the last change). The type tests directly whether a system that has found the states of a
history also gives each one its period: an answer that names the right value with the wrong dates fails it.
The questions were added after the four question types of the volumes; they use the histories of the
package and add none.

## Files

| File | Questions | Histories |
|---|---|---|
| `eval/questions_104K_value_on_date.eval.jsonl` | 120 | the 30 histories of the core set: `data/eval/corpus_104K.eval.json` (the same 30 ids at 42K and 14K) |
| `reference/questions_104K_value_on_date.jsonl` | the same, with gold and labels | `data/reference/corpus_104K.json` |
| `eval/questions_104K_held_out_value_on_date.eval.jsonl` | 150 | `data/held_out_histories/eval/corpus_104K_held_out.eval.json` |
| `reference/questions_104K_held_out_value_on_date.jsonl` | the same, with gold and labels | `data/held_out_histories/reference/corpus_104K_held_out.json` |

A system under test reads the `eval/` copies only (`uid`, `qid`, `qtype`, `question`); `qtype` is
`value_on_date` and `qid` is `<uid>_vod_s<index of the state in the chain>`. The reference copies add `gold`
(the value of the last state that started on or before the asked date), `reference_date` (the asked date),
`today` (the date in the question; never before the last session of the history), `slot`, `pos` (where the
date stands: `MID_FIRST` inside the first state, `MID_INNER` inside a later state that is not the last,
`POST` after the last change), `state_index`, `n_states`, `later_state_exists` (a later state exists after
the asked date), `synthetic_day_risk` (the asked date falls in the year or month of the start of the asked
state or of the next state, and Wikidata gives that start only to the year or month, so its day is synthetic
and the gold depends on it; `data/reference/chain_date_precision.json` and
`data/held_out_histories/reference/facts.json`), `exclude` (empty for every question) and `source`.

## How they were built

Every question has the template

```
(Today is {today}.) What {slot} did I have on {date}? (A change takes effect on the day it happened, which is
the date of the conversation in which it is mentioned unless that conversation says otherwise, and lasts until
a later change to a different value. If this is not stated, answer "not stated".)
```

* Core set: the items of the evidence-only set (`data/evidence_only/reference/items.jsonl`) of block
  `A_base_P1`, type `VA`, at the positions `MID_FIRST`, `MID_INNER` and `POST`, on the 30 chains of the core
  set; one item per state. Two mechanical replacements make the wording fit a chat history: "the note's date
  unless the note says otherwise" became "the date of the conversation in which it is mentioned unless that
  conversation says otherwise", and "If the notes do not say" became "If this is not stated". `source` names
  the item.
* Held-out set: the items of the hidden test set of the evidence-only set at the same positions on the 30
  held-out chains (their states are public with `data/held_out_histories/`), rendered with the template; the
  items themselves are not in the package.
* Golds were recomputed by code from the chains of the reference corpora: 0 mismatches with the items.

| | Core set | Held-out set |
|---|---|---|
| Questions (histories) | 120 (30) | 150 (30) |
| `MID_FIRST` / `MID_INNER` / `POST` | 30 / 60 / 30 | 30 / 90 / 30 |
| employer / position / team / residence | 29 / 60 / 27 / 4 | 30 / 65 / 52 / 3 |
| questions with a later state after the asked date | 90 | 120 |
| `synthetic_day_risk` | 9 | 13 |
| always the first value / always the last value of the chain | 30 (25.0%) / 30 (25.0%) | 30 (20.0%) / 30 (20.0%) |

The gold is never "not stated": every asked date lies inside a stated period. An answer "not stated" is
therefore wrong.

## Rows and results

`outputs/value_on_date/rows/` holds the per-question rows of the first runs (2026-12-17; reader Claude Haiku
4.5, temperature 0, output cap 800; judge Claude Opus 5 with the prompt of `docs/judge_prompt.md`, question
type `value_on_date`):

| File | Reading | Set | Correct (archived judge) |
|---|---|---|---|
| `qvf_104K_value_on_date_run1.jsonl` | reference design (QVF), its answer line | core set, 104K | 109 of 120 (90.8%) |
| `haiku_full_history_104K_value_on_date.jsonl` | Claude Haiku 4.5 on the full history (last 400,000 characters) | core set, 104K | 17 of 120 (14.2%) |
| `question_blind_rule3_104K_value_on_date.jsonl` | question-blind rule 3 | core set, 104K | 59 of 120 (49.2%) |
| `haiku_full_history_42K_value_on_date.jsonl` | Claude Haiku 4.5 on the full history | core set, 42K | 36 of 120 (30.0%) |
| `haiku_full_history_14K_value_on_date.jsonl` | Claude Haiku 4.5 on the full history | core set, 14K | 63 of 120 (52.5%) |
| `qvf_104K_held_out_value_on_date_run1.jsonl` | reference design (QVF), its answer line | held-out set | 140 of 150 (93.3%) |
| `haiku_full_history_104K_held_out_value_on_date.jsonl` | Claude Haiku 4.5 on the full history | held-out set | 26 of 150 (17.3%) |

The reference design reads its shipped ledgers (`outputs/qvf/ledgers/104K/`, `outputs/held_out/qvf/ledgers/`)
unchanged: the ledgers are written without the questions. The comparison of the reference design with plain
reading at 104K was pre-specified for each set (more than 8.3 points and an exact sign-flip test by history
with p < 0.05): +76.7 points on the core set (95% interval by history 68.8 to 83.8; p = 3.7e-9) and +76.0 on
the held-out set (69.2 to 83.0; p = 1.9e-9); both were confirmed. The other readings are descriptive. Plain
reading at 104K stays below the constant answers of the table above, mostly because it answers "not stated".

`outputs/value_on_date/reference_lines/` holds three reference lines run later on the same day, under a design
written before the run that reports them as descriptive (no verdict): BM25 (ten whole sessions given to Claude
Haiku 4.5 with a chat prompt and an output cap of 300 tokens, as for the memory systems) on the core set, 0 of
120 (0.0%), and on the held-out set, 0 of 150 (0.0%); question-blind rule 3 on the held-out set, 69 of 150
(46.0%). The BM25 reader mostly says that it has no information for the date (110 of 120 and 113 of 150
answers); this is a reading of BM25 run the way the package runs it, not its ceiling. An answer that declines
counts as wrong (field `correct_main`); on these rows the judge's verdict gives the same counts. The rows read
in the trial of the run are kept (field `read_in_the_trial`). `docs/DATASHEET.md`, section 3.8, gives the
intervals; `tests/test_value_on_date_reference_lines.py` checks the files.

`RESULTS.md` (*Value-on-date questions*) gives both scorings with intervals by history. To score a prediction
file with the deterministic scorer, give the harness the chains of the set:

```
python -m wikistate.eval_wikistate --questions data/value_on_date/reference/questions_104K_value_on_date.jsonl \
    --corpus data/reference/corpus_104K.json --pred <predictions> --judge match
python -m wikistate.eval_wikistate --questions data/value_on_date/reference/questions_104K_held_out_value_on_date.jsonl \
    --corpus data/held_out_histories/reference/corpus_104K_held_out.json --pred <predictions> --judge match
```

The rule of `wikistate/match.py` for this type, and its agreement with the archived judge on rows that it was
not written on, are in `wikistate/README.md` (*Deterministic scorer*). `tests/test_value_on_date.py` checks the
files, recomputes every gold and recounts the numbers of this file.
