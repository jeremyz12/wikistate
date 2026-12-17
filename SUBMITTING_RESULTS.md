# Reporting a result on WikiState (release `wikistate_v30c_r9`)

This file says how to run a system on WikiState so that its result can be compared with the reference rows of
`RESULTS.md`, what to report beside the accuracy, and how to send a result to the maintainers. `README.md`,
*How to evaluate a system on WikiState*, gives the reasons behind each point.

## 1. Which questions and histories

| Set | The system answers | The system reads | Scored against | Use |
|---|---|---|---|---|
| core set, 14K | the 120 questions of `data/eval/questions_14K.eval.jsonl` whose `qid` stands in `data/eval/questions_104K.eval.jsonl` | `data/eval/corpus_14K.eval.json` | `data/reference/questions_14K.jsonl` with `--qids` | main test |
| core set, 42K | `data/eval/questions_42K.eval.jsonl` (120) | `data/eval/corpus_42K.eval.json` | `data/reference/questions_42K.jsonl` | main test |
| core set, 104K | `data/eval/questions_104K.eval.jsonl` (120) | `data/eval/corpus_104K.eval.json` | `data/reference/questions_104K.jsonl` | main test |
| held-out set, 104K | `data/held_out_histories/eval/questions_104K_held_out.eval.jsonl` (120) | `data/held_out_histories/eval/corpus_104K_held_out.eval.json` | `data/held_out_histories/reference/questions_104K_held_out.jsonl` | generalisation; tune nothing on it |
| long extension, 104K | `data/further_histories/eval/questions_104K_further_p<k>.eval.jsonl` (336 in three files) | `data/further_histories/eval/corpus_104K_further_p<k>.eval.json` | `data/further_histories/reference/questions_104K_further_p<k>.jsonl` | optional; not held out; reference rows in `RESULTS.md` |
| value-on-date questions, core set (104K, also 42K and 14K) and held-out set | `data/value_on_date/eval/questions_104K_value_on_date.eval.jsonl` (120), `data/value_on_date/eval/questions_104K_held_out_value_on_date.eval.jsonl` (150) | the corpora of the core set or of the held-out set | `data/value_on_date/reference/` with `--corpus` of that set | optional; another question type |
| 14K volume, all 576 questions | `data/eval/questions_14K.eval.jsonl` | `data/eval/corpus_14K.eval.json` | `data/reference/questions_14K.jsonl` | optional |

Report the core set at all three lengths; a result at fewer lengths says which. The file of core `qid`s for
the 14K volume is written by

```
python -c "import json; [print(json.loads(l)['qid']) for l in open('data/eval/questions_104K.eval.jsonl')]" > core_qids.txt
```

## 2. What the system may read

During a run, only the `eval` folders under `data/` (and, for the evidence-only set,
`data/evidence_only/eval/`). The `reference` folders under `data/` and everything under `outputs/` hold golds,
evidence positions, judge verdicts and what earlier runs extracted; they are read only to score and diagnose
after the run. A history holds every session, also those dated after a question's reference date; the system
may read all of them. If a system cuts a history (for example to fit a context window), report how. Tune
nothing on the held-out set.

## 3. Scoring

**Primary scorer: the deterministic scorer** (`--judge match`, `wikistate/match.py`). It calls no model and
needs no key, it gives the same verdict on the same answer on every machine and at every later date, and its
rules ship with the package. `RESULTS.md` scores every reference row with it, so a new result scored the same
way stays comparable with all reference rows, also after the judge model of the paper is retired or changes.
Its agreement with that judge on the shipped rows, and the kinds of answers on which the two differ, are in
`wikistate/README.md` (*Deterministic scorer*): it is stricter where an answer paraphrases a value, so its
accuracies are not interchangeable with those of the paper.

**Secondary: the model judge** (`--judge claude`, prompt in `docs/judge_prompt.md`; paid calls). Its
accuracies are comparable with those of the paper only with the paper's judge model (Claude Opus 5, the
default); report the judge model and the date of the run. With a shipped row file as `--baseline`, its
archived verdicts are reused and only the new answers are judged.

