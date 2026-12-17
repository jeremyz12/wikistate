# The evidence-only set (open items on the 144 chains)

A second question set over the 144 chains of the 14K volume. An item gives the reader a short **packet** —
the dated announcing lines of one chain, one line per state, `[YYYY-MM-DD] text` — and one question. There
is no long history and nothing to retrieve: the set asks whether a reader, given the evidence, answers a
date-conditioned question correctly.

| File | Rows | Fields |
|---|---|---|
| `eval/items.eval.jsonl` | 21,682 | `id`, `uid`, `slot`, `question`, `packet` |
| `reference/items.jsonl` | 21,682 | the eval fields plus `gold` and the design labels below |
| `eval/items_ablation.eval.jsonl` | 3,456 | as above |
| `reference/items_ablation.jsonl` | 3,456 | as above; the paired items of block `B_pairs_P1` asked in another wording (block `ABL_cfq_B`) |

A system under test reads the `eval/` files only. Row `i` of an eval file is row `i` of the reference file.
Rows are sorted by `id`.

The four data files are those of release r2, byte for byte. Release r3 adds the section *Known issues of
chains, dates and lines* below.

## What is and is not here

* Built from this release: the packet lines of the unmodified blocks are the announcing lines of the 14K
  volume (checked at build time: each line is found in the announcing session of `corpus_14K`), and every gold
  of a non-premise item was recomputed from the chains in `data/reference/corpus_14K.json` (0 mismatches).
* `uid` is the uid of the 14K volume (no Wikidata item id). `id` (`ge-` + six digits) and `pair` (`gp-` +
  five digits) are serial numbers handed out in a random order; they are not computed from the content.
  The keymap to the authors' internal ids is kept outside the package.
* **Not here:** the open items built on 30 formerly held-out chains of an earlier rebuild (5,074 items; those
  chains have no v3.0c volume), a scorer, and the hidden test set of the evidence-only set (withheld: none of
  its items is here). Thirty of the 156 chains of that test set are in this package as long histories
  (`data/held_out_histories/`), so the states of these 30 chains are public. The evidence packets of the hidden
  items on these 30 chains are built from these chains' dated announcing lines, which now stand in the shipped
  histories (the packets of the twin items, blocks `E_twin_P1_full`, `E_twin_B_X` and `E_twin_prem`, rewrite
  those lines with invented values); results on any hidden item of these 30 chains are therefore no longer
  hidden-test results; the other 126 chains and their items stay withheld. No reader or judge output is included. (The packet lines themselves were rendered by a language model and
  edited by rule; see `docs/DATASHEET.md`, section 4.)
* The question forms differ from the four question types of the three volumes. The two sets cannot be paired
  question by question, and accuracy here is not an upper bound for the long-volume questions.

## Questions and golds

| `qtype` | Question | Gold |
|---|---|---|
| `VA` | the value on the reference date | the value of the last state that started on or before the date; `NOT_STATED` if the date is before the first state |
| `CC` | how many times the value had changed as of the reference date | number of states started on or before the date, minus one (not below 0) |
| `CB` | how many different values before the reference date | number of distinct values of states started strictly before the date |
| `PREM` | a question that presupposes an earlier value as the current one | `premise_holds` when the packet stops at that value (`member = a_trunc`), `premise_outdated|current=<value>` when the packet is complete (`member = b_full`) |

A change counts from the day it happened. `reference_date` is the date the question asks about; `today` is
the "Today is ..." date of the prompt where the form has one. `form` names the prompt template: `P1` ("Today
is `today` ... on / as of `reference_date`"), `P3` ("Today is `reference_date` ... current"), `CFQ` (the
wording of the ablation file).

## Blocks (`block`)

