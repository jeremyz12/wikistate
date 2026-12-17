# WikiState v3.0c — release wikistate_v30c_r9 (data of release r3) — datasheet

Layout after *Datasheets for Datasets*. Verdict words are used in one sense only: **confirmed**, **refuted**,
**not decidable** (pre-specified rules, written down before the run), and *descriptive* (no rule was written
down before the run). "The paper" is *WikiState: User Histories from Dated Wikidata Statements for Testing
Memory of What Used to Be True*. Section 12 says where each group of figures can be checked. Dates of runs and
checks in this datasheet are the calendar dates recorded in the run files; the dates in
`RELEASE_MANIFEST.json` are UTC dates. The paper has four pages and no appendix. The documents of this package
were written alongside a longer manuscript of the same work, which was not published. Where they cite
something of the paper that the four pages do not contain (an appendix, a section number with §, a table or
figure that the four pages do not have, a named rule or a result), that manuscript is meant. Passages that
were moved out of its appendix are in `docs/PAPER_DETAILS.md`. A one-page entry point is `START_HERE.md`; the
terms of `RESULTS.md` are in `docs/GLOSSARY.md`.

**What the resource is.** The resource consists of the 533 files listed in `RELEASE_MANIFEST.json` (the
manifest and every file under its key `files`); the hidden test items of the evidence-only set (section 3.4)
are not part of it. The first public build, of 2026-12-16, named the authors (`LICENSE`,
`wikistate/README.md`), and it added a contact channel and a removal-request process (section 9) and a plan for
availability and maintenance (section 11) (`RELEASE_MANIFEST.json`, record `tenth_revision`).
An earlier build of 2026-12-17 (`CHANGELOG.md`) added a deterministic scorer of all
four question types (`wikistate/match.py`, `--judge match` of the harness) with its tests, reorders
`README.md` and moves the history of the builds to `CHANGELOG.md`; no file under `data/` or `outputs/` changed
(`RELEASE_MANIFEST.json`, record `eleventh_revision`).
A later build of the same day (`CHANGELOG.md`) added reference results of every shipped row file
(`RESULTS.md`), a protocol for reporting a result (`SUBMITTING_RESULTS.md`), machine-readable metadata
(`croissant.json`, `CITATION.cff`); no existing file under `data/` or `outputs/` changed
(`RELEASE_MANIFEST.json`, record `twelfth_revision`).
A later build of the same day (`CHANGELOG.md`) added the value-on-date questions with the rows of their first
runs and a rule for them in the deterministic scorer, reference rows on the long extension and further rows on
the held-out set, the recent-dates subset, the rows of a comparison of hard negatives against length, and the
rows of a model-assisted check of the store audit (section 3.8), and reported a pilot on acknowledged
announcements (section 6.2); no existing file under `data/` or `outputs/` changed (`RELEASE_MANIFEST.json`,
record `thirteenth_revision`).
A later build of the same day (`CHANGELOG.md`) added `data/reference/wikidata_links.jsonl`, the Wikidata items
of the values of the 174 chains (section 3.9), and corrected the sentences of `README.md`, this datasheet,
`data/LICENSE-DATA.md`, `RELEASE_MANIFEST.json` and `croissant.json` that said that the package holds no
Wikidata item id: they then said so of the items of the persons. It also added the clean variant of the core
set at 104K with five reference row files (`data/clean_variant/`, `outputs/clean_variant/rows/`; section
3.10); `outputs/index_additions.json` lists the new row files and `RESULTS.md` was written anew. No other
existing file under `data/` or `outputs/` changed (`RELEASE_MANIFEST.json`, record `fourteenth_revision`).
This build, release `wikistate_v30c_r9`, keeps unchanged what the build before it added (the Wikidata links of
the values, section 3.9, and the clean variant of the core set with its reference rows, section 3.10) and adds
`START_HERE.md`, `docs/GLOSSARY.md`, `RESULTS_extra.md` with `wikistate/extra_scores.py`, three tools under
`tools/` with `docs/WEB_LINKS.md` and `docs/BUILDING_HISTORIES.md`, the JSON-LD export of the chains
`data/reference/wikistate_chains.jsonld` (section 3.9) and the decoded-turn helpers of `wikistate/loader.py`,
with their tests; it gives the release identifier, the title and the year in the metadata, and `RESULTS.md`
labels the 104K lines of Claude Haiku 4.5 (the last 400,000 characters of each history) and the core-set run
of the BM25 and txtai lines of the 576 questions; the first rule of section 6.2 is now described as its code
works (a name counts as new when no other turn of its session holds it). It also adds the per-question rows of
runs that the paper reports and that the earlier builds did not ship (section 3.8, *Rows of reported runs,
added by release r9*), and section 8 of `data/LICENSE-DATA.md` takes the contact and removal wording of
section 9 below in place of the sentence of the anonymous review copy. Of the existing files under `data/` and
`outputs/`, only `data/LICENSE-DATA.md`, `data/held_out_histories/README.md` (its sentence on the later runs
names the GPT-5-mini rows) and `outputs/index_additions.json` (which lists the added row files) changed
(`RELEASE_MANIFEST.json`, record `fifteenth_revision`).

This datasheet describes the second construction (**r2**) of the v3.0c corpora, the bytes in this package.
A first construction (r1) was replaced within two hours, before any model read it; an earlier datasheet
written for r1 is withdrawn (it gave 104K session and turn counts that do not hold for r2).

**Release r3 against release r2.** "r2" names two things: the construction of the corpora (above) and the
release package that was built from it on 2026-10-01. This package is the release revision r3 of the same
corpora. Release r2 was not published; it is named here because the corpora and their manifest entries are
those of r2 and because every reported run was made on its files.
The 21 data files of release r2 (the three volumes, their questions and metadata, the evidence-only set) are
shipped byte for byte; no history, question or gold changed.
r3 corrects and extends the documentation: the rules by which a chain was taken from a person's Wikidata
statements and what they leave out, and two chains that are not persons (section 4.1), the selection probe
(4.2), the synthetic day of coarse dates (6.6), known text issues of the announcing lines (6.8), the thirteen
systems after seven adapter fixes (7.2, 7.3) and the checks of the golds (8). Section 13 lists every statement
of the r2 datasheet that r3 corrects. r3 also adds the code of the reference design of the paper and ledgers
and per-question outputs of the reported runs (section 3.5; `docs/QVF_REFERENCE.md`).
This copy of release r3 was revised on 2026-10-12, 2026-10-14, 2026-10-15, 2026-10-16, 2026-10-17, 2026-10-20
and 2026-10-23: one row file is left out (section 3.5), statements of this datasheet were brought into line with
the paper, 84 further 104K histories were added in a folder of their own (the long extension, section 3.6), 30
held-out 104K histories were added with the ledgers and per-question outputs of the paper's main comparison on
them (the held-out set, section 3.7), the adapters, reader inputs and store-audit inputs of the thirteen systems
were added (section 7.4), the human check of the golds of the 104K volume is mentioned (section 8), the parts of
the package are named as in the paper (section 3.1), the runs that the paper added later are listed in
`docs/PAPER_DETAILS.md`, a section on how to evaluate a system was added to `README.md` (section 2 points to
it), and section 3.5 says which rule of the paper each question-blind row file holds (`RELEASE_MANIFEST.json`,
field `revision_before_publication`).

## 1. Status in one paragraph

WikiState v3.0c is the fourth rebuild of the benchmark. It removed three format shortcuts of the earlier
volumes, and its golds are intact (recomputed two ways, 0 mismatches). **It did not pass its own acceptance
run**: one gate fixed before the run is refuted (section 6.1), and one claim of the acceptance, that no
model-free rule finds the state-announcing turns, was overturned by a later check (section 6.2). The authors
decided to release v3.0c as it is and to disclose the residue; nothing was rebuilt after these findings. The
residual cues are listed in section 6. After release r2 three further
limits were found and are documented here without any change to the data: a chain is a filtered subsequence
of a person's Wikidata statements, so a gold answers the history and not the person's record (section 4.1);
two of the 144 chains are characters of a novel, not persons (section 4.1); and some announcing lines have
text defects (section 6.8).

## 2. Motivation and intended use

WikiState measures **query-conditioned state validity** in long conversational memory. A history is a long
first-person chat log in which one attribute of the user (employer, position held, sports team, residence)
changes several times. The questions depend on a reference date ("How many times did I change my team as of
T?", "Which employer did I hold the longest as of T?"), so a value that was once correct is stale evidence
for one question and required evidence for another.

* Intended use: evaluating memory systems and long-context readers; analysing where an answer is lost
  (writing, retrieval, reading). `README.md`, section *How to evaluate a system on WikiState*,
  describes how to run and report such an evaluation.
* The three volumes hold the same kind of history at three lengths. The 42K and 104K volumes hold the same
  30 chains and the same 120 questions as a 30-history subset of the 14K volume (the core set, section 3.1),
  so they measure how the same questions fare as the history grows; at every length the announcing turns can
  also be located without the question (section 6.2).
* Not intended: learning anything about the real persons whose public role histories the chains come from
  (sections 4.1 and 9).

## 3. Composition

### 3.1 Volumes

| | 14K | 42K | 104K |
|---|---|---|---|
| Histories (chains) | 144 | 30 | 30 |
| States (one announcing session each) | 542 | 120 | 120 |
| States per chain, median (range) | 3 (3–8) | 3 (3–8) | 3 (3–8) |
| Questions | 576 | 120 | 120 |
| Sessions | 5,526 | 3,710 | 10,228 |
| Sessions per history, median (range) | 38 (35–52) | 124 (119–128) | 341 (334–346) |
| Turns | 27,630 | 18,550 | 51,140 |
| Tokens per history, median (range; `o200k_base`) | 10,058 (9,270–14,642) | 31,179.5 (30,489–31,822) | 85,148.5 (83,834–85,900) |
| Chains by attribute: employer / position / team / residence | 51 / 44 / 38 / 11 | 8 / 13 / 8 / 1 | 8 / 13 / 8 / 1 |
| Questions by attribute, same order | 204 / 176 / 152 / 44 | 32 / 52 / 32 / 4 | 32 / 52 / 32 / 4 |
| Years between first and last state, median (range) | 10.05 (1.7–89.2) | 10.0 (4.7–89.2) | 10.0 (4.7–89.2) |
| Years between first and last session, median | 12.3 | 12.4 | 12.9 |

* The labels 14K / 42K / 104K are historical (rendered characters divided by 3.7). Counted with
  `o200k_base` the histories are about 10K / 31K / 85K tokens. Each model's own token count differs again.
* Chains with 3 / 4 / 5 / 6 / 7 / 8 states: 86 / 33 / 9 / 8 / 5 / 3 on 14K; 17 / 5 / 2 / 4 / 1 / 1 on the
  long volumes. No chain returns to an earlier value, and no chain has more than eight states: both are
  rules of the construction (section 4.1), not properties of the persons' records.
* Every session has exactly five turns (user and assistant turns; every session has an assistant turn).
  Borrowed turns were cut at 400 characters and trimmed to the last full sentence; the longest turn in the
  package has 369 characters. Every turn is stored as the text of a Python dict literal
  `{'role': ..., 'content': ...}`.
* A history has 3 to 8 state-announcing sessions among 35 to 346 sessions. At 104K the value of a state lies
  within the first 400 characters of its session's text for 36 of the 120 states (the count of the check
  made for the memory-system runs; a recount from the package gives 36 when each turn is rendered with its
  role label and 37 when only the turn texts are joined). A system that cuts each retrieved session at 400
  characters cannot see the other 84 (83).
* At 104K every history is longer than 400,000 characters once rendered for a reader (median 443,294.5), so
  a reader with a 400,000-character input limit sees a cut history (section 7).
* The 14K volume has 576 questions, of which **only the 120 that belong to the 30 long-volume histories have
  been read by any model at 14K** on this release in the experiments of the paper. Of the other 456, 336 were
  read at 104K, in the long extension.
* **Names used by the paper.** The **core set** is the 30 histories that the three volumes share, at 14K, 42K
  and 104K, with the same 120 questions at each length; every result on the three volumes, at 14K too, uses
  these 120 questions. The **long extension** is the 84 further 104K histories (336 questions) that put 84 of
  the other 114 chains of the 14K volume into the filler of this release (section 3.6,
  `data/further_histories/`). The **held-out set** is the 30 held-out 104K histories (120 questions) on chains
  that are not among the 144, built after the reference design was frozen (section 3.7,
  `data/held_out_histories/`). Neither the long extension nor the held-out set is part of the three volumes;
  this datasheet also calls them the further histories and the held-out histories.

### 3.2 Questions

Four question types, one of each per history; the gold is computed from the chain by code.

| Type | Asks | 14K | 42K | 104K |
|---|---|---|---|---|
| `change_count` | how many times the value changed as of T | 144 | 30 | 30 |
| `count_before` | how many different values before T | 144 | 30 | 30 |
| `longest_tenure` | which value was held longest as of T | 144 | 30 | 30 |
| `first_vs_last` | the first value and the most recent one | 144 | 30 | 30 |

Formulas, prompts and conventions are in `wikistate/README.md`. How each reference date was drawn is in
`data/reference/questions_<V>.meta.json`.

### 3.3 Files

`data/eval/` holds what a system under test may read: sessions with dates and turns, and questions without
gold. `data/reference/` holds the chains (with the announcing sentence of each state), the index of the
announcing session, the golds and build metadata. A system under test must not read `data/reference/`, and it
must not read `outputs/` (section 3.5): the rows there carry the gold and a judge verdict for the 120 questions
of the core set at each length, and the ledgers hold states extracted from those histories. The same holds for
`data/further_histories/reference/`, for `data/held_out_histories/reference/` and for `outputs/held_out/`
(sections 3.6 and 3.7).

### 3.4 The evidence-only set (`data/evidence_only/`)

A second question set built from the same 144 chains: each item gives the reader only the dated announcing
lines of one chain (the "packet"), not a long history, and asks for the value on a date, the number of
changes as of a date, the number of distinct values before a date, or presupposes a stale value. It has
21,682 items in 13 design blocks plus 3,456 items of an ablation that re-asks the paired items in another
wording. The packets are the announcing lines of this release (checked at build time: every packet line of
the unmodified blocks is found in the announcing session of the shipped 14K corpus). Its question forms
differ from those of the three volumes, so the two sets cannot be paired question by question, and it is not
an upper bound for the long-volume questions. Fields and blocks: `data/evidence_only/README.md`, which also
says which items each figure of the paper uses (for example the 6,815 clean open items: 6,619 value and
count items without an exclusion flag plus 196 items of the primary premise set) and which items carry an
announcing line with a known text issue (section 6.8).

Not in this package: the open items built on 30 formerly held-out chains of an earlier rebuild (5,074 items;
those chains have no v3.0c volume), a scorer for the evidence-only set, and the hidden test set of the
evidence-only set (withheld: none of its items is shipped; 30 of its 156 chains are in this package as
histories, section 3.7). Figures of the paper that are computed on all open items (144 + 30 chains)
therefore cannot be recomputed from this package alone. The evidence packets of the hidden items on the 30
chains of section 3.7 are built from these chains' dated announcing lines, which now stand in the shipped
histories (the packets of the twin items rewrite those lines with invented values); results on any hidden
item of these 30 chains are therefore no longer hidden-test results; the other 126 chains and their items
stay withheld.

### 3.5 Ledgers and per-question outputs of the reported runs

The reported runs are the runs on this release whose ledgers and rows this package holds (this section and
section 3.7). Each run and its decision rules were written into the project log before the run; the paper
calls such rules pre-specified, and the departures from the log are listed in `docs/PAPER_DETAILS.md` (section
"Departures from the log"). The runs that the paper added after the first build of this package are listed in
`docs/PAPER_DETAILS.md` (section "Results added after the first package build"); of their per-question outputs
only those of GPT-5-mini on the held-out set are in this package
(`outputs/held_out_additions/readers/gpt5mini_full_history_104K_held_out.jsonl`, section 3.8), and the others
are not. Section 3.8 also lists the rows of the other reported runs that release r9 added: GPT-5-mini on the
complete history at 14K, 42K and 104K, Claude Sonnet 5 on the complete history at the three lengths, the seven
memory systems at 14K and 42K and the newest-value-only ledger (`outputs/core_additions/`).

`outputs/qvf/ledgers/<V>/<uid>.json` holds the ledger that the reference design wrote for each of the 30
histories of each volume in the reported runs: every extracted card with the label of its type audit
(1,615 / 4,946 / 14,657 cards at 14K / 42K / 104K, of which 1,318 / 4,226 / 12,292 were kept and shown to
the reader). `outputs/qvf/rows/qvf_<V>_run<k>.jsonl` holds the per-question rows of its two reads at each
length (six files of 120 rows: the reader's full output, the answer line, judge verdict and reason, token
counts, cost, latency, and two hashes of the reader input); they give 115 and 113, 99 and 98, 81 and 81
correct answers of 120 at 14K, 42K and 104K, the numbers of section 7.1. The field `protocol_deviation` is
true when the reader's output has no line that starts with `ANSWER:`; its last non-empty line was then taken
as the answer (1 and 0, 2 and 2, 4 and 4 rows of the two reads at 14K, 42K and 104K).

