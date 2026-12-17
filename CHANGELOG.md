# Changelog of the WikiState v3.0c package

Newest first. The text under the earlier builds was moved here from `README.md` without change on 2026-12-17;
where it says "this copy", "this build" or "below", it speaks of the build it describes and of the README of
that build.

## wikistate_v30c_r9 (2026-12-18)

* Builds on the release of the entry below, `wikistate_v30c_r8_public_draft`, and keeps unchanged what it
  added: the Wikidata links of the values (`data/reference/wikidata_links.jsonl`) and the clean variant of the
  core set at 104K with five reference row files (`data/clean_variant/`, `outputs/clean_variant/rows/`,
  `tests/test_clean_variant.py`). The items below are what this build adds or changes.
* `START_HERE.md` (new): one page for a new user: what the resource is, four commands, which file answers
  which question, what the shipped runs show to a builder of memory systems, how to report a result, where the
  limits are (with a bullet on the clean variant).
* The clean variant is named where a reader starts: `START_HERE.md`, the overview of `README.md`, the
  description of `croissant.json` and `docs/GLOSSARY.md`, and `START_HERE.md` gives the pilot's verdict
  (refuted) beside its number; `README.md` and `docs/DATASHEET.md` (section 3.10) say that `RESULTS_extra.md`
  covers it only in section 2 (precision-safe questions), where its five row files are scored as every row
  file of `RESULTS.md` is; `SUBMITTING_RESULTS.md` says how to report it as a further reference after the
  held-out set, with a fourth command; the licence paragraph of `README.md` and the licence table of
  `docs/DATASHEET.md` (section 10) give its licences (`data/LICENSE-DATA.md` does not list its folder).
* `docs/DATASHEET.md` (section 6.2) and `README.md` (*Known residual cues*) describe the first question-blind
  rule as its code works: a name counts as new when it occurs in no other turn of the same session (they said:
  of the history); the datasheet also gives the lengths the code counts (capitalised words of three or more
  characters, quoted strings of 3–60 characters) and that the test is on lowercased substrings. The recall
  figures were computed with the code and do not change.
* `docs/DATASHEET.md` puts the sentence on the first public build (2026-12-16, record `tenth_revision`) in the
  past tense; it had said that this copy is that build.
* `README.md` names the single public identifier near the top; `README.md` and `docs/DATASHEET.md` give the
  number of golds that depend on a drawn day for the 576 questions at 104K beside the one of the 14K volume,
  and say that these are two different sets of questions; `SUBMITTING_RESULTS.md` recommends headline numbers
  (held-out set and its off-prior questions beside the question-blind baseline and the fixed-answer prior)
  with the commands that give them.
* `docs/DATASHEET.md` (section 8) states the raters' check of the golds of the 104K volume as recounted from
  the record of the rating site: who the raters were, how many judged each question, the outcome and the
  agreement, that each rater was identified only by a letter code and no personal data about the raters were
  collected, what the rating pages showed, how the judgments were collected, and that the raters' returned
  judgments and the record of the site are kept by the authors and are not part of the package (it had said
  "several raters"). `README.md` (*Checks*) and sections 9 and 13 of the datasheet point to that item. The
  entries of the earlier builds below are left as they were written.
* `docs/GLOSSARY.md` (new): every term and reading of `RESULTS.md`, with the file that defines it.
* `RESULTS_extra.md` and `wikistate/extra_scores.py` (new): five descriptive scores of the shipped rows
  (off-prior questions, precision-safe questions, paired margins over question-blind rule 3, wrong answers on
  the value-on-date questions, accuracy per question type); `tests/test_extra_scores.py`.
* `tools/wikidata_chain.py`, `tools/chains_to_jsonld.py` and `tools/build_history.py` (new, the last one
  experimental), with `tests/test_wikidata_chain.py`, `tests/test_chains_to_jsonld.py`,
  `tests/test_build_history.py`, `docs/WEB_LINKS.md` and `docs/BUILDING_HISTORIES.md`.
