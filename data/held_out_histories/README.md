# Held-out histories at 104K

This folder holds 104K histories for 30 state chains that are in no other part of this package: they are not
among the 144 chains of the 14K volume of WikiState v3.0c, so they are in no volume and not among the further
histories. They are 30 of the 156 chains of the hidden test set of the evidence-only set (`data/evidence_only/`).
`outputs/held_out/` holds what the reference design of the paper and plain Claude Haiku 4.5 wrote on them.

**These histories are not part of the three volumes.** The paper calls them the held-out set. They exist at this
length only, no memory system was run on them, and the paper's main comparison on them is described in *What the
paper reports*, below; the paper also reports later runs on them, whose per-question outputs are not in this
package (`docs/PAPER_DETAILS.md`). "Held out" is said of the chains only: read *What is and is not held out* and
*What differs from the 104K volume* before using a number.

## What is here

| | Held-out histories | 104K volume |
|---|---|---|
| Histories (chains) | 30, in one file | 30 |
| States | 150 | 120 |
| Chains with 3 / 4 / 5 / 6 / 7 / 8 states | 6 / 11 / 2 / 4 / 2 / 5 | 17 / 5 / 2 / 4 / 1 / 1 |
| Questions | 120 | 120 |
| Sessions | 10,213 | 10,228 |
| Sessions per history, median (range) | 340.5 (334-348) | 341 (334-346) |
| Turns | 51,065 | 51,140 |
| Tokens per history, median (range; `o200k_base`) | 85,427.5 (83,785-86,185) | 85,148.5 (83,834-85,900) |
| Tokens in all (`o200k_base`) | 2,555,023 | 2,553,143 |
| Chains by attribute: employer / position / team / residence | 8 / 13 / 8 / 1 | 8 / 13 / 8 / 1 |

| File | Read by | Content |
|---|---|---|
| `eval/corpus_104K_held_out.eval.json` | **the system under test** | 30 histories: `uid`, `type`, `slot`, `attribution`, `sessions[*].{date, turns}` |
| `eval/questions_104K_held_out.eval.jsonl` | the system under test | 120 questions: `uid`, `qid`, `qtype`, `question` (no gold) |
| `reference/corpus_104K_held_out.json` | scorer, audits | the eval content plus `chain`, `sessions[*].chain_index` and `v30_build` |
| `reference/questions_104K_held_out.jsonl` | scorer | the eval questions plus `gold` |
| `reference/facts.json` | analysis | the counts of this page, the draw, the construction, and which chain start dates carry a synthetic day |

The files have the form of `data/eval/` and `data/reference/`:

```
from wikistate import loader
corpus = loader.load_corpus(path="data/held_out_histories/reference/corpus_104K_held_out.json")
questions = loader.load_questions(path="data/held_out_histories/reference/questions_104K_held_out.jsonl")
print(loader.check_golds(corpus, questions))      # {'ok': 120, 'total': 120, 'mismatches': []}
```

`tests/test_held_out_histories.py` checks the counts above, the golds, the rows and ledgers of `outputs/held_out/`
and what the next sections say of sessions that stand in two histories.

## How they were built

* **Chains.** The evidence-only set has a hidden test set on 156 chains that are not among the 144 chains of this
  release; its items are withheld. The 30 chains are a draw from those 156. The other 126 chains and every item
  of that test set are still not in this package. With this folder the states of the 30 chains are public.
* **The draw.** It was fixed before any model read a history of this set. Of the 156 chains, 69 had been used
  in another experiment of the authors and 1 keeps a real surname in an announcing line. The chains of each
  attribute among the remaining 86 (33 / 15 / 21 / 17 employer / position / team / residence chains) were put
  in the order of a hash of their identifier, and the first 8 / 13 / 8 / 1 were taken: the attribute mix of the 104K
  volume. Two employer chains (sixth and seventh of their order) could not be built, because one of their lines
  holds both kinds of quotation mark and cannot be stored in the storage form of a turn; the ninth and the tenth
  took their place.
