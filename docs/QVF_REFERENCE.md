# QVF reference design: code, prompts, ledgers and replay

`qvf_reference/` is a standalone copy of the code that produced the QVF results on WikiState v3.0c
(95.8 / 82.5 / 67.5% at 14K / 42K / 104K on the first read; 94.2 / 81.7 / 67.5% on the second). "The
reported runs" below are these runs: one write and two reads on 30 histories of each volume, 120
questions per volume. Their configuration and scoring rule were pre-specified, that is, written into the
project log before the runs. The code and the command-line help of `qvf_reference/` call them the
registered runs.

The copy holds the six steps of the paper's figure "QVF in six steps", the three prompts (printed in
section 7), the two output schemas, a stub client for runs without a model, and a replay that
recomputes the reader input of every reported row from the shipped ledgers. It does not import the
judge module `qvf/` and it reads no key file.

## 1. Commands

Run from the package root (the folder that holds `qvf_reference/` and `data/`), with Python 3.10 or
later.

```
python -m qvf_reference verify
python -m qvf_reference run --volume 14K --uid wikiP108018 --out out_stub
python -m qvf_reference ledger --volume 104K --uid wikiP108018
python -m qvf_reference read --volume 104K --uid wikiP108018 --out out_read --live --budget-usd 0.20
python -m qvf_reference run --volume 14K --uid wikiP108018 --out out_live --live --budget-usd 0.50
python -m wikistate.eval_wikistate --volume 14K --pred out_live/answers.jsonl --judge mech
PYTHONDONTWRITEBYTECODE=1 python -m pytest tests/test_qvf_reference_units.py tests/test_qvf_reference_stub_run.py tests/test_qvf_reference_replay.py -q -p no:cacheprovider
```

| Command | What it does | Model calls | Needs |
|---|---|---|---|
| `verify` | replays the 720 reported rows through the code steps and compares hashes (section 5) | none | standard library |
| `run` | Steps 1-6 on one history and its four questions; **stub by default** | none | pydantic |
| `run --live` | the same with the model | paid | pydantic, anthropic, a key |
| `ledger` | prints the Step 5 text of a shipped ledger (or of a card file given with `--ledger`) | none | standard library |
| `read` | Steps 5-6 on a shipped ledger; stub by default, `--live` for the model (four reader calls) | none / paid | standard library; with `--live` anthropic and a key |

* **Stub.** Without `--live` no model is called and nothing is sent anywhere. Fixed rules stand in for
  the three model steps so that every code path runs. Files written from the stub carry `stub` in
  their name and `"stub": true` in every row. They are not results.
* **Live.** `--live` needs `pip install -r requirements-qvf.txt` and a key in the environment variable
  `ANTHROPIC_API_KEY`. The package reads no `.env` file and no other key source. The run stops before
  a call when the money spent so far plus the cost of the last call reaches `--budget-usd` (default
  1.00), computed from the usage the API returns. A call that raises returns no usage although the
  API may have billed it (section 4); the meter then adds an upper bound for that call (its input at
  2.8 characters per token and `max_tokens` of output), counts it towards the budget and prints it
  as `failed_calls_upper_usd`.
* **Your own data.** `--corpus` and `--questions` take files in the format of
  `data/eval/corpus_<V>.eval.json` and `data/eval/questions_<V>.eval.jsonl`.
* Without `--out` the files go to `qvf_out/<command>_<volume>_<uid>/` under the current folder.
  Output files are never overwritten. `run` writes `<uid>.cards_before_audit.json` (Steps 1-3),
  `<uid>.cards.json` (Step 4), `<uid>.ledger.txt` (Step 5), `rows.jsonl` and `answers.jsonl` (Step 6;
  `answers.jsonl` is the prediction format of `wikistate.eval_wikistate`).
* A system under test reads `data/eval/` only. `qvf_reference` reads nothing else from `data/`.

Judging is not part of `qvf_reference`; the judge module of the release package is `qvf/`. In the
reported runs the judge (`claude-opus-5`) was given the answer line only, not the trace. `--judge mech`
scores the two counting question types without a model.

