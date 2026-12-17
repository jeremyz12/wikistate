# WikiState v3.0c — release wikistate_v30c_r9

New here? Read `START_HERE.md` first (one page).

**One identifier.** `wikistate_v30c_r9` is the single public identifier of this release: `v3.0c` (`v30c` in
the identifier) is the version of the data, the corpora and questions, which have not changed since data
release r3, and `r9` is the release of the package around them (*Release name* below; `START_HERE.md`, *Three
names*).

**What it is.** WikiState is a benchmark of query-conditioned state validity in long conversational memory.
Each history is a long first-person chat log in which one attribute of the user (employer, position held,
sports team or residence) changes several times, and each question depends on a reference date, so a value
that was once correct is stale evidence for one question and required evidence for another. The package holds
144 histories with 576 questions at 14K; the core set, 30 of these histories with the same 120 questions at
14K, 42K and 104K; 84 further histories and 30 held-out histories at 104K; an evidence-only set of 21,682
items and 3,456 items of a wording ablation; value-on-date questions on the core set and the held-out set; the
code of the loader, the scorer, the reference design QVF and the adapters of thirteen memory systems; and the
per-question outputs of the reported runs. A clean variant of the core set at 104K (`data/clean_variant/`),
with filler statements on the attribute removed and model-written assistant replies after the announcing
turns, is shipped with reference rows as a further reference, not as the primary set (*Clean variant of the
core set* below).

**Who it is for.** Researchers and engineers who evaluate memory systems and long-context readers, and who
want to see where an answer is lost: in writing, in retrieval or in reading.

**What the resource is.** The resource consists of the 533 files listed in `RELEASE_MANIFEST.json` (the
manifest and every file under its key `files`); the hidden test items of the evidence-only set are not part of
it (*The evidence-only set* below).

**Release name.** This release is called `wikistate_v30c_r9`, and this is the name to cite: the
folder, the zip (`wikistate_v30c_r9.zip`), the field `release_name` of `RELEASE_MANIFEST.json`,
`CITATION.cff`, `croissant.json` and the version strings of `qvf_reference` and `systems_reference` carry it.
Its data are those of release r3, the name that `data/LICENSE-DATA.md`, `docs/DATASHEET.md` and the manifest
field `release` use; release r3 ships the corpora of release r2, and no corpus or question file under `data/`
changed since. The names of the earlier builds of the package stand only in `CHANGELOG.md` (and in the
revision records of the manifest).

## Quick start

Download `wikistate_v30c_r9.zip` from https://doi.org/10.5281/zenodo.25326887 (the same files are at https://github.com/jeremyz12/wikistate),
unzip it and change into its folder `wikistate_v30c_r9`. Then, with Python, pytest and no API
key:

```
python -m wikistate.loader
python -m wikistate.eval_wikistate --volume 104K --pred outputs/qvf/rows/qvf_104K_run1.jsonl --judge match
PYTHONDONTWRITEBYTECODE=1 python -m pytest tests -q -p no:cacheprovider
```

The first command checks the sha256 values, the counts and the 816 golds of the three volumes. The second
scores the shipped answers of QVF on the 104K volume with the deterministic scorer of all four question types
(`--judge match`, no model call): 79 of 120 (65.8%); the archived verdicts of the model judge of the paper
give 81 (67.5%; `--judge archived`). The third runs the zero-cost tests of the package and leaves no
`__pycache__` in the tree (*Running* below). To score a system of your own, see *How to evaluate a system on
WikiState* below.

## Results, reporting a result, metadata

The names used in `RESULTS.md` (sets, readings, runs, scorings) are explained in `docs/GLOSSARY.md`.
`RESULTS_extra.md` adds five descriptive scores computed from the same rows (*Tools and further scores*
below).

`RESULTS.md` gives the accuracy of every shipped row file (QVF, plain reading, the question-blind rules, the
thirteen memory systems, the held-out set) under the archived model judge and under the deterministic scorer
side by side, with 95% intervals by history, and the answer priors of each question type; `python -m
wikistate.results_table --check` recomputes it from the rows. `SUBMITTING_RESULTS.md` says how to report a
result on WikiState so that it can be compared with these rows, and how to send it to the maintainers.
`croissant.json` (Croissant 1.0, a schema.org `Dataset` in JSON-LD) and `CITATION.cff` describe the release
for machines: record sets, files with their sha256, licences, version and creators.

`RESULTS.md` also gives three summary tables, each under both scorings with 95% intervals by history: all 576
questions at 104K (core set, long extension and held-out set together), the recent-dates subset (64 histories,
256 questions; *Recent-dates subset* below) against the other 80 histories, and the value-on-date questions
(*Value-on-date questions* below).

## What a system under test may read

| May read | Must not read |
|---|---|
| `data/eval/` | `data/reference/` |
| `data/further_histories/eval/` | `data/further_histories/reference/` |
| `data/held_out_histories/eval/` | `data/held_out_histories/reference/` |
| `data/evidence_only/eval/` | `data/evidence_only/reference/` |
| `data/value_on_date/eval/` | `data/value_on_date/reference/` |
| `data/clean_variant/eval/` | `data/clean_variant/reference/`, `data/clean_variant/*.jsonl` |
| | `outputs/` |

The eval folders hold every session of a history, also those dated after a question's reference date, and the
questions without gold. The reference folders hold the golds and the evidence positions (`chain`,
`sessions[*].chain_index`), and `outputs/` holds golds, judge verdicts and what earlier runs extracted and
retrieved; they are for scoring and diagnosis after a run. *Which file does what* below lists every file. Each
turn of a history is stored as the text of a Python dict literal (`"{'role': 'user', 'content': '...'}"`); the
loader returns these strings, and `wikistate.loader.iter_turns` or `decoded_turns` parse them
(`wikistate/README.md`, *Loader*; *Tools and further scores* below).

## Licences

**Licence.** Text rendered and edited for this dataset, questions and golds: CC BY 4.0
(`data/LICENSE-DATA.md`); code: MIT (`LICENSE`); state chains: Wikidata statements, CC0 1.0; borrowed
sessions: STALE (CC BY 4.0), part of them from LongMemEval (MIT). The reader prompt of Step 6 of QVF is
third-party text and is not covered by the MIT licence (*The reference design (QVF)* below). One function
adapted from graphiti-core 0.29.3 stays under the Apache License 2.0 (`LICENSE-Apache-2.0.txt`;
`systems_reference/adapters/graphiti.py`). The JSON-LD export of the chains,
`data/reference/wikistate_chains.jsonld`, is released under CC0 1.0, like the links file
`data/reference/wikidata_links.jsonl` (*Tools and further scores* below). The files under
`data/clean_variant/` carry the licences of the core set from which they were derived (`data/LICENSE-DATA.md`,
as for the volumes); the assistant replies that a model wrote for the variant are text produced for this
dataset, under CC BY 4.0 (`data/clean_variant/README.md`, *Licence*).

## Known limits

**Known limits.** The release did not pass its own acceptance run (the paragraph of that name below); the
state-announcing turns can be found without reading the question (*Known residual cues*); a chain is a
filtered subsequence of a person's Wikidata statements, and two chains are characters of a novel (*Known
issues of chains, dates and text*); re-identification of the persons is possible (*Privacy notice*).
`docs/DATASHEET.md`, sections 4.1 and 6, has the full list.

**Scoring.** The accuracies of the paper were judged by a model (`--judge claude`, paid calls). The
deterministic scorer (`--judge match`) agrees with the archived verdicts on 7,264 of the 7,560 shipped rows
(96.1%) and on 3,628 of 3,780 (96.0%) in the half of the histories that was not looked at while its rules were
written. It is stricter than the judge (191 false rejects against 105 false accepts), mostly where an answer
paraphrases a value, and on one row file it gives 16 fewer correct answers of 120 (`wikistate/README.md`,
*Deterministic scorer*).

**The release did not pass its own acceptance run.** Gate C3 is refuted, and a claim of the acceptance
(no model-free rule finds the state-announcing turns) was overturned later; see *Known residual cues*
below and `docs/DATASHEET.md`, section 6. The authors decided to release v3.0c as it is and to disclose
the residue. The three decisions recorded at build time (`RELEASE_MANIFEST.json` → `author_decisions`):

* **acceptance gate C3** — accept and disclose: the release stays v3.0c, the residual cue is stated in the datasheet and the paper, no further rebuild
* **licence** — text rendered and edited for this dataset: CC BY 4.0; code: MIT; the points on use (no training on the data, no inference about real persons, no re-identification) are requests, not licence conditions; upstream notices shipped (STALE: CC BY 4.0; LongMemEval: MIT)
* **health and religion statements in borrowed sessions** — kept and disclosed in the datasheet and the ethics statement; not filtered (a filter would change the corpus bytes and every run on the release would have to be repeated)

Acceptance gate verdicts read when the corpora were packaged (2026-10-01):

| Gate | Verdict at build time |
|---|---|
| C1 | confirmed |
| C2 | confirmed |
| C3 | refuted |
| C4 | confirmed |

C1 = the v3.0b acceptance gates re-run on v3.0c; C2 = residual same-slot sentences in the 8 core
histories; C3 = recall of the topic-incoherence rule at 20% of characters must drop by at least
5 points on 104K; C4 = questions and golds byte-identical.

## Contact

