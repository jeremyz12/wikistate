# Glossary of the terms of `RESULTS.md`

Every term, set name, reading and scoring that `RESULTS.md` uses, in one or two lines, with the file (and
section) that defines it. Where two names mean the same thing, both are given. Section numbers refer to the
files named.

## Data

| Term | Meaning | Defined in |
|---|---|---|
| history | One long first-person chat log (dated sessions of turns) built around one chain; the unit that a system reads and over which intervals are bootstrapped. | `wikistate/README.md`, *Entry fields*, *Sessions* |
| chain, state, chain state | The ordered dated values (three to eight, no value twice) of one attribute of one person: a filtered subsequence of that person's Wikidata statements. A state is one value with its start date. | `wikistate/README.md`, *What a chain is*; `docs/DATASHEET.md`, section 4.1 |
| slot | The attribute that changes in a history: `employer`, `position`, `team` or `residence` (Wikidata P108, P39, P54, P551). | `wikistate/README.md`, *Entry fields* |
| gold | The correct answer of a question, computed by code from the chain and the reference date; no gold was written by hand. | `wikistate/README.md`, *The four question types* |
| 14K, 42K, 104K | Historical length labels of a history (rendered characters divided by 3.7); counted with `o200k_base`, about 10K, 31K and 85K tokens. The versions of one history share chain, announcing sessions and questions. | `README.md`, *The three volumes*; `docs/DATASHEET.md`, section 3.1 |
| volume, 14K volume | One of the three corpora `data/*/corpus_<V>.json`. The 14K volume has 144 histories and 576 questions; the 42K and 104K volumes have the 30 histories of the core set. | `README.md`, *The benchmark in brief*, *The three volumes* |
| core set | 30 histories at all three lengths with the same 120 questions at each length; every result on the volumes uses these questions. | `README.md`, *The benchmark in brief* |
| long extension (= further histories) | 104K histories for 84 further chains of the 14K volume (336 questions). They hold the development chains of QVF, so they are not held out. | `README.md`, *Further histories at 104K*; `data/further_histories/README.md` |
| development chains | Chains that were used while QVF and the cleaning rules were developed; results on them are not held-out results. | `docs/DATASHEET.md`, section 3.8 (*Reference rows on the long extension*) |
| held-out set (= held-out histories) | 30 histories at 104K on chains outside the 144, built after QVF was frozen (120 questions). Tune nothing on it. | `README.md`, *Held-out histories at 104K*; `data/held_out_histories/README.md` |
| all 576 questions at 104K | The core set (120), the long extension (336) and the held-out set (120) together: the 144 chains that have a 104K history. | `README.md`, *Results, reporting a result, metadata* |
| recent-dates subset | The 64 of those 144 histories in which every session is dated on or after 1990-01-01 (256 questions), defined after the runs from session dates only; it also changes the mix of slots. | `README.md`, *Recent-dates subset*; `data/reference/recent_subset_104K.json` |
| hard negatives | First-person lines about another person's change or about an earlier change of the same attribute, added to the long histories for density. | `outputs/analyses/hard_negatives/README.md` |
| clean variant (of the core set) | The 30 histories of the core set at 104K with the filler statements on the attribute that a model-assisted audit flagged removed, and with assistant replies written by a model after the announcing turns; the questions and golds are those of the core set. A variant, not the primary set: every number on it is descriptive, the pre-specified verdict of the pilot on acknowledged replies is refuted (`docs/DATASHEET.md`, section 6.2), and `RESULTS_extra.md` covers it only in section 2 (accuracy on precision-safe questions, descriptive). Its line set in `RESULTS.md` is `clean variant of the core set, 104K`. | `data/clean_variant/README.md`; `README.md`, *Clean variant of the core set*; `docs/DATASHEET.md`, section 3.10 |

## Question types

| Term | Meaning | Defined in |
|---|---|---|
| `change_count` | How many times the value changed as of the reference date (the initial value is not a change). | `wikistate/README.md`, *The four question types* |
| `count_before` | How many different values were held strictly before the reference date. | same |
| `longest_tenure` | Which value was held longest as of the reference date. | same |
| `first_vs_last` | The first value and the most recent value as of the reference date. | same |
| the two count types | `change_count` and `count_before`. | same |
| value-on-date questions | A fifth type, kept in its own folder: "What <slot> did I have on <date>?", one question per chain state (120 on the core set, 150 on the held-out set). | `data/value_on_date/README.md` |

## Scorings and statistics