```
python -m wikistate.eval_wikistate --volume 104K --pred my_104K.jsonl --judge match --baseline outputs/readers/haiku_full_history_104K.jsonl
python -m wikistate.eval_wikistate --volume 42K --pred my_42K.jsonl --judge match --baseline outputs/readers/haiku_full_history_42K.jsonl
python -m wikistate.eval_wikistate --volume 14K --pred my_14K.jsonl --qids core_qids.txt --judge match --baseline outputs/readers/haiku_full_history_14K.jsonl
python -m wikistate.eval_wikistate --questions data/held_out_histories/reference/questions_104K_held_out.jsonl --pred my_held_out.jsonl --judge match --baseline outputs/held_out/readers/haiku_full_history_104K_held_out.jsonl
```

Prediction files: one JSON object per line, `{"qid": "...", "answer": "..."}`, one line for every question of
the set (the harness skips questions without a line, so check `n`); optional fields `usage_input_tokens`,
`usage_output_tokens`, `latency_s`. With `--baseline` and `--judge match` the baseline is scored by the same
scorer and the harness adds an exact McNemar test on the paired questions. The `--baseline` files above are
rows of Claude Haiku 4.5 with the plain prompt: at 14K and 42K it read the whole history, and in the two 104K
files (the 104K volume and the held-out set) it read the last 400,000 characters of each history (row field
`context_chars`; every 104K history is longer). Say how your own system cut a history (section 4).

**Recommended headline numbers.** Lead with the held-out set (120 questions; tune nothing on it) and with its
off-prior questions, the 80 of the 120 on which the fixed answer of the question type is wrong
(`RESULTS_extra.md`, section 1), and put two references from the shipped rows beside each. The question-blind
baseline, question-blind rule 3 + Claude Haiku 4.5 (the same reader on the text that a rule selects without
seeing the question), scores 29/120 (24.2%) on the held-out set and 13/80 (16.2%) on its off-prior questions
under the deterministic scorer (archived judge: 32/120 (26.7%) and 17/80 (21.2%); `RESULTS.md`, *Accuracy of
every shipped row file*; `RESULTS_extra.md`, section 1). The fixed-answer prior, which reads no history,
scores 40/120 (33.3%) on the held-out set (`RESULTS.md`, *Answer priors*) and, by definition, 0 on the
off-prior questions. Give the margin over the question-blind baseline as `RESULTS_extra.md`, section 3,
computes it: the accuracy of the system minus that of rule 3 on the same questions, in points (for the first
read of QVF on the held-out set: +55.8 [+42.5, +68.3] under the deterministic scorer, with its 95% interval
over histories). For a new prediction file (my_held_out.jsonl below) these commands give the numbers: the
first writes the qids of the 80 off-prior questions, the second scores the held-out set and the third its
off-prior questions, each beside rule 3 (the margin is the difference of the two `all` lines; the harness adds
McNemar on the paired questions). `wikistate/extra_scores.py` scores only the shipped row files, so the
interval of the margin over histories that section 3 gives is not computed for a new file. After these
numbers, and apart from them, the clean variant of the core set at 104K (`data/clean_variant/`; a variant, not
the primary set) can be reported as a further reference: run the system on its eval copies in
`data/clean_variant/eval/`, score it with the fourth command below (beside question-blind rule 3 on the
variant, 41/120 (34.2%) under the deterministic scorer; `RESULTS.md`, *Clean variant of the core set (104K)*),
and give with the number what `data/clean_variant/README.md`, *How to cite results on the variant*, asks for.