| Block | Items | What varies |
|---|---|---|
| `A_base_P1` | 5,640 | base grid: for every chain, reference dates before the first state, inside each segment, the day before / of / after each change, and after the last state; complete packet |
| `B_pairs_P1` | 3,456 | pairs of items with a byte-identical packet whose questions differ only in the reference date; `cls = X`: the two golds differ, `cls = S`: they are the same |
| `C_P1_k0` | 2,100 | as in A, but the packet stops at the state that holds on the reference date (no later notes) |
| `C_P1_neu` | 2,100 | as in A, but every line after that state is replaced by a neutral line of the same date (a non-state remark taken from another chain) |
| `C_P3_full` | 2,100 | as in A, asked as a "current value" question with Today set to the reference date |
| `C_P3_k0` | 2,100 | the same question form on the cut packet |
| `D_prem` | 288 | stale-premise pairs: the question presupposes the second-to-last value; `a_trunc` packets stop there, `b_full` packets are complete |
| `E_twin_P1_full` | 1,430 | twins of A items in which every real value is replaced by an invented one (`twin_values`, in chain order) |
| `E_twin_B_X` | 1,356 | twins of the `X` pairs of B |
| `E_twin_prem` | 226 | twins of D |
| `F_rev` | 410 | A items with the packet lines in reverse order (a sample) |
| `G_latest_only` | 238 | A items with only the last line of the packet (a sample) |
| `G_closed_book` | 238 | A items with the packet replaced by `(no notes)` (a sample); the gold is still the true answer, so a correct answer here comes from outside the packet |

The gold of an item is the same in A and in the four C levels built from it.

## Other reference fields

| Field | Meaning |
|---|---|
| `pos` | where the reference date sits: `PRE` (before the first state), `MID_FIRST`, `MID_INNER` (inside a segment), `BND_M1` / `BND_0` / `BND_P1` (the day before / of / after a change), `POST` (after the last state) |
| `change_index` | for boundary items, the index of the change in the chain |
| `future` | whether the complete packet holds a line dated after the state that is valid on the reference date |
| `pair`, `member`, `cls` | pair id, member (`a` / `b`, or `a_trunc` / `b_full`), pair class (see B) |
| `ppos`, `stratum` | strata of the pair generator (`mid` / `last`; `near` / `far`); the generator is not shipped, treat them as opaque strata |
| `twin_values`, `twin_rule` | invented values of a twin item in chain order; version label of the replacement rule |
| `neu_rev` | version label of the neutral-line rule |
| `premise`, `current_value` | for `PREM` items: the presupposed value and the last value of the chain |
| `exclude` | flags used to leave items out of some analyses: `shift_word` / `coarse_only` (the announcing line at that change contains a relative or coarse time word), `position_term` (a position chain with numbered terms of the same office, count questions), `pre_count_ambiguous` (count question before the first state) |

## Which items the figures of the paper use

All rules below are over `reference/items.jsonl`; "no flag" means that `exclude` is empty or absent.
`tests/test_wikistate_v30c_r2_additions.py` recounts every size given here.

| Subset | Rule | Items |
|---|---|---|
| clean value and count items | `block` is `A_base_P1` or `B_pairs_P1`, no flag | 6,619 |
| primary premise set | `block` is `D_prem`, `slot` is `employer`, `team` or `residence`, and `uid` is not `wikiP108029` or `wikiP108035` | 196 (98 pairs: the `a_trunc` and `b_full` items of one chain; premise items carry no `pair` field) |
| **clean open items** (the set on which the paper compares the reference design with plain readers on these items) | the two rows above together | **6,815** |
| gate items | `block` is `A_base_P1`; `pos` is `MID_FIRST`, `MID_INNER`, `BND_M1` or `BND_0`; `qtype` is `VA` or `CC`; `future` is true; no flag | 1,611 |
| clean `X` pairs | `block` is `B_pairs_P1`, `cls` is `X`, no flag | 1,254 (627 pairs) |
| step-by-step ablation set | gate items + clean `X` pairs + primary premise set | 3,061 |
| pairs and premise set (memory systems given the evidence) | clean `X` pairs + primary premise set | 1,450 |

