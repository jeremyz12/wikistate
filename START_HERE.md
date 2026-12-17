# Start here

**What WikiState is.** A benchmark of whether a memory system, or a model reading a long chat history, can
recover the earlier states of a user (values that were later replaced) together with their dates. Each history
is a long first-person chat log in which one attribute of the user (employer, position held, sports team or
residence) takes three to eight dated values in turn, following one person's dated Wikidata statements. Each question
depends on a reference date, so a value that is stale for one question is required evidence for another.
Golds are computed by code from the chain of states; no gold was written by hand. The package also ships the
per-question outputs of the reported runs: the reference design QVF, plain long-context reading, three
question-blind rules and thirteen memory systems.

**Three names.** `v3.0c` is the version of the corpora; release `r3` is the data release (no corpus or
question file under `data/` changed since it); the release name of this package, `wikistate_v30c_r9`, is the
field `release_name` of `RELEASE_MANIFEST.json`, and that is the single public identifier to cite
(`CITATION.cff`).

## Four commands

Python 3.9 or later and pytest; no API key, no model call, no network. Run them from the unzipped package
folder (the folder that holds this file).

```
python -m wikistate.loader
python -m wikistate.eval_wikistate --volume 104K --pred outputs/qvf/rows/qvf_104K_run1.jsonl --judge match
python -m wikistate.results_table --check
python -B -m pytest tests -q -p no:cacheprovider
```

1. Checks the 12 corpus and question files of the three volumes against their sha256 in
   `RELEASE_MANIFEST.json`, checks the counts of the three volumes and recomputes their golds; it ends with
   `"ok": true` (command 4 checks every file of the manifest).
2. Scores the shipped answers of QVF on the 104K volume with the deterministic scorer: 79 of 120 (65.8%), the
   number in the row of that file in `RESULTS.md`.
3. Recomputes `RESULTS.md` from the shipped rows and says whether it is up to date.
4. Runs the zero-cost tests of the package, in about five minutes; `-B` turns bytecode writing off so that no
   `__pycache__` is left. Some tests are skipped when pydantic, numpy, pyyaml or rank_bm25 is not installed,
   so the number of passed tests depends on what is installed; none should fail.

To score your own system, write one line `{"qid": "...", "answer": "..."}` per question and replace the
`--pred` file of command 2 (`SUBMITTING_RESULTS.md`, section 3, has the commands for every set).

**Reading the corpus.** Each turn is stored as the text of a Python dict literal,
`"{'role': 'user', 'content': '...'}"`; the loader returns the stored strings. Use
`wikistate.loader.iter_turns(session)` or `iter_entry_turns(entry)`, which parse each turn and give
`role` and `content`, or `load_eval_corpus_decoded(volume)`, which returns the eval corpus with every turn
as a `{"role", "content"}` dict (`wikistate/README.md`, *Loader*). Do not parse the turns with `json`.

## Which file answers which question

| Question | File |
|---|---|
| What may my system read during a run, and what not? | `README.md`, *What a system under test may read* |
| Which questions and histories make the main test? | `SUBMITTING_RESULTS.md`, section 1; `README.md`, *The benchmark in brief* |
| What fields does a history or a question have, and how is each gold computed? | `wikistate/README.md` |
| What do the names in `RESULTS.md` mean (sets, readings, runs, scorings)? | `docs/GLOSSARY.md` |
| What did the reference systems score? | `RESULTS.md` |
| How do they score on the questions that a fixed answer gets wrong, or that do not depend on a drawn day, and by how much do they beat a question-blind rule? | `RESULTS_extra.md` (descriptive) |
| How do the chains link to Wikidata and schema.org? | `docs/WEB_LINKS.md`; `data/reference/wikidata_links.jsonl`; `data/reference/wikistate_chains.jsonld` |
| How can I make a chain or a history of my own in the format of the package? | `docs/WEB_LINKS.md` (`tools/wikidata_chain.py`); `docs/BUILDING_HISTORIES.md` (`tools/build_history.py`, experimental) |
| How was the data built, what is in it, who is behind it? | `docs/DATASHEET.md` (sections 3 and 4; section 9 for privacy) |
| How do QVF and the thirteen memory systems work, and how were they run? | `docs/QVF_REFERENCE.md`, `docs/SYSTEMS_REFERENCE.md` |
| What does each file of the package hold? | `README.md`, *Which file does what* and *Package contents* |
| What changed between builds? | `CHANGELOG.md` |
| What licence applies to what? | `data/LICENSE-DATA.md`, `LICENSE` |

## How to report a result

Follow `SUBMITTING_RESULTS.md`: report the core set at 14K, 42K and 104K, score with the deterministic scorer
(`--judge match`) and say so, report plain reading of the full history by the same reader beside your system,
say whether and how a history was cut, tune nothing on the held-out set, and give the release name and the
sha256 of `RELEASE_MANIFEST.json` of the copy you used. Section 6 of that file says how to send rows to the
maintainers.