| Term | Meaning | Defined in |
|---|---|---|
| archived judge | The verdict of the paper's model judge (Claude Opus 5), stored in each row as `judge_correct`; the scoring of every accuracy in the paper. | `RESULTS.md` (top); `docs/judge_prompt.md`; `docs/SYSTEMS_REFERENCE.md`, section 2 (*Judge*) |
| deterministic scorer | `wikistate/match.py` (`--judge match`): no model, no key; stricter than the judge where an answer paraphrases a value. | `wikistate/README.md`, *Deterministic scorer* |
| agreement | Rows on which the two scorings give the same verdict. | `RESULTS.md`, *Value-on-date questions* |
| 95% interval | Percentile bootstrap over the histories of a file (each history keeps all its questions; 10,000 resamples); descriptive. | `RESULTS.md` (top) |
| declines, abstention | An answer that says it has no information. The archived-judge columns count it as correct when the judge accepted it. | `docs/DATASHEET.md`, section 3.8 |
| `correct_main` | Field of the rows run on 2026-12-17: the pre-specified reading of those runs, which also counts a declining answer of the two count types as wrong. | `docs/DATASHEET.md`, section 3.8; `data/value_on_date/README.md` |
| pre-specified | A rule or claim written down before the run; verdict words then are confirmed, refuted or not decidable. | `docs/DATASHEET.md` (opening paragraph) |
| descriptive | No rule was written down before the run; no verdict is drawn. | same |
| answer priors | What an answer that ignores the history scores: a constant (the most frequent gold) for the two count types, the chain's first value for `longest_tenure`. | `RESULTS.md`, *Answer priors*; `docs/DATASHEET.md`, section 6.5 |
| row file | A JSONL file with one row per question: the answer, the archived verdict and the run's fields. | `README.md`, *Which file does what* |
| reference rows (long extension), further rows (held-out set) | Row files added on 2026-12-17 or converted then from earlier run records: on the long extension (`outputs/further_histories/`) and, for rule 3, BM25 and txtai, on the held-out set (`outputs/held_out_additions/`). | `docs/DATASHEET.md`, section 3.8 |
| `outputs/index.json`, `outputs/index_additions.json` | The list of row files with system, run, reading and number of correct answers; the second lists the files added after the first was frozen. | `README.md`, *Package contents* |

## Systems and readers

| Term | Meaning | Defined in |
|---|---|---|
| reference design of the paper (QVF) | Writes a dated ledger once per history (Steps 1-5; Steps 1-4 never see a question), then a reader answers from the whole ledger (Step 6). All model steps use Claude Haiku 4.5. | `README.md`, *The reference design (QVF)*; `docs/QVF_REFERENCE.md` |
| first read, second read | Two reads of the same written ledger by the Step-6 reader; the ledger is written once, so variation on the writing side is not measured. | `docs/DATASHEET.md`, sections 3.5 and 7.1 |
| one read | A single read of the ledger (the value-on-date rows). | `data/value_on_date/README.md` |
| Claude Haiku 4.5 on the full history, plain prompt (plain reading, plain reader); at 104K: Claude Haiku 4.5 on the last 400,000 characters of the full history | The reader is given the whole history and the question under a plain prompt; the whole answer is judged. At 104K every history is longer than 400,000 characters, and every 104K row file of this reader (core set, long extension, held-out set, value-on-date questions, hard-negative comparison) read the history cut to its last 400,000 characters, so its line in `RESULTS.md` and `RESULTS_extra.md` says so; the row field `context_chars` gives the characters read, and `tail_guard`, `truncated_by_tail_guard` and `chars_untruncated` record the cut where the rows have them. On the core set all 120 announcing sentences were inside the cut. | `docs/DATASHEET.md`, sections 3.5 and 7.1 |
| GPT-5-mini on the complete history | GPT-5-mini (default reasoning, at most 8,000 output tokens) given the whole history without a cut (row field `truncation`); long extension, core set at 14K, 42K and 104K, held-out set. | `docs/DATASHEET.md`, section 3.8 |
| Claude Sonnet 5 on the complete history, plain prompt | Claude Sonnet 5 given the whole history without a cut (row field `truncation`) under the plain prompt, extended thinking disabled and no temperature sent (`reader_params`), at most 800 output tokens (`reader_max_tokens`); the whole answer is judged; core set at 14K, 42K and 104K. Its rows have a field list of their own. | `docs/DATASHEET.md`, sections 3.8 and 7.1 |
| question-blind rule 1, 2, 3 + Claude Haiku 4.5 | Model-free rules select text without seeing the question; Claude Haiku 4.5 answers from that text. Rule 1: unanswered new proper names, ranked; rule 2: the same as a threshold; rule 3: first person plus proper name, ranked by topic incoherence. Rules 1 and 2 are the paper's rule A in its two forms, rule 3 its rule B (the recall of each row of the table in section 6.2 identifies it). | `docs/DATASHEET.md`, sections 3.5, 6.2 and 6.3 |
| thirteen memory systems | Mem0, Graphiti, Engram, HippoRAG 2, A-MEM, ConvMemory v3, txtai, lgstore (a LangGraph `InMemoryStore`), BM25, and four authors' re-implementations. | `docs/SYSTEMS_REFERENCE.md`, section 3.1 |
| authors' re-implementation | Systems whose code the authors wrote after a paper or a blog post, not the original code: the Timeline in the style of TReMu, the Letta-FS-style file agent, A-TMA-style and MemoryBank-style. | `docs/SYSTEMS_REFERENCE.md`, section 3.1 |
| Graphiti (Kuzu backend) | graphiti-core 0.29.3 through its Kuzu driver; the engine under it was LadybugDB 0.19.0. | `docs/SYSTEMS_REFERENCE.md`, section 6 |
| Engram (`engram_bt` in file names) | The Engram system; `engram_bt` is the file-name stem of its rows. | `docs/SYSTEMS_REFERENCE.md`, section 3.1 |
| first run | The run of all thirteen systems on 2026-10-01. | `docs/SYSTEMS_REFERENCE.md`, section 3.2 |
| rerun with the fixed adapters | The run of 2026-10-05 of the seven systems whose adapter (written by the authors) had a defect; each defect and fix is listed. | `docs/DATASHEET.md`, section 7.3; `docs/SYSTEMS_REFERENCE.md`, section 3.2 |
| chat prompt | The shared reader prompt of the memory systems: Claude Haiku 4.5, temperature 0, 300 output tokens, retrieved items as MEMORIES. | `docs/SYSTEMS_REFERENCE.md`, section 2 |
| ten whole sessions, chat prompt, Claude Haiku 4.5 | The reading of the BM25 and txtai rows added on 2026-12-17: the ten top sessions, not cut, under the chat prompt. | `docs/DATASHEET.md`, section 3.8 |