* `data/reference/wikistate_chains.jsonld` (new): the 174 chains as JSON-LD, written by
  `tools/chains_to_jsonld.py` from the chains and `data/reference/wikidata_links.jsonl` (692 roles, 692 with a
  value item, 13,125 triples, no end date).
* `wikistate/loader.py`: `decoded_turns`, `decoded_entry` and `load_eval_corpus_decoded` return turns as
  dicts; the stored data do not change (`tests/test_decoded_turns.py`, new).
* `RESULTS.md`: the line of Claude Haiku 4.5 at 104K says that it read the last 400,000 characters of the
  history, and the BM25 and txtai lines of the 576 questions say which run their core-set column comes from
  (`wikistate/results_table.py`; the keys and intervals of the lines are unchanged;
  `tests/test_reference_rows_576.py` checks the shown labels).
* One release identifier, `wikistate_v30c_r9`, the title of the dataset and the paper and the year in
  `README.md`, `docs/DATASHEET.md` (heading), `SUBMITTING_RESULTS.md`, `CITATION.cff`, `croissant.json`, the
  citation entry of `wikistate/README.md` and the version strings. `README.md` no longer says that the long
  extension has no shipped outputs, and says how turns are stored.
* `README.md` and `SUBMITTING_RESULTS.md` say wherever they name the 104K rows of Claude Haiku 4.5 that it
  read the last 400,000 characters of each history; `docs/DATASHEET.md` says so for its row files and says
  what rule B is (section 3.5).
* Licences: the JSON-LD export is released under CC0 1.0, like the links file (`README.md`,
  `docs/DATASHEET.md`, sections 3.9 and 10, `docs/WEB_LINKS.md`); `CITATION.cff` lists CC0-1.0 and Apache-2.0
  beside CC-BY-4.0 and MIT, and `croissant.json` adds the Apache License 2.0 (`tests/test_release_metadata.py`
  checks the new list).
* `tests/test_wikistate_v30c_r3_additions.py` counts `tools/` among the top folders and leaves the JSON-LD
  export out of the 21 data files of release r2; `tests/test_wikistate_v30c_release.py` lets the JSON-LD
  export hold the value items of the links file (`tests/test_chains_to_jsonld.py` checks it);
  `tests/test_wikistate_v30c_r2_additions.py` lets it hold date-times at midnight UTC (`xsd:dateTime` of the
  Wikidata start qualifier) and no other time of day.
* Per-question rows of runs that the paper reports and that the earlier builds did not ship (23 row files, 120
  rows each; `docs/DATASHEET.md`, section 3.8): GPT-5-mini on the complete history on the core set at 14K, 42K
  and 104K (105/120 (87.5%), 95/120 (79.2%), 77/120 (64.2%)) and on the held-out set (59/120 (49.2%)); the
  seven memory systems at 14K and 42K in their main readings (15/120 (12.5%; Mem0) to 61/120 (50.8%; Timeline
  in the style of TReMu) at 14K, 6/120 (5.0%; Mem0) to 55/120 (45.8%; Timeline in the style of TReMu) at 42K);
  the ledger of Table 4 that keeps only the newest value (round 1 10/120 (8.3%), round 2 6/120 (5.0%)); Claude
  Sonnet 5 on the complete history on the core set at 14K, 42K and 104K (91/120 (75.8%), 78/120 (65.0%),
  54/120 (45.0%); extended thinking disabled, at most 800 output tokens). They are in
  `outputs/core_additions/` and
  `outputs/held_out_additions/readers/gpt5mini_full_history_104K_held_out.jsonl`, converted from the authors'
  run records with the conversion code of the earlier builds, and the Sonnet 5 rows, which another runner
  wrote, with a field list of their own (`docs/DATASHEET.md`, section 3.8, lists it; package identifiers
  only), and listed in `outputs/index_additions.json`; `RESULTS.md` shows them with both scorings and has a
  GPT-5-mini line of all 576 questions at 104K (345/576 (59.9%)); `RESULTS_extra.md` scores them in sections 1
  and 2, the 104K files also in section 3 (margins over rule 3), and the GPT-5-mini line of the 576 questions
  in sections 1, 2, 3 and 5. `tests/test_core_additions_rows.py` (new) checks them;
  `tests/test_reference_rows_576.py` checks the GPT-5-mini file of the held-out set and its line of the 576
  questions. The sentences of `README.md`, `docs/DATASHEET.md`, `docs/PAPER_DETAILS.md`,
  `docs/SYSTEMS_REFERENCE.md` and `START_HERE.md` that said these rows are not shipped now say where they are.
  The rows of Claude Sonnet 5 on the cut history and with the output limit of 4,000 tokens, of the second
  judge, of the reader given only the announcing sessions and of the other readers of the paper are still not
  shipped.