`outputs/readers/` holds the rows of the plain-prompt lines of section 7.1 that use Claude Haiku 4.5:
`haiku_full_history_<V>.jsonl` (the full history, at 104K cut to its last 400,000 characters; 54, 20 and 9 correct answers of 120 at 14K, 42K and 104K)
and `question_blind_rule<k>_104K.jsonl` (the three question-blind rules of section 6.3 at 104K, in the order
given there; 50, 50 and 53 correct). `question_blind_rule1_104K.jsonl` and `question_blind_rule2_104K.jsonl`
are the paper's rule A in its two forms (ranked, and as a threshold; section 6.2), and
`question_blind_rule3_104K.jsonl` is its rule B (the rule on first person and proper names ranked by topic incoherence, third row of the table in section 6.2). `outputs/systems/` holds the rows of the thirteen systems
of section 7.2 at 104K, one file of 120 rows per run and reading in `first_run/` and `rerun/`; its folders
`inputs/`, `stores/` and `audit/` are described in section 7.4. `first_run/` has 31 files: the
as-configured reading of all thirteen systems, the uncut reading of the seven systems that return whole
sessions, and the neutral-prompt reading of eleven. Twelve systems were re-read under that prompt; the
first-run rows of Engram under it are left out of this package, because one answer in that file holds a
personal-name-like string produced by the system's model: a placeholder name that it gave the user. Its
rerun rows under the same prompt, which give the number in the table of section 7.2, are shipped. `rerun/` has the 17 files of the seven systems with a
fixed adapter (section 7.3): the main reading of seven, the as-configured reading of three, the
neutral-prompt reading of six, and the unfixed ranking of the A-TMA-style system on its rewritten store. The
table of section 7.2 is built from the rerun files of these seven systems and the first-run files of the
other six. `outputs/index.json` lists the 54 files with system, run, reading and the number of correct
answers; in the rows of the thirteen systems the field `pilot` marks the 20 questions that were run first
(section 7.2).

These files are the ledgers and rows as recorded by the runs, with the following changes and no other edit. Identifiers
follow the rule of the corpus (no Wikidata item id in any field, in free text or in a file name). From every
ledger two fields were dropped (`derived_from`, a local folder name, and `src_sha256`, a hash of that
folder). From every row of the reference design ten fields were dropped: two clock times (`started`,
`ended`), two names of local files (`data_file`, `questions_file`), five labels of the authors' run scripts
(`arm`, `qset`, `line`, `version`, `context_note`) and a character count (`input_chars`); from the rows of
`outputs/readers/` eleven fields: nine of these ten (those rows never had `context_note`) and two more
labels (`reader_call`, `context_kind`). The rows of `outputs/systems/` are a selection of the recorded
fields under the field names of the other rows: question, gold, system, answer, reader error, the number and
total length of the retrieved items, token counts, cost, latency, judge verdict and reason. The round and
tool counts of the file agent are in its rerun file only; the first run did not record them. A field that
repeats the answer (`raw_trace`) was left out there. Clock times, file names, hashes, labels of the run
scripts and labels that are not in English are not included; the items each reader read are shipped separately
(`outputs/systems/inputs/`, section 7.4); for the first run the
judge record of each question, which was stored in a file of its own, was merged into its row. No kept value
was changed; `run`, `reading`, `pilot` and `items_of_reading` are written from the corresponding labels of
the run scripts. `items_of_reading` is in the neutral-prompt files of both runs and says which retrieved
items the reader read there (`uncut` or `as_configured`). A ledger and a row are model output. A ledger card
quotes a span of a session turn, and a reader trace or an answer may repeat text of the history. `python -m
qvf_reference verify` rebuilds the reader input of every row of the reference design from the ledgers and
the histories and compares it with the hashes in the rows (720 of 720 equal);
`tests/test_outputs_baselines.py` recounts the correct answers of the other 54 files against
`outputs/index.json` and against the tables of sections 7.1 to 7.3.

The ledgers and rows of the paper's main comparison on the held-out set are in a folder of
their own, `outputs/held_out/` (30 ledgers and 3 row files); section 3.7 describes them.

### 3.6 Further histories at 104K (`data/further_histories/`)

Beside the three volumes the package holds the long extension of the paper: 104K histories for 84 further
chains of the 14K volume, so that 114 of the 144 chains have a history of this length (456 questions). **They
are not part of the three volumes**: they exist at this length only, no memory system other than BM25 and
txtai (section 3.8) was run on them, and section 7 reports nothing on them. The paper uses them to repeat the
comparison of the reference design with plain reading on other histories, and reports a few further runs on
them ("What was run on them", below).

| | Further histories | 104K volume (section 3.1) |
|---|---|---|
| Histories (chains) | 84, in three files of 28 | 30 |
| States | 311 | 120 |
| Questions | 336 | 120 |
| Sessions | 28,778 | 10,228 |
| Sessions per history, median (range) | 343 (337–348) | 341 (334–346) |
| Turns | 143,890 | 51,140 |
| Tokens per history, median (range; `o200k_base`) | 85,545.5 (84,730–86,317) | 85,148.5 (83,834–85,900) |
| Chains by attribute: employer / position / team / residence | 36 / 19 / 19 / 10 | 8 / 13 / 8 / 1 |

The further histories have 28,778 sessions and 7,188,203 tokens in all; chains with 3 states: 51
of 84.

* *Which chains.* The 84 are the chains of the 14K volume that had not been in any long volume when these
  histories were built: 30 are in the long volumes of this release and 30 had been in a long volume of the
  development phase. They are not a random draw.
* *Questions and golds.* The 336 questions are the rows of the 14K question set for these chains, text and gold
  unchanged; the chains are those of the 14K volume (`tests/test_further_histories.py`).
* *Construction.* The generator of the release was called unchanged on these chains on 2026-10-02 and
  2026-10-03 (no model call), with the filler pool of the release: of the 9,772 pool sessions used as filler,
  9,728 are also used in the 104K volume (counted on the builder's record of the pool, which is not in this
  package; one pool session can carry other inserted lines or moved sentences from one use to the next). Each of
  the three files was built like a volume of its own: no filler session is used twice within a file. The cleaning
  rules of v3.0c were applied mechanically. The announcing sessions are those of the 14K volume for these chains,
  turn for turn (311 of 311; `tests/test_further_histories.py`).
* *One more cleaning step, not applied to the volumes.* In 17 of the 84 histories (15 employer
  chains, 2 residence chains) 31 sentences in 20 filler sessions were removed, two of
  them rewritten (18 of the user, 13 echoes of the assistant; 2,799 characters): sentences
  in which the user calls a named organisation, an own company or a place the own employer or home although it
  is not on the chain. Candidates were picked by trigger words and read by a language model (an assistant of the
  authors), not by a person. This kind of sentence had been found in wrong answers of the reference design on
  the release, so the step may favour the reference design. It is a lower bound: statements without a name stay,
  as they do in the volumes. Announcing sessions, companion sessions, hard-negative lines and questions were not
  touched; `data/further_histories/reference/facts.json` lists the 17 histories.
* *Not held out.* The reference design had read these chains at the shortest length while it was tuned, and the
  filler is that of the release. No reader, no run of the reference design and no judge had read these 104K
  histories before the runs that the paper reports on them.
* *Not comparable with the 104K volume.* The mix of attributes differs (table above), and so does the share of
  questions whose gold is the first value (78 of the 84 longest-tenure golds; 24 of 30 in the 104K volume).
* *Not audited.* The audits of section 6.4 were not made for these histories. The keyword scan of section 9
  finds first-person statements of the borrowed speakers on health in 84 and on religion in 82 of
  the 84 histories; this filler is not filtered, as in the volumes.
* *Two chains are characters of a novel* (`wikiP551004`, `wikiP551005`; section 4.1); both are among the 84.
* *What was run on them.* The reference design and variants of it, plain reading by Claude Haiku 4.5 and by
  GPT-5-mini, and one question-blind rule (the paper; its numbers are not repeated here). The rows of these runs
  are in `outputs/further_histories/` (section 3.8); the ledgers are not in this package.
* *Files.* `data/further_histories/reference/` (with chains, `chain_index` and golds) and `data/further_histories/eval/`
  (without them) have the form of `data/reference/` and `data/eval/`; a system under test reads `eval/` only.
  `wikistate.loader.load_corpus(path=...)`, `load_questions(path=...)` and `check_golds` read them.

### 3.7 Held-out histories at 104K (`data/held_out_histories/`, `outputs/held_out/`)