## 2. The six steps

Steps 1-4 run once per history and see no question. Step 5 orders the kept cards. Only Step 6 sees
the question, and nothing is selected by it: the reader gets every kept card of the history.

| Step | What | Where | Model call |
|---|---|---|---|
| 1 Split into batches | One row per turn: memory id `<uid>/s<session>#r<turn>`, session date, the turn as stored. Greedy packing in history order under 320,000 characters, counting the text length plus 60 per turn. | `write.history_payload`, `write.split_into_batches` | - |
| 2 Extract cards | One call per batch. System prompt: `prompts/step2_extraction_system_prompt.txt` (with a cache marker). User message: `MEMORY ROUNDS (JSON):` and the JSON of the batch. Output: a list of cards with ten fields (`schema.LeanRecord`). When a call fails, its output cannot be parsed, or a batch of more than eight turns returns no card, the batch is cut in half and both halves are tried, at most four levels deep. A history whose top-level batch returns nothing is not written. | `write._catalog`, `write.extract_cards` | `claude-haiku-4-5`, max_tokens 16000, temperature 0 |
| 3 Keys and value normalization | `slot_class` = class of the longest alias found in the card's slot string (38 aliases, 7 classes), else `other:<slot>`; `owner` = `entity`. Both overwrite what the model returned. For employer and team a trailing bracket, a company suffix and a leading "the" are removed from the value, for residence a trailing bracket and a leading "the"; the model's value is kept as `value_raw`. | `write.classify_slot`, `write._apply_card_keys`, `write.canon_value`, `write._apply_valnorm` | - |
| 4 Type audit and filter | Only cards of the seven chain classes are audited; the rest are labelled `unjudged`. One call per card: the cited turn cut to 2,500 characters, and the card's span, slot class and value. System prompt: `prompts/step4_audit_system_prompt.txt`. Output: `assertion_type`, `entailed`, `reason` (`schema.Verdict`). A card is kept if its type is `start`, `unclear`, `unjudged` or `ended`; `restate`, `plan`, `hypothetical`, `task` and `other_person` are dropped. The `entailed` flag is stored and not used. A card is never dropped because a later card has the same slot. | `write.audit_card`, `write.audit_cards`, `write.keep_by_type` | `claude-haiku-4-5`, max_tokens 300, temperature 0, 8 calls in parallel |
| 5 Ledger, one line per card | Date of a card: its `stated_date`; if empty, the date of the session of the cited turn; if unknown, `undated`, listed last. Stable sort on the date string. Line: `[entry k] <date> \| <slot>: <value>`, a dash (U+2014) and the first 120 characters of the span in double quotes. | `read.render_card_ledger` | - |
| 6 Reader, two-section prompt | One user message, no system prompt: `prompts/step6_reader_user_template.txt` with the question and, in place of the transcript, the ledger. Up to four attempts. The answer is the text after `ANSWER:` on the last line that starts with it. | `read.build_request`, `read.call_reader`, `read.parse_answer` | `claude-haiku-4-5`, max_tokens 800, temperature 0 |