* `data/LICENSE-DATA.md`, section 8: the sentence of the anonymous review copy (questions through the
  conference system, no contact information, no removal procedure) is replaced by the contact and removal
  wording of `README.md`; its introduction names the change. `README.md` and `docs/DATASHEET.md` (section 9)
  no longer say that this sentence predates the public build.
* `README.md` (what is not in the package), `docs/DATASHEET.md` (section 3.5) and
  `data/held_out_histories/README.md` no longer say that none of the per-question outputs of the runs that the
  paper added after the first build of this package are shipped: of these, the rows of GPT-5-mini on the
  held-out set are in the package, and the other runs listed in `docs/PAPER_DETAILS.md` (*Results added after
  the first package build*) are not; `README.md` and the datasheet also name the other added rows (GPT-5-mini
  and Claude Sonnet 5 on the core set, the seven systems at 14K and 42K, the newest-value-only ledger).
  Section 3.8 of the datasheet describes the change 'newest value only' as one of the paper's single changes
  to the reference design (`docs/PAPER_DETAILS.md`, Appendix D) instead of by a table number.
* `docs/PAPER_DETAILS.md` (now titled *Details of the runs*) has a table of plain reading by nine readers on
  the core set (section *Readers of Table 5*): the three readers with rows in the package and six readers
  without, with the context windows of the four local readers. Its introduction, `README.md` and
  `docs/DATASHEET.md` say that the paper has four pages and no appendix, and that what the documents cite of
  the paper beyond the four pages (an appendix, a section number with §, a further table or figure, a named
  rule or a result) is in a longer manuscript of the same work, which was not published.
* The resource has 533 files. Of the existing files under `data/` and `outputs/`, only `data/LICENSE-DATA.md`,
  `data/held_out_histories/README.md` and `outputs/index_additions.json` changed (`RELEASE_MANIFEST.json`,
  record `fifteenth_revision`).

## wikistate_v30c_r8_public_draft (2026-12-17)

* `data/reference/wikidata_links.jsonl` (new): one line per chain (144 chains and 30 held-out chains) with the
  property IRI, the window in which Wikidata was read and the check of the kind of subject; per state (692)
  the start date, the flag for a synthetic day and the IRI of the Wikidata item of the value (511 distinct
  items). No item of a person, no statement id, no name. Described in `README.md` (*Wikidata links of the
  values*) and `docs/DATASHEET.md` (section 3.9); checked by the new test file `tests/test_wikidata_links.py`.
* Sentences that said that Wikidata item ids are not in the package or were removed now say so of the items of
  the persons and name the links file: `README.md` (*What the release copy changes*, *Privacy notice*),
  `docs/DATASHEET.md` (section 4, item 2; section 9), `data/LICENSE-DATA.md` (sections 2 and 8),
  `RELEASE_MANIFEST.json` (`transformations`, `not_included`) and `croissant.json`
  (`rai:personalSensitiveInformation`). `data/LICENSE-DATA.md` and `outputs/index_additions.json` are the only
  existing files under `data/` or `outputs/` that changed.
* `croissant.json` lists the links file with a record set; `tests/test_wikistate_v30c_release.py` exempts the
  links file from its rule on item tokens (`tests/test_wikidata_links.py` checks it), and
  `tests/test_wikistate_v30c_r3_additions.py` leaves it out of the 21 data files of release r2.