* The primary premise set leaves out the position chains (consecutive terms, concurrent mandates and the like
  make "the earlier value has ended" unsafe to assume) and two employer chains whose last state does not end
  the one before it (a concurrent appointment; a visiting position). The flags in `exclude` are not used for
  premise items.
* A figure of the paper that is stated on "all" items of blocks A, B and D uses 11,424 items: the 9,384 items
  of those blocks in this folder plus 2,040 items on the 30 formerly held-out chains, which are not shipped.
  Such a figure cannot be recomputed from this package alone.
* The paper's results on these subsets need reader outputs and a scorer; neither is in this package. What the
  package lets a reader of the paper check is which items a figure is about, and their golds.

## Known issues of chains, dates and lines

Nothing below was repaired in the data. Counts are over `reference/items.jsonl`; counts for
`reference/items_ablation.jsonl` are in brackets. Details: `docs/DATASHEET.md`, sections 4.1, 6.6 and 6.8.

* **A chain is a filtered subsequence of a person's Wikidata statements.** The packet holds the announcing
  lines of the chain's states and the gold follows the chain; neither is the person's full record (88 of 630
  recorded statements are left out, in 55 of the 144 chains).
* **Two chains are characters of a novel, not persons.** 248 items (48) are built on the residence chains
  `wikiP551004` and `wikiP551005`; 108 of the 248 are among the 6,815 clean open items (104 value and count
  items, 4 items of the primary premise set). Their golds are computed like all others.
* **Synthetic day.** A note date that Wikidata gives only to the year or the month carries a drawn day (231
  of the 542 states; `data/reference/chain_date_precision.json`). How many golds of this set depend on the
  drawn day was not computed.
* **Glued sentence.** In 1,888 items (360) a packet line holds an announcing sentence that runs into the
  next word without a space, for example "… San Diegobadge photo …". 15 states are affected; twin items keep
  the defect with the invented value. No gold is affected.
* **Missing full stop.** In 1,448 items (312) the packet line of one of 13 states ends without sentence-end
  punctuation. No gold is affected.
* **Wording against the note date.** One announcing sentence (`uid` `wikiP108030`, second state, note dated
  2016-04-28) says that the new employer starts "this fall", and the question text says that a change takes
  effect on the note's date "unless the note says otherwise". 112 items (24) carry this line. For 22 of them
  (3) the gold counts the state as started on a reference date at which, under the literal reading (a start
  between 2016-09-01 and 2016-11-30), it has not started:
  `ge-000233`, `ge-001307`, `ge-003727`, `ge-004903`, `ge-005054`, `ge-005359`, `ge-006455`, `ge-006753`,
  `ge-006820`, `ge-006988`, `ge-008780`, `ge-009017`, `ge-012453`, `ge-014798`, `ge-016365`, `ge-016880`,
  `ge-018804`, `ge-020667`, `ge-021605`, `ge-024325`, `ge-024351`, `ge-024742`.
  21 of the 22 carry the `coarse_only` flag and are outside every "no flag" subset of the table above;
  `ge-018804` (block `B_pairs_P1`, class `S`) carries no flag and is one of the 6,815 clean open items.
  The three ablation items are `ge-007457`, `ge-009424` and `ge-011597`. The four premise items that carry
  the line were not examined.
* The readings behind the last three points were made by a language model on rule-based hits, not by a
  person; the items were counted again on the files of this folder by code.

## Licence and privacy

The packets are announcing lines written for this dataset (CC BY 4.0) with real Wikidata values (CC0) or
invented values; neutral lines are companion lines of other chains (CC BY 4.0). No borrowed session text is
in this folder. The privacy notes of the main README apply: the values and dates of a chain can be looked up
in Wikidata, and a chain is a filtered subsequence of the person's statements, not the person's record.