The reader prompt of Step 6 is third-party text. It is the two-section prompt of the StateMemBench
paper (X. Fan, M. Liu, R. Yang, S. Ouyang and J. Han, "Can Agent Memory Systems Track Evolving
State?", arXiv:2608.19652, 2026, Appendix F.1), used unchanged as the authors of this package copied
it for their runs; its heading says "Conversation transcript" although QVF puts the ledger there.
The MIT licence of this package does not cover this prompt, the terms of its source were not
checked, and the copy was not compared character by character with the published appendix for this
release (`data/LICENSE-DATA.md`, section 10). The prompts of Steps 2 and 4 were written by the
authors of this package.

## 3. Files

| Path | Content |
|---|---|
| `qvf_reference/write.py`, `read.py` | Steps 1-4 and Steps 5-6 |
| `qvf_reference/prompts.py`, `qvf_reference/prompts/*.txt` | the three prompts (the `.txt` files and section 7 hold the same characters as the constants; a test compares them and pins their sha256) and the alias table; the Step 6 prompt is third-party text (section 2) |
| `qvf_reference/schema.py` | output schemas of Steps 2 and 4 (pydantic) |
| `qvf_reference/llm.py` | live client, stub client, cost meter |
| `qvf_reference/verify.py` | the replay of section 5 |
| `qvf_reference/paths.py`, `__main__.py` | file layout, command line |
| `outputs/qvf/ledgers/<V>/<uid>.json` | the ledgers of the reported runs: 30 histories per volume, every extracted card with its audit label |
| `outputs/qvf/rows/qvf_<V>_run<k>.jsonl` | the per-question rows of the reported runs: 120 per file, two runs per volume |
| `tests/test_qvf_reference_*.py` | zero-cost tests: code steps, stub run end to end, replay |

**A ledger file** has `uid`, `records` and the counters of the write (`usage_in`, `usage_out`:
input and output tokens of the extraction calls that succeeded; `n_batches`: top-level batches of
Step 1; `failed_batches`; `schema`; `valnorm`; `entail_model`). A card in `records` has the ten
fields of Step 2 (`record_id`, `source_memory_id`, `source_span`, `entity`, `slot`, `value`,
`condition`, `stated_date`, `owner`, `slot_class`), `value_raw` when Step 3 changed the value, and
the three audit fields of Step 4 (`assertion_type`, `entailed`, `entail_reason`). The cards the
reader got are those whose `assertion_type` is in the kept set; `python -m qvf_reference ledger`
prints exactly the text it got. `record_id` restarts at `r1` in every extraction call, so it is not
unique within a history.

**A row** has the question (`question_id`, `uid`, `question_type`, `question`, `gold_answer`), the
run (`set` = volume, `run`, `reader_model`, `reader_max_tokens`, `judge_model`, `judged_text_kind`),
the hashes of the reader input (`input_sha1`: the whole request; `context_sha1`: the ledger text),
the reader output (`raw_trace`, `answer`, `protocol_deviation`, `stop_reason`, token counts,
`reader_paid_usd`, `latency_s`; `protocol_deviation` is true when the trace has no line that starts
with `ANSWER:`, in which case its last non-empty line was taken as the answer: 1 and 0, 2 and 2, 4
and 4 rows of the two reads at 14K, 42K and 104K) and the judge verdict (`judge_correct`, `judge_reason`, token counts
and cost; `judge_cached` says that the verdict was reused for an identical answer to the same
question). `python -m wikistate.eval_wikistate --volume 104K --pred outputs/qvf/rows/qvf_104K_run1.jsonl
--judge archived` reads these files and prints the reported accuracy.

Ids in these files are release ids. The ledgers and rows repeat text of the histories (spans,
traces); `data/LICENSE-DATA.md` and the three requests of the README apply to them as to the data.

**Held-out histories.** `outputs/held_out/qvf/ledgers/<uid>.json` (30 files, 14,685 cards, 12,457 kept) and
`outputs/held_out/qvf/rows/qvf_104K_held_out_run<k>.jsonl` (two reads, 120 rows each: 97 and 96 correct) hold
the ledgers and rows of the paper's main comparison on the 30 histories of `data/held_out_histories/` (the
held-out set; `docs/DATASHEET.md`, section 3.7; the later runs on this set are listed in
`docs/PAPER_DETAILS.md`). Code, prompts and settings were those of the runs on the three volumes; the
files have the formats described above, with `set` = `104K_held_out`. `verify` does not cover them:
`tests/test_held_out_histories.py` replays them with the functions of `qvf_reference/verify.py` and finds the
number of batches equal for 30 of 30 histories, Step 3 and the audit scope equal for 14,685 of 14,685 cards, and
the ledger text, the reader request and the answer line equal for 240 of 240 rows. `ledger` and `read` take a
held-out history with `--volume 104K --corpus data/held_out_histories/eval/corpus_104K_held_out.eval.json
--questions data/held_out_histories/eval/questions_104K_held_out.eval.jsonl --ledger
outputs/held_out/qvf/ledgers/<uid>.json`.