The package holds the held-out set of the paper, 104K histories for 30 state chains that are in no other part
of it: they are not among the 144 chains of the 14K volume, so they are in no volume and not among the further
histories of section 3.6. **They are not part of the three volumes**: they exist at this length only, no
memory system other than BM25 and txtai (section 3.8) was run on them, and section 7 reports nothing on them.
The paper's main comparison on them is the reference design against plain reading ("What the paper reports",
below), and `outputs/held_out/` holds the ledgers and per-question outputs of that comparison. The paper also
reports later runs on them; their per-question outputs are not in this package, apart from those of GPT-5-mini
(section 3.8; `docs/PAPER_DETAILS.md`, section "Results added after the first package build"). Rows of
question-blind rule 3, BM25 and txtai on these histories, run on 2026-12-17, are in
`outputs/held_out_additions/` (section 3.8). "Held out" is said of the chains only ("What is and is not held
out", below).

| | Held-out histories | 104K volume (section 3.1) |
|---|---|---|
| Histories (chains) | 30, in one file | 30 |
| States | 150 | 120 |
| Chains with 3 / 4 / 5 / 6 / 7 / 8 states | 6 / 11 / 2 / 4 / 2 / 5 | 17 / 5 / 2 / 4 / 1 / 1 |
| Questions | 120 | 120 |
| Sessions | 10,213 | 10,228 |
| Sessions per history, median (range) | 340.5 (334–348) | 341 (334–346) |
| Turns | 51,065 | 51,140 |
| Tokens per history, median (range; `o200k_base`) | 85,427.5 (83,785–86,185) | 85,148.5 (83,834–85,900) |
| Chains by attribute: employer / position / team / residence | 8 / 13 / 8 / 1 | 8 / 13 / 8 / 1 |
| Years between first and last state, median (range) | 13.0 (3.0–48.6) | 10.0 (4.7–89.2) |

The held-out histories have 2,555,023 tokens in all. State years run from 1485 to 2020; 61 of the 150 states
are before 1900 (12 of the 30 histories; 31 of 120 and 7 of 30 in the 104K volume).

* *Which chains.* The evidence-only set (section 3.4) has a hidden test set on 156 chains that are not among the
  144 chains of this release; its items are withheld. The 30 chains are a draw from those 156. The other 126
  chains and every item of that test set are still not in this package. With this folder the states of the 30
  chains are public.
* *The draw.* It was fixed before any model read a history of this set. Of the 156 chains, 69 had been used in
  another experiment of the authors and 1 keeps a real surname in an announcing line. The chains of each attribute
  among the remaining 86 (33 / 15 / 21 / 17 employer / position / team / residence chains) were put in the order of
  a hash of their identifier, and the first 8 / 13 / 8 / 1 were taken, the attribute mix of the 104K volume. Two
  employer chains (sixth and seventh of their order) could not be built, because one of their lines holds both
  kinds of quotation mark and cannot be stored in the storage form of a turn; the ninth and the tenth took their
  place.
* *Lines, questions and golds.* The announcing and companion lines are those of the hidden test set, as fixed on
  2026-09-28: rendered by the model and prompt of section 4.3 (the model was given the subject's name), with names
  replaced by pseudonyms under the rule of the release. They stand in the histories byte for byte (600 of 600
  lines). The question generator of the release wrote four questions per chain, one of each type, and the golds are
  computed by code (`tests/test_held_out_histories.py` recomputes the 120). No chain returns to an earlier value
  and none has more than eight states. How the chains of the hidden test set were collected is not described in
  this package, and the counts of sections 4.1, 4.2, 6.6 and 6.8 (statements left out by the chain rules, the
  selection probe, golds that depend on a synthetic day, text issues of announcing lines) were not made for them.
  47 of the 150 states (42 year, 5 month), in 15 of the 30 chains, carry a synthetic day; they are listed in
  `data/held_out_histories/reference/facts.json`.
* *Construction.* The generator of the release was called unchanged on 2026-10-13 with a seed of its own (no
  model call), with the filler pool and the cleaning rules of v3.0c. The cleaning step that was applied to the
  further histories only (section 3.6) was not applied; the volumes do not have it either. The generator embedded
  the lines in a run that held the 144 chains and the 30 drawn chains together. Per-session build records are not
  shipped.
* *What is and is not held out.* Held out are the chains: the 156 chains were not used to develop the reference
  design or to write the cleaning rules, and none of them is in a volume. Before this run the 30 drawn chains had
  been read only as evidence packets of the hidden test set of the evidence-only set (the dated announcing lines of
  a chain, without any filler): on 2026-09-28 by the reference design and by five plain readers (Claude Haiku 4.5,
  Claude Sonnet 5, Claude Opus 5, GPT-4.1, GPT-4o-mini), and on 2026-09-29 by the same five readers with a neutral
  prompt, three of them also with a step-by-step prompt, on 22 of the 30 chains. The code and prompts of the
  six steps of the reference design were fixed before 2026-09-28 and were not changed after it. Not held out is everything else: the filler
  comes from the filler pool of the release
  (8,794 of the 9,149 pool sessions used as filler are also used in the 104K volume; counted on the builder's
  record of the pool, which is not in this package), and the generator, the cleaning rules, the question generator,
  the way the histories were read and the judge are those of the release. This is a test on held-out chains, not on
  a held-out dataset.
* *What differs from the 104K volume.*
  * More states: 150 against 120, in longer chains (table above).
  * Other values: 46 of the 65 values of the 13 position chains have no capital letter (1 of 60 in the 104K
    volume), and a value has 2 words at the median against 5 (the word count was made after the result was known).
    Fewer announcing lines therefore introduce a new proper name: the four rules of section 6.2 keep
    69.3 / 55.3 / 72.0 / 80.7% of the announcing turns here against 99.2 / 94.2 / 97.5 / 73.3% in the 104K
    volume (the builder's acceptance record; not recounted for this datasheet).
  * A filler session can stand in two histories: 464 of the 9,149 pool sessions used as filler stand in two of the
    30 histories (none in three, none twice within a history); in the 104K volume and in each file of the further
    histories none does. Once the host sessions of this build were set aside, the pool was too small for 30 more
    histories of this length without repeats. By the text of the five turns, 14 of the 10,049 distinct sessions
    that announce no state stand in two histories (one pool session can carry other inserted lines or moved
    sentences from one use to the next; `tests/test_held_out_histories.py`).
  * A filler session can be a host session of a volume: 324 of the 9,149 pool sessions used as filler are
    sessions that host a line in the 14K volume or in the formerly held-out volume of the development phase
    (274 in the 14K volume, 50 in the formerly held-out volume, none in both); the generator did not
    withdraw the host sessions of the 14K volume and of the formerly held-out volume from its filler pool.
  * The gate of the acceptance of a long volume on repeated sessions therefore fails for this set in both of these
    parts, and the set was not rebuilt: a history is stored and read by itself, so a repeated session never enters
    one request. The `v30_build` note of every entry is the generator's lineage note, the same as in the volumes;
    its words "each used once globally" and "de-duplicated" describe the volumes, not this set (counted by pool
    session, 464 sessions stand in two histories; counted by the text of their turns, 14).
  * Host sessions: a session that hosts an announcing or a companion line of this set can be a filler session of a
    volume of this release (429 of the 600 host sessions) or a host session of the 14K volume or of the formerly
    held-out volume of the development phase (171).
  * Hard negatives: their values and lines come from the other chains of the build run, the 144 chains and the
    other drawn chains. No value or line of a chain of the hidden test set outside the 30 is used.
  * Announcing lines from a later run: the announcing lines of this set were rendered with the same model, prompt
    and checks as those of the volumes (section 4.3), but in a later run, on 2026-09-28, and their processing differs: the lines of the
    volumes were rendered for the development versions of the dataset and passed through those versions before
    the rebuild rounds of section 4, while these lines went from the rendering straight into the rule step of v3.0
    (openers, punctuation, pseudonyms). They use same-day wording more often. By one rule applied to both sets (a
    line counts if it holds "today", "tonight", "this morning", "this afternoon" or "this evening" as words, in
    any case), 109 of the 150 announcing lines here count, against 57 of the 120 announcing lines of the 104K
    volume (259 of the 542 of the 144 chains). This is a further reason why the accuracies are not comparable.
* *What the paper reports.* The main comparison, pre-specified: the rule, the draw and the settings were
  written down before any model read these histories. At 104K, the reference design against Claude Haiku 4.5
  on the full history (cut to its last 400,000 characters; all 150 announcing sentences are inside the cut),
  reader settings and judge (Claude Opus 5) as in section 7.1. The reference design has 97 and 96 correct
  answers of 120 in two reads of one ledger per history on the same day (80.8% and 80.0%); Claude Haiku 4.5
  has 11 of 120 in one read (9.2%). The first read is 71.7 points above plain reading: 88 questions are
  answered correctly only by the reference design and 2 only by plain reading (exact McNemar p = 6.6e-24; 95%
  interval clustered by history [60.0, 81.7], the authors' computation). Under the rule written down before
  the run (a difference above 8.3 points with p < 0.05) the verdict is **confirmed**. Limits of this
  comparison: one written ledger per history, one plain read, one judge, one length, one reader model, 30
  chains. A trial on five of the histories (20 questions) was run first; its rows are not results and are not
  shipped, and all 120 questions were read again in the run reported here. The ledgers of those five histories
  were written during the trial and used unchanged in the reported run; they are among the 30 shipped ledgers.
  The paper also reports later runs on these histories: three more reads of the reference design (79.2% and
  78.3% two days later, 80.8% four days later), two single changes to it, GPT-5-mini with reasoning on the
  complete history, and a slot index written by a single-prompt extractor of the authors
  (`docs/PAPER_DETAILS.md`, section "Results added after the first package build"); their per-question outputs
  are not in this package, apart from those of GPT-5-mini
  (`outputs/held_out_additions/readers/gpt5mini_full_history_104K_held_out.jsonl`, section 3.8).
* *Not comparable with the 104K volume.* The accuracies on these histories (80.8% and 9.2%) and on the 104K volume
  (67.5% and 7.5%) are not two measurements of one quantity: the chains and their lines differ as listed above.
* *Not audited.* The audits of section 6.4 were not made for these histories. The keyword scan of section 9 finds
  first-person statements of the borrowed speakers on health in 30 and on religion in 25 of the 30 histories;
  this filler is not filtered, as in the volumes.
* *Subjects.* The 30 chains are role histories of 30 subjects of Wikidata statements. Whether each is a real person,
  a public figure, alive, or a character of a work of fiction was not examined (section 9).
* *Two ideographs.* One announcing line (`wikiP39910`, state 3) holds two CJK ideographs, written by the rendering
  model outside the announcing sentence (section 6.7).
* *Outputs.* `outputs/held_out/qvf/ledgers/<uid>.json` holds the ledger of the reference design for each of the 30
  histories (14,685 cards with the label of their type audit, 12,457 of them kept and shown to the reader),
  `outputs/held_out/qvf/rows/qvf_104K_held_out_run<k>.jsonl` the per-question rows of its two reads, and
  `outputs/held_out/readers/haiku_full_history_104K_held_out.jsonl` those of Claude Haiku 4.5 on the full history
  (three files of 120 rows). They have the form of the files of section 3.5: identifiers under the rule of the
  corpus and the same fields dropped. One value was rewritten: the field `set`, which held an internal label of
  the run, says `104K_held_out`. `protocol_deviation` is true in 6 and 4 rows of the two reads. `outputs/index.json`
  lists the three row files under `held_out_histories`. `tests/test_held_out_histories.py` rebuilds the reader input
  of the 240 rows of the reference design from the ledgers and the histories and compares it with the hashes in the
  rows (240 of 240 equal) and recounts the correct answers; `python -m qvf_reference verify` covers the three
  volumes only. What section 3.5 says of quoted text, and what section 9 says of the ledgers, holds for these files.
* *Files.* `data/held_out_histories/reference/` (with chains, `chain_index` and golds) and
  `data/held_out_histories/eval/` (without them) have the form of `data/reference/` and `data/eval/`; a system
  under test reads `eval/` only, and it must not read `outputs/held_out/`. `wikistate.loader.load_corpus(path=...)`,
  `load_questions(path=...)` and `check_golds` read them, and `python -m wikistate.eval_wikistate --questions
  data/held_out_histories/reference/questions_104K_held_out.jsonl --pred <rows> --judge archived` scores a row file.

### 3.8 Files added after the reported runs (value-on-date questions, reference rows, subset, analyses)

The files of this section were added by a later build (`CHANGELOG.md`). Their runs were made on 2026-12-17
with the readers and the judge of the paper (Claude Haiku 4.5 as the reader unless stated, temperature 0;
Claude Opus 5 as the judge with the prompt of `docs/judge_prompt.md`), each under a design written before the
paid calls ("pre-specified": the claim, the rule and the expected ranges were fixed before any answer was
read). Every row file has the form of the files of section 3.5: release identifiers, no internal run label, no
clock time, no local file name. `outputs/index_additions.json` lists the row files with the line of
`RESULTS.md` of each, and the other added files.

**Value-on-date questions** (`data/value_on_date/`, `outputs/value_on_date/rows/`). The value-on-date
questions ask "What <slot> did I have on <date>?" with one question per state of the chain: 120 on the core
set and 150 on the held-out set (`data/value_on_date/`). The comparison of the reference design with plain
reading on them was pre-specified: on the core set at 104K, 109 of 120 (90.8%) against 17 (14.2%), a
difference of +76.7 points (95% interval by history 68.8 to 83.8; exact sign-flip test by history p = 3.7e-9);
on the held-out set, 140 of 150 (93.3%) against 26 (17.3%), +76.0 points (69.2 to 83.0; p = 1.9e-9). Both were
confirmed (the rule written before the run: more than 8.3 points and p < 0.05). Plain reading of the same 120
questions on the core set scores 52.5% at 14K and 30.0% at 42K, and question-blind rule 3 scores 49.2% at 104K
(descriptive). The core-set questions are the items of the evidence-only set of block `A_base_P1` at positions
`MID_FIRST`, `MID_INNER` and `POST` on the 30 chains of the core set, with two mechanical replacements of the
wording (`data/value_on_date/README.md`); the held-out questions are rendered with the same template from the
items of the hidden test set of the evidence-only set on the 30 held-out chains, whose states are public with
the held-out histories (section 3.7). Golds were recomputed by code from the chains (0 mismatches). The seven
row files hold the reference design (one read on each set; the judge reads its answer line), Claude Haiku 4.5
on the full history (core set at 14K, 42K and 104K, held-out set) and question-blind rule 3 (core set, 104K);
an answer "not stated" counts as wrong. Fields that a whole file held only as null were left out
(`reader_attempts` of the two files of the reference design, `sessions_kept` and `sessions_total` of the four
plain-reading files). The deterministic scorer has a rule for this type (`wikistate/README.md`): on the
evaluation half, on which it was not written, it agrees with the archived judge on 445 of 447 rows (1 false
accept, 1 false reject).

**Reference lines on the value-on-date questions** (`outputs/value_on_date/reference_lines/`). Three lines
were run later on 2026-12-17 under a design written before the run that reports them as descriptive, with no
verdict: BM25 (ten whole sessions given to Claude Haiku 4.5 with a chat prompt and an output cap of 300
tokens, as for the memory systems) on the core set and the held-out set, and question-blind rule 3 (neutral
prompt, output cap 800) on the held-out set. An answer that declines counts as wrong (field `correct_main`;
field `abstention`); on these rows the judge's verdict alone gives the same counts. Results (95% intervals by
history in `RESULTS.md`): BM25 0 of 120 (0.0%) on the core set and 0 of 150 (0.0%) on the held-out set;
question-blind rule 3 69 of 150 (46.0%) on the held-out set, against 59 of 120 (49.2%) on the core set. On the
same 150 held-out questions the reference design answers 140, 47.3 points more than rule 3 (95% interval by
history in the run record 37.2 to 56.9; 73 questions right only for the reference design, 2 only for rule 3).
The BM25 reader mostly says that it has no information for the date (110 of 120 and 113 of 150 answers): the
ten sessions held the announcement of the gold value for 7 of the 120 and 8 of the 150 questions. This is a
reading of BM25 run the way the package runs the memory systems, not its ceiling. The lines differ in prompt
and output cap, the judge is a model, and these differences are not a new comparison of methods. The
deterministic scorer gives the archived judge's verdict on all 420 rows (rows it was not written on). The rows
read in the trial of the run (16, 29 and 29) are kept (field `read_in_the_trial`); the field `qset` of the run
records is the field `set`.

**Reference rows on the long extension** (`outputs/further_histories/`, 336 rows per file). The two reads of
the reference design (2026-10-03), Claude Haiku 4.5 on the full history and question-blind rule 3 (2026-10-06)
and GPT-5-mini on the complete history (2026-10-06; default reasoning, at most 8,000 output tokens; the cap is
in its field `reader_params`) were converted from the run records with the rules of section 3.5; BM25 and
txtai (ten whole sessions given to Claude Haiku 4.5 with a chat prompt and an output cap of 300 tokens, as in
section 7.2) were run on 2026-12-17. Two differences of fields: in the two files of the reference design 113
and 114 rows have the 33 fields of the held-out rows and the others 30, because a row whose verdict came from
the judge's cache has no `judge_api_calls`, `judge_cache_read_tokens` and `judge_cache_write_tokens` (as in 8
rows of the second held-out read); the GPT-5-mini file has six fields of its own (`model_returned`,
`reader_params`, `truncation`, `answer_empty`, `usage_cached_tokens`, `usage_reasoning_tokens`) and lacks nine
fields of the Claude reader rows (`reader_max_tokens`, `sessions_kept`, `sessions_total`, `spans_in_context`,
`spans_total`, `tail_guard`, `truncated_by_tail_guard`, `usage_cache_read_tokens`,
`usage_cache_write_tokens`), which its run did not record. The long extension holds the development chains of
the reference design; these are not held-out results, and the reads were made on other days than those of the
core set.

**Further rows on the held-out set** (`outputs/held_out_additions/`, 120 rows per file): question-blind rule
3, BM25 and txtai, run on 2026-12-17. With the 2026-12-17 rows of the long extension they make a pre-specified
comparison on all 576 questions at 104K: the reference design (first read) above BM25 and txtai on the
held-out set, on the long extension and on all 576 questions (6 comparisons), and rule 3 above BM25 on the
held-out set and on all 576 questions; all eight were confirmed (difference above the noise band of the set
and p < 0.0167 by a sign-flip test over histories). On all 576 questions: reference design 425 (73.8%), rule 3
228 (39.6%), Claude Haiku 4.5 on the full history 40 (6.9%), BM25 24 (4.2%), txtai 18 (3.1%). In that design
an answer of the two count types that says it has no information counts as wrong even when the judge accepted
it (the field `correct_main`; the field `abstention` marks such answers); `RESULTS.md` counts the judge's
verdict, so its BM25 and txtai lines are a few answers higher (BM25 on the long extension: 20 judged correct,
16 under that reading). The 20 rows of each file that were read in the trial of the run were kept in the
result, as the design allowed (field `read_in_the_trial`).

**Rows of reported runs, added by release r9** (`outputs/core_additions/`, and
`outputs/held_out_additions/readers/gpt5mini_full_history_104K_held_out.jsonl`; 120 rows per file). These are
not new runs: they are the per-question rows of runs that the paper reports and that the earlier builds did
not ship, converted from the authors' run records with the conversion code of the earlier builds (the
GPT-5-mini rows with the field list of the GPT-5-mini file of the long extension, the system rows with the
export that wrote the 104K system rows of section 3.5, the ledger variant with the field list of the rows of
the reference design): question ids, uids, questions and golds equal those of the package, no internal run
label, no clock time, no local file name, and the number of correct answers by the archived judge equals the
number printed in the paper. (1) GPT-5-mini on the complete history (default reasoning, at most 8,000 output
tokens; read on 2026-10-01) on the core set: 105/120 (87.5%) at 14K, 95/120 (79.2%) at 42K and 77/120 (64.2%)
at 104K; on the held-out set (read on 2026-10-15; `docs/PAPER_DETAILS.md`, *Results added after the first
package build*): 59/120 (49.2%). With the GPT-5-mini rows of the long extension they give a line of all 576
questions at 104K in `RESULTS.md`: 345/576 (59.9%). (2) The seven memory systems that the paper ran at 14K and
42K (read on 2026-10-09), each in its main reading, as at 104K (Timeline, HippoRAG 2 and A-MEM from the first
run; Letta-FS-style, A-TMA-style, Mem0 and BM25 from the rerun with the fixed adapters; field `pilot` marks
the 20 rows of the trial batch): from 15/120 (12.5%; Mem0) to 61/120 (50.8%; Timeline in the style of TReMu)
at 14K and from 6/120 (5.0%; Mem0) to 55/120 (45.8%; Timeline in the style of TReMu) at 42K; their reader
inputs and stores are not shipped. (3) The variant of the reference design whose ledger keeps only the newest
value per slot (the change 'newest value only' among the paper's single changes to the reference design,
`docs/PAPER_DETAILS.md`, Appendix D; read on 2026-10-02; field `run` is the round): 10/120 (8.3%) in round 1
and 6/120 (5.0%) in round 2; its ledgers are not shipped, and its rows lack the field `stub`. (4) Claude
Sonnet 5 on the complete history with the plain prompt on the core set (the line "uncut" of the table of
section 7.1; read on 2026-10-01): 91/120 (75.8%) at 14K, 78/120 (65.0%) at 42K and 54/120 (45.0%) at 104K. As
the rows show it: field `truncation` is "none" and `context_chars` is the length of the whole history (the
same text, by `context_sha1`, as the GPT-5-mini rows of the same question); `reader_max_tokens` is 800;
`reader_params` is extended thinking disabled and no temperature sent (`{"thinking": {"type": "disabled"},
"temperature": null}`), and every answer is a single text block (`response_block_types`); 1, 15 and 23 answers
stopped at the output limit (`stop_reason` "max_tokens") at 14K, 42K and 104K. These rows come from another
runner and have a field list of their own: they keep the answer, the verdict fields (`judge_correct`,
`judge_reason`, `judge_fallback`, and `judge_correct_strict`, which is `judge_correct` and not `refusal`; no
answer was a refusal) and the reader's own fields `model_returned`, `reader_params`, `truncation`,
`answer_empty`, `refusal` and `response_block_types`; the history's length and hash, the prices paid and the
number of judge calls are under the names of the other rows (`context_chars`, `context_sha1`,
`reader_paid_usd`, `judge_paid_usd`, `judge_api_calls`); they have no `input_sha1`, `raw_trace`,
`judged_text_kind` or `judge_cached`, which the run did not record. The judge read the whole answer. The
GPT-5-mini files of the core set, the Claude Sonnet 5 files and the two files of the newest-value-only ledger
each merge the trial batch of the run (20 questions) with the remaining 100 questions, and carry no field that
marks the trial rows. Still not shipped: the rows of Claude Sonnet 5 on the history cut like Haiku's and with
the output limit of 4,000 tokens (section 7.1), of the second judge, of the reader given only the announcing
sessions, and of the other readers that the paper reports.

**Recent-dates subset** (`data/reference/recent_subset_104K.json`). Nearly a quarter of the sessions at 104K
(11,700 of 49,219, 23.8%) are dated before 1900, all of them in 35 of the 144 histories. The subset lists the
64 histories in which every session is dated on or after 1990-01-01 (core set 12, long extension 44, held-out
set 8; 256 questions, 64 of each type); the file also gives the counts for the cut-offs 1970-01-01 (92
histories) and 2000-01-01 (48). It was defined after the reported runs, from session dates only, and it
changes the mix of slots (34 employer, 25 team, 4 position and 1 residence history, against 18, 10, 41 and 11
in the other 80; 41 of the 45 position histories are outside it). `RESULTS.md` gives the lines of all 576
questions on it and on the other 80 histories; these numbers are descriptive. A difference between the two
groups is mostly a difference of slots, not of dates: for example GPT-5-mini on the complete history answers
about as well on employer histories in both groups.

**Hard negatives against length** (`outputs/analyses/hard_negatives/`). The 104K histories of the core set
carry 2,403 logged hard-negative lines (statements about other people's or earlier changes of the same
attribute), about 80 per history against 20 at 14K. On one day Claude Haiku 4.5 read the 120 questions on the
histories unchanged (11 correct, 9.2%), with all hard-negative lines removed (19, 15.8%) and with only the
lines that the long-volume build added for density removed, which leaves the count of the 14K history (19,
15.8%); the 400,000-character window kept every announcing line in all three. Pre-specified claim: with the
count held at the 14K level, at least half of the drop from 14K (45.0%, the read of section 3.5) to 104K
remains. Confirmed: 81.4% remains (95% interval by history 64.1% to 103.3%). The two single differences (+6.7
points each) are not decidable (sign-flip p = 0.136 and 0.154). `removed_lines.jsonl` says where each removed
line stands in `data/reference/corpus_104K.json` (history, session, turn, character offset, length, sha1 of
the line; the offset was found by the sha1 and checked), so the two edited corpora can be rebuilt; they are
not shipped. In 59 rows the verdict was taken from the judge's cache of the trial (the reader's answer was the
same); those rows lack the judge's call counts.