## Readings of a memory system

A reading is how the items retrieved for a question were given to the reader. File names end in the reading.

| Term | Meaning | Defined in |
|---|---|---|
| main reading | The reading reported for a system: as configured for six systems, uncut for the seven that return whole sessions (written down before the first run); field `main_reading_of_the_system` of `outputs/index.json`. | `docs/DATASHEET.md`, section 7.2 |
| as configured | Each retrieved item cut at 400 characters, as the adapter was configured. | `docs/DATASHEET.md`, section 7.2; `docs/SYSTEMS_REFERENCE.md`, section 3.1 |
| uncut | The same retrieved sessions from the same store and ranking, passed to the reader whole; only for the seven systems that return whole sessions (HippoRAG 2, lgstore, A-MEM, txtai, ConvMemory v3, MemoryBank-style, BM25). | `docs/SYSTEMS_REFERENCE.md`, sections 3.1 and 3.2 |
| neutral prompt | The same items read again under a plain prompt ("the complete record of my past conversations", 800 output tokens) instead of the chat prompt; the items are those of the reading named in the row field `items_of_reading`. | `docs/SYSTEMS_REFERENCE.md`, section 2; `docs/DATASHEET.md`, section 7.2 |
| unfixed ranking | A-TMA-style only: the first-run ranking applied to the store written in the rerun. | `docs/SYSTEMS_REFERENCE.md`, section 3.2; `docs/DATASHEET.md`, section 7.3 |
| uncut reading of the rerun on the core set (BM25); uncut reading of the first run on the core set (txtai) | In the 576-question tables, the core-set column of BM25 is `outputs/systems/rerun/bm25_uncut.jsonl` (the rerun with the fixed adapters) and that of txtai is `outputs/systems/first_run/txtai_uncut.jsonl` (the first run); on the other two sets both read ten whole sessions. | `wikistate/results_table.py` (the lines of the 576-question table) |

## Hard-negative comparison

| Term | Meaning | Defined in |
|---|---|---|
| unchanged (same-day control) | Claude Haiku 4.5 on the unchanged 104K histories, read on the same day as the two other conditions (neutral prompt, cap 800, last 400,000 characters). | `outputs/analyses/hard_negatives/README.md` |
| all hard negatives removed | The same read with all 2,403 hard-negative lines removed. | same |
| hard negatives cut to the 14K count | The same read with the 1,803 lines added for density removed, so that the count of the 14K history is left. | same |

## Value-on-date reference lines

| Term | Meaning | Defined in |
|---|---|---|
| reference lines | Three lines run later on 2026-12-17 as descriptive references on the value-on-date questions: BM25 on both sets and rule 3 on the held-out set (`outputs/value_on_date/reference_lines/`). | `docs/DATASHEET.md`, section 3.8 |