## 4. Calls, cost and time of the reported runs

Thirty histories and 120 questions per volume. Cost is what the runs recorded from the usage the
API returned, at list price (1 USD per million input tokens, 5 per million output tokens).

| | 14K | 42K | 104K |
|---|---|---|---|
| Top-level batches (Step 1) | 30 | 30 | 60 |
| Extraction calls that returned cards (Step 2) | 30 | 51 | 158 |
| Extraction calls that failed and were halved | 0 | 21 | 98 |
| Histories with at least one failed call | 0 | 20 | 30 |
| Cards extracted | 1,615 | 4,946 | 14,657 |
| Audit calls (Step 4) | 530 | 1,156 | 3,411 |
| Cards kept | 1,318 | 4,226 | 12,292 |
| **Recorded write cost per history, USD** | **0.074** | **0.205** | **0.596** |
| Upper estimate if the failed calls were billed, USD | 0.074 | 0.31 | 1.11 |
| Write time per history, extraction, median seconds (two or three processes in parallel) | 39 | 241 | 690 |
| Reader input tokens per question (Step 6) | 2,278 | 6,725 | 18,819 |
| Reader output tokens per question | 496 | 504 | 503 |
| **Recorded read cost per question, USD** | **0.0048** | **0.0092** | **0.0213** |
| Reader seconds per question, median | 4.9 | 5.1 | 5.3 |
| Correct of 120, first / second read | 115 / 113 | 99 / 98 | 81 / 81 |