**Model-assisted check of the store audit** (`outputs/systems/audit/model_assisted_check_240.jsonl`). The
store audit of section 7.4 decides by string matching whether each value a wrong answer needed, with its year,
reached the reader. Claude Opus 5 read the reader input of 240 wrong answers sampled by layer (system and
step) and said for each needed value whether it, its year, and the asking person are there, allowing other
wording. This is a model-assisted check, not a human check. Pre-specified claims: (1) most wrong answers that
the audit can place were lost before the reader, and (2) the audit's verdict 'lost before the reader' stands
under the check. Both were confirmed: the verdict stood in 237 of 240 (weighted by layer 99.7%), and after the
correction 88.2% of the placeable wrong answers (1,055 of 1,196) were lost before the reader. The three
overturned verdicts are all in the writing layer of the Timeline system, whose memory lines restate a position
in other words. The pre-specified interval method (Jeffreys by layer) gives intervals that lie below the point
estimates when every layer stands in full (95.1% to 98.9%; 83.8% to 87.4%); the unweighted share is 98.75%
(Wilson interval 96.4% to 99.6%). The rows keep the model's reply (`text`, `parsed`) and its decision; the
provider's request id and the clock times were not copied.


### 3.9 Wikidata links of the values (`data/reference/wikidata_links.jsonl`)

This file was added by a later build (`CHANGELOG.md`). It has one line per chain: 174 lines, for the 144
chains of the volumes and the long extension and the 30 held-out chains of section 3.7. Per chain it gives the
property IRI (`wdt:P108`, `wdt:P39`, `wdt:P54` or `wdt:P551`, written in full), the window in which the online
interface was read (2026-08-07 to 2026-08-10 for the 144 chains, 2026-09-02 to 2026-09-04 for the held-out
chains, UTC+10) and what is known of the kind of subject: `character_of_a_novel` for `wikiP551004` and
`wikiP551005` (section 4.1), `not_checked_one_by_one` for the other 142 chains, and `not_checked` for the 30
held-out chains, whose subjects were not checked for being real persons (section 9). Per state (692) it gives
the value and the start date as in the package, the precision of the start in Wikidata (day 414, month 39,
year 239) with a flag for a synthetic day (the states listed in `data/reference/chain_date_precision.json` and
in `data/held_out_histories/reference/facts.json`), and the IRI of the Wikidata item of the value (511
distinct items: 398 in the 144 chains, 115 in the held-out chains).

**How the items were found.** The collection kept, for each statement of a chain's subject, the item of the
value, its label and the start and end; the package keeps the label. Each state of the package was matched to
the collection record of its chain by the label and the start: 414 states by the exact start date, 278 by the
same year or month (the states whose day is synthetic), 0 by the label alone; no label stands for two items
within a record. The reading window is taken from the modification times of the collection files, since the
collection recorded no time of reading. The values were read through the public Wikidata API
(`Special:EntityData`); no dump was used. Statement ids and revision ids were not recorded.

**What the file holds and does not hold.** No Wikidata item of a person, no statement id (a statement id
begins with the item id of its subject) and no name of a person. When the file was built it was checked
against the collection records, which hold the item ids of the 174 subjects and are not in this package: none
of these ids stands in the file and none of them is also the item of a value, and every item token in the file
stands in a `value_item` field. `tests/test_wikidata_links.py` recounts the figures of this section from the
shipped files and checks the values and dates against the chains of the package. What the file changes for
re-identification is said in section 9 and in `README.md`, *Wikidata links of the values*.

### 3.10 Clean variant of the core set (`data/clean_variant/`, `outputs/clean_variant/rows/`)

This variant was added by a later build (`CHANGELOG.md`). It is a variant of the 30 histories of the core set
at 104K, not the primary set: the results of section 7 and of the paper are on the core set as shipped. It was
made on 2026-12-17, after the pilot of section 6.2, to see how much of the question-blind cue is left when the
assistant acknowledges the announcements. It changes `data/reference/corpus_104K.json` in two ways. (1) The
830 first-person statements on the attribute that the model-assisted audit of section 6.4 found were removed
(788 ranges in 778 user turns; 160 turns became empty and stay in place). (2) After the announcing turns the
assistant replies to the new value: 76 replies that followed an announcing turn were rewritten and 41 replies
were appended to sessions that ended with the announcing turn, written by Claude Opus 5 with the prompt and
the checks given in `data/clean_variant/README.md`; 3 announcing turns that closed their session have no
reply, because none of their drafts passed the release check, so 117 of the 120 announcing turns have a reply.
Of the 51,140 turns of the core set, 50,286 are unchanged; the questions and golds are those of the core set.
Five appended replies failed the release check of the new turns; for these five only, up to 10 more drafts
were drawn and the first that passed was taken, a step added after the pre-specified procedure (a deviation);
it fixed 2. The new replies were checked by code only; they were not read by raters.
`data/clean_variant/assistant_turns.jsonl` and `removed_statements.jsonl` say what changed where, and
`tests/test_clean_variant.py` rebuilds every changed turn of the variant from them and the core set.

**Recall of the question-blind rules (descriptive).** Within 20% of the characters, the three rules of section
6.2 find 119, 113 and 117 of the 120 announcing turns on the core set as shipped (99.2%, 94.2%, 97.5%), 119,
113 and 117 on the histories with the statements removed only, and 22, 9 and 83 (18.3%, 7.5%, 69.2%) on the
variant, counted with the code of the rules as they ran for the paper. The best rule falls from 99.2% (rule 1)
to 69.2% (rule 3), 30.0 points: the replies take away most of the cue of a new name that nobody answers, and
the cue of rule 3, which sits in the announcing line itself, mostly stays. The only pre-specified verdict on
acknowledged replies is that of the pilot: **refuted** (section 6.2).

**Reference rows (descriptive).** Read on 2026-12-17 with the readers and the judge of section 3.8: the
reference design 101 (84.2%) in each of two reads of the same ledgers, which it built anew on the variant
histories (the two reads gave the same 120 answers); Claude Haiku 4.5 on the full history (last 400,000
characters) 11 (9.2%); question-blind rule 3 + Claude Haiku 4.5 41 (34.2%); BM25 (ten whole sessions) + Claude
Haiku 4.5 6 (5.0%). On the core set as shipped the same lines score 81 (67.5%), 9 (7.5%), 53 (44.2%) and 5
(4.2%); on the histories with the statements removed only, the reference design scored 101 (84.2%) and plain
reading 10 (8.3%) (section 6.4). No comparison on the variant was pre-specified; `RESULTS.md` gives the 95%
intervals by history and the deterministic scorer; `RESULTS_extra.md` covers the variant only in section 2
(accuracy on precision-safe questions, descriptive). A number on the variant should be reported with the
pilot's verdict (refuted), with the statement that numbers on the variant are descriptive, with the recall of
the best rule on it (69.2%, rule 3), and with the five replies drawn again and the three announcing turns
without a reply.

**The same links as JSON-LD.** `data/reference/wikistate_chains.jsonld` is the export of the 174 chains by
`tools/chains_to_jsonld.py`, written when this package was built from the chains and this file: 692 roles, 692
with the item of their value, persons as blank nodes without any identifier, no end date (the package has
none); position held is mapped to schema.org `Occupation`, an approximation. It adds no identifier to those of
this file (`docs/WEB_LINKS.md`; `tests/test_chains_to_jsonld.py` checks that it equals what the tool writes).
Like this file, it is released under CC0 1.0 (section 10).

## 4. Collection and construction

1. **Chains.** Wikidata statements of four properties: employer (P108), position held (P39), member of
   sports team (P54), residence (P551). A person qualifies with at most five sitelinks and at least three
   states left after the rules below; the sitelink limit is meant to reduce what a model can answer from
   pre-training, and it also selects little-known persons. **A chain is a filtered subsequence of the
   person's statements, not the person's full record.** A statement is read only if it has both a
   start-time and an end-time qualifier; a value is kept once, at its earliest start; and a statement is
   left out if it starts before the previously kept statement ends, if its recorded start is not earlier
   than its recorded end, if its value has no English label, or if it follows the eighth state. These rules
   leave out 88 of the 630 statements recorded at collection, in 55 of the 144 chains (section 4.1). The
   collection did not read what kind of entity an item is: two of the 144 chains are characters of a novel
   (section 4.1). Persons for whom a small reader answered a probe question without any history were
   removed (section 4.2). Start dates that had year or month precision in Wikidata were given a day drawn
   inside that interval; these states are listed in `data/reference/chain_date_precision.json` (section
   6.6).
2. **Pseudonyms and identifiers.** Person names found in the session text were replaced by pseudonyms.
   Wikidata item ids of the persons are not in the package: `uid` and `qid` carry none, and the `attribution`
   string says `[QID withheld]`. The keymap is kept by the authors. The Wikidata items of the values are in
   `data/reference/wikidata_links.jsonl` (section 3.9).
3. **Announcing lines.** Each state was rendered once by a language model (Claude Opus 5) as a first-person
   chat remark announcing the new value, with invented everyday detail; the model was given the person's
   real name at that time (prompt and checks: section 4.3). Later rounds edited these lines by rule only
   (openers, punctuation, pseudonyms); the sentence that carries the value (`chain[*].state_span`) was not
   changed. Two of these rule passes left text defects in some lines (section 6.8).
4. **Borrowed sessions.** Everything around the announcing lines is borrowed from the STALE benchmark
   (20,000 sessions in the source file, 12,992 distinct after normalisation, 12,987 usable after sessions
   with a real-name form of any subject were excluded). STALE states that part of its distractor sessions
   come from LongMemEval; by a prefix match at least 26.7% / 27.3% / 28.5% of the probed filler user turns
   of the three volumes start like a turn of one LongMemEval file (a lower bound; the true share is not
   known). The borrowed sessions were modified in eight ways, listed in `data/LICENSE-DATA.md`, section 3.
5. **Embedding.** An announcing line replaces a run of middle sentences in one user turn of a borrowed
   session, so a state session looks like any other session. *Hard negatives* are embedded the same way in
   other borrowed sessions: lines that look like announcements but describe someone else's change of the
   same attribute, or a first-person change of something else. Some filler turns also received one or two
   sentences moved from another filler session, so that embedded text is not only evidence.
6. **Format unification and the four rebuild rounds.** The volumes used during development (v2.6; not part
   of this release) could be solved without reading the question: announcing turns had a storage form of
   their own, announcing sessions had no assistant turn, and coarse dates were written in a form of their
   own. Four rounds followed; the numbers of each round are in the authors' build records and are not
   repeated here.
   * *v2.7:* one storage form for every turn; every announcing line embedded in a borrowed session with
     assistant turns; filler dates redrawn inside the history's own years; sessions sorted by date.
   * *v3.0:* opening phrases of announcing lines redrawn from a pool shared with hard negatives; coarse
     dates given a day; reference dates redrawn (near a change, inside the chain, or after it); new question
     set; pseudonyms.
   * *v3.0b:* borrowed sessions redrawn so that each hosting session is used once across all volumes and
     no filler twice within a volume; more hard negatives in the long volumes; sentence moves between
     fillers; questions regenerated under a rejection rule so that the reference date matters more often.
     The v3.0b question set is the question set of this release, unchanged.
   * *v3.0c:* sentences in borrowed text that state the user's own value of the history's attribute were
     removed (section 6.4). The second construction r2 added one sentence rule and a wider screen on newly
     borrowed sessions. In r2: 11 / 6 / 27 sentences cut, 17 / 17 / 56 filler sessions dropped, 23 / 18 / 32
     clean fillers borrowed to restore length, 10 / 3 / 8 hard-negative lines moved to a new host session
     (14K / 42K / 104K); rendered length against the source volume +0.73% / −0.82% / −0.89%.
7. No build script of v2.7 to v3.0c or of this package called a model. In the construction, models were
   called at two points, both in the original construction: the selection probe (section 4.2) and the
   rendering of the announcing and companion lines (section 4.3). Language models also read text in the
   audits and checks around the construction; section 9 lists them.

### 4.1 Chain rules and what they leave out

The rules, in the order in which the construction applied them. "Recorded" means written to the collection
file; what the first two rules skip was never recorded and cannot be counted.

| Stage | Rule | Statements left out |
|---|---|---|
| collection | a statement is read only if its value is an item and it has a start-time (P580) and an end-time (P582) qualifier; dates are read as strings, the precision field of Wikidata is not read | not recorded |
| collection | statements are sorted by start date; a value that occurs again is kept once, at its earliest start | not recorded |
| collection | the person needs at most five sitelinks and at least three statements | — |
| building | *non-overlap:* a statement is dropped if it starts before the end of the previously kept statement; of two statements with the same start date, the one Wikidata lists first is kept | 36, and 3 more that also fail the next rule |
| building | *start before end:* a statement is dropped if its recorded start is not earlier than its recorded end | 43, and the same 3 |
| building | *English label:* a value without an English label is dropped, and so is a second value with the same label | 2 |
| building | at least three states must be left; the selection probe (section 4.2) | whole persons |
| rendering | *eight states:* only the first eight states are kept | 4 |

* **Counts.** 630 statements were recorded for the 144 persons; 542 are states of the release; 88 were left
  out, in 55 chains: 36 by the non-overlap rule alone, 43 by the start-before-end rule alone, 3 by both, 2 by
  the label rule, 4 by the cut at eight states. By attribute: employer 16 (non-overlap 12, both 2, label 2),
  position 27 (non-overlap 22, start-before-end 1, eight states 4), team 45 (start-before-end 42,
  non-overlap 2, both 1), residence 0. Chains that lost at least one statement to each rule: non-overlap 27,
  start-before-end 27, label 2, eight states 2.
* **Non-overlap** (39 statements with the 3 that fail both rules; 27 chains) is a modelling choice: a
  history holds one value at a time. Six of the 39 have the same start date as the statement that was kept,
  so which of the two is in the chain follows the order of Wikidata's list.
* **Start before end** (46 statements with the same 3; 27 chains). All 46 are recorded with the same start
  and end year (44 at year precision, 2 stored as 1 January), and 43 of them are team memberships: because
  the precision of a date was not read, a statement that Wikidata dates to a single year has a start equal
  to its end and is dropped. This rule has no modelling reason.
* **English label** (2 statements in 2 employer chains, the same organisation, which has labels in other
  languages). A third statement without an English label is already left out by the two rules above. As
  implemented, the rule tests whether the label starts with the capital letter Q, the form of the
  identifier that stands in for a missing label, so a value whose English name starts with that letter
  would be dropped too. No recorded statement was dropped for that reason, and none of the 542 state
  values of the release starts with that letter.
* **Eight states** (4 statements in 2 position chains).
* **Check.** Replaying these rules on the recorded statements reproduces the released chain for 144 of 144
  chains. For 13 chains (4 employer, 9 team) the collection file had been overwritten by a later run; their
  statements were read again from the last Wikidata revision before collection (a model-assisted
  reading).
* **Lower bound.** Statements without an end date (for example a role that is still held) and repeated
  values were never recorded, so 88 is a lower bound of what a chain lacks against the person's record.
* **Effect on the golds** (a computation on the chains; no announcing line was written for a left-out
  statement and no model was run). If the 84 statements left out by the three building rules were put back
  (a value once, at most eight states, a coarse date anywhere in its year or month), the gold would change
  for 68 of the 576 questions under every placement and for up to 84 under some (19 to 23 of the 120
  long-volume questions; 65 to 87 of the 576 across five variants of the placement rule). Of these, the 36
  statements dropped by the non-overlap rule alone account for 31 to 34 questions (9 to 10 of the 120), and
  only if concurrent statements are counted one after another, which is not the convention of the task; the
  45 statements dropped by the other two rules alone account for 33 to 46 questions (10 to 13 of the 120).
* **Sampling.** The persons are a convenience sample: Wikidata items that satisfy the conditions above
  were collected until a target number of candidates was reached. They are not a random sample of
  Wikidata.