## If you build memory systems: what the shipped runs show

Rows of `RESULTS.md` and `RESULTS_extra.md`, archived judge (the next column of each row holds the
deterministic scorer); brackets hold 95% intervals; all of them are descriptive.

* **Every reader with rows at all three lengths loses accuracy with length.** On the core set (the same 120
  questions at each length) Claude Haiku 4.5 with the plain prompt scores 54/120 (45.0%) at 14K, 20/120
  (16.7%) at 42K and 9/120 (7.5%) at 104K, where it read the last 400,000 characters of each history; the
  reference design QVF, with the same reader model, 115/120 (95.8%), 99/120 (82.5%) and 81/120 (67.5%) (first
  read; the second read falls the same way); GPT-5-mini on the complete history (no cut at 104K, default
  reasoning) 105/120 (87.5%), 95/120 (79.2%) and 77/120 (64.2%); Claude Sonnet 5 on the complete history
  (plain prompt, extended thinking disabled, at most 800 output tokens) 91/120 (75.8%), 78/120 (65.0%) and
  54/120 (45.0%); on the value-on-date questions Claude Haiku 4.5 falls from 63/120 (52.5%) to 36/120 (30.0%)
  and 17/120 (14.2%). Rows: `RESULTS.md`, *Accuracy of every shipped row file*, sets `core set, 14K`, `core
  set, 42K`, `core set, 104K` and their value-on-date sets.
* **On the core set at 104K no memory system as configured exceeds the question-blind baseline.**
  Question-blind rule 3 + Claude Haiku 4.5 (the same reader on the text that a rule selects without seeing the
  question) scores 53/120 (44.2%). The best of the 13 memory systems in the reading as configured is Timeline
  in the style of TReMu (authors' re-implementation), first run: 47/120 (39.2%), a paired margin over rule 3
  of -5.0 [-15.8, +5.0] points. One row of another reading is numerically above rule 3: Timeline in the style
  of TReMu (authors' re-implementation), first run, reading neutral prompt: 55/120 (45.8%), margin +1.7 [-6.7,
  +10.0]. Rows: `RESULTS.md`, *Accuracy of every shipped row file*, set `core set, 104K`; margins:
  `RESULTS_extra.md`, section 3.
* **A ledger that keeps every dated state is the highest row; one that keeps only the newest value is far
  below it.** QVF writes every dated state of a history into a ledger, superseded ones included, and gives the
  reader the whole dated list. It is the highest row of every set on which it was run: 81/120 (67.5%) on the
  core set at 104K, 97/120 (80.8%) on the held-out set, 247/336 (73.5%) on the long extension (first read),
  margins over rule 3 of +23.3 [+11.7, +34.2] and +54.2 [+43.3, +65.8] points on the first two. It is the
  authors' design, and only its held-out rows are held-out results (`SUBMITTING_RESULTS.md`, section 5). A
  variant of QVF whose ledger keeps only the newest value per slot scored 41.7 to 65.8 and 50.8 to 72.5 points
  below QVF on the core set in two rounds (95% intervals of the difference; `docs/PAPER_DETAILS.md`, Appendix
  D, *Table 4 in detail*); it scored 10/120 (8.3%) and 6/120 (5.0%) (rows: `outputs/core_additions/qvf/`).
  Rows: `RESULTS.md`, *Accuracy of every shipped row file*; margins: `RESULTS_extra.md`, section 3.

## Where the limits are listed

* `README.md`, *Known limits*, *Known residual cues* and *Known issues of chains, dates and text*.
* `docs/DATASHEET.md`, section 4.1 (what the chain rules leave out) and section 6 (known issues and residual
  cues, among them: the announcing turns can be found without reading the question, and answer priors are
  strong for three of the four question types).
* **Clean variant (not the primary set).** `data/clean_variant/` holds the core set at 104K with 830 filler
  statements on the attribute removed and a model-written assistant reply after 117 of the 120 announcing
  turns; the best question-blind rule still finds 69.2% of the announcing turns on it (rule 3; 99.2% on the
  core set); the pre-specified verdict of the pilot on acknowledged replies stands: refuted
  (`docs/DATASHEET.md`, section 6.2). Rows: `outputs/clean_variant/rows/`; scores: `RESULTS.md`, *Clean
  variant of the core set (104K)*, descriptive; `RESULTS_extra.md` covers it only in section 2 (accuracy on
  precision-safe questions). How it was made and what to report with a number on it:
  `data/clean_variant/README.md`.
* `RESULTS.md`, *Answer priors*: what an answer that ignores the history would score, per question type.
* `docs/DATASHEET.md`, section 9: the histories follow real persons; do not try to identify them.