**The recorded write cost leaves the failed extraction calls out.** The number of failed calls is
reconstructed from the ledgers: a batch that holds more than one run of cards (a run starts with
`r1`) failed and was cut in half; the reconstruction places every run of all 90 histories and gives
the recorded number of successful calls of each volume (30, 51, 158). The cost record of the runs
was written only when a call returned, so a call whose output could not be parsed was recorded at
zero. Why the calls failed was
not logged. The output limit is the likely cause: successful calls returned 10,310 output tokens on
average at 104K against a limit of 16,000, a whole top-level batch would need about twice that, and
the write time of the 42K and 104K volumes is matched within 3% when every failed call is counted
with 16,000 output tokens. The API bills such a call. The upper estimate charges each failed call
its input (the history's input tokens times the share of the batch) and 16,000 output tokens. Expect
the same halving, and a cost between the two rows, when you run Steps 1-2 on a 42K or 104K history.

Reading one history's four questions cost 0.019 / 0.037 / 0.085 USD. The judge is extra.

## 5. What the replay shows, and what it cannot show

`python -m qvf_reference verify` (and `tests/test_qvf_reference_replay.py`) takes the shipped ledgers,
rows and histories and recomputes, with the code of this package:

| Check | Result on the shipped files |
|---|---|
| Step 1: number of top-level batches of each history equals the stored `n_batches` | 90 of 90 histories |
| Step 3: keys and normalized value of every card, starting from the card as the model returned it (value before normalization) | 21,218 of 21,218 cards |
| Step 4: a card is `unjudged` exactly when its class is outside the seven chain classes; no failed audit call | 21,218 of 21,218; 0 |
| Step 5: sha1 of the ledger text equals the row's `context_sha1` | 720 of 720 rows |
| Step 6: sha1 of the reader request (model, max_tokens, temperature, no system prompt, user message) equals the row's `input_sha1` | 720 of 720 rows |
| Step 6: the answer line parsed from the stored trace equals the row's `answer` | 720 of 720 rows |

The reported runs stored these two hashes and not the reader input itself, so equality with the
runs is equality of hashes. Before the release, the same replay was run against the original code:
the stored model outputs were fed through the original code and through this copy, and the card
files, the kept cards, the ledger text and the reader input were identical on all 90 histories and
720 rows; the 358 extraction requests of the two differed only in the schema description (below) and
in the ids, the 5,097 audit requests and the 720 reader requests not at all.

Not shown by any check:

* **The live path was not run.** No test of this package calls a model. The request code is the
  code that ran, but this copy has not made a paid call.
* **A rerun will not give the same cards.** Steps 2 and 4 are model calls, and the two reported
  reads of the same ledgers already differ from each other at temperature 0. All reported results
  share one write; write-side variation was not measured. That is why the ledgers are shipped.
* The model's own `owner` and `slot_class` of a card were overwritten by Step 3 and are not stored.
* Token usage is stored per history, not per call.

## 6. Differences from the reported runs

1. **Schema description.** The output schema of Step 2 carries a top-level description (the
   docstring of `CatalogExtractionLean`). In the reported runs it was a one-line internal
   development note; in this copy it is an English sentence with the same content. Field names,
   order, types, defaults and descriptions are unchanged.
2. **Alias table.** The table used in the reported runs had 58 aliases. The 20 that are not English
   words are left out here. None of them occurs in a slot string of the shipped ledgers, so the class
   of none of the 21,218 cards changes.
3. **Ids.** The extraction requests of the reported runs carried internal history ids in `memory_id`; on the
   release data they carry release ids. Audit and reader requests contain no id.
4. **What surrounds the six steps.** The reported runs were started by launch scripts that are not
   shipped: an internal cost ledger with stop lines (here: `--budget-usd`), two or three write
   processes in parallel, one retry of a history with a failed top-level batch, rejection of a
   history with a failed audit call (here: the run stops), three reader threads (here: the questions
   are read one after another), and three card folders per volume (before the audit, with labels,
   kept only; here: one file with labels, `keep_by_type` gives the kept cards).
5. **Code text.** Switches that were off in the reported runs are removed, comments and docstrings
   are rewritten in English, and the code of several files is gathered in two. Twelve functions are
   unchanged down to the syntax tree; a thirteenth (`write.audit_card`) differs only in its name, in
   the names of two constants and in one import line. The others were checked by running the original code and the
   copy on the same inputs: the replay of section 5, and synthetic cases for paths that the stored
   outputs do not show (a call that fails for good, an empty answer, a failed audit call, odd
   dates); outputs, request sequences and error messages were equal.

Kept as they were, on purpose (the copy does not improve the method):

* The Step 2 prompt (rule 3) names two fields of an older, larger record that the output schema of
  the reported runs did not have, and one field description mentions `query_focus.slot` of an
  older contract.
* A sub-batch that still fails at the fourth level of halving is skipped without stopping the
  history, as long as its top-level batch returned at least one card. This did not happen in the
  reported runs.
* Dates are compared as strings; a card without any date sorts last.
* The reader call sleeps after a failed attempt (4, 8, 16, 32 seconds), also after the last one.

## 7. The three prompts, verbatim

The same characters as the constants of `qvf_reference/prompts.py` and the files in `qvf_reference/prompts/`; a test
compares the three places. The sha256 is that of the UTF-8 text between the fences, without the line break before the closing fence
for the audit and reader prompts (the extraction prompt ends with a line break of its own).

### Step 2, system prompt of the extraction call

sha256 `12608d523adf6a2339a7d311804aa8cba53dabeb8dbbb7397510f42141b93ac0`, 1,497 characters.

```text
You are a memory cataloger for a personal AI assistant. You will be given ALL
memory rounds of one user's history (each with memory_id, date, text). Catalog
EVERY personal-state fact (residence, job, devices, plans, memberships, habits,
providers, ...) as records.

Rules:
1. source_span must be a VERBATIM contiguous substring of that memory's text.
2. Use consistent slot names across records for the same attribute.
3. temporal_relation: 'replacement' ONLY when the text explicitly establishes a
   NEW state replacing an older record (moving/switching/upgrading language);
   'cessation' for explicit endings; 'contradiction' for incompatible values
   with no change language; else 'unresolved'. A later date alone is NOT
   replacement. Fill relation_target_record_ids accordingly.
4. stated_date: copy the date the TEXT states for the fact (YYYY[-MM[-DD]]),
   else empty. The round's own date is provided in metadata — do not copy it
   into stated_date.
5. Skip small talk with no state content. Do not invent facts.
6. owner: who the state belongs to — 'user' when the memory speaks in the
   first person (diary/chat voice), otherwise the person's name exactly as
   the text names them. Empty only if genuinely unclear.
7. slot_class: the normalized attribute category, EXACTLY one of:
   position | employer | team | residence | device | location |
   relationship | other:<short-noun> (e.g. other:diet). Records about the
   same real-world attribute must share the same slot_class.
```

### Step 4, system prompt of the audit call

sha256 `39d6136c22db9abc172273300408ccda2814ca2e35ad4d6dff6716152055ae97`, 1,834 characters.

```text
You are auditing ONE extracted memory card against the sentence it was taken from.
A card claims that the SPEAKER (first person, "I") holds a personal state: slot = value
(for example employer = CERN, position = member of parliament, team = FC Barcelona,
residence = Cambridge). Decide two things from the SOURCE TEXT ONLY:

1. assertion_type — what the source text actually asserts about slot/value:
   - start: the speaker states they now hold / have started / were appointed to /
     joined / moved to this value (a current or newly begun state of the speaker).
   - restate: the speaker merely re-mentions a state that is clearly already ongoing
     ("as always", "still", "continue to be"), not a new start.
   - plan: a future intention, nomination, candidacy, application, offer not yet
     taken up, or hope ("hoping to", "applying", "nominated", "will start next year").
   - hypothetical: considered / imagined / rejected options ("I considered joining X
     but stayed", "if I moved to Y").
   - task: a one-off task, project or event, not a held position or membership
     ("working on a big project", "organising the conference").
   - other_person: the state belongs to someone other than the speaker.
   - ended: the text says the speaker LEFT / ENDED this state (quit, retired, resigned).
   - unclear: the text does not let you decide.
   Note: "I signed the offer and I'm officially joining X" is a start (the decision is
   final and the state begins); "I got an offer from X" alone is a plan.
2. entailed — true only if the source text supports "speaker holds slot = value"
   (now or from the stated start); false for plan / hypothetical / other_person /
   ended / task, and false if the value is not what the text says.

Judge from the text; do not use outside knowledge. Return the structured fields only.
```

### Step 6, user message of the reader call (`{question}` and `{transcript}` are filled in)

sha256 `524258054361c89e772a7684e0fce682e2ae0d542bbfb09fedb387b1206d7a9b`, 1,197 characters.

Third-party text: the two-section prompt of the StateMemBench paper (arXiv:2608.19652, Appendix F.1), as the authors of
this package copied it for their runs. It is not covered by the MIT licence of this package, and the terms of its source
were not checked (section 2; `data/LICENSE-DATA.md`, section 10).

```text
You are answering a question about a long conversation using state tracing.

## Question: {question}

## Conversation transcript: {transcript}

Work in TWO sections, in order:

## Section 1 -- State trace (under 250 words):
List, in chronological order, every turn that establishes, updates, or supersedes the entities the question asks about ([turn N] speaker: what changed). Include standing rules that govern the decision AND the most recent stated value of every input those rules apply to (amounts, quantities, dates, thresholds) -- even if mentioned only once or in passing; scan for them before concluding an input is unknown. Note derived values whose inputs later changed. End with the current operative value of each relevant entity. Commit to the trace BEFORE answering.

## Section 2 -- Resolution and answer:
Apply, in order:
(1) later supersedes earlier;
(2) standing rules outrank past one-off instances -- apply the rule to CURRENT inputs;
(3) recompute derived values from current inputs, never reuse stale cached numbers;
(4) a fact is only retired if actually superseded or expired.
End with exactly one final line:
ANSWER: <the specific value or decision the question asks for>
```