```
python -c "from wikistate import extra_scores as x; qs = x.question_sets(x.ROOT)['held-out set (30 histories)']; f = x.fixed_answers(qs); open('off_prior_held_out.txt', 'w').write(''.join(q['qid'] + '\n' for q in qs if x.off_prior(q, f)))"
python -m wikistate.eval_wikistate --questions data/held_out_histories/reference/questions_104K_held_out.jsonl --pred my_held_out.jsonl --judge match --baseline outputs/held_out_additions/readers/question_blind_rule3_104K_held_out.jsonl
python -m wikistate.eval_wikistate --questions data/held_out_histories/reference/questions_104K_held_out.jsonl --pred my_held_out.jsonl --qids off_prior_held_out.txt --judge match --baseline outputs/held_out_additions/readers/question_blind_rule3_104K_held_out.jsonl
python -m wikistate.eval_wikistate --questions data/clean_variant/reference/questions_104K_clean_variant.jsonl --corpus data/clean_variant/reference/corpus_104K_clean_variant.json --pred my_clean_variant.jsonl --judge match --baseline outputs/clean_variant/rows/question_blind_rule3_104K_clean_variant.jsonl
```

## 4. What to report beside the accuracy

* the accuracy at each length and for each question type (30 questions each in the core set), next to the
  answer priors of `RESULTS.md` for that type;
* a 95% interval that resamples histories, not questions (each history carries four questions);
  `wikistate/results_table.py` and `systems_reference/stats.py` hold such a bootstrap;
* the paired comparison with plain reading of the full history by the same reader on the same questions (the
  paper's neutral prompt is in `docs/SYSTEMS_REFERENCE.md`, section 2), or, if the reader differs, with the
  plain reading rows of `RESULTS.md`;
* the scorer (`match`, and `claude` with its judge model if used) and the number of unjudged rows;
* the release identifier and the sha256 of `RELEASE_MANIFEST.json` of the copy that was used;
* the memory system, the reader model and their versions, the prompts, whether and how a history was cut, how
  many runs were made and how far they differ;
* tokens, cost and seconds per question, and the cost of writing a history;
* what was tuned, and on which set;
* optionally, for wrong answers, where the answer was lost (writing, retrieval or reading), with
  `systems_reference/audit/` as a template.

## 5. Reference rows

`RESULTS.md` lists every shipped row file with both scorings: QVF, the authors' reference design (its results
on the three lengths are not held-out results: the cleaning rules and the design were developed on these
histories); Claude Haiku 4.5 reading the full history with the plain prompt (at 104K cut to its last 400,000
characters); the same reader on the text that three question-blind rules select; the thirteen memory systems
at 104K; and the held-out set. Compare a result with rows of the same set and length only: the held-out set
and the long extension are other chains, and their accuracies are not comparable with those of the 104K
volume.

Rows added later: reference rows on the long extension (the two reads of the reference design, Claude Haiku
4.5, GPT-5-mini, question-blind rule 3, BM25 and txtai) and further rows on the held-out set (rule 3, BM25,
txtai); and rows on the value-on-date questions (`data/value_on_date/`), whose sets have their own lines.
`RESULTS.md` also gives all 576 questions at 104K together and the recent-dates subset; report a result on the
subset beside, not instead of, the results by set.

## 6. Sending a result to the maintainers

Send the following through the issue tracker of the repository (https://github.com/jeremyz12/wikistate/issues): the prediction files of section 3; a description in the form
below; and, if public, a link to the code. The maintainers score the predictions with `--judge match` on the
release named in the description and check that every question has one line. With the consent of the
submitter, a later release adds the rows (under the data licence of the package) and a line of `RESULTS.md`
marked as submitted by its authors; the maintainers do not rerun the system.

```
{
 "release": "wikistate_v30c_r9",
 "manifest_sha256": "<sha256 of RELEASE_MANIFEST.json of the copy used>",
 "system": "<name and version>",
 "reader_model": "<model and version>",
 "sets": [
  "core set 14K",
  "core set 42K",
  "core set 104K",
  "held-out set 104K"
 ],
 "prediction_files": [
  "<file name per set>"
 ],
 "scorer": "match",
 "judge_model_if_any": null,
 "history_cut": "<none, or how>",
 "runs": 1,
 "tuned_on": "<what, and on which set>",
 "tokens_cost_latency_per_question": "<numbers and how they were measured>",
 "code": "<link, or none>",
 "how_to_reach_the_submitter": "<as you prefer>",
 "consent_to_publish_rows": true
}
```