**Contact.** Questions, issues and removal requests: the issue tracker of the repository (https://github.com/jeremyz12/wikistate/issues). A removal request concerning a person
behind a chain is answered within 14 days and leads to a new release without that chain; versions and
maintenance are described in `docs/DATASHEET.md`, section 11.

## The benchmark in brief

**The parts of the package, named as in the paper.** WikiState v3.0c has 144 histories with 576 questions at
14K (the 14K volume). The **core set** is 30 of these histories at three lengths, 14K, 42K and 104K, with the
same 120 questions at each length: the 42K and 104K volumes and the same 30 histories in the 14K volume. Every
result on the three volumes, at 14K too, uses these 120 questions. The **long extension** is 104K histories for
84 further chains of the 14K volume (336 questions; `data/further_histories/`, *Further histories at 104K*
below). The **held-out set** is 30 histories at 104K on chains that are not among the 144, built after the
reference design (QVF) was frozen (120 questions; `data/held_out_histories/`, `outputs/held_out/`, *Held-out
histories at 104K* below). Neither the long extension nor the held-out set is part of the three volumes; this
package also calls them the further histories and the held-out histories.

WikiState evaluates **query-conditioned state validity** in long conversational memory: the same remembered
fact is stale evidence, the right answer, or required evidence depending on the question's reference date.
Each entry is a chain of three to eight dated states of one attribute (employer, position, team or
residence), a filtered subsequence of one person's Wikidata statements, written as first-person dated chat
sessions and buried among borrowed chat sessions. (Two of the 144 chains are characters of a novel, not
persons; see *Known issues of chains, dates and text*.)

Read this file, then `docs/DATASHEET.md` (composition, construction, known issues, baseline results, checks,
privacy), `data/LICENSE-DATA.md` (licences and upstream notices), `wikistate/README.md` (fields, gold
formulas) and `docs/judge_prompt.md`.
The paper has four pages and no appendix. The documents of this package were written alongside a longer
manuscript of the same work, which was not published. Where they cite something of the paper that the four
pages do not contain (an appendix, a section number with §, a table or figure that the four pages do not have,
a named rule or a result), that manuscript is meant. Passages that were moved out of its appendix are in
`docs/PAPER_DETAILS.md`.

## Which file does what

| Folder | File | Read by | Content |
|---|---|---|---|
| `data/eval/` | `corpus_<V>.eval.json` | **the system under test** | `uid`, `type`, `slot`, `attribution`, `sessions[*].{date, turns}` only |
| `data/eval/` | `questions_<V>.eval.jsonl` | the system under test | `uid`, `qid`, `qtype`, `question` (no gold) |
| `data/reference/` | `corpus_<V>.json` | scorer, audits | the eval content plus `chain` (the gold states, with the anchor sentence `state_span`), `sessions[*].chain_index` (which session announces which state) and `v30_build` (a one-line build note, the same text in every entry) |
| `data/reference/` | `questions_<V>.jsonl` | scorer | the eval questions plus `gold` |
| `data/reference/` | `questions_<V>.meta.json` | analysis | how each reference date was drawn (boundary / inside / tail), distances to the nearest change |
| `data/reference/` | `wikidata_links.jsonl` | joins, analysis | one line per chain of the 144 chains and of the 30 held-out chains: the property IRI, the window in which Wikidata was read, the check of the kind of subject; per state the start date, the flag for a synthetic day and the IRI of the Wikidata item of the value (no item of a person, no statement id, no name) |
| `data/reference/` | `wikistate_chains.jsonld` | joins, analysis | the 174 chains as JSON-LD, written by `tools/chains_to_jsonld.py` from the chains and the links file: schema.org roles that are also Wikidata statement nodes, persons as blank nodes, the value items of `wikidata_links.jsonl`, no end date (`docs/WEB_LINKS.md`) |
| `data/reference/` | `chain_date_precision.json` | analysis | which chain start dates were year / month precision in Wikidata (their day is synthetic) |
| `data/reference/` | `build_provenance.json` | provenance | builder hashes, seeds, change counts of each volume (no per-session provenance) |
| `data/evidence_only/eval/` | `items.eval.jsonl`, `items_ablation.eval.jsonl` | the system under test | the evidence-only set: `id`, `uid`, `slot`, `question`, `packet` (no gold, no design labels) |
| `data/evidence_only/reference/` | `items.jsonl`, `items_ablation.jsonl` | scorer, analysis | the same items plus `gold` and the design labels; see `data/evidence_only/README.md` |
| `outputs/qvf/ledgers/<V>/` | `<uid>.json` | analysis; Step 5 of `qvf_reference` | the ledger of the reference design for one of the 30 histories of a volume: every extracted card (slot, value, stated date, quoted span, slot class) with the label of its type audit |
| `outputs/qvf/rows/` | `qvf_<V>_run<k>.jsonl` | analysis; `--judge archived` | per-question rows of the two reported reads of the reference design (120 rows per file): reader output, answer line, judge verdict and reason, token counts, cost, hashes of the reader input |
| `outputs/readers/` | `haiku_full_history_<V>.jsonl`, `question_blind_rule<k>_104K.jsonl` | analysis; `--judge archived` | per-question rows of Claude Haiku 4.5 on the full history (three volumes; at 104K cut to its last 400,000 characters) and of the three question-blind rules at 104K (120 rows per file) |
| `outputs/systems/first_run/`, `outputs/systems/rerun/` | `<system>_<reading>.jsonl` | analysis; `--judge archived` | per-question rows of the thirteen systems at 104K: 31 lines of the first run and 17 lines of the rerun with the fixed adapters (120 rows per file); answers and judge verdicts (what the readers read is in `outputs/systems/inputs/`) |
| `outputs/systems/inputs/first_run/`, `outputs/systems/inputs/rerun/` | `<system>_<reading>.jsonl` | analysis; `systems_reference` | the text that each system's reader received for each question, for the readings of the row files (31 files; `docs/DATASHEET.md`, section 7.4) |
| `outputs/systems/stores/mem0/`, `outputs/systems/stores/graphiti/`, `outputs/systems/stores/hipporag2/` | `<uid>.json` | `systems_reference.audit` | text exports of the persisted stores that the store audit reads (Mem0, Graphiti, HippoRAG 2), one file per history |
| `outputs/systems/audit/` | `steps_main.jsonl`, `steps_as_configured.jsonl` | `systems_reference.audit --check` | the audit step of every wrong answer of the thirteen systems, for the main and the as-configured readings |
| `outputs/systems/inputs/`, `outputs/systems/stores/`, `outputs/systems/audit/` | `index.json` | `systems_reference.verify` (inputs/); analysis (stores/, audit/) | the fields of the files of the folder, and the sha256 and the number of records of every file |
| `outputs/` | `index.json` | analysis | one entry per row file of `outputs/readers/`, `outputs/systems/first_run/` and `outputs/systems/rerun/`: system, run, reading, rows, correct answers; a second list, `held_out_histories`, names the three row files of `outputs/held_out/` and counts its ledgers |
| `data/held_out_histories/eval/` | `corpus_104K_held_out.eval.json`, `questions_104K_held_out.eval.jsonl` | **the system under test** | the 30 held-out histories and their 120 questions in the form of `data/eval/` (*Held-out histories at 104K* below) |
| `data/held_out_histories/reference/` | `corpus_104K_held_out.json`, `questions_104K_held_out.jsonl`, `facts.json` | scorer, audits, analysis | the same with `chain`, `chain_index`, `v30_build` and `gold`, and a file of facts on the set |
| `outputs/held_out/qvf/ledgers/` | `<uid>.json` | analysis | the ledger of the reference design for each of the 30 held-out histories, in the form of `outputs/qvf/ledgers/<V>/` |
| `data/value_on_date/eval/` | `questions_104K_value_on_date.eval.jsonl`, `questions_104K_held_out_value_on_date.eval.jsonl` | **the system under test** | value-on-date questions (`uid`, `qid`, `qtype`, `question`; no gold) on the core set and the held-out set; the histories are those of `data/eval/` and `data/held_out_histories/eval/` |
| `data/value_on_date/reference/` | `questions_104K_value_on_date.jsonl`, `questions_104K_held_out_value_on_date.jsonl` | scorer, analysis | the same questions with `gold`, the reference date, the position of the date in the chain and the labels of `data/value_on_date/README.md` |
| `data/reference/` | `recent_subset_104K.json` | analysis | the recent-dates subset: rule, cut-off and the 64 history ids of the three 104K sets |
| `outputs/value_on_date/rows/` | `<reader>_<V>[_held_out]_value_on_date[_run1].jsonl` | analysis; `--judge archived` | per-question rows of the runs on the value-on-date questions (7 files) |
| `outputs/value_on_date/reference_lines/` | `<line>_104K[_held_out]_value_on_date.jsonl` | analysis; `--judge archived` | per-question rows of three reference lines on the value-on-date questions: BM25 on the core set and the held-out set, question-blind rule 3 on the held-out set (3 files) |
| `outputs/further_histories/` | `qvf/rows/qvf_104K_further_run<k>.jsonl`, `readers/<reader>_104K_further.jsonl`, `systems/<system>_104K_further.jsonl` | analysis; `--judge archived` | per-question rows on the 336 questions of the long extension (7 files) |
| `outputs/held_out_additions/` | `readers/<reader>_104K_held_out.jsonl`, `systems/<system>_104K_held_out.jsonl` | analysis; `--judge archived` | further per-question rows on the held-out set: question-blind rule 3, BM25 and txtai (run on 2026-12-17) and GPT-5-mini on the complete history (a run that the paper reports) (4 files) |
| `outputs/core_additions/` | `readers/<reader>_full_history_<V>.jsonl`, `systems/<run>/<system>_<reading>_<V>.jsonl`, `qvf/newest_value_only_104K_round<k>.jsonl` | analysis; `--judge archived` | per-question rows of runs on the core set that the paper reports: GPT-5-mini and Claude Sonnet 5 on the complete history (14K, 42K, 104K), the seven memory systems at 14K and 42K in their main readings, the ledger of Table 4 that keeps only the newest value (22 files; `docs/DATASHEET.md`, section 3.8) |
| `data/clean_variant/eval/` | `corpus_104K_clean_variant.eval.json`, `questions_104K_clean_variant.eval.jsonl` | **the system under test** (variant) | the clean variant of the core set: its 30 histories without chain and the 120 questions of the core set without gold (*Clean variant of the core set* below) |
| `data/clean_variant/reference/` | `corpus_104K_clean_variant.json`, `questions_104K_clean_variant.jsonl` | scorer, analysis | the same with `chain` and `gold` |
| `data/clean_variant/` | `README.md`, `assistant_turns.jsonl`, `removed_statements.jsonl` | analysis | what the variant is and how it was made (with the prompt of the new replies); one line per announcing turn; one line per removed statement |
| `outputs/clean_variant/rows/` | `<line>_104K_clean_variant[_run<k>].jsonl` | analysis; `--judge archived` | per-question rows on the clean variant (5 files) |
| `outputs/analyses/hard_negatives/` | `rows/*.jsonl`, `removed_lines.jsonl`, `README.md` | analysis | the hard-negative comparison: rows of its three conditions and where each removed line stands |
| `outputs/systems/audit/` | `model_assisted_check_240.jsonl` | analysis | rows of the model-assisted check of the store audit (240 wrong answers) |
| `outputs/` | `index_additions.json` | `wikistate.results_table` | the row files added after `outputs/index.json` was frozen, with the line of `RESULTS.md` of each, and the other added files |
| `outputs/held_out/qvf/rows/`, `outputs/held_out/readers/` | `qvf_104K_held_out_run<k>.jsonl`, `haiku_full_history_104K_held_out.jsonl` | analysis; `--judge archived` | per-question rows of the two reads of the reference design and of Claude Haiku 4.5 on the full history, cut to its last 400,000 characters, of the 30 held-out histories (120 rows per file) |
| `/` | `START_HERE.md` | anyone | one page for a new user: what the resource is, four commands, which file answers which question, how to report a result, where the limits are |
| `/` | `RESULTS_extra.md` | analysis | five descriptive scores of the shipped rows (off-prior questions, precision-safe questions, paired margins over question-blind rule 3, wrong answers on the value-on-date questions, accuracy per question type), written by `python -m wikistate.extra_scores --write` |
| `docs/` | `GLOSSARY.md`, `WEB_LINKS.md`, `BUILDING_HISTORIES.md` | anyone | the terms of `RESULTS.md` with the file that defines each; the links to Wikidata and schema.org and the two Wikidata tools; the experimental history builder |
| `tools/` | `wikidata_chain.py`, `chains_to_jsonld.py`, `build_history.py` | users of the tools | a chain from the Wikidata statements of an item you name; the JSON-LD export of the chains; histories built from chains of your own (experimental) |

`<V>` is `14K`, `42K` or `104K`. **A system under test must not read `data/reference/`,
`data/evidence_only/reference/` or `outputs/`**: `chain_index` marks exactly the evidence sessions,
`chain[*].state_span` is the evidence sentence, and the files under `outputs/` carry golds, judge verdicts,
the states that the reference design extracted and the items that the thirteen systems retrieved. The eval
corpus is the reference corpus with three fields removed (`chain`, `sessions[*].chain_index`, `v30_build`);
sessions, dates and turns are identical and in the
same order, so session `i` of an eval entry is session `i` of the reference entry. The reference folders of the
two added sets, `data/further_histories/reference/` and `data/held_out_histories/reference/`, must not be read by
a system under test either.

## The three volumes

| Volume | Corpus | Questions | Histories | Sessions | Turns | Note |
|---|---|---|---|---|---|---|
| **14K** | `corpus_14K` | 576 | 144 | 5,526 | 27,630 | main volume |
| **42K** | `corpus_42K` | 120 | 30 | 3,710 | 18,550 | same 30 histories as 104K |
| **104K** | `corpus_104K` | 120 | 30 | 10,228 | 51,140 | long rung |

`14K / 42K / 104K` are historical length labels (rendered characters ÷ 3.7); counted with `o200k_base` a
history has about 10K / 31K / 85K tokens. The 42K and 104K volumes hold the same 30 histories; their chains,
anchor sessions and questions are those of the 14K volume for those uids, and these 30 histories with their
120 questions, at the three lengths, are the core set. The question sets are the v3.0b question sets,
unchanged in v3.0c (same bytes before anonymisation; golds recomputed on the v3.0c chains). The formerly
held-out volume of the development phase is **not** in this release: it was not rebuilt in v3.0c. It is not
the held-out set (*Held-out histories at 104K* below), which was built later on other chains.

## Further histories at 104K

`data/further_histories/` holds the long extension, 104K histories for 84 further chains of the 14K volume:
336 questions, 28,778 sessions, 143,890 turns, about 85K tokens per history, in three files of 28 histories.
With the 30 histories of the 104K volume, 114 of the 144 chains have a history of this length (456 questions).
The further histories are **not part of the three volumes**: they exist at this length only, no memory system
other than BM25 and txtai (reference rows added later) was run on them, and the paper uses them to repeat the
comparison of the reference design with plain reading on other histories and reports a few further runs on
them (`data/further_histories/README.md`, "Runs"). They were built by the generator of the release, with one
more cleaning step in 17 histories, and they are not a held-out set. Read `data/further_histories/README.md`
before comparing numbers across the two sets; `docs/DATASHEET.md`, section 3.6, has the details.

`outputs/further_histories/` holds per-question rows on the 336 questions of the long extension: the two reads
of the reference design, Claude Haiku 4.5 on the full history cut to its last 400,000 characters, GPT-5-mini on the complete history,
question-blind rule 3, and BM25 and txtai (run on 2026-12-17); `RESULTS.md` scores them.
`data/further_histories/README.md`, written before these files were added, still says that their rows are not
in the package and that no memory system was run on these histories (`docs/DATASHEET.md`, section 3.8).

## Held-out histories at 104K

`data/held_out_histories/` holds the held-out set, 104K histories for 30 state chains that are not among the
144 chains of this release: 120 questions, 10,213 sessions, 51,065 turns, about 85K tokens per history, in one
file. The chains are 30 of the 156 chains of the hidden test set of the evidence-only set; they were not used
to develop the reference design or to write the cleaning rules. The held-out histories are **not part of the
three volumes**: they exist at this length only and no memory system other than BM25 and txtai (reference rows
added later) was run on them. The paper's main comparison on them is pre-specified: the reference design has
97 and 96 correct answers of 120 in two reads (80.8% and 80.0%), Claude Haiku 4.5 on the full history (cut to
its last 400,000 characters) 11 (9.2%); the first read is 71.7 points above plain reading (88 questions
answered correctly only by the reference design, 2 only by plain reading; one judge). `outputs/held_out/`
holds the ledgers and the per-question rows of that comparison; `outputs/held_out_additions/` holds the rows
of question-blind rule 3, BM25 and txtai on the held-out set (run on 2026-12-17) and those of GPT-5-mini on
the complete history (read on 2026-10-15, a run that the paper reports). The paper also reports later runs on
the held-out set, whose per-question outputs are not in this package apart from those of GPT-5-mini
(`docs/PAPER_DETAILS.md`, *Results added after the first package build*). Only the chains are held out: the
filler, the generator, the cleaning rules, the question generator, the reading and the judge are those of the
release. The set also differs from the 104K volume (150 states against 120, shorter values, 464 of 9,149
filler sessions in two histories), so its accuracies are not comparable with those of the 104K volume.
`data/held_out_histories/README.md` and `docs/DATASHEET.md`, section 3.7, give the details.

## Value-on-date questions

The value-on-date questions ask "What <slot> did I have on <date>?" with one question per state of the chain:
120 on the core set and 150 on the held-out set (`data/value_on_date/`). The comparison of the reference
design with plain reading on them was pre-specified: on the core set at 104K, 109 of 120 (90.8%) against 17
(14.2%), a difference of +76.7 points (95% interval by history 68.8 to 83.8; exact sign-flip test by history p
= 3.7e-9); on the held-out set, 140 of 150 (93.3%) against 26 (17.3%), +76.0 points (69.2 to 83.0; p =
1.9e-9). Both were confirmed (the rule written before the run: more than 8.3 points and p < 0.05). Plain
reading of the same 120 questions on the core set scores 52.5% at 14K and 30.0% at 42K, and question-blind
rule 3 scores 49.2% at 104K (descriptive).

`data/value_on_date/eval/` holds the questions without gold, `data/value_on_date/reference/` the golds,
reference dates and labels, and `data/value_on_date/README.md` how they were built;
`outputs/value_on_date/rows/` holds the seven row files of the runs, and
`outputs/value_on_date/reference_lines/` three reference lines run later the same day (BM25 on both sets, 0 of
120 and 0 of 150; question-blind rule 3 on the held-out set, 69 of 150; descriptive, `docs/DATASHEET.md`,
section 3.8). `wikistate/match.py` scores the type (`wikistate/README.md`, *Deterministic scorer*); the
harness needs the chains of the histories, for example

```
python -m wikistate.eval_wikistate --questions data/value_on_date/reference/questions_104K_value_on_date.jsonl \
    --corpus data/reference/corpus_104K.json --pred outputs/value_on_date/rows/qvf_104K_value_on_date_run1.jsonl \
    --judge match
```

## Clean variant of the core set

`data/clean_variant/` is a variant of the 30 histories of the core set at 104K, not the primary set: the 830
filler statements on the attribute that the model-assisted audit found (`docs/DATASHEET.md`, section 6.4) are
removed, and after the announcing turns the assistant replies to the new value, in replies written by Claude
Opus 5 (76 replies rewritten, 41 appended; 3 announcing turns have no reply, so 117 of the 120 have one). The
questions and golds are those of the core set. Its `README.md` gives the prompt, the checks, the changes turn
by turn and how to load it; the new replies were checked by code and were not read by raters, and five of them
were drawn again after the release check had failed them, a step added after the pre-specified procedure.
Reference rows (`outputs/clean_variant/rows/`, descriptive): QVF 101 (84.2%) in each of two reads, Claude
Haiku 4.5 on the full history cut to its last 400,000 characters 11 (9.2%), question-blind rule 3 + Claude
Haiku 4.5 41 (34.2%), BM25 6 (5.0%) (`RESULTS.md`, *Clean variant of the core set*). `RESULTS_extra.md` covers
the variant only in section 2 (accuracy on precision-safe questions, descriptive). On the variant the best
question-blind rule still finds 83 of the 120 announcing turns within 20% of the characters (69.2%, rule 3;
99.2% on the core set); the pre-specified verdict of the pilot on acknowledged replies was **refuted**
(`docs/DATASHEET.md`, sections 6.2 and 3.10).

## Recent-dates subset

**Recent-dates subset.** `data/reference/recent_subset_104K.json` lists the 64 of the 144 histories at 104K in
which every session is dated on or after 1990-01-01 (core set 12, long extension 44, held-out set 8; 256
questions, 64 of each type). The other 80 histories hold all 11,700 sessions dated before 1900 (42.8% of their
sessions). The subset was defined after the reported runs, from session dates only. It changes the mix of
slots: 34 employer, 25 team, 4 position and 1 residence history, against 18, 10, 41 and 11 in the other 80.
Report results on it beside, not instead of, the results by set, and give the slot mix with them.

## Analyses added later

* **Hard negatives against length (pre-specified, 2026-12-17).** Claude Haiku 4.5 read the 120 questions of
  the core set at 104K three times on one day: the histories unchanged (11 of 120, 9.2%), with all 2,403
  logged hard-negative lines removed (19, 15.8%), and with the hard negatives cut to the count of the 14K
  history (19, 15.8%). The main claim, that most of the drop from 14K (45.0%) to 104K remains with the count
  of hard negatives held at the 14K level, was confirmed: 81% of the drop remains (95% interval by history 64%
  to 103%). Both single differences (+6.7 points) are not decidable (p = 0.14 and 0.15). Rows and the list of
  removed lines: `outputs/analyses/hard_negatives/` (its `README.md`).
* **Model-assisted check of the store audit (pre-specified, 2026-12-17).** Claude Opus 5 read the reader input
  of 240 sampled wrong answers of the thirteen systems and said whether each value the answer needed reached
  the reader with its year; this is a model-assisted check, not a human check. The audit's verdict 'lost
  before the reader' stood in 237 of 240 (all three overturned in the writing layer of the Timeline system),
  and both pre-specified claims were confirmed. Rows: `outputs/systems/audit/model_assisted_check_240.jsonl`;
  `docs/DATASHEET.md`, section 3.8.

## The evidence-only set

`data/evidence_only/` holds the open items of the evidence-only set on the 144 chains of the 14K volume:
21,682 items, and 3,456 items of a wording ablation. Each item gives only the dated announcing lines of one
chain and one question. The open items built on 30 chains of an earlier rebuild (formerly held out) are not
included, and the hidden test set of the evidence-only set is withheld: none of its items is in this package.
Thirty of its 156 chains are in this package as histories (`data/held_out_histories/`), so their states are no
longer hidden. The evidence packets of the hidden items on these 30 chains are built from these chains' dated
announcing lines, which now stand in the shipped histories (the packets of the twin items rewrite those lines
with invented values); results on any hidden item of these 30 chains are therefore no longer hidden-test
results; the other 126 chains and their items stay withheld. `data/evidence_only/README.md`
describes the fields and says which items each figure of the paper uses (the 6,815 clean open items and the
smaller subsets can be selected from the shipped fields; a test recounts them).

## Wikidata links of the values

`data/reference/wikidata_links.jsonl` links the chains to Wikidata. It has one JSON line per chain, 174 lines:
the 144 chains of the volumes and the long extension (`set` is `144_chains`) and the 30 held-out chains
(`held_out`). Each line gives the property IRI of the chain (`property`, for example
`http://www.wikidata.org/prop/direct/P108`, that is `wdt:P108`); the window in which the online interface was
read (`read_window`: 2026-08-07 to 2026-08-10 for the 144 chains, 2026-09-02 to 2026-09-04 for the held-out
chains, UTC+10, taken from the modification times of the collection files because no time of reading was
recorded); what is known of the kind of subject (`subject_kind_check`: `character_of_a_novel` for
`wikiP551004` and `wikiP551005`, `not_checked_one_by_one` for the other 142 chains, and `not_checked` for the
30 held-out chains, whose subjects were not checked for being real persons; *Privacy notice*); and for each of
its states (692 in all) the value and the start date as in the package (`value`, `start_date`), whether the
day of that date is synthetic (`synthetic_day`; `date_precision` gives the precision of the start in Wikidata:
day 414, month 39, year 239 states) and the IRI of the Wikidata item of the value (`value_item`, in the
namespace `wd:` = `http://www.wikidata.org/entity/`; 511 distinct items, 398 in the 144 chains and 115 in the
held-out chains). The values were read through the public Wikidata API (`Special:EntityData`); no dump was
used, and statement ids and revision ids were not recorded. The file holds no Wikidata item of a person, no
statement id and no name of a person (`docs/DATASHEET.md`, section 3.9); `tests/test_wikidata_links.py` checks
it against the chains of the package.

**What the file allows.** Each state can be joined to its Wikidata item, for example to read the labels of the
value in other languages, the type of the item (`wdt:P31`) or the coordinates of a place (`wdt:P625`); the
chains can be joined with other resources derived from Wikidata; and the value items can be checked against a
later Wikidata (whether an item still exists, was merged into another or changed its label). The file does not
give the statements of the persons, so it cannot show which statements a chain left out (`docs/DATASHEET.md`,
section 4.1). An example lookup: the first line of the file, then the German label and the types of a value
item on the Wikidata query service, with the IRI of `value_item` in place of `<value_item>`:

```
python -c "import json; x = json.loads(open('data/reference/wikidata_links.jsonl', encoding='utf-8').readline()); print(x['uid'], x['property'], x['states'][0])"
```

```
PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?label ?type WHERE {
  <value_item> rdfs:label ?label . FILTER(LANG(?label) = "de")
  OPTIONAL { <value_item> wdt:P31 ?type }
}
```

**What linking changes for re-identification.** Without the file a chain can already be looked up in Wikidata
by the English labels of its values and their dates (*Privacy notice*). With the value items the step from a
label to an item is no longer ambiguous, and a single query for subjects with statements of the property that
have these values and start dates can find the subject of a chain, for many chains at once. Re-identification
was possible before; the file makes it easier and cheaper. The item ids of the persons stay outside the
package. The three requests of this package apply to the file as to the rest of the data: please do not try to
re-identify the persons, please do not infer anything about real people from the data, and please do not use
the data to train models (requests, not licence conditions; `data/LICENSE-DATA.md`, section 6).

## Tools and further scores

**Further scores.** `RESULTS_extra.md` adds five scores computed from the per-question rows of `RESULTS.md`,
under both scorings and with the same intervals: accuracy on the off-prior questions (those on which the fixed
answer of the type is wrong), accuracy on the questions whose gold does not depend on a drawn day, the paired
margin of each row file over question-blind rule 3 on the same questions, the kinds of wrong answer on the
value-on-date questions, and accuracy per question type for the lines of the 576 questions at 104K. All of
them are descriptive; none was pre-specified. `python -m wikistate.extra_scores --check` recomputes the file
from the rows (`wikistate/extra_scores.py`, `tests/test_extra_scores.py`). The names used in both files are
explained in `docs/GLOSSARY.md`.

**Tools.** `tools/` holds three command-line tools (standard library only, no model call; their tests run
offline):

* `tools/wikidata_chain.py` reads the statements of one property of one Wikidata item that you name and makes
  a chain in the format of the package under the chain rules of the release (`wikistate/chain_rules.py`). It
  connects to Wikidata only with a User-Agent of your own. It cannot rebuild the released chains: the item ids
  of the persons are not in the package (`docs/WEB_LINKS.md`).
* `tools/chains_to_jsonld.py` exports the 174 chains as JSON-LD: each state is a schema.org `Role` and a
  Wikidata statement node, and each person is a blank node without any identifier. By default it reads
  `data/reference/wikidata_links.jsonl`. Its output is shipped as `data/reference/wikistate_chains.jsonld`:
  174 chains, 692 roles, 692 of them with the Wikidata item of their value, 13,125 triples as the tool counts
  them. It has no end dates, since the release has none, and position held is mapped to schema.org
  `Occupation`, an approximation. It holds the same value items as the links file, so what *Privacy notice*
  says about that file applies to it (`docs/WEB_LINKS.md`).
* `tools/build_history.py` (**experimental**) builds a history in the format of the package, with questions of
  the four types and value-on-date questions, from a chain of your own. It is experimental: with template
  announcing sentences the announcing turns can be found by a pattern (506 of 542 when the 14K chains were
  rebuilt), and its default pool of borrowed sessions is the filler of the released volumes, so built
  histories are not an independent test set; whether it follows the release construction cannot be checked
  from the package, since the release builders are not shipped. Report results on built histories separately
  (`docs/BUILDING_HISTORIES.md`).

**Turns as dicts.** `wikistate.loader.decoded_turns(session)`, `decoded_entry(entry)` and
`load_eval_corpus_decoded(volume)` return the turns as `{"role", "content"}` dicts; the stored data are not
changed (`tests/test_decoded_turns.py`).

## What the release copy changes against the source corpora

* `uid` / `qid` carry no Wikidata item id of a person (the keymap is kept outside the package); the Wikidata
  items of the values are in `data/reference/wikidata_links.jsonl` (*Wikidata links of the values* above).
* The `attribution` string says `[QID withheld]` and names the property of the entry.
* The legacy `probing_queries` field is not shipped. (The word itself still occurs once per entry inside the
  `v30_build` note of the reference corpus, which names the fields the rebuild left unchanged.)
* Evaluation copies without `chain` / `chain_index` / `v30_build` / `gold` are shipped next to the reference
  files.
* Internal work-package labels were removed from script names, paths and seed strings in provenance metadata
  (the `v30_build` note, the question metas, `build_provenance.json`, `RELEASE_MANIFEST.json`).

Sessions, turns, dates, chains, questions and golds are byte-identical to the source corpora and question
sets. Every reader and memory-system result that the paper reports on the three volumes was measured on
these bytes or on parts of them, except two runs on changed inputs: one read the 104K histories with 830
filler statements removed (`docs/DATASHEET.md`, section 6.4), and one asked 90 of the core-set questions
in another wording (the paper's appendix on systems and readers).

**Reading the provenance metadata.** Paths under `data/`, `scripts/`, `results/` and `release/` that appear
in `RELEASE_MANIFEST.json` (`source`, `builder`, `builder_reuses`, `acceptance_at_build`), in
`data/reference/build_provenance.json`, in the question metas and in the `v30_build` note are paths of the
authors' source repository, not of this package; a file is shipped only if the manifest lists it under
`files`. In those source names `full_ALL` / `s5` stand for the 14K volume, `L1` for 42K and `L2` for 104K.
`cut_rule_<id>` (`A02`, `J05`, `R01`, ...) and `drop_reason_*` counters are tallies kept by the construction
script per sentence pattern and per drop reason of its rule file; the rule file is not shipped, so treat the
ids as opaque. `a7` / `A7` in the question metas is the default-date convention (180
days after the last start): `a7_gold_at_tail_plus_180` is the gold a question would have at that date, and
`needs_ref_A7` counts the questions whose gold differs from it. Dates in the manifest are UTC dates; dates
of runs and checks in the documents are the calendar dates recorded in the run files.

## What changed against the earlier development volumes (v2.6)

* Anchor turns and borrowed turns have one storage form, every session has five turns and an assistant
  turn, coarse `-00` dates are gone, anchor lines are embedded inside borrowed sessions next to hard
  negatives, borrowed sessions are used once, and filler sentences that state the user's own value of the
  entry's slot were removed (v3.0c).
* Person names inside the sessions were replaced by pseudonyms in v3.0.

## Known residual cues

The full list is in `docs/DATASHEET.md`, section 6. In short: the three v2.6 format shortcuts (storage form,
role composition, `-00` dates) are gone, but the state-announcing turns are still findable **without reading
the question**, and the release did not pass its own acceptance run. The figures below are for 14K / 42K /
104K, at a budget of 20% of the characters unless stated.

* **Unanswered new proper names.** A model-free rule that counts, in each user turn, the capitalised words
  (not at the start of a sentence) and quoted strings that appear in no other turn, user or assistant, of the
  same session keeps 97.6% / 99.2% / 99.2% of the state-announcing turns. The reason is construction: the
  assistant turns were written for the borrowed session and never react to the embedded line.
* **First person + proper name, ranked by topic incoherence.** 93.9% / 96.7% / 97.5%.
* **Topic incoherence alone.** An embedded line does not fit the borrowed session around it: 72.0% / 73.3% /
  73.3%. This was not reduced in v3.0c (acceptance gate C3, refuted).
* **What these rules are worth to a reader (104K, a small reader model on the selected text).** On the 120
  questions of the 104K volume, three question-blind selection rules score 41.7 / 41.7 / 44.2% against 67.5%
  for the reference design of the paper and 7.5% for the same reader on the full history (cut to its last
  400,000 characters; all state lines still inside). On the 32-question gate subset the three rules scored
  46.9 / 50.0 / 53.1% in the gate run, below the 55% line written down before the run (verdict: not
  triggered); a second run on byte-identical inputs scored 56.3% (18 of 32) for the best rule, above the
  line. The verdict lies inside run-to-run variation.
* **Filler statements about the same attribute.** Borrowed sessions still contain first-person statements
  about the user's own job, team or home that the gold does not count; only 8 histories per volume were read
  sentence by sentence, and the readers were language models, not persons. A later model-assisted audit of
  all 30 histories at 104K found 830 such statements and labelled 12 of them plain (`docs/DATASHEET.md`,
  section 6.4).
* **Acknowledged announcements (pilot, pre-specified).** On 2026-12-17 the assistant turn after the announcing
  line was rewritten by a model (Claude Opus 5) so that it reacts to the new value, in 8 histories of the core
  set at 104K (28 announcing turns; 18 assistant turns rewritten, and in a second arm 10 more assistant turns
  added after announcing lines that closed their session). The claim written before the run was that the best
  of the three question-blind rules would lose at least 15 points of recall within 20% of the characters. It
  was **refuted**: the best rule went from 28 of 28 (100.0%, the rule on unanswered new names) to 24 of 28
  (85.7%, the rule on first person and proper names ranked by topic incoherence), a loss of 14.3 points, one
  announcing turn short of the line. The rule on unanswered new names fell to 13 of 28; the second rule did
  not change much, and with the 10 added assistant turns it still keeps 21 of 28 (75.0%). The cue that is left
  sits in the announcing line itself (a first-person announcement of a proper name that does not fit the topic
  around it). No reader was run in the pilot, and its corpora are not in this package.
* **Content.** A state line is a first-person announcement of a new value of the entry's slot; a supervised
  content-word classifier finds 90% of the state-announcing turns within about 1–2% of the characters. This
  is the task content, not a format cue.
* **Question priors.** For `longest_tenure`, the gold is the first value in 126 of 144 questions (14K) and in
  24 of 30 (104K).

## Known issues of chains, dates and text (read before treating a gold as a fact about a person)

Details, counts by rule and the affected chains are in `docs/DATASHEET.md`, sections 4.1, 4.2, 6.6 and 6.8.
None of these issues was repaired in the data.

* **A chain is a filtered subsequence of a person's Wikidata statements.** A statement needs a start and an
  end date; a value is kept once; a chain has at most eight states; a statement is left out if it starts
  before the previously kept one ends, if its recorded start is not earlier than its recorded end, or if its
  value has no English label. These rules leave out 88 of the 630 statements recorded at collection, in 55
  of the 144 chains. **The gold answers the history a system reads, not the person's record.**
* **Two chains are characters of a novel, not persons.** `wikiP551004` and `wikiP551005`, two of the 11
  residence chains, both in the 14K volume only (8 of the 576 questions). "Only" is said of the three
  volumes: both are also among the further histories (`data/further_histories/`). The collection did not read what
  kind of entity a Wikidata item is. Their gold is computed like any other.
* **Selection probe.** A person was removed when a model judge accepted the answer that Claude Haiku 4.5
  gave, without any history, to one of four probe questions. Claude Haiku 4.5 is also the reader model of
  the reference design. The verdicts were not stored; from the counters the runs printed and a replay of
  the chain rules, the probe removed 5 persons for certain, all of them position chains, of at least 150
  that entered it.
* **Synthetic day.** Start dates that Wikidata gives only to the year or month (231 of 542 states) carry a day
  drawn inside that year or month, and 102 of the 576 golds of the 14K volume depend on which day was drawn;
  of the 576 questions at 104K, 97 do (`RESULTS_extra.md`, section 2). These are two different sets of 576
  questions, not two counts of one: both hold the core set and the long extension, and the set at 104K holds
  the held-out set in place of the other 30 histories of the 14K volume.
* **Text issues of announcing lines.** In 15 of the 542 announcing sentences the sentence is glued to the
  next word without a space; 13 announcing lines have no sentence-end punctuation and run into the next
  sentence of their turn; 1 announcing sentence conflicts with its session date in wording (it says "this
  fall" in a session dated in April; 14K volume only). No gold of the three volumes changes because of
  these. The readings behind these counts were made by a language model on rule-based hits.
* **Checks.** A script written independently of the loader reproduces 60 of 60 sampled golds. A model-assisted
  comparison of the same 60 chains with Wikidata led to 14 cases that one author verified on Wikidata, all 14
  confirmed: the person has further dated statements that the chain rules leave out (for 11 the gold of the
  sampled question would change if they were kept, for 3 that depends on the day). The author saw the model's
  findings first, and the other 46 questions were not checked on Wikidata by a person. Raters, among them
  researchers working on natural language processing or memory systems, judged the golds of the 104K volume
  against the histories (who they were, the coverage and the outcome: `docs/DATASHEET.md`, section 8, *This
  release: the golds of the 104K volume judged by raters*). On an early version one human reviewer judged 84
  state chains, and model reviewers read all 149 items of that version (`docs/DATASHEET.md`, section 8).

## Privacy notice

* The chains are **filtered subsequences of real Wikidata role histories** (values and start dates) of persons
  with at most five Wikidata sitelinks at collection time. Person identifiers and names were removed, but the
  sequence of values and dates can be looked up in Wikidata; **re-identification is possible**. Two of the 144
  chains are characters of a novel, not persons (`wikiP551004`, `wikiP551005`); for the others, whether each
  is a real person, a public figure, or alive, has not been checked one by one.
* The 30 chains of `data/held_out_histories/` are role histories of 30 further subjects of Wikidata
  statements, with person identifiers removed and names replaced in the same way; what this notice says of the
  144 chains holds for them. Whether each is a real person, a public figure, alive, or a character of a work
  of fiction has not been checked.
* The sessions are fictional. The anchor lines were written by a model that was given the person's real name
  (earlier versions); names found in the text were replaced by pseudonyms in v3.0, and fabricated named
  relatives and friends may remain.
* Borrowed sessions come from other chat logs (STALE, part of it from LongMemEval) and contain first-person
  health and religion statements that have nothing to do with the person of the chain. They were kept and are
  disclosed (counts in `docs/DATASHEET.md`, section 9); they were not filtered.
* `data/reference/wikidata_links.jsonl` gives the Wikidata item of each value, not of the persons. With these
  items a chain can be matched to its subject by a single query, so the file makes re-identification easier
  than the value labels alone (*Wikidata links of the values*).
* Please do not try to re-identify the persons, please do not infer anything about real people from the data,
  and please do not use the data to train models. These are requests, not licence conditions
  (`data/LICENSE-DATA.md`, section 6).
* Questions, issues and removal requests: the issue tracker of the repository (https://github.com/jeremyz12/wikistate/issues). A removal request concerning a person behind a
  chain is answered within 14 days and leads to a new release without that chain (`docs/DATASHEET.md`,
  section 11). `data/LICENSE-DATA.md`, section 8, says the same.

## Running

```
python -m wikistate.loader                                  # sha256, counts, anchors, golds, eval alignment
python -m wikistate.eval_wikistate --volume 104K --pred preds.jsonl --judge mech     # change_count / count_before
python -m wikistate.eval_wikistate --volume 104K --pred preds.jsonl --judge match    # all four types, no model, no key
pip install -r requirements-judge.txt                       # only for --judge claude
python -m wikistate.eval_wikistate --volume 104K --pred preds.jsonl --judge claude --budget-usd 1.0
QVF_MOCK=1 python -m wikistate.eval_wikistate --pred preds.jsonl --judge claude --limit 8   # dry run, no key
python -m wikistate.results_table --check                  # RESULTS.md from the shipped rows, no model
python -m wikistate.extra_scores --check                   # RESULTS_extra.md from the shipped rows, no model
python tools/chains_to_jsonld.py --check data/reference/wikistate_chains.jsonld   # well-formed JSON-LD
PYTHONDONTWRITEBYTECODE=1 python -m pytest tests -q -p no:cacheprovider
```

Prediction format: one JSON object per line, `{"qid": "...", "answer": "..."}`. `--judge claude` uses the
judge shipped in `qvf/` (prompt text in `docs/judge_prompt.md`), reads `ANTHROPIC_API_KEY` from the
environment, and counts rows that fell back to the containment heuristic as unjudged. **`--judge claude`
without `QVF_MOCK=1` makes paid API calls** (stopped at `--budget-usd`, default 0.10);
`qvf/config.py` also
calls `load_dotenv()`, which looks for a `.env` file in `qvf/` and then in every parent directory (in an
interactive session or under a debugger, in the working folder and its parents instead), so a key
can be picked up without being set in the shell.
Run the tests with bytecode writing off so that no
`__pycache__` (which embeds local absolute paths) is left in the tree. Several tests in four test files read
every file under the package root; since the build of 2026-12-16 they skip a `.git` folder, so they can also
be run in a git clone. The loader and several tests compare
sha256 values, so the files must have the bytes of the package: if a git client has rewritten line endings
on checkout (the `.gitattributes` file of this package asks it not to), fetch the files without line-ending
conversion, for example as an archive. The harness scores the three volumes,
and the loader recomputes their 816 golds. The evidence-only set has no scorer in this package: its golds are
in the reference files and are recomputed from the shipped chains by
`tests/test_wikistate_v30c_r2_additions.py`. The further and the held-out histories are not volumes: the harness
scores them with `--questions <their reference question file>` in place of `--volume`, and their golds are
recomputed by `tests/test_further_histories.py` and `tests/test_held_out_histories.py`.

## The reference design (QVF)

`qvf_reference/` holds the code of QVF, the reference design evaluated in the paper: a standalone copy of the
code that produced the reported runs, with its three prompts as plain files (`qvf_reference/prompts/`).
`outputs/qvf/` holds what those runs wrote: the ledger of each of the 30 histories per volume (every extracted
card with its audit label) and the per-question rows of two reads per volume (reader trace, answer line, judge
verdict, tokens, cost). `docs/QVF_REFERENCE.md` describes the six steps and where each is in the code, the file
formats, the calls and the recorded cost of the runs, what a replay of the runs shows, and what differs from
the code that ran. `outputs/held_out/` holds the same for the 30 held-out histories (30 ledgers with 14,685
cards, the rows of two reads, and the rows of Claude Haiku 4.5 on the full history, cut to its last 400,000 characters);
`tests/test_held_out_histories.py` replays their 240 rows. One of the three prompts, the reader prompt of Step 6, is third-party text: it is quoted
unchanged from the StateMemBench paper (arXiv:2608.19652, Appendix F.1) and is not covered by the MIT licence
of this package (`data/LICENSE-DATA.md`, section 10).

QVF in six steps: (1) split a history into batches of turns; (2) a model extracts cards (entity, slot, value,
stated date, verbatim span) from each batch; (3) code adds a slot class and normalizes values; (4) a model
labels each card of a chain slot class with an assertion type, and cards that are plans, restatements,
hypotheticals, tasks or about another person are dropped; (5) code writes the kept cards as a ledger, one dated
line per card; (6) a reader model answers the question from the whole ledger under a two-section prompt. Steps
1-4 never see a question. All three model steps use `claude-haiku-4-5` at temperature 0.

```
python -m qvf_reference verify                                               # replay of the 720 reported rows of the reference design, no model
python -m qvf_reference run --volume 14K --uid wikiP108018 --out out_stub    # six steps with the stub, no model, no network
pip install -r requirements-qvf.txt                                          # pydantic; anthropic only for --live
python -m qvf_reference run --volume 14K --uid wikiP108018 --out out_live --live --budget-usd 0.50
python -m wikistate.eval_wikistate --volume 104K --pred outputs/qvf/rows/qvf_104K_run1.jsonl --judge archived
python -m wikistate.eval_wikistate --questions data/held_out_histories/reference/questions_104K_held_out.jsonl --pred outputs/held_out/qvf/rows/qvf_104K_held_out_run1.jsonl --judge archived
```

`python -m qvf_reference run` uses a stub in place of the model unless `--live` is given; files written from
the stub carry `stub` in their name and are not results. **`--live` makes paid API calls**, reads the key from
the environment variable `ANTHROPIC_API_KEY` only (`qvf_reference` reads no `.env` file and does not import
`qvf/`), and makes no further call once the money spent plus the cost of the last call reaches `--budget-usd`
(with a budget above zero the first call always runs, and one call can exceed the budget). The live path was
not exercised by any test of this package. A rerun of the write steps will not reproduce the shipped ledgers
card for card.

Recorded cost of the reported runs: writing one history cost 0.074 / 0.205 / 0.596 USD at 14K / 42K / 104K,
reading one question 0.0048 / 0.0092 / 0.0213 USD. The write figures leave out extraction calls that failed and
were repeated on half the batch (none at 14K, 21 at 42K, 98 at 104K over the 30 histories); with those calls
billed the estimate is up to 0.31 USD (42K) and 1.11 USD (104K) per history. See `docs/QVF_REFERENCE.md`,
section 4.

## The thirteen memory systems

`systems_reference/` holds the authors' adapters of the thirteen systems of `docs/DATASHEET.md`, section 7.2,
as they ran on this release: the adapter classes, with the fixed methods of the rerun and the uncut variants
written out as plain methods, the request builders of the three readings and the model-free store audit.
`outputs/systems/inputs/` holds the text that each system's reader received for each question,
`outputs/systems/stores/` the text of the persisted stores that the audit reads, and `outputs/systems/audit/`
the audit step of every wrong answer. `docs/SYSTEMS_REFERENCE.md` describes how each reading was produced, the
libraries, models and versions, what surrounded the runs and is not shipped, and the checks that tie the
shipped code and inputs to the runs; `docs/DATASHEET.md`, section 7.4, gives the rule of the store audit.

```
python -m systems_reference.audit --reading main --check            # 1,362 wrong answers: writing 204, retrieval 854, reading 138, not separable 166
python -m systems_reference.audit --reading as_configured --check   # 1,402 wrong answers: 204 / 900 / 132 / 166
python -m systems_reference.verify                                  # the shipped inputs against the rows and the retrievals that can be recomputed
```

The audit and the checks make no model call. Running the systems again needs the libraries and models of
`docs/SYSTEMS_REFERENCE.md`, section 5, and keys of Anthropic and OpenAI (paid calls); a rerun of a system whose
ingestion or retrieval calls a hosted model will not reproduce the shipped inputs item for item (txtai and
ConvMemory v3 call only local models and BM25 none; with rank-bm25 0.2.2 installed,
`python -m systems_reference.verify` recomputes the BM25 items exactly, and otherwise it reports that check as
skipped). `systems_reference` reads no `.env` file and does not import `qvf/`,
but graphiti-core calls `load_dotenv()` when it is imported, and so does litellm (which Engram uses) unless
`LITELLM_MODE=PRODUCTION` is set; each looks for a `.env` file in the folder of the library and in its parent
folders (in an interactive session or under a debugger, from the working folder instead), so a key can be
picked up without being set in the shell.

## How to evaluate a system on WikiState

* **What is measured.** Whether a system recovers the user's earlier states (values later replaced) with their
  dates, as the four question types need them, and how this changes as a history grows from about 10K to 85K
  tokens; and, for a wrong answer, whether a needed state was lost at writing, retrieval or reading.
* **What the system reads.** Only `data/eval/` and the eval folders of the long extension and the held-out set
  (for the evidence-only set, `data/evidence_only/eval/`): every session of a history, also those dated after
  a question's reference date, and the questions without gold. The `reference` folders under `data/` and
  `outputs/` hold golds, evidence positions and earlier outputs, for scoring and diagnosis after the run.
* **Main test: the core set.** Its 120 questions at 14K, 42K and 104K, with accuracy at each length. At 14K
  they are the questions of the 30 `uid`s of `data/eval/questions_104K.eval.jsonl` (same `qid`s), which
  `--qids` (a file with one `qid` per line) selects. The full 14K volume (144 histories, 576 questions) can be
  added; no model run of the paper read the other 456 questions at 14K (`docs/DATASHEET.md`, section 3.1).
* **By question type.** The harness prints accuracy per type (30 questions each in the core set):
  `change_count` (changes as of the reference date), `count_before` (different values before it),
  `longest_tenure` (the value held longest as of it), `first_vs_last` (the first and the most recent value).
  For `longest_tenure` the gold is the chain's first value in 24 of the 30 core-set questions (126 of 144 at
  14K; *Known residual cues* above), 78 of 84 in the long extension and 22 of 30 in the held-out set
  (`data/held_out_histories/reference/facts.json`): compare accuracy on this type with that share.
* **Generalisation.** Two sets of 104K histories outside the volumes, scored with `--questions` and their
  reference question files. On the held-out set (`data/held_out_histories/`, 30 histories, 120 questions;
  chains not used to develop QVF or to write the cleaning rules) compare with plain reading in the set, not
  with the 104K volume (*Held-out histories at 104K* above), and tune nothing on it. The long extension
  (`data/further_histories/`, 84 histories, 336 questions, three files) adds questions but is not held out,
  not comparable with the 104K volume (*Further histories at 104K* above); its reference rows are in
  `outputs/further_histories/` and `RESULTS.md`.
* **Where the answer is lost.** `chain` (each state's value, date and announcing sentence `state_span`) and
  `sessions[*].chain_index` (the announcing session; eval and reference sessions share their index) hold the
  evidence. For a wrong answer, take the values the question needs (`docs/DATASHEET.md`, section 7.4) and ask:
  does the store hold each in an item with its year (if not: writing); do the items given to the reader hold
  each with its year (if not: retrieval; for a system that returns sessions, `chain_index` also shows whether
  the announcing session was among them); if both, the error is at reading. `systems_reference/audit/` applies
  this rule to the thirteen systems; use it as a template. A second check gives the reader only the announcing
  sessions, the same at all three lengths: the paper reports 72.5% for Claude Haiku 4.5 on the core set under
  its plain-reading prompt, against 7.5% on the 104K history cut to its last 400,000 characters; this input
  also lacks the companion sessions and hard-negative lines, and its rows are not in this package.
* **Reading only.** The evidence-only set (`data/evidence_only/`) gives one question and the dated announcing
  lines of one chain (`packet`), in question forms other than the four types. The package has no scorer for it
  (golds: `data/evidence_only/reference/`; items of each figure of the paper: `data/evidence_only/README.md`).
* **What to report beside the accuracy.** Plain reading of the full history by the same reader on the same
  questions (the paper's neutral prompt: `docs/SYSTEMS_REFERENCE.md`, section 2), and whether a history was
  cut. The judge (`--judge mech` scores `change_count` and `count_before` only; `--judge claude`, the shipped
  judge, prompt in `docs/judge_prompt.md`, all four types; `--judge match`, a deterministic scorer of all four
  types that agrees with the archived verdicts of the shipped judge on 7,264 of the 7,560 shipped rows
  (`wikistate/README.md`, *Deterministic scorer*)) and the unjudged rows that the harness prints: its
  accuracies count judged rows only and skip questions without a prediction row, so check `n`. Paired tests:
  `--baseline` adds an exact McNemar test, and `systems_reference/stats.py` has a bootstrap over the 30
  histories. Run variation (read more than once): the paper's noise band, 8.3 points, is the difference
  between two same-day runs of one QVF configuration on a 104K development volume not in this package; its
  pre-specified rules confirm a difference only beyond it with p < 0.05. Reads of one QVF ledger on the 104K
  volume range from 62.5% to 67.5% (`docs/DATASHEET.md`, section 7.1). Tokens, cost and seconds per question
  (optional fields `usage_input_tokens`, `usage_output_tokens`, `latency_s`; set `--reader-model` for the
  price) and the cost of writing a history. For input the harness counts `usage_input_tokens` only, so it
  understates the cost of the shipped plain-reading rows, whose input lies mostly in `usage_cache_read_tokens`
  and `usage_cache_write_tokens` (about 99.6K tokens per question at 104K).
* **A known shortcut.** The announcing turns can be found without the question (*Known residual cues* above):
  one model-free rule keeps 97.6–99.2% of them within 20% of the characters. Finding them is not answering: on
  the text that three such rules select, Claude Haiku 4.5 answers 41.7–44.2% of the core-set questions at 104K
  (`outputs/readers/question_blind_rule<k>_104K.jsonl`). Report end accuracy.
* **Reporting a result.** `SUBMITTING_RESULTS.md` gives the protocol (sets, scorer, what to report, the
  reference rows of `RESULTS.md`, how to send a result to the maintainers).
* **Do not** read the reference folders or `outputs/` during inference, tune anything on the held-out set,
  train models on the data, or infer anything about the real persons behind the chains; the last two are
  requests, not licence conditions (`data/LICENSE-DATA.md`, section 6).
* **Comparison with the shipped outputs.** The row files in `outputs/qvf/rows/`, `outputs/readers/`,
  `outputs/systems/first_run/`, `outputs/systems/rerun/`, `outputs/held_out/qvf/rows/` and
  `outputs/held_out/readers/` (*Package contents* below) hold one row per question with the verdict of the
  paper's judge, Claude Opus 5, the default model of `--judge claude`. Given as `--baseline` with that judge,
  their verdicts are reused and only the new answers are judged (paid calls; *Running* above), so a system can
  be paired question by question with QVF, plain reading and the thirteen systems:

```
python -m wikistate.eval_wikistate --volume 104K --pred my_104K.jsonl --baseline outputs/qvf/rows/qvf_104K_run1.jsonl --judge claude --budget-usd <limit>
python -m wikistate.eval_wikistate --volume 14K --pred my_14K.jsonl --qids core_qids.txt --judge claude --budget-usd <limit>
python -m wikistate.eval_wikistate --questions data/held_out_histories/reference/questions_104K_held_out.jsonl --pred my_held_out.jsonl --baseline outputs/held_out/readers/haiku_full_history_104K_held_out.jsonl --judge claude --budget-usd <limit>
```

## Package contents

| Path | What |
|---|---|
| `data/eval/`, `data/reference/` | the three volumes (see above); `data/reference/wikidata_links.jsonl`, the Wikidata items of the values of the 174 chains (*Wikidata links of the values* above), and `data/reference/wikistate_chains.jsonld`, the chains as JSON-LD (*Tools and further scores* above) |
| `data/further_histories/` | the long extension: 84 further 104K histories with their questions and golds, in the form of the volumes (`eval/` and `reference/` copies), a description and a file of facts; not part of the three volumes (*Further histories at 104K* above) |
| `data/held_out_histories/` | the held-out set: 30 held-out 104K histories with their questions and golds, in the form of the volumes (`eval/` and `reference/` copies), a description and a file of facts; not part of the three volumes (*Held-out histories at 104K* above) |
| `data/evidence_only/` | the open items of the evidence-only set on the 144 chains (see above) |
| `data/value_on_date/` | value-on-date questions on the core set (120) and the held-out set (150), in `eval/` and `reference/` copies, with a description (*Value-on-date questions* above) |
| `data/clean_variant/`, `outputs/clean_variant/rows/` | the clean variant of the core set at 104K (a variant, not the primary set) in `eval/` and `reference/` copies, with a description, the list of new replies and of removed statements, and five reference row files (*Clean variant of the core set* above) |
| `data/LICENSE-DATA.md` | data licences and upstream terms (Wikidata CC0, STALE CC BY 4.0, LongMemEval MIT) |
| `data/third_party/LongMemEval_LICENSE` | MIT notice of LongMemEval (standard text; not compared with the upstream file) |
| `LICENSE`, `LICENSE-Apache-2.0.txt` | the MIT licence of the code in this package, with its scope and exceptions; the text of the Apache License 2.0, under which one function adapted from graphiti-core 0.29.3 stays (`systems_reference/adapters/graphiti.py`) |
| `wikistate/` | loader / verifier, evaluation harness (`eval_wikistate`), deterministic scorer of the four question types and of the value-on-date questions (`match.py`, `--judge match`), the writer and checker of `RESULTS.md` (`results_table.py`) and of `RESULTS_extra.md` (`extra_scores.py`), field reference |
| `qvf/` | the judge module only (`judge.py`, `config.py`); comments of `judge.py` were rewritten in English, the program is unchanged |
| `scripts/gen_wsc_v2.py`, `scripts/mech_consistency_check.py` | gold date parsing / tenure rule, mechanical judge rule (imported by the loader and the harness); comments rewritten in English, the programs are unchanged. `gen_wsc_v2.py` is the generator of an earlier question set: it is shipped for the two functions the loader imports (`d`, `tenure_gold`); the question sets of this release were generated by a later generator that is not shipped |
| `qvf_reference/` | the reference design of the paper (QVF) as a standalone copy of its six steps: Steps 1-4 (`write.py`), Steps 5-6 (`read.py`), prompts (`prompts.py`, `prompts/*.txt`), output schemas (`schema.py`), live client, stub and cost meter (`llm.py`), replay of the reported runs (`verify.py`), command line (`__main__.py`); it does not import `qvf/`; see `docs/QVF_REFERENCE.md` |
| `systems_reference/` | the authors' adapters of the thirteen systems as they ran on this release (adapter classes, the fixed and uncut methods written out), the request builders of the three readings, the model-free store audit and its checks; it does not import `qvf/`; see `docs/SYSTEMS_REFERENCE.md` |
| `outputs/qvf/` | ledgers (90 files, 21,218 cards with audit labels) and per-question rows (6 files, 720 rows) of the reported runs of the reference design (`docs/DATASHEET.md`, section 3.5) |
| `outputs/readers/`, `outputs/systems/`, `outputs/index.json` | per-question rows of Claude Haiku 4.5 on the full history (at 104K cut to its last 400,000 characters) and of the three question-blind rules (6 files), and of the thirteen systems at 104K (48 files: first run and rerun), 120 rows per file; `index.json` lists them with their numbers of correct answers (`docs/DATASHEET.md`, section 3.5) |
| `outputs/systems/inputs/`, `outputs/systems/stores/`, `outputs/systems/audit/` | the reader inputs behind the 48 row files of the thirteen systems (31 files), text exports of the stores of Mem0, Graphiti and HippoRAG 2, and the audit step of every wrong answer (`docs/DATASHEET.md`, section 7.4) |
| `outputs/held_out/` | for the held-out set: the ledgers of the reference design (30 files, 14,685 cards with audit labels), the per-question rows of its two reads and of Claude Haiku 4.5 on the full history (cut to its last 400,000 characters) in the paper's main comparison (3 files, 120 rows per file); `outputs/index.json` lists the row files under `held_out_histories` (`docs/DATASHEET.md`, section 3.7) |
| `outputs/value_on_date/`, `outputs/further_histories/`, `outputs/held_out_additions/`, `outputs/core_additions/`, `outputs/analyses/`, `outputs/index_additions.json` | rows added after `outputs/index.json` was frozen: the value-on-date runs (7 files) and reference lines on them (3 files), reference rows on the long extension (7 files) and on the held-out set (3 files), the hard-negative comparison (3 row files and the list of removed lines), rows of runs that the paper reports (GPT-5-mini on the core set and the held-out set, Claude Sonnet 5 on the core set, the seven memory systems at 14K and 42K, the newest-value-only ledger; 23 files); `index_additions.json` lists them (`docs/DATASHEET.md`, section 3.8) |
| `wikistate/chain_rules.py` | the statement rules by which a chain was taken from a person's Wikidata statements, as code (`docs/DATASHEET.md`, section 4.1) |
| `requirements-qvf.txt` | pydantic (stub and live), anthropic (live only), pytest (tests) |
| `tests/` | zero-cost tests of this package |
| `docs/` | datasheet (`DATASHEET.md`); glossary of `RESULTS.md` (`GLOSSARY.md`); links to Wikidata and schema.org and the two Wikidata tools (`WEB_LINKS.md`); the experimental history builder (`BUILDING_HISTORIES.md`); judge prompt (`judge_prompt.md`); the reference design: steps, file formats, cost, replay, prompts (`QVF_REFERENCE.md`); the thirteen systems: readings, libraries and versions, what surrounded the runs, the ties to the runs (`SYSTEMS_REFERENCE.md`); passages moved out of the paper's appendix (`PAPER_DETAILS.md`) |
| `RESULTS.md`, `SUBMITTING_RESULTS.md` | reference results of every shipped row file under both scorings, with intervals and answer priors (written by `python -m wikistate.results_table --write`); the protocol for reporting a result |
| `CITATION.cff`, `croissant.json` | citation metadata; machine-readable description of the release (Croissant 1.0, schema.org `Dataset`, JSON-LD) with its record sets and the sha256 of the files they read |
| `CHANGELOG.md` | the builds of this package, newest first, with the paragraphs on the earlier builds that the README held before |
| `.gitattributes`, `.gitignore` | `.gitattributes` tells git to leave line endings as they are (the sha256 checks of the loader and of the tests need the bytes unchanged); `.gitignore` keeps build artefacts and the output folders of the documented commands out |
| `START_HERE.md` | one page for a new user: what the resource is, four commands, which file answers which question, how to report a result, where the limits are |
| `RESULTS_extra.md` | five descriptive scores of the shipped rows (written by `python -m wikistate.extra_scores --write`; *Tools and further scores* above) |
| `tools/` | `wikidata_chain.py` (a chain from the Wikidata statements of an item you name), `chains_to_jsonld.py` (the JSON-LD export of the chains), `build_history.py` (histories from chains of your own; experimental); *Tools and further scores* above |
| `RELEASE_MANIFEST.json` | sha256 of every file, source file and transformation of every data file, acceptance status and author decisions at build time |

**Not in this package:**

* of the runs on this release: the launch scripts and the cost ledger around the six steps of the reference
  design, the launch scripts, cost ledger and SDK observers around the runs of the thirteen systems
  (`docs/SYSTEMS_REFERENCE.md`, section 4), the logs of all runs, the cards and rows of the pilot run of the
  reference design (the pilot is not a result), the rows of its ablations and variants (apart from the
  newest-value-only ledger, `outputs/core_additions/qvf/`), the native stores of the thirteen systems (vectors
  and databases; the store text that the store audit reads is in `outputs/systems/stores/` or rebuilt from the
  histories and the reader inputs (`docs/DATASHEET.md`, section 7.4), and every reader input is in
  `outputs/systems/inputs/`), judge caches, and the per-question rows of Claude Sonnet 5 on the cut history
  and with an output limit of 4,000 tokens (its rows on the complete history are in
  `outputs/core_additions/readers/`) and of the runs that the datasheet does not tabulate
  (`docs/DATASHEET.md`, section 3.8, lists the rows of reported runs that this release added);
* the scripts that collected the chains, built and rebuilt the corpora and generated the questions of this
  release, and their logs: they read files that hold the persons' names and Wikidata item ids (the rules are
  documented in `docs/DATASHEET.md`, sections 4.1 to 4.3). `tools/wikidata_chain.py` and the experimental
  `tools/build_history.py` are re-implementations written for the package, not these scripts: they do not
  reproduce the released chains or histories (`docs/WEB_LINKS.md`, `docs/BUILDING_HISTORIES.md`);
* the uid keymaps and per-session construction provenance (it marks evidence positions);
* third-party benchmarks and systems; the names, versions and commits of the thirteen systems are in
  `docs/SYSTEMS_REFERENCE.md`, section 5, and the authors' adapters for them in `systems_reference/`;
* the earlier development volumes, the open items of the evidence-only set on the 30 formerly held-out
  chains, a scorer for the evidence-only set, and the hidden test set of the evidence-only set: none of its
  items, and none of its chains except the 30 of `data/held_out_histories/`;
* of the main comparison on the held-out set: the launch scripts, logs and cost records, the rows of the trial
  on five histories (not a result), judge caches, and the builder's per-session records;
* the per-question outputs of the runs that the paper added after the first build of this package (they carry
  internal identifiers; `docs/PAPER_DETAILS.md`, *Results added after the first package build*), apart from
  those of GPT-5-mini on the held-out set
  (`outputs/held_out_additions/readers/gpt5mini_full_history_104K_held_out.jsonl`), and the 104K histories
  with 830 filler statements removed and the ledgers rebuilt from them, which one of these runs read. The rows
  of the other reported runs that this release added are in the package: GPT-5-mini on the complete history at
  14K, 42K and 104K, Claude Sonnet 5 on the complete history at the three lengths, the seven memory systems at
  14K and 42K and the newest-value-only ledger (`outputs/core_additions/`; `docs/DATASHEET.md`, section 3.8).