* `data/clean_variant/` (new): the clean variant of the core set at 104K, version 2 (a variant, not the
  primary set): 830 model-flagged filler statements removed and, after 117 of the 120 announcing turns, an
  assistant reply written by Claude Opus 5 (76 rewritten, 41 appended; 3 announcing turns without a reply), in
  `eval/` and `reference/` copies, with `README.md` (the prompt, the checks, the deviation of the five replies
  drawn again; the new replies were not read by raters), `assistant_turns.jsonl` and
  `removed_statements.jsonl`. `outputs/clean_variant/rows/` (new): five reference row files on it (QVF two
  reads, Claude Haiku 4.5 on the full history, question-blind rule 3, BM25), descriptive. Described in
  `README.md` (*Clean variant of the core set*) and `docs/DATASHEET.md` (new section 3.10, with the recall of
  the question-blind rules; sections 6.2 and 6.4 point to it); checked by the new test file
  `tests/test_clean_variant.py`.
* `outputs/index_additions.json` lists the five new row files; `wikistate/results_table.py` adds a table
  *Clean variant of the core set* that sets each line beside the same line on the core set as shipped, and
  `RESULTS.md` was written anew (the lines of the earlier row files did not change; the sentence below the
  first table counts the new files). `croissant.json` lists the six data files of the variant with record
  sets.
* One release identifier, `wikistate_v30c_r8_public_draft`: `README.md`, `docs/DATASHEET.md`,
  `SUBMITTING_RESULTS.md`, `CITATION.cff`, `croissant.json`, the citation note of `wikistate/README.md` and
  the version strings.
* The resource has 494 files (`RELEASE_MANIFEST.json`, field `revision_before_publication`, record
  `fourteenth_revision`).

## wikistate_v30c_r7_public_draft (2026-12-17)

* Value-on-date questions (new): `data/value_on_date/` (120 questions on the core set, 150 on the held-out
  set; `eval/` and `reference/` copies and a `README.md`) and the seven row files of their first runs
  (`outputs/value_on_date/rows/`); checked by the new test file `tests/test_value_on_date.py`.
* `wikistate/match.py`: a rule for the value-on-date questions; it agrees with the archived judge on 445 of
  447 rows of the evaluation half, on which it was not written (`wikistate/README.md`).
* Reference lines on the value-on-date questions (new): `outputs/value_on_date/reference_lines/` (BM25 on the
  core set and the held-out set, question-blind rule 3 on the held-out set; descriptive, `docs/DATASHEET.md`
  section 3.8); checked by the new test file `tests/test_value_on_date_reference_lines.py`.
* Reference rows on the long extension (new): `outputs/further_histories/` (seven row files of 336 rows: two
  reads of the reference design, Claude Haiku 4.5, GPT-5-mini, question-blind rule 3, BM25, txtai); further
  rows on the held-out set (new): `outputs/held_out_additions/` (question-blind rule 3, BM25, txtai); checked
  by the new test file `tests/test_reference_rows_576.py`.
* Recent-dates subset (new): `data/reference/recent_subset_104K.json`, checked by the new test file
  `tests/test_recent_subset.py`; `tests/test_wikistate_v30c_r3_additions.py` leaves it out of the 21 data
  files of release r2.
* Hard negatives against length (new): `outputs/analyses/hard_negatives/` (rows of three conditions, the list
  of removed lines, a `README.md`); model-assisted check of the store audit (new):
  `outputs/systems/audit/model_assisted_check_240.jsonl`; both checked by the new test file
  `tests/test_analyses_r7.py`.
* `outputs/index_additions.json` (new) lists the added row files and the other added files.
* `RESULTS.md` covers the new row files and adds three summary tables (all 576 questions at 104K, the
  recent-dates subset, the value-on-date questions); `wikistate/results_table.py` writes them.
* `README.md`, `docs/DATASHEET.md` (new section 3.8; a paragraph in 6.2 on the pilot on acknowledged
  announcements, whose pre-specified claim was refuted), `wikistate/README.md`, `SUBMITTING_RESULTS.md`,
  `croissant.json`, `CITATION.cff` and the version strings: the files above and the release identifier
  `wikistate_v30c_r7_public_draft`.
