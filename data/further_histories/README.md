# Further histories at 104K

This folder holds 104K histories for 84 further chains of the 14K volume of WikiState v3.0c. With the 30
histories of the 104K volume (`data/`), 114 of the 144 chains have a history of this length. (The 30 held-out
histories of `data/held_out_histories/` are another set: their chains are not among the 144.)

**These histories are not part of the three volumes.** They exist at this length only, no memory system was run
on them, and the paper uses them to repeat the comparison of the reference design with plain reading on other
histories and reports a few further runs on them (*Runs*, below). Read *What differs from the 104K volume* below
before comparing numbers across the two sets.

## What is here

| | Further histories | 104K volume |
|---|---|---|
| Histories (chains) | 84, in three files of 28 | 30 |
| States | 311 | 120 |
| Questions | 336 | 120 |
| Sessions | 28,778 | 10,228 |
| Sessions per history, median (range) | 343 (337-348) | 341 (334-346) |
| Turns | 143,890 | 51,140 |
| Tokens per history, median (range; `o200k_base`) | 85,545.5 (84,730-86,317) | 85,148.5 (83,834-85,900) |
| Tokens in all (`o200k_base`) | 7,188,203 | 2,553,143 |
| Chains by attribute: employer / position / team / residence | 36 / 19 / 19 / 10 | 8 / 13 / 8 / 1 |

| File | Read by | Content |
|---|---|---|
| `eval/corpus_104K_further_p<k>.eval.json` | **the system under test** | 28 histories: `uid`, `type`, `slot`, `attribution`, `sessions[*].{date, turns}` |
| `eval/questions_104K_further_p<k>.eval.jsonl` | the system under test | 112 questions: `uid`, `qid`, `qtype`, `question` (no gold) |
| `reference/corpus_104K_further_p<k>.json` | scorer, audits | the eval content plus `chain`, `sessions[*].chain_index` and `v30_build` |
| `reference/questions_104K_further_p<k>.jsonl` | scorer | the eval questions plus `gold` |
| `reference/facts.json` | analysis | the counts of this page and the list of the 17 histories of the second cleaning step |

`<k>` is 1, 2 or 3. The files have the form of `data/eval/` and `data/reference/`:

```
from wikistate import loader
corpus = loader.load_corpus(path="data/further_histories/reference/corpus_104K_further_p1.json")
questions = loader.load_questions(path="data/further_histories/reference/questions_104K_further_p1.jsonl")
print(loader.check_golds(corpus, questions))      # {'ok': 112, 'total': 112, 'mismatches': []}
```

`tests/test_further_histories.py` checks the counts above and what the next section says of chains and questions.

## How they were built

* **Chains.** The 84 are the chains of the 14K volume that had not been in any long volume when these histories
  were built: 30 are in the long volumes of this release and 30 had been in a long volume of the development
  phase. They are not a random draw. Their chains are those of the 14K volume.
* **Questions and golds.** The 336 questions are the rows of the 14K question set for these chains, text and gold
  unchanged, four per history, one of each type.
* **Announcing sessions.** They are those of the 14K volume for these chains, turn for turn (311 of 311). The
  known text issues of announcing lines (`docs/DATASHEET.md`, section 6.8) are therefore here too where the `uid`
  is one of the 84: 11 of the 15 glued sentences and 6 of the 13 lines without sentence-end punctuation.
* **Histories.** The generator of the release was called unchanged on these chains on 2026-10-02 and 2026-10-03
  (no model call), with the filler pool of the release: of the 9,772 pool sessions used as filler, 9,728 are also
  used in the 104K volume (counted on the builder's record of the pool, which is not in this package; one pool
  session can carry other inserted lines or moved sentences from one use to the next). The cleaning rules of
  v3.0c were applied mechanically. Within one file no filler session is used twice; the three files share filler
  with one another and with the volumes.
* **One more cleaning step, not applied to the volumes.** In 17 of the 84 histories (15 employer
  chains, 2 residence chains) 31 sentences in 20 filler sessions were removed, two of
  them rewritten (18 of the user, 13 echoes of the assistant; 2,799 characters). In these
  sentences the user calls a named organisation, an own company or a place the own employer or home although it is
  not on the chain. Candidates were picked by trigger words and read by a language model (an assistant of the
  authors), not by a person. This kind of sentence had been found in wrong answers of the reference design on the
  release, so the step may favour the reference design. The list is a lower bound: statements without a name
  ("my company") stay, as they do in the volumes. Announcing sessions, companion sessions, hard-negative lines
  and questions were not touched.
* **Release form.** The transformation of the volumes was applied: no Wikidata item id in a uid or in the
  attribution, `probing_queries` dropped, evaluation copies without chain and gold. Per-session build metadata is
  not shipped, as for the volumes.

## What differs from the 104K volume

* **Not held out.** The reference design had read these chains at the shortest length while it was tuned, and
  the filler is that of the release. No reader, no run of the reference design and no judge had read these 104K
  histories before the runs that the paper reports on them.
* **Not comparable.** The mix of attributes differs (table above), and so does the share of questions whose gold
  is the first value of the chain (78 of the 84 longest-tenure golds; 24 of 30 in the 104K volume). An accuracy
  on these histories and an accuracy on the 104K volume are not two measurements of one quantity.
* **Not audited.** The audits that `docs/DATASHEET.md`, section 6.4, reports for the volumes (first-person
  statements of the borrowed speakers on the user's attribute) were not made for these histories. A keyword scan
  with false positives finds first-person statements of the borrowed speakers on health in 84 and on
  religion in 82 of the 84 histories; this filler is not filtered, as in the volumes.
* **Two chains are characters of a novel, not persons** (`wikiP551004`, `wikiP551005`; `docs/DATASHEET.md`,
  section 4.1).
* **Runs.** The reference design and variants of it, plain reading by Claude Haiku 4.5 and by GPT-5-mini, and one
  question-blind rule were run on these histories; the numbers are in the paper. The rows and ledgers of these
  runs are not in this package. No memory system was run on them.

Licence, upstream notices and the requests on use: `data/LICENSE-DATA.md`, which covers this folder as it
covers `data/`. Privacy: `docs/DATASHEET.md`, section 9.