* **Lines.** The announcing and companion lines are those of the hidden test set, as fixed on 2026-09-28: rendered
  by the model and prompt of `docs/DATASHEET.md`, section 4.3 (the model was given the subject's name), with names
  replaced by pseudonyms under the rule of the release. They stand in the histories byte for byte (600 of 600
  lines).
* **Questions and golds.** The question generator of the release wrote four questions per chain, one of each type;
  the golds are computed by code.
* **Histories.** The generator of the release was called unchanged on 2026-10-13 with a seed of its own (no model
  call), with the filler pool and the cleaning rules of v3.0c. The cleaning step that was applied to the further
  histories only (`data/further_histories/README.md`) was not applied here; the volumes do not have it either.
  The generator embedded the lines in a run that held the 144 chains and the 30 drawn chains together.
* **Release form.** The transformation of the volumes was applied: no Wikidata item id in a uid or in the
  attribution, `probing_queries` dropped, evaluation copies without chain and gold. Per-session build metadata is
  not shipped, as for the volumes.
* **The `attribution` string.** It differs from that of every other corpus file and names an "audited v2.3
  filler pool". It was written on 2026-09-28, when the lines of the hidden test set were rendered and each rendered
  entry got filler from the audited filler pool of version 2.3 of the dataset; the generator keeps an entry's
  attribution unchanged. The filler of these histories does not come from that pool: as in the volumes, it comes
  from the release's filler pool, sessions of STALE (CC BY 4.0). Both pools are remixed from STALE, so the licence
  and the attribution of `data/LICENSE-DATA.md`, section 3, hold for these histories as for the volumes.

## What is and is not held out

* **Held out: the chains.** The 156 chains were not used to develop the reference design or to write the cleaning
  rules, and none of them is in a volume. Before this run the 30 drawn chains had been read only as evidence
  packets of the hidden test set of the evidence-only set (the dated announcing lines of a chain, without any
  filler): on 2026-09-28 by the reference design and by five plain readers (Claude Haiku 4.5, Claude Sonnet 5,
  Claude Opus 5, GPT-4.1, GPT-4o-mini), and on 2026-09-29 by the same five readers with a neutral prompt, three of
  them also with a step-by-step prompt, on 22 of the 30 chains. The code and prompts of the six steps of the
  reference design were fixed before 2026-09-28 and were not changed after it.
* **Not held out: everything else.** The filler comes from the filler pool of the release (8,794 of the
  9,149 pool sessions used as filler are also used in the 104K volume; counted on the builder's record of
  the pool, which is not in this package). The generator, the cleaning rules, the question generator, the way the
  histories were read and the judge are those of the release. This is a test on held-out chains, not on a held-out
  dataset.

## What differs from the 104K volume

* **More states.** 150 against 120; the chains are longer (table above).
* **Other values.** 46 of the 65 values of the 13 position chains have no capital letter (1 of 60
  in the 104K volume), and a value has 2 words at the median against 5 (the word count was made after the result
  was known). Fewer announcing lines therefore introduce a new proper name: the four question-blind rules of
  `docs/DATASHEET.md`, section 6.2, keep 69.3 / 55.3 / 72.0 / 80.7% of the announcing turns here against
  99.2 / 94.2 / 97.5 / 73.3% in the 104K volume (the builder's acceptance record; not recounted for this
  package).
* **A filler session can stand in two histories.** 464 of the 9,149 pool sessions used as filler stand in two
  of the 30 histories (none in three, none twice within a history); in the 104K volume and in each file of the
  further histories none does. Once the host sessions of this build were set aside, the pool was too small for 30
  more histories of this length without repeats. By the text of the five turns, 14 of the 10,049
  distinct sessions that announce no state stand in two histories (one pool session can carry other inserted
  lines or moved sentences from one use to the next).
* **A filler session can be a host session of a volume.** 324 of the 9,149 pool sessions used as filler
  are sessions that host a line in the 14K volume or in the formerly held-out volume of the development phase
  (274 in the 14K volume, 50 in the formerly held-out volume, none in both): the generator did not
  withdraw the host sessions of the 14K volume and of the formerly held-out volume from its filler pool.
* **The acceptance gate on repeated sessions fails.** The gate of the acceptance of a long volume on repeated
  sessions fails for this set in both of the parts above: a filler session stands in two histories, and a filler
  session is a host session of a volume. The set was not rebuilt: a history is stored and read by itself, so a
  repeated session never enters one request. The `v30_build` note of every entry of
  `reference/corpus_104K_held_out.json` is the generator's lineage note, the same as in the volumes; its words
  "each used once globally" and "de-duplicated" describe the volumes, not this set (counted by pool session,
  464 sessions stand in two histories here; counted by the text of their turns, 14).
* **Announcing lines from a later run.** The announcing lines of this set were rendered with the same model,
  prompt and checks as those of the volumes (`docs/DATASHEET.md`, section 4.3), but in a later run, on 2026-09-28,
  and their processing differs: the lines of the volumes were rendered for the development versions of the
  dataset and passed through those versions before the rebuild rounds, while these lines went from the rendering
  straight into the rule step of v3.0 (openers, punctuation, pseudonyms). They use same-day wording more often.
  By one rule applied to both sets (a line counts if it holds "today", "tonight", "this morning", "this
  afternoon" or "this evening" as words, in any case), 109 of the 150 announcing lines here count, against
  57 of the 120 announcing lines of the 104K volume (259 of the 542 of the 144 chains). This is a further
  reason why the accuracies on the two sets are not comparable.
* **Host sessions.** A session that hosts an announcing or a companion line of this set can be a filler session of
  a volume of this release (429 of the 600 host sessions) or a host session of the 14K volume or of the
  formerly held-out volume of the development phase (171).
* **Hard negatives.** Their values and lines come from the other chains of the build run: the 144 chains and the
  other drawn chains. No value or line of a chain of the hidden test set outside the 30 is used.
* **Not comparable.** An accuracy on these histories and an accuracy on the 104K volume are not two measurements
  of one quantity.
* **Not audited.** The audits that `docs/DATASHEET.md`, section 6.4, reports for the volumes were not made for
  these histories, and the counts of its sections 4.1, 4.2, 6.6 and 6.8 (statements left out by the chain rules,
  the selection probe, golds that depend on a synthetic day, text issues of announcing lines) were not made for
  these chains; how the chains of the hidden test set were collected is not described in this package.
  47 of the 150 states, in 15 of the 30 chains, carry a synthetic day (`reference/facts.json`). A keyword
  scan with false positives finds first-person statements of the borrowed speakers on health in 30 and on
  religion in 25 of the 30 histories; this filler is not filtered, as in the volumes.
* **Subjects.** The 30 chains are role histories of 30 subjects of Wikidata statements. Whether each is a real
  person, a public figure, alive, or a character of a work of fiction was not examined (two of the 144 chains of
  the release are characters of a novel; `docs/DATASHEET.md`, section 4.1).
* **Two ideographs.** One announcing line (`wikiP39910`, state 3) holds two CJK ideographs, written by the
  rendering model outside the announcing sentence. No other file of the package holds a character of the Han,
  kana or full-width ranges.

## What the paper reports

The main comparison, pre-specified: the rule, the draw and the settings were written down before any model read
these histories. At 104K, the reference design against Claude Haiku 4.5 on the full history (cut to its last
400,000 characters; all 150 announcing sentences are inside the cut), reader settings and judge (Claude Opus 5)
as for the 104K volume.

| | Correct of 120 | Accuracy |
|---|---|---|
| Reference design, first read | 97 | 80.8% |
| Reference design, second read of the same ledgers, same day | 96 | 80.0% |
| Claude Haiku 4.5 on the full history, one read | 11 | 9.2% |

The first read is 71.7 points above plain reading: 88 questions are answered correctly only by the reference
design and 2 only by plain reading (exact McNemar p = 6.6e-24; 95% interval clustered by history
[60.0, 81.7], the authors' computation). Under the rule written down before the run (a difference above
8.3 points with p < 0.05) the verdict is **confirmed**. Limits: the two reads share one written ledger per
history, there is one plain read and one judge, and the test covers one length, one reader model and 30 chains.
A trial on five of the histories (20 questions) was run first; its rows are not results and are not shipped, and
all 120 questions were read again in the run reported here. The ledgers of those five histories were written
during the trial and used unchanged in the reported run; they are among the 30 shipped ledgers.

Later runs on these histories, reported in the paper: three more reads of the reference design (79.2% and
78.3% two days later, 80.8% four days later), two single changes to it, GPT-5-mini with reasoning on the
complete history, and a slot index written by a single-prompt extractor of the authors. Their per-question
outputs are not in this package, apart from those of GPT-5-mini
(`outputs/held_out_additions/readers/gpt5mini_full_history_104K_held_out.jsonl`; `docs/DATASHEET.md`, section
3.8; `docs/PAPER_DETAILS.md`, section "Results added after the first package build").

## Outputs of that comparison (`outputs/held_out/`)

| File | Content |
|---|---|
| `outputs/held_out/qvf/ledgers/<uid>.json` | the ledger of the reference design for each of the 30 histories: 14,685 cards with the label of their type audit, 12,457 of them kept and shown to the reader |
| `outputs/held_out/qvf/rows/qvf_104K_held_out_run<k>.jsonl` | per-question rows of its two reads (120 rows per file) |
| `outputs/held_out/readers/haiku_full_history_104K_held_out.jsonl` | per-question rows of Claude Haiku 4.5 on the full history (120 rows) |

They have the form of `outputs/qvf/` and `outputs/readers/` (`docs/DATASHEET.md`, section 3.5): identifiers
under the rule of the corpus and the same fields dropped. One value was rewritten: the field `set`, which held an
internal label of the run, says `104K_held_out`. `protocol_deviation` is true in 6 and 4 rows of the two reads.
The strict scan for the names of the subjects finds no person's name in these rows; its rule "surname with
title" matches 24 times on title words, none of them a name: where a reader lists the titles of a chain one
after the other, one title word that starts a state value is also the surname of a subject of the release, and a
separator stands between the two words in every place (`docs/DATASHEET.md`, section 9).
**A system under test must not read `outputs/held_out/` or `reference/`.** The rows are scored without any call by

```
python -m wikistate.eval_wikistate --questions data/held_out_histories/reference/questions_104K_held_out.jsonl --pred outputs/held_out/qvf/rows/qvf_104K_held_out_run1.jsonl --judge archived
```

and `tests/test_held_out_histories.py` rebuilds the reader input of the 240 rows of the reference design from the
ledgers and the histories and compares it with the hashes in the rows (240 of 240 equal). `python -m qvf_reference
verify` covers the three volumes only.

Licence, upstream notices and the requests on use: `data/LICENSE-DATA.md`, which covers this folder as it
covers `data/`. Privacy: `docs/DATASHEET.md`, section 9.