* The resource has 479 files. No existing file under `data/` or `outputs/` changed (`RELEASE_MANIFEST.json`,
  field `revision_before_publication`, record `thirteenth_revision`).

## wikistate_v30c_r6_public_draft (2026-12-17)

* `RESULTS.md` (new): the accuracy of every shipped row file under the archived model judge and under the
  deterministic scorer, with 95% intervals by history and the answer priors of each question type, written by
  the new module `wikistate/results_table.py` and checked by the new test file `tests/test_results_table.py`.
* `SUBMITTING_RESULTS.md` (new): how to report a result on WikiState (sets, what a system may read, the
  primary scorer, what to report beside the accuracy, the reference rows, how to send a result).
* `croissant.json` and `CITATION.cff` (new): machine-readable metadata of the release, checked by the new test
  file `tests/test_release_metadata.py`.
* One release identifier, `wikistate_v30c_r6_public_draft`: `README.md`, `docs/DATASHEET.md`, the citation
  note of `wikistate/README.md`, the version strings of `qvf_reference` and `systems_reference` (before:
  `wikistate_v30c_r3` and `wikistate_v30c_r3f`), the manifest field `release_name`, the folder and the zip.
  The names of the earlier builds stand only in this file and in the revision records of the manifest.
* The resource has 441 files. No existing file under `data/` or `outputs/` changed (`RELEASE_MANIFEST.json`,
  field `revision_before_publication`, record `twelfth_revision`).

## wikistate_v30c_r5_public_draft (2026-12-17)

* A deterministic scorer of all four question types: `wikistate/match.py`, used by `python -m
  wikistate.eval_wikistate --judge match` (with the option `--corpus`); the model judge (`--judge claude`) and
  the other options are unchanged. Its agreement with the archived judge verdicts of the shipped row files is
  in `wikistate/README.md` and is recomputed by the new test file `tests/test_match_scorer.py`.
* `README.md` was reordered: what the resource is, the release name, a quick start of three commands, what a
  system under test may read, licences, known limits and contact come first; the paragraphs on the builds and
  the section on release r3 against release r2 moved to this file. No statement of a known defect was deleted.
* The release name `wikistate_v30c_r5_public_draft` is used by the folder, the zip, `README.md` and the new
  manifest field `release_name`; the field `release` keeps `r3`, the name of the data release.
* Also changed: `wikistate/eval_wikistate.py` (the option `match`, the option `--corpus`, the functions
  `load_chain_values` and `judge_match`), `wikistate/README.md` (a section on the scorer, the commands, the
  citation note), `docs/DATASHEET.md` (the number of files and this build) and
  `tests/test_wikistate_v30c_r3_additions.py` (its README checks also read this file, and a file of the
  harness that stayed as in release r2 until this build is counted as such). No file under `data/` or
  `outputs/` changed (`RELEASE_MANIFEST.json`, field `revision_before_publication`, record
  `eleventh_revision`).

## wikistate_v30c_r4_public_draft (2026-12-16)

**This copy.** This is the public build of 2026-12-16. Against the build of 2026-10-23 (the paragraph on the
builds below) it names the authors (`LICENSE`, `wikistate/README.md`), gives a contact channel, a
removal-request process and a plan for availability and maintenance, adds this block, and lets several tests
in four test files skip a `.git` folder; no file under `data/` or `outputs/` changed, and no code outside
`tests/` changed (`RELEASE_MANIFEST.json`, field `revision_before_publication`, record `tenth_revision`).

## Builds of release r3 before the public build

**Status: release r3, public release.** Built from the second construction (r2) of the v3.0c
corpora (sha256 prefixes of the source corpora: 2bddc087 / 968afb6b / d1cadc85 for 14K / 42K / 104K). Every
reader and memory-system run that the paper reports on the three volumes used this construction (two of
them on changed inputs; *What the release copy changes against the source corpora* below).