* **Two chains are not persons.** The collection took any Wikidata item with enough dated statements of
  the property and did not read what kind of entity the item is. Two of the 11 residence chains,
  `wikiP551004` and `wikiP551005`, are characters of a novel: on Wikidata both items are instances of
  "fictional human" and are described as characters of that novel (as read on Wikidata on 2026-10-05;
  neither item had a sitelink at collection). Both are in the 14K volume only (8 of the 576 questions); neither is among
  the 30 histories of the long volumes, so the results of section 7 were not measured on them. "Only" is said
  of the three volumes: both chains are also among the 84 further histories of section 3.6 (8 of their 336
  questions), and the paper's results on those histories include them. The
  evidence-only set holds 248 items and 48 ablation items on the two chains, 108 of them among the 6,815
  clean open items (section 3.4), so the paper's results on that set include them. Their chains,
  histories, questions and golds were built like all others, and their gold is computed like any other.
  The other 142 chains were not examined for this. Where this datasheet says "person", it means the
  subject of a chain.
* **Consequence.** The history announces exactly the states of the chain, and the gold is computed from the
  same chain: **the gold answers the history a system reads, not the person's record in Wikidata.** The
  recorded end dates were used by these rules and by the probe of section 4.2 only: the histories announce
  starts, not ends, and for the gold a state lasts until the next state starts (`wikistate/README.md`,
  tenure convention). Comparisons between systems use the same histories and golds; that they are
  unaffected follows from the construction and was not measured. In one position chain two hard-negative
  lines about another person name a value that Wikidata also records for the chain's own person in a
  left-out statement.

### 4.2 Selection probe

After the chain rules, a person was removed when a model judge accepted the answer that Claude Haiku 4.5
gave, **without any history**, to any of four probe questions. Claude Haiku 4.5 is also the reader model of
the reference design and of the thirteen systems, and one of the two plain readers of section 7. The probes
are third-person questions that name the person (`{name}` is the person's English label in Wikidata,
`{noun}` the attribute; values and dates come from the chain):

```text
What {noun} does {name} have these days?
Since {name}'s current {noun} is {a middle value of the chain}, what would typically be relevant to know about it?
What {noun} did {name} have on {the midpoint of the first state, between its recorded start and end}?
How did {name}'s {noun} change over time — which values, in order?
```

Each was sent as `(Assume today is {start date of the last state}.) {question} Answer in 1-2 sentences.`
(temperature 0, 300 output tokens) and judged against a gold derived from the chain by the LLM judge module
of this package (`qvf/judge.py`), in its version of that time.

* **Counts.** The verdicts of the probe were printed during the runs and not written to a result file, and
  no list of the removed persons was kept. The counts below were put together on 2026-10-05 from the
  counters that the build runs printed (read from a saved log of those runs) and from a replay of the chain
  rules on the collection files that still exist.

  | Attribute | Entered the probe | Removed by the probe | Chains in the release |
  |---|---|---|---|
  | employer | 51 | 0 | 51 |
  | team | 38 | 0 | 38 |
  | residence | 12 | 0 | 11 (one more was removed after the probe by a filter on names) |
  | position | 49 to 51 | 5 to 7 | 44 |

  For position the run printed its final count only. A replay of the chain rules on its 76 candidates
  gives 44 that are in the release, 25 with fewer than three states (never probed), 5 that pass every
  chain rule and are not in the release (removed by the probe), and 2 for which a value label is not
  stored locally, so that either the English-label rule or the probe removed them. **The probe removed 5
  persons for certain, all of them position chains, of at least 150 that entered it**; a note written at
  the time of the runs also gives 5.
* The probes are not the question types of the release, one reader was tested once, and the probe named
  the person while the histories do not. The probe therefore does not show that a question of this release
  cannot be answered without the history. Because the probe model is the reader model of section 7, the
  selection removed persons for whom this reader answered a probe without the history; the probe was not
  repeated with any other model.

### 4.3 Rendering prompt and checks

Each state was rendered by Claude Opus 5 with this prompt (`{name}` the person's English label, `{date}`
the start date of the state, `{title}` the value, `{noun}` the attribute, `{k}` the index of the state):

```text
You render real life events as personal-assistant memory sessions.
The user is {name}. Write ONE session dated {date}: 3-4 casual first-person
user messages (talking to their AI assistant), exactly one of which naturally
states that "{title}" is now their new {noun} — the span must contain that
EXACT name verbatim. Include mundane life details; do not mention any other
{noun} values. Vary tone (style hint #{k}).
```

A rendering was accepted when its date equals the start date, the announcing sentence is a verbatim part
of one message and contains the value; after three failed attempts for one state the person was skipped.
The message with the announcing sentence became the announcing line, the other messages the companion
lines. Names in these texts were replaced by pseudonyms in v3.0 (item 2).

The building and rendering rules of section 4.1 are also shipped as code, `wikistate/chain_rules.py`, with a
test on invented statements (`tests/test_chain_rules.py`). The collection script, the builders of the four
rebuild rounds and the question generator are not shipped: they read files that hold the persons' names and
Wikidata item ids. `tools/wikidata_chain.py` (the statements of one item under the chain rules) and the
experimental `tools/build_history.py` (histories from new chains by the documented steps) are
re-implementations written for the package, not these scripts; they do not reproduce the released chains or
histories (`docs/WEB_LINKS.md`, `docs/BUILDING_HISTORIES.md`).

## 5. Gold

Golds are computed from the chain by code; there is no annotation. For this package all 576 + 120 + 120 golds
were recomputed with two independent implementations, on the source corpora and again on the files in the
package: 0 mismatches. `python -m wikistate.loader` and the tests repeat this. It is an integrity check: it
shows that the gold follows the stated formula on the stated chain, not that the formula is the only
reasonable convention, and not that the borrowed text contains no competing statement (section 6.4). It also
does not show that the chain is the person's record: a chain is a filtered subsequence of the person's
Wikidata statements (section 4.1), and for 102 of the 576 questions of the 14K volume the gold depends on a
synthetic day (section 6.6; 97 of the 576 questions at 104K, another set of questions).

## 6. Known issues and residual cues

### 6.1 Acceptance run: not passed

The acceptance criteria were written down before the run (four gates):

| Gate | Claim | Verdict |
|---|---|---|
| C1 | every gate of the previous round, re-run on v3.0c with unchanged thresholds, passes | confirmed |
| C2 | in the 8 audited histories, 0 questions are affected by filler sentences that state the user's own value (two implementations; strict definition only, see 6.4) | confirmed: 0 / 0 / 0 |
| C3 | at 104K the topic-incoherence rule recovers at least 5 points fewer state-announcing turns than in the previous round | **refuted**: 88 of 120 (73.3%), unchanged |
| C4 | questions and golds are byte-identical to the previous round | confirmed |

C3 is refuted, so the run did not pass. The paper counts five acceptance criteria, these four gates and the
claim that section 6.2 overturns: three hold and two are refuted. The embedding method was not changed in v3.0c: three repairs were
simulated and none was applied (two created a new cue, the third would have rewritten most filler
sessions). The criteria were written after the builder's detector results for v3.0c had been read; the text
new in v3.0c was read by one language-model reader, not by a person.

### 6.2 State-announcing turns can be found without reading the question

The three format shortcuts of the development volumes are gone (one storage form for all 27,630 / 18,550 /
51,140 turns; 0 sessions without an assistant turn; 0 coarse dates). But model-free rules still find the
announcing turns. Recall of state-announcing turns for 14K / 42K / 104K, within 20% of the characters
unless stated:

| Rule (no model, no question) | Recall |
|---|---|
| New proper names nobody answers: per user turn, count capitalised words of three or more characters (not sentence-initial) and quoted strings of 3–60 characters that occur, as lowercased substrings, in no other turn (user or assistant) of the same session; rank | 97.6% / 99.2% / 99.2% |
| Same rule as a threshold (two or more such names; 12.9–13.2% of the characters) | 87.5% / 94.2% / 94.2% |
| First person + proper name, ranked by topic incoherence | 93.9% / 96.7% / 97.5% |
| Topic incoherence alone (the sentence least connected to the rest of its session) | 72.0% / 73.3% / 73.3% |

The first rule works because of the construction: assistant turns were written for the borrowed session as
it was before the announcing line was inserted, so they never react to the new employer, city or team. The
acceptance claim "no single rule and no pair of rules recovers 90% within 20% of the characters" is
therefore **refuted**; it had been checked on a smaller rule list. A supervised content-word classifier
finds 90% of the announcing turns within about 1–2% of the characters (2.10% / 1.16% / 0.95%, measured
during the v3.0c construction and not re-measured for this datasheet); this is the task content (a
first-person announcement of a new value), not a format cue.

**Acknowledged announcements (pilot, pre-specified).** On 2026-12-17 the assistant turn after the announcing
line was rewritten by a model (Claude Opus 5) so that it reacts to the new value, in 8 histories of the core
set at 104K (28 announcing turns; 18 assistant turns rewritten, and in a second arm 10 more assistant turns
added after announcing lines that closed their session). The claim written before the run was that the best of
the three question-blind rules would lose at least 15 points of recall within 20% of the characters. It was
**refuted**: the best rule went from 28 of 28 (100.0%, the rule on unanswered new names) to 24 of 28 (85.7%,
the rule on first person and proper names ranked by topic incoherence), a loss of 14.3 points, one announcing
turn short of the line. The rule on unanswered new names fell to 13 of 28; the second rule did not change
much, and with the 10 added assistant turns it still keeps 21 of 28 (75.0%). The cue that is left sits in the
announcing line itself (a first-person announcement of a proper name that does not fit the topic around it).
No reader was run in the pilot, and its corpora are not in this package. A variant of the whole core set at
104K with a reply after the announcing turns, with reference rows on it, is in `data/clean_variant/` (section
3.10); numbers on it are descriptive, and the verdict above is the only pre-specified one.

### 6.3 What these rules are worth to a reader

A small reader (Claude Haiku 4.5) answered from the text selected by three question-blind rules at 104K.

* **Gate run, 32 audited questions.** The rule written before the run: if any rule reaches 55% (18 of 32),
  the volume must be rebuilt. The three rules scored 46.9% / 50.0% / 53.1% (15 / 16 / 17 of 32).
  Verdict of the pre-specified rule: **not triggered** (expected before the run: "triggered").
* **Same inputs, second run.** A later run sent byte-identical requests for the same 32 questions: 14 / 13 /
  18 correct, 56.3% for the third rule, above the line (descriptive). The verdict of the pre-specified rule is
  kept; the decision lies within run-to-run variation (one question).
* **All 120 questions.** 41.7% / 41.7% / 44.2%.

For comparison at 104K on the same 120 questions (section 7): the same reader on the full history 7.5%; a
stronger reader (Claude Sonnet 5) on the full history 45.0%; the reference design of the paper 67.5%; none
of thirteen memory systems has more correct answers than the best rule (53 of 120; the highest system has
47).

### 6.4 Filler still contains first-person statements about the same attribute

Borrowed sessions were written by other people about their own lives. Some say things about "my job",
"my team" or where "I" live, and the gold does not count them.

* *Audited:* 8 histories per volume were read sentence by sentence by language models, not by a person
  (two model readers for the text carried over from v3.0b, one for the text new in v3.0c). The labels
  behind the figures of this bullet are model labels; no person checked them. Sentences that announce or
  name the user's current value (strict definition) were removed; 0 remain there. Under a wider definition
  (studying, further training, an opening shift, self-employment), 61 sentences had been listed and
  **53 remain**. If
  these were counted as states, up to 10 / 12 / 19 of the 32 audited questions would get another answer
  (upper-bound model, 14K / 42K / 104K). Two kinds of such sentences were taken as states by the reference
  design in earlier runs.
