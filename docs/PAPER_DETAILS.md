# Details of the runs

These passages give details of the runs behind WikiState. The paper has four pages and no appendix. The documents of this package were written alongside a longer manuscript of the same work, which was not published. The passages below give the details that its appendix stated in short form: the appendix letters, the section numbers written with §, the table numbers and the notes of the tables are those of that manuscript, and so is every result below that the four pages do not state. The table of plain reading by nine readers (section *Readers of Table 5*) was added for this build, and the last section lists the runs added after the first build of this package.

## Appendix A. Systems, prompts and rules

### Versions as run

The following versions were run: mem0ai 2.0.16 (GPT-4o-mini; the optional keyword search was not installed), graphiti-core with Kuzu and Haiku 4.5, and hipporag 2.0.0a3 (GPT-4o-mini). A-Mem also calls GPT-4o-mini.

### Models, temperature and run dates

The models were `claude-haiku-4-5`, `claude-sonnet-5`, `claude-opus-5` and `gpt-5-mini`. Sonnet 5 and GPT-5-mini were sent no temperature, nor was Haiku 4.5 with extended thinking (the API's default, 1, applies). The runs on v3.0c and the long extension were made on 1–3 October 2026, the adapter rerun on 5 October and the later reads on 6–17 October; the runs of 15–17 October are listed in the last section.

### Departures from the log

1. Rule (ii) of Appendix A assumed the same questions. The volumes differ in reference dates and golds, so questions were paired by chain and question type.
2. The systems' pilot failed its pass condition as written (parse retries); only rate-limit retries were counted.
3. The systems' scoring script was frozen after its first run.
4. The uncut reading as main result for seven systems was written into the log before the run and approved explicitly only after it.
5. The Sonnet 5 pilot failed its output-cap condition; the full set was run and the arm with cap 4,000 was added.
6. On the held-out set, GPT-5-mini was read after the Haiku 4.5 lines, not beside them as the log had it (one launcher per output folder); each comparison stayed within one day.
7. The comparisons with the other-person cards kept and with the extractor's slot index were logged with an output cap of 800. Their trials on 20 questions failed the logged check (too many answers at the cap or without an answer line); both, each with a new same-day QVF read, were then read at a cap of 4,000 under rules added to the log before these reads, when a same-day QVF read at the cap of 800, whose 120 outputs equal those of the read at 4,000, had already been scored. The comparisons at 800, and an arm that kept every card Step 4 deletes, were not run in full.

## Appendix C. Systems and readers on the core set

### Reader with reasoning (Table 7)

GPT-5-mini's plain reading loses 23.3 points from 14K to 104K ([15.0, 31.7]; confirmed) and takes 98.5K input tokens per question at 104K (on the ledger: 1,996, 5,899 and 16,492). On the ledger it loses 18.3 points from 14K to 104K (27/5), and on a 42K development volume the ledger cost it 10.8 points (p=0.015; Table 8).

Against QVF with Haiku 4.5, the difference is +8.3 points for QVF at 14K (15/5, p=0.041) and +3.3 at both 42K (19/15, p=0.61) and 104K (31/27, p=0.69); all three were computed after the runs. On the long extension it is +11.3 (73.5% against 62.2%; by history p=0.022; not confirmed at the split threshold of 0.0167; Table 8, note 1; reader settings differ), from -5.6 on the 36 employer histories to +31.6 on the 19 position histories (descriptive). On the held-out set: see the last section.

### Readers of Table 5

**Plain reading by nine readers.** In plain reading a reader gets the history and the question under the neutral prompt. The table gives the accuracy (%) on the core set (120 questions of four types; model judge Claude Opus 5), sorted by the 14K column; the line of Claude Sonnet 5 is from Table 3, that of GPT-5-mini from Table 7 and the others from Table 5. The four-page paper plots these nine lines in its Figure 1b. Every 104K history is longer than 400,000 characters, and the column *input at 104K* says which readers read all of it.

| Reader | 14K | 42K | 104K | loss from 14K to 104K (points) | output cap (tokens) | input at 104K | rows in the package |
|---|---|---|---|---|---|---|---|
| GPT-5-mini (default reasoning) | 87.5 | 79.2 | 64.2 | 23.3 | 8,000 | complete history | yes |
| Claude Sonnet 5 | 75.8 | 65.0 | 45.0 | 30.8 | 800 | complete history | yes |
| Gemma 4 31B | 62.5 | 42.5 | 38.3 | 24.2 | 2,000 | last 400,000 characters | no |
| Qwen3.5 27B | 52.5 | 42.5 | 35.8 | 16.7 | 800 | last 400,000 characters | no |
| GPT-4.1-mini | 47.5 | 28.3 | 16.7 | 30.8 | 2,000 | last 400,000 characters | no |
| Claude Haiku 4.5 | 45.0 | 16.7 | 7.5 | 37.5 | 800 | last 400,000 characters | yes |
| Gemma 4 12B | 44.2 | 21.7 | 16.7 | 27.5 | 2,000 | last 400,000 characters | no |
| Claude Haiku 5.5 | 32.5 | 19.2 | 7.5 | 25.0 | 2,000 | last 400,000 characters | no |
| Qwen3.5 9B | 31.7 | 17.5 | 9.2 | 22.5 | 800 | last 400,000 characters | no |

The rows of GPT-5-mini, Claude Sonnet 5 and Claude Haiku 4.5 are scored in `RESULTS.md`. The per-question outputs of the other six readers carry internal identifiers and are not in this package, so their lines cannot be recomputed from it; they lose 16.7 to 30.8 points from 14K to 104K, and these losses are descriptive (no verdict). The two paragraphs below give their settings and how many of their answers the output cap cut. For the four local readers the Ollama context window (`num_ctx`) at 14K, 42K and 104K was 28,672, 57,344 and 131,072 tokens for Qwen3.5 and 24,576, 49,152 and 110,592 tokens for Gemma 4; the runner stops when a prompt plus the output cap comes within 64 tokens of the window, the longest prompts had 99,383 tokens (Qwen3.5) and 101,356 (Gemma 4), and none of the 1,440 plain answers is marked as a suspected overflow.

**Qwen3.5.** Qwen3.5 ran on 7 October as the Ollama tags `qwen3.5:9b` and `qwen3.5:27b` on local GPUs, with thinking off and the default presence penalty, and was sent Haiku 4.5's requests; verdicts are by a sign-flip test by history. The 800-token output cap cut 17–29 of the 120 ledger answers per cell (1–9 of them judged correct, some on an unfinished last line) and 16–39 of the plain ones.

**Five further readers.** They ran on 10 October with the same requests, a cap of 2,000 on both lines and no reasoning or thinking: `claude-haiku-5-5`, `gpt-4.1-mini-2025-04-14`, the Ollama tags `gemma4:12b` and `gemma4:31b` (on local GPUs) and, through the ledger only, `claude-sonnet-5`. Sonnet 5's gain pairs these answers with its plain answers of 1 October at a cap of 800 (1 / 15 / 15 of 120 at the cap; 104K: cut). The two Claude models ran at the API's default temperature and effort, the others at temperature 0; Gemma 4 kept its tags' other sampling defaults. No ledger answer reaches the cap of 2,000 (plain answers at the cap, of 120: GPT-4.1-mini 1 / 1 / 15, Gemma 4 12B 0 / 0 / 6, Haiku 5.5 and Gemma 4 31B 0), and no request was declined.

### Data integrity

At 104K the logs show no rate-limit retry, 98 lines of parse retries (A-TMA-style: 63, with 19 sessions without a record; Graphiti: 35) and 61 parse errors (A-Mem: 56, Graphiti: 4, HippoRAG 2: 1); their effect on the stores is unmeasured. The reader's output cap was reached in 6 timeline answers (effect unmeasured).

### Adapter defects

Seven adapter defects were fixed and the systems were rerun once, four days later; every accuracy stayed on par (paired p≥0.33).

| System | Defect | Accuracy before -> after (%) |
|---|---|---|
| Mem0 | 20 items were returned, not 10 | 2.5 -> 4.2 |
| ConvMemory v3 | validity notes arrived empty | 4.2 -> 5.8 |
| A-TMA-style | boosts matched substrings; store rewritten | 30.8 -> 26.7 |
| MemoryBank-style | 30 questions took the cut-off date as today | 5.8 -> 5.0 |
| BM25 | tokens kept punctuation | 4.2 -> 4.2 |
| Engram | 50 pre-1970 dates printed as negative seconds; store not rebuilt | 5.0 -> 5.8 |
| Letta-FS | no answer requested in the last round; 19 unfinished answers, now none | 26.7 -> 30.8 |

Not fixed were the basic retrieval calls (Engram, Graphiti), the MemoryBank-style weights after the question's date, the A-TMA-style boosts from question words, and Letta-FS's 60-line display and 12 rounds.

### Systems at 14K and 42K

Seven systems were run once per length (one write, one judge) on 9 October, after the 104K runs (QVF and plain reading: 1 October), with the reading and adapter of their main result at 104K. They are the three most accurate at 104K (ours), three third-party systems chosen by name (HippoRAG 2, A-Mem, Mem0; Graphiti was left out for cost) and BM25. When they were chosen, results of six of them (not A-Mem) on an earlier development volume of about 14K were known; none existed on the release at these lengths.

The logs of these runs show no rate-limit retry, 18 lines of parse retries (6 A-TMA-style sessions without a record; the rest ingested) and 36 parse errors. Letta-FS used all 12 rounds in 4 answers at 14K and 17 at 42K and left one answer unfinished (14K, at the output cap); its 14K run was resumed for the last 26 questions.

## Appendix D. Ablation: variants and reference points

### Table 4 in detail

For each change on the core set, the table below gives the 95% interval and p of the difference in rounds 1 and 2 and the input tokens per question (QVF: 18,819). The tests are those of §4; no subtraction is made across the two batches.

| Change | Round 1: 95% interval | Round 1: p | Round 2: 95% interval | Round 2: p | Input tokens per question |
|---|---|---|---|---|---|
| No two-section prompt | [-11.7, 2.5] | 0.26 | [-10.0, 3.3] | 0.52 | 18,589 |
| One line per session | [-23.3, 4.2] | 0.12 | [-27.5, 2.5] | 0.044 | 16,913 |
| Asked slot's rows | [-8.3, 15.8] | 0.61 | [-3.3, 20.8] | 0.13 | 2,035 |
| Newest value only | [-65.8, -41.7] | <0.0001 | [-72.5, -50.8] | <0.0001 | 18,346 |
| Transcript | [-35.8, -1.7] | 0.010 | [-40.0, -7.5] | 0.0005 | 99,824 |
| Partly out of order | [0.0, 20.8] | 0.050 | [-1.7, 19.2] | 0.099 | 18,819 |
| Code final step | [0.8, 20.0] | 0.029 | [-3.3, 15.8] | 0.23 | – |

### Single changes on the core set

Three changes scored numerically higher in both rounds (no verdict; p from 0.029 to 0.61): rows partly out of date order (an incomplete shuffle), a final step computed by code from the rows the reader selected, and *slot projection* (only the rows of the asked slot, 2.0K instead of 18.8K tokens). The gains of the first two did not recur on the long extension. There the first was read as a fully random order, new in each round; the incomplete shuffle itself and slot projection were not read there. On the development volumes (where the shuffle was nearly complete) the first two lowered accuracy (not every loss is decidable; Table 8). On the held-out set, slot projection and the code final step were read later and scored below same-day QVF in both rounds (confirmed; last section).

### Long extension

The long extension (84 further histories) is distributed with the release and is not part of its volumes. Its 104K histories (336 questions) combine 84 chains of the 14K volume in no long volume, which QVF had read at 14K during tuning, with the release's filler pool. No reader, QVF run or judge had read these histories before, and each later read was made once. In 17 of them, 31 filler sentences naming an off-chain employer or residence of the user were removed or rewritten, chosen by trigger words and a model's reading. This class was found in QVF's behaviour on the core set, so the step may favour QVF. Slot mix and first-value share differ from the 104K volume (78 of 84 longest-tenure golds are the first value, 24 of 30 there), so accuracies on the two are not comparable.

Before this set was read, a preliminary run on the core set (pre-specified as descriptive: no verdict) read three orderings twice against same-day QVF (65.8%, 65.8%): the ledger grouped by slot scored +6.7 and +5.0 points, rows of the asked slot first +12.5 and +11.7 (by history p=0.020, 0.035; by question 0.003, 0.009), and store order (unsorted; core set only) +1.7 and +5.0.

QVF read this set on 3 October (73.5%, 73.2%; Table 8). The tests on it (Table 8, note 1) use two rounds and an exact sign-flip test by history, with a noise band of 4.98 (8.33 × sqrt(120/336)). Verdicts need p<0.025 for the ledger grouped by slot and for rows of the asked slot first (grouped by slot: p=0.035, 0.083), p<0.05 for the fully random order, the tool-calling reader and the reader-written plan executed by code, and p<0.0167 for each of the three later reads of this set: two in §6.2 (plain Haiku 4.5 and GPT-5-mini) and rule B (Table 8, note 16).

On this set the code final step (four rules by question type) scored -11.3 and -10.4 points (descriptive; Table 4, lower block). Rule B on this set (Table 8, note 16) was read on a later day than QVF and tested by history; B keeps 92.3% of the announcing turns there (release: 97.5%).

### Held-out set

Thirty chains of the evidence-only set's hidden test set (Table 8, notes 10 and 11), in no other set and read by QVF only as dated announcing lines, were built into 104K histories on 13 October with the release's generator, filler and cleaning rules. The draw (a hash order per slot at the long volumes' slot mix) and rule (i) of Appendix A were fixed before any model read these histories.

The set is not comparable with the 104K volume: its values are shorter (a median of 2 words against 5; 46 of its 65 position values have no capital letter, 1 of 60 there), it has 150 states against 120, and 464 of its 9,149 filler sessions are in two histories (none there). Its filler and part of its hard-negative values are the release's.

### Development volumes and the evidence-only set (Table 8)

The development volumes (Table 8, note 3) are earlier versions at 14K, 42K and 104K (QVF was tuned on the first and the last; v3.0c is their fourth rebuild) and a 104K volume on 30 other chains, which was sealed until it was inspected and reused (the *unsealed* volume); later runs on it are not held-out results.

On the evidence-only set (Table 8, note 11), QVF is compared with plain Haiku 4.5 and with Sonnet 5 on the 6,815 clean open items on the release's 144 chains; the readers ran under the neutral prompt, Sonnet 5 without extended thinking. The intervals are [-1.57, 2.56] (on par) and [-6.14, -2.06]. Readers are judged on the full response and QVF by its frozen scorer; with one mechanical scorer on both sides, QVF minus Haiku 4.5 is +1.54 [-0.49, 3.38]. Only open items are used: the neutral-prompt run on a hidden test set stopped unscored, and the non-inferiority rule pre-specified for that set is not decidable on the open items (Holm-corrected p=0.013>0.01).

### Reference points: runs at the deeper setting

Among the reference points of Table 8, the seven runs at the deeper setting of §5.3 reach at most 11.7%. These runs used the chat prompt and a 300-token cap; the best question-blind rule (plain Haiku 4.5 on B's turns) used the neutral prompt and an 800-token cap. At ten items the adapter rerun changed no verdict against the rule.

## Results added after the first package build

The paper reports the following runs, made on 15–17 October 2026, after the first build of this package. Their per-question outputs are not in this package (they carry internal identifiers), except those of GPT-5-mini on the held-out set, converted to the identifiers of the package (`outputs/held_out_additions/readers/gpt5mini_full_history_104K_held_out.jsonl`; `docs/DATASHEET.md`, section 3.8). All are at 104K, on the 120 questions of the core set or of the held-out set, with Haiku 4.5 as the reader unless stated and Claude Opus 5 as the judge; verdicts follow the pre-specified rules of §4 unless a number is marked descriptive. Margins over or under QVF are against a QVF read of the same day, not against the 67.5% of Table 3: on 17 October against 64.2% (core set) and 80.8% (held-out set); the runs of 15 and 16 October name their own same-day QVF reads. The removal of the same-slot statements is the one exception: it is compared with the first read of Table 3.

**Held-out set: two single changes to QVF (§6.4; Appendix D).** On 15 October two rows of Table 4 were read twice on the held-out set, beside two same-day QVF reads (79.2% and 78.3%; the reads of 13 October gave 80.8% and 80.0%). With only the asked slot's rows (a timestamped slot-index baseline on QVF's cards) the reader is 15.0 points below QVF in both rounds (p by question 0.0014 and 0.0009, by history 0.021 and 0.018); with the final step computed by code from the rows the reader listed, 19.2 and 18.3 points below (p by question <0.0001 and 0.0001, by history 0.0096 and 0.012). Both losses are confirmed. On the core set both changes had scored numerically higher (Table 4; no verdict).

**GPT-5-mini with reasoning on the held-out set (§6.2).** On the same day GPT-5-mini (default reasoning, at most 8,000 output tokens, neutral prompt) read the complete held-out histories: 49.2% against 79.2% for the same-day QVF read (descriptive).

**Same-slot statements removed (Appendix B).** On 15 October the 830 first-person statements on the asked slot that an LLM-assisted audit had flagged in the histories of the 104K volume (`docs/DATASHEET.md`, section 6.4) were removed and QVF's ledgers rebuilt. QVF rises from 67.5% (the first read of Table 3) to 84.2% (30/10, p=0.0022; confirmed); plain Haiku 4.5 shows no measurable effect (7.5% to 8.3%). The edited histories and the rebuilt ledgers are not in this package.

**Same reader and prompt: QVF's ledger against rule B's turns (§6.4; Table 8; Appendix D).** On 16 October Haiku 4.5 read, once each, QVF's ledger and the turns that rule B picks (the best question-blind rule; `docs/DATASHEET.md`, sections 6.2 and 6.3), both under QVF's two-section prompt with an output cap of 4,000. The turns are about 1.3 times the ledger's input tokens (24.5K against 18.8K on average). They give 47.5% and the ledger 65.0% (+17.5 points; 40/19, p=0.0086, 95% interval [0.8, 33.3]; confirmed; by history p=0.059).

**Haiku 4.5 on the complete history (Table 3, note c).** On 17 October plain Haiku 4.5 read the complete 104K histories (neutral prompt, no extended thinking, cap 800): 9.2%, against 7.5% for the cut read of Table 3 (8/6; another day; descriptive).

**Haiku 4.5 with extended thinking (§6.2).** On the same day Haiku 4.5 read the complete histories under the neutral prompt with extended thinking (budget 4,000 tokens), temperature 1 and a cap of 4,800: 45.0%. This is 35.8 points above its plain read of the complete history and 19.2 points below the same-day QVF read (64.2%; 38/15, by history p=0.0037); both differences are confirmed. Thinking, temperature and cap changed together.

**QVF with the other-person cards kept (§6.4; Appendix D).** On the same day, both at an output cap of 4,000, QVF with the 1,099 *other_person* cards that Step 4 deletes put back into the ledger (the other four deleted types stay deleted) reached 46.7% against 64.2% for unchanged QVF (34/13, p=0.0031, 95% interval [-28.3, -6.7], by history p=0.0082; confirmed). The loss is confined to counting questions. 847 of these cards come from the release's hard-negative lines, which the 14K development volume lacks; there the same change gave +0.2 points.

**A slot index from a single-prompt extractor (§6.4; Appendix D).** On the same day an extractor of the authors (one prompt, Haiku 4.5, untuned; it knew the four slots) wrote dated records from each 104K history of the core set and of the held-out set, and Haiku 4.5 read the records of the asked slot under QVF's prompt, at an output cap of 4,000 on both sides: 13.3% on the core set and 15.8% on the held-out set, against 64.2% and 80.8% for the same-day QVF reads (confirmed; by history p≤4.2e-7). Every count it gives is too high: only 21% (core set) and 28% (held-out set) of the records shown are chain states, the rest passing mentions (hobbies, classes), other people's changes and the user's unrelated changes. With 104 of 120 and 133 of 150 chain states present with value and correct year, the shortfall is precision, not recall or dating.