Before this public build, the last build was that of 2026-10-23. Since the build of 2026-10-15, which was not
published, only documents changed, in four builds (2026-10-16, also not published, 2026-10-17, 2026-10-20 and
2026-10-23): they mention the human check of the golds of the 104K volume (2026-10-16), name the parts of the
package as the paper does and list the runs that the paper added after the first build of this package
(2026-10-17; `docs/PAPER_DETAILS.md`, *Results added after the first package build*), add a section on how to
evaluate a system (2026-10-20; *How to evaluate a system on WikiState* below), and correct a reference and the
name of one ablation change in `docs/PAPER_DETAILS.md` and say which rule of the paper each question-blind row
file holds (`docs/DATASHEET.md`, section 3.5; build of 2026-10-23); in these four builds no data file, ledger,
row file, code or test changed. The build
of 2026-10-15 added to that of 2026-10-14, also not published, the adapter code of the thirteen systems, their
reader inputs and the text exports of the Mem0, Graphiti and HippoRAG 2 stores that the store audit reads
(`systems_reference/`, `outputs/systems/`; *The thirteen memory systems* below), and aligned the wording of the
documents with the paper; no data file, ledger or row file of that build changed. The build of 2026-10-14
differed from that of 2026-10-05, also not published: one row file is left out (the first-run neutral-prompt
rows of Engram; `docs/DATASHEET.md`, section 3.5), statements of the documents were brought into line with the
paper, the long extension was added in a folder of its own (`data/further_histories/`), and the held-out set
was added with the ledgers and per-question outputs of the paper's main comparison on it
(`data/held_out_histories/`, `outputs/held_out/`). No file of the three volumes, no ledger and no other row
file of the build of 2026-10-05 changed (`RELEASE_MANIFEST.json`, field `revision_before_publication`).

## What release r3 changes against release r2

Release r2 is the package that was built from the same corpora on 2026-10-01. It was not published; it is
named here because the corpora and their manifest entries are those of r2 and because every reported run
was made on its files.

* **The data did not change.** The 21 data files of release r2 (the three volumes, their questions and
  metadata, the evidence-only set) are shipped byte for byte.
* **The documentation was corrected.** A chain is a filtered subsequence of a person's Wikidata statements,
  not the person's record; r2 did not say so. The rules, what they leave out, two chains that are
  characters of a novel, the selection probe, the synthetic day of coarse dates and known text issues of
  the announcing lines are now documented (*Known issues of chains, dates and text* below;
  `docs/DATASHEET.md`, sections 4.1, 4.2, 6.6, 6.8). Where r2 said that text "was read" without saying by
  whom, r3 says that the reader was a language model (`docs/DATASHEET.md`, sections 6.1, 6.4 and 9).
* **Results of thirteen systems were updated.** Seven of the authors' adapters had defects; they were fixed
  and these seven systems were run again on 2026-10-05. The datasheet gives the numbers before and after
  (`docs/DATASHEET.md`, sections 7.2 and 7.3).
* **The check of the golds: what was done.** r2 announced a check of 60 golds by one person and said that
  no model output would stand in for it. The check was not carried out in that form. What was done instead:
  a recomputation of the 60 golds by an independent script, a comparison of the 60 chains with Wikidata by
  a language model, and a verification by one author of the 14 cases that the model flagged; the other 46
  were not checked on Wikidata by a person. The golds of the 104K volume were later judged by several
  raters against the histories (`docs/DATASHEET.md`, section 8).
* **Material was added.** The code of the reference design as a standalone copy of its six steps
  (`qvf_reference/`, with its three prompts; a stub stands in for the model unless `--live` is given), the
  ledgers it wrote in the reported runs and the per-question rows of its two reads at each length
  (`outputs/qvf/`), the per-question rows of Claude Haiku 4.5 on the full history, of the three
  question-blind rules and of the thirteen systems (`outputs/readers/`, `outputs/systems/`), the adapters of
  the thirteen systems with their reader inputs and the text exports of the Mem0, Graphiti and HippoRAG 2 stores
  that the store audit reads (`systems_reference/`, `outputs/systems/`), and the chain rules as code (`wikistate/chain_rules.py`). The
  ledgers, rows, reader inputs and store texts went through the identifier rule and the scans of the corpus.