* *Not audited:* the other 136 histories of 14K and 22 histories of each long volume were filtered by rule
  only. A broad pattern (first person + a noun of the attribute) still matches 638 / 655 / 1,928 filler
  sentences across the three volumes; these were listed, not labelled. After the runs, a model-assisted audit
  of all 30 histories at 104K (no check by a person) found 830 first-person statements on the user's attribute
  and labelled 12 of them plain, all 12 in the 22 histories that had been filtered by rule only. A reader that
  obeyed the dates and counted those 12 could answer 8 of the 120 questions differently, and 113 if it counted
  all 830 (the authors' computation). In a later run, pre-specified, the 830 statements were removed and the
  ledgers of the reference design rebuilt from the edited histories: the reference design rose from 67.5% to
  84.2% (30 wins, 10 losses, exact McNemar p = 0.0022; **confirmed**), and plain reading by Claude Haiku 4.5
  showed no measurable effect (7.5% to 8.3%; `docs/PAPER_DETAILS.md`, section "Results added after the first
  package build"). The edited histories are not in this package; the clean variant of section 3.10 removes the
  same 830 statements, and its list of removed statements (`data/clean_variant/removed_statements.jsonl`)
  rebuilds them from the core set.
* The rules that remove such sentences were extended after looking at errors of the reference design: on
  the 32 audited questions of the previous round at 104K, 6 of its 8 wrong answers followed such a sentence,
  and one more rule of r2 came from a sentence it had extracted as a state. The chains are also the chains
  on which the reference design was tuned (on the development volumes). **No result on the three volumes is
  a held-out result**, and the cleaning favours the reference design and any system that extracts states.
  The runs on chains that were used for none of this are those on the held-out set (section 3.7); its
  filler, generator and cleaning rules are those of this release.

### 6.5 Question priors

* `longest_tenure`: the gold is the first value of the chain in 126 of 144 questions on 14K and in 24 of 30
  on the long volumes. The three question-blind rules score 53–70% on this type at 104K. Accuracy on this
  type is therefore reachable without date-conditioned tenure reasoning.
* `change_count`: the most frequent gold covers 31.25% (14K) and 36.67% (long volumes) of its questions;
  `count_before`: 36.11% and 40.0%.
* The reference date matters for about half of the questions: for 51.9% / 53.3% / 53.3% the gold differs
  from the gold at a default date (180 days after the last start). For the others the gold is the same at
  the default date.
* Of the questions with a drawn reference date, 34.95% (14K) and 38.89% (long volumes) have it within 30
  days of a change, and 75.93% / 76.67% not after the last start (figures reported by the generator).

### 6.6 Dates and eras

* State years run from 1423 to 2024 (median 1997 on 14K, 1992 on the long volumes). 132 of 542 states on
  14K and 31 of 120 on the long volumes are before 1900 (30 of 144 and 7 of 30 histories); 38 of 120
  long-volume states are before 1970 (10 of 30 histories).
* Session dates follow the chain: 21.1% / 21.7% / 22.1% of the sessions are dated before 1900 (1,168 of
  5,526; 806 of 3,710; 2,263 of 10,228). The borrowed text is contemporary chat, so such sessions talk about
  present-day things under an old date, and some filler turns mention a year later than their session
  date. A system that stores dates as Unix timestamps meets negative values for sessions before 1970.
* Announcing lines were written for the original dates; after coarse dates were given a day, a line can
  mention a season or month that no longer matches.
* **Synthetic day.** A start date that Wikidata gives only to the year or the month carries a day drawn inside
  that year or month: 231 of the 542 states (197 year, 34 month) in 87 of the 144 chains; in the long volumes
  49 of the 120 states in 18 of the 30 chains (`data/reference/chain_date_precision.json`). The gold is
  computed with the drawn day, and **102 of the 576 golds of the 14K volume (21 of the 120 long-volume golds)
  depend on it**: with another day of the same year or month, the chain kept in order, another answer is
  possible. By type: `change_count` 30, `count_before` 32, `longest_tenure` 24, `first_vs_last` 16 (for
  `first_vs_last` the last state could start after the question's "Today", so that the most recent value as of
  that date would be the one before it). Of the 576 questions at 104K, 97 depend on the day
  (`RESULTS_extra.md`, section 2). These are two different sets of 576 questions, not two counts of one: both
  hold the core set and the long extension, and the set at 104K holds the held-out set in place of the other
  30 histories of the 14K volume.
* The precision field of Wikidata was not read at collection; a coarse date was recognised by a zero month
  or day in its date string. A date stored as 1 January may therefore be a year-precision date as well; if
  those are counted too, 125 of the 576 golds (26 of the 120) depend on the day. In one residence chain
  (`wikiP551006`) a start that Wikidata gives to the decade was taken as a year (found by the model-assisted
  reading of section 8, not verified by a person; the other chains were not examined for this).

### 6.7 Other limits

* One language (English; a few borrowed turns quote words in another script, for example Korean), one
  single-valued attribute per history, no chain that returns to an earlier value, no relative time
  expressions in questions.
* Residence has 11 chains on 14K and a single chain (4 questions) in the long volumes. Two of the 11 are
  characters of a novel, not persons (section 4.1); neither is the chain of the long volumes.
* Hard negatives come from a small template library and repeat across histories.
* Moved sentences make some filler sessions read less smoothly.
* The formerly held-out volume of the development phase was not rebuilt in v3.0c and is not in this
  package. It is not the set of section 3.7, which was built later on other chains.
* One announcing line of the held-out histories (section 3.7; `wikiP39910`, state 3) holds two CJK ideographs,
  written by the rendering model outside the announcing sentence. No other file of the package holds a character
  of the Han, kana or full-width ranges.
* Twelve tokens made of the letter Q followed by digits remain in borrowed turn text (six in each of the
  reference and evaluation copies: product model names and a quarter label). None is an identifier.
  The corpus files of the further histories (section 3.6) hold twelve more: the same two strings in each of the
  six files. The two corpus files of the held-out histories (section 3.7) hold 10 more: 3 strings, 5
  occurrences in each file, all of which also occur in the turn text of the volumes. The reader inputs of the
  timeline and of the file agent, and the store texts of Mem0, Graphiti and HippoRAG 2 of one history (section
  7.4), repeat one of these strings where they repeat or restate the borrowed turn that holds it.

### 6.8 Text issues of the announcing lines (known, not repaired)

Found after release r2 by rule-based scans of the embedded lines of the three volumes; the hits were read
by a language model, not by a person. The affected lines listed below were located again in the files of
this package by code. Nothing was repaired: a repair would change the corpus bytes, and every run reported
on this release would have to be repeated.

* **Glued sentence (15 of the 542 announcing sentences, in 15 chains; 2 of the 120 states of each long
  volume).** The sentence that carries the value runs into the next word without a space, for example
  "… I officially started at University of California, San Diegobadge photo looks like …". A punctuation
  pass of the v2.7 round removed a dash that stood directly after the value. No gold changes (0). The
  histories of 60 of the 576 questions (8 of the 120) hold such a sentence. In the evidence-only set 1,888
  of the 21,682 items and 360 of the 3,456 ablation items carry such a line.
* **No sentence-end punctuation (13 announcing lines, in 13 chains; 2 in each long volume).** The embedded
  line has no final punctuation mark, and the next sentence of the hosting turn follows after one space, so
  the two read as one sentence. The value is never at the junction. No gold changes (0). The histories of 52
  of the 576 questions (8 of the 120) hold such an announcing line. The same is true of 55 / 5 / 5 companion
  lines and of 84 / 10 / 17 hard-negative lines (14K / 42K / 104K). In an evidence-only packet the line
  stands alone, so there the only trace is the missing full stop (1,448 of the 21,682 items and 312 of the
  3,456 ablation items).
* **Wording against the session date (1 announcing sentence; not in the long volumes).** In `wikiP108030`,
  state 2, the session is dated 2016-04-28 and the sentence says that the new employer starts "this fall";
  the gold counts the state from the session date. Under the other reading no gold of the 576 questions
  changes (0). In the evidence-only set 112 items (and 24 ablation items) carry the sentence; for 22 of them
  (3 ablation items) the gold counts the state as started on a date at which the sentence, read literally,
  says it has not started (`data/evidence_only/README.md` lists them). Two other readings met the same
  sentence: the model comparison of 60 sampled questions (section 8) marked its wording as inconsistent
  with the date of the chain, and the human reviewer of the early version (section 8) gave this chain the
  only "unsure" verdict of the 84. No person has verified the sentence since.
* **Weaker cases, from the same model reading (lower bounds, not verified by a person).** At least 16 more
  announcing sentences use a future form or a period ("as of this week") that sits loosely with the session
  date, and 5 announcing lines keep a fragment of an earlier opening phrase. The 5 fragments and the three
  kinds above make 32 of the 542 announcing lines (5 of the 120 in each long volume) with a text defect of
  their own; with the 16 weaker cases, 46 (8 of the 120).

| Issue | `uid` (state number; session date); * = also in the 42K and 104K volumes |
|---|---|
| announcing sentence glued to the next word (15) | `wikiP108014` (1; 2012-10-01); `wikiP108031` (2; 2000-05-27); `wikiP108032` (3; 1997-05-01); `wikiP108045` (1; 1997-11-01); `wikiP108049` (4; 2007-07-30); `wikiP39014` (3; 1853-07-04)*; `wikiP39016` (2; 1866-02-28); `wikiP39032` (3; 1997-05-01); `wikiP39034` (4; 1841-06-29)*; `wikiP54001` (2; 2007-07-01); `wikiP54029` (2; 2022-09-15); `wikiP54031` (2; 2009-02-13); `wikiP54032` (3; 2024-04-19); `wikiP551002` (3; 1871-04-10); `wikiP551004` (1; 1835-01-11) |
| announcing line without sentence-end punctuation (13) | `wikiP108008` (2; 2016-06-22); `wikiP108030` (2; 2016-04-28); `wikiP54002` (3; 2024-10-25); `wikiP54003` (3; 2022-07-10); `wikiP54006` (2; 2017-12-27); `wikiP54012` (2; 2019-04-18)*; `wikiP54018` (4; 2022-03-22); `wikiP54019` (3; 2023-02-27); `wikiP54029` (2; 2022-09-15); `wikiP54030` (5; 2021-03-25)*; `wikiP54033` (3; 2020-08-31); `wikiP54036` (4; 2018-05-06); `wikiP551008` (2; 2017-11-11) |
| wording against the session date (1) | `wikiP108030` (2; 2016-04-28) |

One state (`wikiP54029`, state 2) is in both of the first two rows.

The further histories (section 3.6) carry the announcing sessions of the 14K volume for their chains, so the
rows above hold for them where the `uid` is one of the 84: 11 of the 15 glued sentences and 6 of the 13 lines
without sentence-end punctuation (`wikiP54029`, state 2, in both); `wikiP108030` is not among the 84. The other
counts of this section were not made for the further histories.

None of the scans of this section was made for the announcing lines of the held-out histories (section 3.7).

## 7. Baseline results on this release

### 7.1 The reference design and plain readers

All results: the core set (30 histories, the same 120 questions at each length), judge Claude Opus 5, one run
each unless stated, accuracy in % with Wilson 95% intervals where given. The accuracies are those of the
paper; the intervals, the p values of single systems and the counts of wins and losses were computed by the
authors from the same rows. The paper reports more on this release than this section tabulates: further
readers (its table of readers, and a reader with reasoning in its results and its appendix), a second judge on
part of the runs, seven of the thirteen systems at 14K and 42K, the long extension (section 3.6) and the runs
listed in `docs/PAPER_DETAILS.md`, section "Results added after the first package build". The rows of those
runs are not in this package, apart from those of the long extension (section 3.8, *Reference rows on the long
extension*) and those of section 3.8, *Rows of reported runs, added by release r9* (GPT-5-mini on the complete
history at the three lengths and on the held-out set, Claude Sonnet 5 on the complete history at the three
lengths, the seven systems at 14K and 42K). The numbers of the paper's main comparison on the held-out set are
in section 3.7, and its ledgers and rows in `outputs/held_out/`. The per-question outputs behind the rows of
this table for the reference design, for Claude Haiku 4.5 on the full history and for the question-blind rules
are in `outputs/qvf/rows/` and `outputs/readers/` (section 3.5); those of Claude Sonnet 5 on the complete
history (the line "uncut", output limit 800) are in
`outputs/core_additions/readers/sonnet5_full_history_<V>.jsonl` (section 3.8), and those of its other two
lines (history cut like Haiku's; output limit 4,000) are not in this package.

| System | 14K | 42K | 104K |
|---|---|---|---|
| Reference design of the paper (QVF): Claude Haiku 4.5 reads a dated ledger written once per history | 95.8 [90.6, 98.2] | 82.5 [74.7, 88.3] | 67.5 [58.7, 75.2] |
| — second read of the same ledger | 94.2 | 81.7 | 67.5 |
| Claude Haiku 4.5 reads the full history, plain prompt | 45.0 [36.4, 53.9] | 16.7 [11.1, 24.3] | 7.5 [4.0, 13.6] (history cut to its last 400,000 characters) |
| Claude Sonnet 5 reads the full history, plain prompt, uncut | 75.8 [67.4, 82.6] | 65.0 [56.1, 72.9] | 45.0 [36.4, 53.9] |
| — same, history cut like Haiku's | | | 50.0 [41.2, 58.8] |
| — same, uncut, output limit 4,000 instead of 800 tokens | | | 44.2 [35.6, 53.1] |
| Best question-blind rule + Claude Haiku 4.5 (three rules) | | | 44.2 (41.7 / 41.7 / 44.2) |

Notes that belong to these numbers:

* Sonnet 5 ran with extended thinking off, no temperature sent, output limit 800 tokens; at 104K 23 of 120
  answers hit that limit. With the limit at 4,000 the score did not improve (44.2%).
* Haiku at 104K read a cut history in the runs of this table; all 120 announcing sentences were still
  inside the cut. A later plain read of the complete histories, on another day, gives 9.2% (8 wins, 6
  losses against the cut read; `docs/PAPER_DETAILS.md`). The effect of the cut on Sonnet 5 is not
  decidable (50.0% cut against 45.0% uncut).
* The reference design uses a two-section prompt and only its answer line is judged; the other lines use a
  plain prompt and the whole answer is judged. Eight earlier reads of its 104K ledger are on record (67.5,
  67.5, 67.5, 66.7, 62.5, 66.7, 65.8 and 65.8%): the first two are the rows in `outputs/qvf/rows/`, the
  other six are same-day reference reads of later experiments, whose rows are not in this package. Three
  later reference reads of the same ledger, each made on the day of the comparison it served, gave 65.0% on
  16 October (output cap 4,000) and 64.2% twice on 17 October (caps 800 and 4,000, with the same 120
  outputs; `docs/PAPER_DETAILS.md`). All eleven share one written ledger, so variation on the writing side
  was not measured.
* Pre-specified comparisons at 104K: reference design above the best question-blind rule by 23.3 points
  (40 wins, 12 losses, exact McNemar p = 1.3e-4), **confirmed**; above Haiku on the full history by 60.0
  points, **confirmed** (the paper also gives 18.3 to 24.2 points over the conversation text read under the
  reference design's own prompt, in two later same-day rounds); above Sonnet 5 on the full history by 22.5 points (limit 800) and 23.3 points
  (limit 4,000), "reference design higher" under the rule written before the run. Its own drop from 14K to
  104K is 28.3 points (descriptive).
* "The reference design does not depend on the rebuild": **refuted** under the rule written before the run.
  At 104K it is 13.3 points lower than on the 104K development volume (16 against 32 discordant pairs,
  p = 0.029). The two volumes share chains and question types but not reference dates or golds, so this is
  a sign of a lower score, not a strict test.

### 7.2 Thirteen memory systems and retrieval baselines

This table: 104K only, 120 questions, reader Claude Haiku 4.5, judge Claude Opus 5, as run by the authors
through their own adapters (code: `systems_reference/`; section 7.4). **Seven of the thirteen adapters had
defects that were found after the first run (2026-10-01). They were fixed, and these seven systems were run
again once on 2026-10-05** (section 7.3). The table gives the rerun for these seven and the first run for the
other six. It replaces the table of the r2 datasheet, whose numbers were those of the first run for all
thirteen.

* *Main reading:* as configured for six systems; for the seven systems that return whole sessions, the
  retrieved sessions were passed to the reader uncut (written down before the first run).
* *As configured:* for these seven, the reading that cuts each retrieved item at 400 characters, from the
  same store and the same ranking (`docs/SYSTEMS_REFERENCE.md`, section 3.2).
* *Neutral prompt:* the same reader read the same retrieved items again under the plain prompt of section
  7.1 with an output limit of 800 tokens, in place of the shared chat prompt with a limit of 300 tokens.
  Twelve systems; the file agent reads files over several turns and has no single reader input. For the
  six of them with a fixed adapter, the items are those of the rerun, read on 2026-10-05; the other six were
  read on 2026-10-01.

Accuracy in %, with the number of correct answers of the main reading in brackets; last column: the first
read of the reference design (67.5) minus the main reading, in points.

| System | Rows of the | Main reading | As configured (where different) | Neutral prompt | Reference design minus system (Holm-corrected p) |
|---|---|---|---|---|---|
| Timeline in the style of TReMu (authors' re-implementation) | first run | 39.2 (47) |  | 45.8 | +28.3 (1.2e-6) |
| Letta-FS-style file agent (authors' re-implementation) | rerun, fixed adapter | 30.8 (37) |  | not re-read | +36.7 (2.1e-7) |
| A-TMA-style (authors' re-implementation) | rerun, fixed adapter | 26.7 (32) |  | 39.2 | +40.8 (4.1e-10) |
| Graphiti (open-source library, Kuzu backend) | first run | 11.7 (14) |  | 12.5 | +55.8 (1.4e-18) |
| HippoRAG 2 | first run | 11.7 (14) | 3.3 | 13.3 | +55.8 (1.1e-15) |
| lgstore | first run | 7.5 (9) | 2.5 | 10.8 | +60.0 (2.6e-18) |
| A-MEM | first run | 6.7 (8) | 2.5 | 10.8 | +60.8 (2.8e-19) |
| Engram | rerun, fixed adapter | 5.8 (7) |  | 9.2 | +61.7 (2.2e-20) |
| txtai | first run | 5.8 (7) | 0.0 | 10.8 | +61.7 (2.2e-20) |
| ConvMemory v3 | rerun, fixed adapter | 5.8 (7) | 1.7 | 8.3 | +61.7 (1.6e-19) |
| MemoryBank-style (authors' re-implementation) | rerun, fixed adapter | 5.0 (6) | 0.8 | 5.8 | +62.5 (1.2e-20) |
| Mem0 (open-source release 2.0.16) | rerun, fixed adapter | 4.2 (5) |  | 5.0 | +63.3 (4.8e-20) |
| BM25 | rerun, fixed adapter | 4.2 (5) | 2.5 | 8.3 | +63.3 (6.8e-21) |

* **The reference design is above all thirteen** (each comparison "reference design higher"; largest
  Holm-corrected p = 1.2e-6), **confirmed**, as on the first-run rows; also with its second read, and above
  the twelve systems re-read under the neutral prompt (largest Holm-corrected p = 5.4e-4). It is a
  system-level comparison: prompts, input budgets and the number of retrieved items differ.
* **No system has more correct answers than the best question-blind rule** (53 of 120). The highest is the
  timeline with 47; under the neutral prompt it has 55 (20 wins and 18 losses against the rule, p = 0.87).
* **Ten systems are not distinguishable from Claude Haiku 4.5 on the full history** (9 of 120; smallest
  p = 0.33). The three highest, all re-implementations by the authors, are above it (p = 1.9e-4 or
  smaller).
* **Uncut against as configured** (seven systems, rule written before the first run): +8.3 points for
  HippoRAG 2 (11 wins, 1 loss), **confirmed**; no measurable effect for three (BM25, A-MEM,
  MemoryBank-style); not decidable for three (lgstore, txtai, ConvMemory v3); median +4.2. On the first-run
  rows ConvMemory v3 was in the class "no measurable effect". The paper adds for HippoRAG 2: +5.8 or +4.2
  points, inside the noise band, when answers that only report missing information on questions with gold 0
  are scored uniformly.
* **Neutral prompt against main reading** (twelve systems, rule written before the first re-read: a gain
  above 8.3 points with p < 0.05): one system gains beyond that band, the A-TMA-style system, +12.5 points
  (19 wins, 4 losses, p = 0.0026, 95% interval [+4.2, +20.8]); five differences are not decidable and six
  show no measurable effect; median +3.3. On the first-run rows no system gained beyond the band (nine not
  decidable, three no measurable effect). The r2 datasheet said that no system had been re-read with a
  neutral prompt; the re-read was made after r2 was built.
* Each line of 120 questions was run once. It consists of 20 questions on five histories, run first as a
  pilot whose rows were kept, and the 100 questions on the other 25 histories. No row is a judge fallback
  or a reader error in the rerun.
* Three systems call another vendor's language model internally (GPT-4o-mini: Mem0, HippoRAG 2, A-MEM), and
  seven call its embedding model text-embedding-3-small (Mem0, Graphiti, Engram, HippoRAG 2, lgstore,
  A-TMA-style, MemoryBank-style); `docs/SYSTEMS_REFERENCE.md` lists every model and library version.
* Readers get ten items per question, except for Engram (one or two) and Graphiti (at most ten edges); the
  timeline reader gets one model-written line per session, and the file agent can open any session file.

### 7.3 Seven adapter defects, their fixes, and what was left as it was

All seven defects were in the authors' adapters, not in the systems' own code. Reader, reader prompts,
output limits (except the file agent's) and the judge were not changed. Accuracy in % (correct answers of
120); differences are rerun minus first run on the same questions.

| System | Defect in the authors' adapter (first run) | Fix (rerun) | First run | Rerun | Difference; wins / losses; exact McNemar p; 95% interval |
|---|---|---|---|---|---|
| Mem0 | the adapter passed `limit=10`, an argument that release 2.0.16 of the library does not read (its parameter is `top_k`, default 20): the reader received 20 items for 120 of 120 questions | `top_k=10`, retrieval repeated on a copy of the same store; the ten items are the first ten of the twenty for 120 of 120 questions | 2.5 (3) | 4.2 (5) | +1.7; 4 / 2; 0.69; [-2.5, +5.8] |
| ConvMemory v3 | the validity note of each item was read as an attribute of a dictionary and arrived as an empty string (1,200 of 1,200 items per reading) | read by key: 948 notes say possibly outdated, 252 unknown; the ten sessions and their text are those of the first run for 120 of 120 questions | 4.2 (5) | 5.8 (7) | +1.7; 4 / 2; 0.69; [-2.5, +5.8] |
| A-TMA-style | the slot boost matched substrings (`time` inside `times`): 1,150 of 1,200 returned items carried a boost, 351 for the attribute asked | whole-word match; the store was written again (20,556 records, first run 20,604) | 30.8 (37) | 26.7 (32) | -4.2; 7 / 12; 0.36; [-10.0, +1.7] |
| MemoryBank-style | `count_before` questions took their cut-off date as today (30 questions) | today is the date in the question's `Today is ...`, otherwise the date of the last session; 0 of the 30 questions correct (first run 1) | 5.8 (7) | 5.0 (6) | -0.8; 1 / 2; 1.00; [-3.3, +1.7] |
| BM25 | tokens kept their punctuation (`employer?` did not match `employer`): the attribute word was glued to punctuation in 60 of 120 questions | tokenizer keeps letters and digits only (dates are split into numbers as well); the ten sessions differ from the first run for 120 of 120 questions | 4.2 (5) | 4.2 (5) | +0.0; 3 / 3; 1.00; [-3.3, +3.3] |
| Engram | dates before 1970 were printed as negative numbers of seconds (50 places, 32 questions, 8 histories) | seconds printed as dates; the stored reader inputs of the first run were replayed with the 50 places replaced (the store was not rebuilt; the other 88 inputs are byte-identical) | 5.0 (6) | 5.8 (7) | +0.8; 1 / 0; 1.00; [+0.0, +2.5] |
| Letta-FS-style | the last of 12 rounds offered no tool and did not ask for an answer; 700 output tokens per turn: 19 unfinished answers, all judged wrong | a final note asks for the answer and the limit is 2,000: 0 unfinished answers, 0 calls at the limit; 29 questions used all 12 rounds, 7 of them correct | 26.7 (32) | 30.8 (37) | +4.2; 11 / 6; 0.33; [-2.5, +10.8] |

* **No accuracy changed distinguishably** (exact McNemar p from 0.33 to 1.00). The two runs are four days
  apart and each ran once, so the differences contain re-read variation.
* **A-TMA-style.** On the newly written store the fixed ranking is 4.2 points below the unfixed ranking
  (11 wins, 16 losses, p = 0.44), and the unfixed ranking on the new store has the accuracy of the first
  run (30.8; 9 wins, 9 losses). Neither the whole-word match nor the rewritten store changed the accuracy
  distinguishably.
* **BM25.** The new tokenizer also splits a date into three numbers, which then match the date line at the
  start of each session; a tokenizer that only strips punctuation from the ends of words was not run with a
  reader.
* **Left as it was** (not fixed, not measured): sessions dated after the question's "today" keep full weight
  in the MemoryBank-style forgetting rule; whole words of the question (`change`, `count`, `date`, `recent`
  and others) still boost A-TMA-style slots whose names contain them; sessions whose A-TMA-style extraction
  could not be parsed in three attempts have no record (19 sessions in the rerun, 16 in the first run); the
  file agent's other limits (60 displayed lines per search, 12 rounds); the basic retrieval entry points of
  Engram and Graphiti; Mem0's optional keyword search and entity extraction, which were not installed in
  either run.
* **Not rerun with the fixed adapters:** the same systems on the development volumes and on the
  evidence-only set, which the paper also reports; their numbers are those of the first adapters. The
  second judge that the paper reports rejudged the answers of the first run only.

### 7.4 Adapters, reader inputs and the store audit

The code of the authors' adapters is in `systems_reference/`: the adapter classes of the thirteen systems as
they ran, with the fixed methods of the rerun and the uncut variants written out as plain methods, the request
builders of the three readings, and the store audit. How each reading was produced, the libraries and models
with their versions, what surrounded the runs and is not shipped, and how the shipped code and inputs are tied
to the runs are described in `docs/SYSTEMS_REFERENCE.md`.

* **Reader inputs** (`outputs/systems/inputs/`, 31 files). For every question, the text that a system's reader
  received: the retrieved items as placed in the prompt or, for the file agent, the whole input of its last
  call. `first_run/` holds the as-configured reading of the thirteen systems and the uncut reading of the seven
  systems that return whole sessions; `rerun/` holds the ten readings of the seven fixed adapters and the
  unfixed ranking of the A-TMA-style system. A neutral-prompt row read the items of the reading named in its
  field `items_of_reading`. The items are borrowed session text, or text that a system's model wrote from it.
  In one record of each Engram input file (question `wikiP39034_v30bcc`), a placeholder name that Engram's model
  gave the user is written `[masked]` (sections 3.5 and 9); the record carries the field `masked`, and its
  `memtext_sha256` is the hash of the masked text.
* **Store texts** (`outputs/systems/stores/`). Text exports of the three persisted stores that the audit reads:
  Mem0 (memories with the day on which each was written, and the counts of the events of its history database,
  whose texts are those of the memories in the same order), Graphiti (edges with their dates, entities with their summaries)
  and HippoRAG 2 (extracted triples and entities). Vectors and native databases are not shipped. The step is
  decided on the layer that a system's search returns: Mem0's memories, Graphiti's edges and HippoRAG 2's
  passages. Mem0's history texts, Graphiti's entities and episodes and HippoRAG 2's triples and entities are
  reported as further layers and do not decide the step. The other store texts that the audit reads are rebuilt
  from files of this package: HippoRAG 2's passages, Graphiti's episodes, the file agent's files and the stores
  of the six systems that keep raw session text are the session texts of the histories, and the timeline store
  is the memo lines that its reader received (its reader inputs).
* **Rule.** Only wrong answers are classified. A question needs these values: for `change_count` and
  `count_before` every value before the reference date, for `first_vs_last` the first and the most recent
  value, for `longest_tenure` the gold value and the value after it. A wrong answer is put at the earliest step
  at which a needed value or its correct year is missing: *writing* (not in the store, or no item of the store
  that holds it carries its year), *retrieval* (in the store with its year, not in the reader input) or
  *reading* (value and year in the reader input). It is *not separable* when the store is not read and a value
  or its year is missing from the reader input. Values are matched after normalisation and with an alias
  table. A value's year (the 4-digit year of its start date) counts in the reader input only within 450
  normalised characters before or 150 after the value, and in the store only in an item that mentions the value:
  in the item's text once the chain values are taken out of it, or in the item's own start date (Graphiti's
  `valid_at`, the file agent's file name); write times do not count. No person checked the matches. The *reading* class also holds errors of
  the judge and answers misled by other text. The audit is descriptive: no rule decides on it. Its rule was
  designed after runs on a development volume; its script for this release was frozen after the first run had
  been scored and before the audit was run.
* **What follows from the rule.** Writing loss is 0 by construction for the six systems whose adapter keeps
  each session's raw text (lgstore, A-MEM, txtai, ConvMemory v3, BM25, MemoryBank-style). The stores of Engram
  and of the A-TMA-style system are not read: their first-run extractions stayed in process memory, the Engram
  rerun replays the first-run inputs, and the store that the A-TMA-style rerun wrote was not audited. Their
  wrong answers are therefore at reading or not separable.
* **Totals.** `python -m systems_reference.audit --reading main --check` and `--reading as_configured --check`
  recompute the step of every wrong answer from the shipped rows, inputs, store texts, chains and histories and
  compare it with `outputs/systems/audit/steps_<reading>.jsonl`. Main readings (the rerun rows of the seven
  fixed adapters and the first-run rows of the other six, as in section 7.2): 1,362 wrong answers, 204 at
  writing, 854 at retrieval, 138 at reading and 166 not separable. As-configured readings: 1,402 wrong answers,
  204 / 900 / 132 / 166.
* **Graphiti.** graphiti-core 0.29.3 ran through its Kuzu driver on a `kuzu` module that was a compatibility
  layer over LadybugDB 0.19.0, installed with cognee 1.5.3.
* **Model-assisted check of the audit.** A check of the step 'lost before the reader' by a model that reads
  the reader input (Claude Opus 5, which may accept a value in other words) is described in section 3.8; it is
  a model-assisted check, not a human check.

## 8. Human verification

* **Early version (not the release).** On an early version of the dataset one human reviewer judged 84
  state chains against the session logs, 3 of them with planted errors (2 found), and flagged 5 of the other
  81 as having errors (6.2%, Wilson 95% [2.7, 13.6]). The reviewer's median time per chain was 29 seconds;
  18 of the 84 verdicts were given within 3 seconds, all of them "correct", and one of these 18 is the
  planted error that was missed. Two model reviewers (Claude Sonnet 5 and Claude Opus 5, one pass each)
  read all 149 items (144 chains and 5 planted errors); both found all 5 planted errors. A third model
  reviewer (Claude Haiku 4.5), run first, flagged 93 of the 144 chains and was set aside; it gave the same
  verdict as the human reviewer on 21.4% of the 84 chains. On the 84 chains read by both, the human reviewer
  and a model reviewer gave the same verdict on 88.1% (Opus 5; Cohen's kappa 0.38) and 85.7% (Sonnet 5;
  kappa 0.33); on the 81 chains without planted errors kappa is 0.25 and 0.20. Agreement between human
  reviewers was not measured: only one reviewer completed the task. The later cleaning rounds addressed
  the kind of error flagged. The r2 datasheet called the 84 items questions; they were state chains.
* **This release: a check of 60 golds.** 60 questions of the 14K volume were drawn with a fixed seed: 15 of
  each type, 60 different chains, 12 of them chains of the long volumes.
  1. *Recomputation.* A script written independently of the loader recomputed the 60 golds from the chains:
     60 of 60 equal the released golds.
  2. *Model-assisted comparison with Wikidata.* A language model compared each of the 60 chains with the
     person's Wikidata page; how it examined each page is not recorded (its 60 answers were saved in one
     step). It reported a difference for 27 chains; a replay of the chain rules traces 26 of them to dated
     statements that the rules leave out (section 4.1) and 1 to a date of coarser
     precision (section 6.6). For 14 of the 27 it reported that the gold of the sampled question would
     change (11) or might change (3) if the statements were kept; for the other 13 it reported no change
     of the gold.
  3. *Verification by one author.* One of the authors then checked each of these 14 cases on Wikidata and
     confirmed all 14: the statements exist with the dates given and are absent from the chain. For 11
     of the 14 the released gold of the sampled question would change if the statements were kept, for 6 of
     these only if concurrent statements are counted one after another; for 3 it depends on the day assigned
     to a date given only to the year or month, for 1 of these only if concurrent statements are counted one
     after another.
* **How to read this.** No gold of the 60 is wrong for the history a system reads; the mismatch concerns
  the person's Wikidata record. Step 3 is a verification of flagged cases by one person who had read the
  model's statement; no agreement figure is reported. The verification form recorded each answer and its
  save time: the 14 answers were saved within 3.6 minutes and agree with the model's statement in 14 of 14.
  According to the author's statement, each case was checked on Wikidata before its answer was saved; the
  form records nothing further. The other 46
  chains, among them the 13 for which the model reported a difference without a change of the gold, were
  compared with Wikidata by the model only; no person checked them on Wikidata. "Would change" is a
  computation that keeps the other states of the chain where they are.

The 14 verified cases, by question id of this release:

| Question (`qid`) | Attribute | Question type | Also in 42K / 104K | Rule of section 4.1 that left the statement(s) out | Released gold, if the statement(s) were kept | Only if concurrent statements are counted one after another |
|---|---|---|---|---|---|---|
| `wikiP108010_v30blt` | employer | `longest_tenure` | no | English label | would change | no |
| `wikiP108025_v30bcc` | employer | `change_count` | no | non-overlap | would change | yes |
| `wikiP108031_v30bcb` | employer | `count_before` | no | non-overlap | would change | yes |
| `wikiP108040_v30blt` | employer | `longest_tenure` | no | non-overlap | depends on the day | yes |
| `wikiP39013_v30bcb` | position | `count_before` | yes | non-overlap | would change | yes |
| `wikiP39041_v30bcc` | position | `change_count` | no | non-overlap | would change | yes |
| `wikiP54000_v30bcb` | team | `count_before` | yes | start before end | would change | no |
| `wikiP54002_v30bcc` | team | `change_count` | no | start before end | depends on the day | no |
| `wikiP54012_v30bfl` | team | `first_vs_last` | yes | start before end | would change | no |
| `wikiP54018_v30blt` | team | `longest_tenure` | no | non-overlap and start before end | would change | yes |
| `wikiP54024_v30bcc` | team | `change_count` | no | non-overlap | would change | yes |
| `wikiP54028_v30blt` | team | `longest_tenure` | no | start before end | depends on the day | no |
| `wikiP54032_v30bcc` | team | `change_count` | no | start before end | would change | no |
| `wikiP54036_v30bcb` | team | `count_before` | no | start before end | would change | no |

By rule: non-overlap alone 6 (5 would change, 1 depends on the day), start before end alone 6 (4 and 2),
both rules 1, English label 1. Three of the 14 chains are also in the 42K and 104K volumes.

* **This release: the golds of the 104K volume judged by raters.** Eight raters took part: two researchers
  working on natural language processing or memory systems and six raters from outside the field. For each of
  the 120 questions of the 104K volume they judged whether the gold follows from the history's dated
  announcing sessions under the conventions of `wikistate/README.md`. Every question was judged by at least
  one of the two researchers and by three raters from outside the field: 88 questions by four raters and 32 by
  five (both researchers and three others), 512 judgments in all. Every judgment was "correct"; no rater left
  a comment, and no gold was disputed. Because every judgment fell in the same category, a chance-corrected
  agreement coefficient is undefined; raw agreement is 100%. Each rater was identified only by a letter code,
  and no personal data about the raters were collected. The rating pages showed the history's dated announcing
  sessions and asked the raters to judge from them; they did not show Wikidata. The raters returned their
  judgments to an author, who entered them on the rating site; the returned judgments and the site record are
  kept by the authors and are not part of the package.

## 9. Privacy and ethics

* **Public records.** The chains are filtered subsequences of public Wikidata role histories (values and start
  dates; section 4.1). Two of the 144 are role histories of characters of a novel, not of persons (`wikiP551004`,
  `wikiP551005`; section 4.1). For the other 142, whether the subject is a real person, a public figure, or
  alive, was not checked one by one. The last listed state is before 1900 for 28 of the 144 chains and from 2000
  or later for 88 (core set: 6 and 17 of 30). The 30 chains of the held-out set (section 3.7) are role histories
  of 30 further subjects of Wikidata statements; none of them was examined for whether the subject is a real
  person, a public figure, alive, or a character of a work of fiction. Their last listed state is before 1900 for
  12 and from 2000 or later for 10.
* **Pseudonyms.** Names in the session text were replaced; a strict scan of the package for the names of
  the 174 subjects known to the authors finds no person's name (full name, surname with title, first and last
  name). The same scan for the names of the 156 subjects of the hidden test set of the evidence-only set, 30 of
  whom are the subjects of the held-out histories (section 3.7), finds none either. Its rule "surname with title"
  matches 24 times in model outputs on title words, none of them a name: in the rows of `outputs/held_out/`, where
  a reader lists the titles of a position chain one after the other, one title word that starts a state value is
  also the surname of a subject of the release (4 chains; 19 reader traces and 5 answers). A line break, a list
  mark or a punctuation mark stands between the two words in every place.
  The scan covers subjects only: named relatives or friends invented by the rendering model may remain.
* **Re-identification is possible.** The sequence of values and dates is a quasi-identifier. Looking it up in
  Wikidata can lead back to the person. Removing the person ids does not prevent this, because the values are
  the content of the task. `data/reference/wikidata_links.jsonl` names the Wikidata item of each value
  (section 3.9). With it the lookup no longer has to resolve the labels of the values to items, and a single
  query can find the subject of a chain, for many chains at once: the file makes re-identification easier. The
  item ids of the persons stay outside the package.
* **Sensitive statements in borrowed text.** Borrowed sessions contain first-person statements about health
  and religion that were written by other people and now stand next to a role history taken from a
  person's Wikidata record. A
  rough keyword scan (own word list, false positives not removed; first-person user turns of borrowed
  sessions) counts 161 / 129 / 340 health turns in 78 of 144 / 28 of 30 / 29 of 30 histories and
  53 / 43 / 117 religion turns in 34 of 144 / 18 of 30 / 28 of 30 histories (14K / 42K / 104K), and 340
  health turns in 30 of 30 and 111 religion turns in 25 of 30 held-out histories (section 3.7). They were
  **kept and are disclosed here; they were not filtered**. Filtering would change the corpus bytes, and
  every run reported on this release would have to be repeated. Finance and other categories were not
  scanned.
* **The sessions are fiction.** They must not be read as statements by, or facts about, the persons whose
  role histories the chains come from. A chain is also not the person's complete record (section 4.1).
* **Ledgers and per-question outputs.** The files in `outputs/` (section 3.5) were produced by runs that
  read the pseudonymised release text. Their identifiers were mapped by the same rule as the corpus, and
  they went through the same scans as the corpus: no Wikidata item id, no original name of a subject under
  the strict rule (full name, surname with title, first and last name). As in the corpus, a single first or
  last name is not a hit of that rule; borrowed text and model output hold common given names. The files
  repeat chain values, dates and borrowed session text, so everything said above about re-identification and
  about sensitive statements applies to them as well. The ledgers turn what a history says into cards
  (entity, slot, value), and some cards were written from borrowed sessions that speak about health or
  religion. By a match of the slot name against two short word lists (the authors' own lists; false
  positives, such as a card about a pet's medication, were not removed), 18 / 82 / 173 cards at 14K / 42K /
  104K concern health (in 13 / 23 / 30 of the 30 histories) and 6 / 23 / 59 concern religion (in 4 / 11 /
  25); 220 of the 273 health cards and 87 of the 88 religion cards name the user of the history as their
  entity. These cards restate what other people wrote in the borrowed sessions. They are not facts about the
  persons whose role histories the chains come from. By the same match the ledgers of the held-out histories
  (`outputs/held_out/`, section 3.7) hold 198 health cards (in 27 of the 30 histories) and 61 religion cards
  (in 24).
* **Reader inputs and store texts of the thirteen systems.** The files of section 7.4 repeat borrowed session
  text and hold text that the systems' models wrote from it (memories, graph edges and entity summaries,
  extracted triples, facts and records, timeline lines), which can restate the health and religion statements
  of the borrowed sessions. They carry the identifiers of the corpus; the store texts leave out the ids of the
  systems' own stores (users, groups, points, episodes); the reader inputs are as the readers received them,
  with the record numbers of the A-TMA-style system and the file agent's file names; and they went through the
  scans of the corpus. One placeholder name
  that Engram's model gave the user, the string for which the first-run neutral-prompt rows of Engram are left
  out (section 3.5), is masked in the two Engram input records that hold it (section 7.4).
* **Three requests to users** (requests, not licence conditions; `data/LICENSE-DATA.md`, section 6):
  1. please do not try to re-identify the persons behind the chains;
  2. please do not infer anything about real people from the data;
  3. please do not use the data to train models.

  Whatever the use, the personal data in the package and the upstream terms remain for each user to assess.
* **Contact and removal requests.** Questions, issues and removal requests are received through
  the issue tracker of the repository (https://github.com/jeremyz12/wikistate/issues). A removal request concerning a person behind a chain is answered within 14 days and
  leads to a new release without that chain (section 11). `data/LICENSE-DATA.md`, section 8, says the same.
* Language models rendered the announcing lines, answered and judged. Language models were also used in the
  selection probe (section 4.2), in reading again from Wikidata revisions the statements of 13 chains (section
  4.1), in the sentence-by-sentence reading of the audited histories (sections 6.1 and 6.4), in the reading of
  text issues (section 6.8), as reviewers of state chains of an early version, and in the comparison of 60
  chains with Wikidata (section 8). What people did is said where it was done: one human reviewer judged 84
  chains of an early version, one author verified 14 flagged cases, and a group of raters, identified only by
  letter codes, judged the golds of the 104K volume (who they were, the coverage and the outcome: section 8).

## 10. Licence

| Part | Licence |
|---|---|
| Announcing lines, companion lines, hard-negative lines, questions, golds, metadata, the evidence-only set (text rendered and edited for this dataset) | CC BY 4.0 |
| Code in this package | MIT (`LICENSE`), except the quoted prompt of the last row and one function adapted from graphiti-core 0.29.3, which stays under the Apache License 2.0 (`LICENSE`; licence text in `LICENSE-Apache-2.0.txt`) |
| State chains (Wikidata statements) | CC0 1.0 |
| Wikidata items of the values and the JSON-LD export of the chains (`data/reference/wikidata_links.jsonl`, `data/reference/wikistate_chains.jsonld`) | CC0 1.0 |
| Borrowed sessions | STALE, CC BY 4.0; modified, eight kinds of change listed in `data/LICENSE-DATA.md`, section 3 |
| The part of the borrowed sessions that comes from LongMemEval | MIT, Copyright (c) 2024 Di Wu; notice in `data/third_party/LongMemEval_LICENSE` |
| Material upstream of LongMemEval (ShareGPT, UltraChat) | not assessed; check the terms yourself |
| Clean variant of the core set (`data/clean_variant/`) | the licences of the core set from which it was derived (the rows above; `data/LICENSE-DATA.md`); the assistant replies that a model wrote for the variant: CC BY 4.0, as other text produced for this dataset (`data/clean_variant/README.md`, *Licence*) |
| Ledgers, per-question outputs, reader inputs and store texts of the reported runs | text produced by the runs: CC BY 4.0; quoted corpus text keeps the licence of its source (`data/LICENSE-DATA.md`, section 9) |
| The reader prompt of Step 6 of the reference design (the constant `READER_PROMPT` of `qvf_reference/prompts.py`, the file `qvf_reference/prompts/step6_reader_user_template.txt`, and its copy in `docs/QVF_REFERENCE.md`, section 7) | third-party text, quoted unchanged from the StateMemBench paper (arXiv:2608.19652, Appendix F.1); not covered by the MIT licence of this package; the terms of its source were not checked (`data/LICENSE-DATA.md`, section 10) |

The eight changes made to the STALE material: selection; truncation; sentence deletion; re-assembly into
other histories; insertion of lines written for this dataset; de-duplication; sentence moves; new dates.
The upstream notice files were not on the build machine: the notices in this package were written from the
standard licence texts and the reported copyright line, and have not been compared word for word with the
upstream files. The terms that apply to the output of the rendering model were not checked.

## 11. Maintenance

* Every file is frozen by sha256 in `RELEASE_MANIFEST.json`. A correction makes a new revision with a new
  manifest; reported numbers are tied to the revision they were measured on. All results in the paper on
  the three volumes were measured on the r2 corpora of this package, which release r3 ships unchanged, or
  on parts of them, except two runs on changed inputs (830 filler statements removed, section 6.4; 90
  questions reworded, the paper's appendix on systems and readers). The paper's results on the long
  extension and the held-out set were measured on the histories of sections 3.6 and 3.7.
* **Availability and maintenance.** WikiState is hosted at https://github.com/jeremyz12/wikistate and archived with a DOI at
  https://doi.org/10.5281/zenodo.25326887. Each release is a versioned snapshot whose files are fixed by the SHA-256 values of
  `RELEASE_MANIFEST.json`, and reported results are tied to the release on which they were measured.
  Corrections are published as a new release with a change log; no file of a published release is changed.
  Issues and removal requests are received through the issue tracker of the repository (https://github.com/jeremyz12/wikistate/issues); a removal request concerning a person
  behind a chain is answered within 14 days and leads to a new release without that chain. The resource
  is maintained by the authors for at least 3 years.
* Known defects are listed in sections 4.1 and 6 and are not planned to be repaired in v3.0c. A later
  version would be a new corpus, not a patch.
* Removal requests: see section 9 and the item on availability and maintenance above.

## 12. Where each figure can be checked

| Figures | Where |
|---|---|
| Counts of histories, sessions, turns, states, questions; storage form; golds | `python -m wikistate.loader`; `tests/`; `RELEASE_MANIFEST.json` |
| Question statistics (sections 3.2, 6.5) | `data/reference/questions_<V>.meta.json`, field `summary` |
| Date precision of chain states (section 6.6: 231 states, 87 chains) | `data/reference/chain_date_precision.json` |
| JSON-LD export of the chains: 174 chains, 692 roles (section 3.9) | `data/reference/wikistate_chains.jsonld`, `tools/chains_to_jsonld.py`, `tests/test_chains_to_jsonld.py` |
| Off-prior and precision-safe questions, paired margins over question-blind rule 3 (descriptive) | `RESULTS_extra.md`, `wikistate/extra_scores.py`, `tests/test_extra_scores.py` |
| Wikidata links: 174 chains, 692 states, 511 distinct value items (section 3.9) | `data/reference/wikidata_links.jsonl`, `tests/test_wikidata_links.py`; that no item of a person and no statement id is in the file was checked by the build against the collection records, which are not in this package |
| Clean variant: changed turns, removed statements, new replies, recall of the question-blind rules, reference rows (section 3.10) | `data/clean_variant/` (its `README.md`), `outputs/clean_variant/rows/`, `tests/test_clean_variant.py`, `RESULTS.md` |
| Construction counts of r2 (section 4, item 6), size of the borrowed-session pool | `data/reference/build_provenance.json` |
| Eras, turn lengths (sections 3.1, 6.6) | recount from `data/reference/corpus_<V>.json` |
| States whose value lies in the first 400 characters of the session (section 3.1) | recount from `data/reference/corpus_104K.json`: the session of state `i` is the one with `chain_index = i`; the count depends on how the five turns are rendered (36 with role labels, 37 without) |
| Tokens per history | recount with `o200k_base`, each turn rendered as one line "role: content" |
| States per chain, no repeated value (section 4.1) | recount from `data/reference/corpus_14K.json` |
| Statements left out by the chain rules, the two chains that are not persons, the probe (sections 4.1, 4.2) | reported by the authors from zero-cost replays on the collection records, which hold the persons' names and Wikidata item ids and are not in this package; the probe counts also use the counters printed by the build runs; the kind of entity of the two chains was read on Wikidata |
| Golds that depend on the synthetic day (section 6.6) | can be recounted from `data/reference/`: give every state listed in `chain_date_precision.json` its whole year or month, keep the chain strictly increasing, and ask for each question of `questions_14K.jsonl` whether another answer is possible (the authors' recount on the package files gives 102 and, with 1 January dates as years, 125); `wikistate/extra_scores.py` recounts both and gives 97 for the 576 questions at 104K, another set of questions (`RESULTS_extra.md`, section 2) |
| Text issues of the announcing lines (section 6.8) | the listed states can be read in `data/reference/corpus_<V>.json` (the session with `chain_index` = state number − 1); the scans that found them are not in this package |
| The check of 60 golds and the early review (section 8) | reported by the authors; the review records are not in this package |
| Residual cues, gate run (section 6) | the paper (its section on cleaning and residual cues, and the reference points of its appendix on ablation); the underlying logs are not in this package |
| Baseline results (section 7) | the accuracies of the reference design, of Claude Haiku 4.5 on the full history, of the question-blind rules and of the thirteen systems (first run and rerun, every reading except the first-run neutral-prompt reading of Engram, section 3.5) can be recounted from the judge verdicts in `outputs/` (`python -m wikistate.eval_wikistate --judge archived`; `outputs/index.json` gives the counts), and the reader inputs of the reference design can be rebuilt from its ledgers (`python -m qvf_reference verify`); the intervals and paired tests are the authors' computations on these rows (those of the thirteen systems in section 7.2 are recomputed by `python -m systems_reference.stats`), and the accuracies of Claude Sonnet 5 on the complete history can be recounted the same way from `outputs/core_additions/readers/sonnet5_full_history_<V>.jsonl` (section 3.8), while the numbers of its cut read and of its read with output limit 4,000 are those of the paper (their rows are not in this package); the reader inputs of the thirteen systems are in `outputs/systems/inputs/` (section 7.4); the rows of GPT-5-mini, of Claude Sonnet 5, of the seven systems at 14K and 42K and of the newest-value-only ledger (section 3.8) are recounted the same way (`RESULTS.md`; `tests/test_core_additions_rows.py`) |
| Store audit of the thirteen systems (section 7.4) | `python -m systems_reference.audit --reading main --check` and `--reading as_configured --check` recompute the step of every wrong answer from `outputs/`, the chains and the histories |
| Further histories (section 3.6) | the counts can be recounted from `data/further_histories/` (`tests/test_further_histories.py`; `data/further_histories/reference/facts.json`); the token counts need the `o200k_base` tokenizer; the rows of the reference design, the plain readers, rule 3, BM25 and txtai on these histories are in `outputs/further_histories/` (section 3.8), and the other results on them are reported in the paper only |
| Held-out histories (section 3.7) | the counts can be recounted from `data/held_out_histories/` (`tests/test_held_out_histories.py`; `data/held_out_histories/reference/facts.json`); the token counts need the `o200k_base` tokenizer; the correct answers, the wins and losses and the exact p value can be recounted from the judge verdicts in `outputs/held_out/` (`python -m wikistate.eval_wikistate --questions data/held_out_histories/reference/questions_104K_held_out.jsonl --judge archived`, with `--baseline` for the paired counts), and the reader inputs of the reference design can be rebuilt from its ledgers (the same test); the draw, the counts made on the builder's records of the filler pool, the shares kept by the question-blind rules and the interval are reported by the authors (the records are not in this package); the later runs on this set are reported by the authors (`docs/PAPER_DETAILS.md`), and their rows are not in this package, apart from those of GPT-5-mini (section 3.8) |
| Cards on health and religion in the ledgers (section 9) | recount from `outputs/qvf/ledgers/<V>/<uid>.json`: a card is counted when its `slot`, in lower case, contains one of `health`, `medic`, `diagnos`, `illness`, `disease`, `symptom`, `allerg`, `therap`, `surgery`, `injur` (health) or one of `relig`, `church`, `faith`, `spiritual`, `prayer`, `worship`, `bible`, `mosque`, `temple`, `synagogue` (religion); the second count is of the cards whose `entity`, in lower case, is `user` |
| Value-on-date questions, reference rows on the long extension and the held-out set, recent-dates subset, hard negatives, model-assisted check of the audit (section 3.8) | `RESULTS.md` (`python -m wikistate.results_table --check`); `tests/test_value_on_date.py`, `tests/test_value_on_date_reference_lines.py`, `tests/test_reference_rows_576.py`, `tests/test_recent_subset.py`, `tests/test_analyses_r7.py` recount the figures of section 3.8 from the shipped files; the intervals, p values and verdicts of the pre-specified comparisons are reported by the authors from the run records, which are not in this package |
| Sensitive-statement scan, LongMemEval lower bound | reported by the authors from zero-cost scans of the source corpora; the scan scripts are not in this package |

## 13. What release r3 corrects in the r2 datasheet

| r2 datasheet | r3 |
|---|---|
| section 4, item 1: chains are "Wikidata statements with start-time qualifiers" | a chain is a filtered subsequence; an end-time qualifier is required as well; rules and counts in section 4.1 |
| no mention of a selection probe; section 4, item 7: "Models were used once" | the probe is described in section 4.2, with the counts that can be reconstructed; models were called at two points of the original construction, and section 9 lists where else a language model read text |
| sections 6.1 and 6.4: "new text was read by one reader"; "8 histories per volume were read sentence by sentence" | the readers were language models, not persons; the labels of section 6.4 are model labels |
| section 6.6: coarse dates "were given a day" | 231 states; 102 of the 576 golds of the 14K volume depend on that day (97 of the 576 questions at 104K, another set of questions; `RESULTS_extra.md`, section 2) |
| section 6.7: "One language (English)" | a few borrowed turns quote words in another script |
| no list of text issues | section 6.8 |
| section 7: thirteen systems, first run; "no system was re-read with a neutral prompt"; "One run per system"; Mem0 with 20 items per question; negative timestamps for Engram | sections 7.2 and 7.3: seven adapters fixed and rerun on 2026-10-05; neutral-prompt column |
| section 8: a check of 60 golds by one person, "pending"; "No model output is used as a substitute for it" | the check was not carried out in that form. Section 8 reports what was done instead: a recomputation of the 60 golds, a comparison of the 60 chains with Wikidata by a language model, and one author's verification of the 14 cases the model flagged; the other 46 were not checked on Wikidata by a person. The golds of the 104K volume were later judged by raters against the histories (who they were, the coverage and the outcome: section 8) |
| section 8: the early review counted in questions | counted in state chains; the reviewer's timing, the model reviewers (named as such, with the one that was set aside) and both kappa pairs are given |
| section 9: "The chains are public Wikidata role histories" of real persons | "filtered subsequences of public Wikidata role histories"; two of the 144 chains are characters of a novel, not persons |
| section 10: no third-party text in the code | the reader prompt of the reference design is quoted from another paper (last row of the table of section 10); one function of `systems_reference/adapters/graphiti.py` is adapted from graphiti-core 0.29.3 and stays under the Apache License 2.0 (section 10, row "Code in this package") |
