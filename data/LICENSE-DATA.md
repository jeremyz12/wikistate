# Data licence — WikiState v3.0c (release r3)

This file covers the datasets in `data/` (the 14K / 42K / 104K volumes of WikiState v3.0c, their question
sets, and the evidence-only set in `data/evidence_only/`) and the further histories in `data/further_histories/`,
which are built from the same sources by the same steps: what sections 1 to 8 say of the volumes holds for
them, each of their three files being built like a volume of its own (the three files and the volumes draw on
one pool of borrowed sessions); one more change to borrowed text is named at the end of section 3. It also
covers the held-out histories in `data/held_out_histories/`, which are built from the same sources by the same
steps (the eight changes of section 3 and no further one): what sections 1 to 8 say of the volumes holds for
them, with the exception to item 6 that is named in section 3, after the list of changes. The code in
this package is licensed separately
under MIT (root `LICENSE`), except one function adapted from graphiti-core 0.29.3, which stays under the Apache
License 2.0 (`LICENSE-Apache-2.0.txt`).
Section 9 covers the ledgers, per-question outputs, reader inputs and store texts of the reported runs in
`outputs/`, those of the comparison on the held-out histories (`outputs/held_out/`) included.
Section 10 covers one piece of third-party text in the code of the reference design: its reader prompt.
The licences and upstream notices of sections 1 to 8 are those of release r2; release r3 changed the
sentences on what a chain is (sections 2 and 8) and added sections 9 and 10. Later builds changed the
sentences of sections 2 and 8 on Wikidata item ids, and release `wikistate_v30c_r9` replaced the contact
sentence of section 8, written for the anonymous review copy, by the contact and removal wording of
`README.md` (`CHANGELOG.md`).

## 1. Summary

| Component | Where it comes from | Licence | Details |
|---|---|---|---|
| State chains (`chain[*].value`, `chain[*].date`) | Wikidata statements | CC0 1.0 | section 2 |
| Announcing lines (the state lines, including `chain[*].state_span`) and companion lines | rendered for this dataset from the chain, later edited by rule | CC BY 4.0 | section 7 |
| Hard-negative lines, questions, golds, metadata files, the evidence-only set | produced by rule or by code for this dataset | CC BY 4.0 | section 7 |
| Borrowed sessions (the sessions that host the lines, and the filler sessions) | STALE, modified by us: selected, cut, re-assembled into other histories, lines inserted | CC BY 4.0 (upstream licence; attribution and list of changes required) | section 3 |
| The part of the borrowed sessions that originates in LongMemEval | LongMemEval, reached through STALE | MIT, Copyright (c) 2024 Di Wu (notice must be kept) | section 4 |
| Material upstream of LongMemEval | ShareGPT, UltraChat | not assessed here; check the terms yourself | section 5 |
| Ledgers, per-question outputs, reader inputs and store texts of the reported runs | produced by the authors' runs on this release; they quote corpus text | CC BY 4.0 for the text produced by the runs; quoted text keeps the licence of its source | section 9 |
| The reader prompt of the reference design (Step 6), in `qvf_reference/` and `docs/QVF_REFERENCE.md` | quoted unchanged from the StateMemBench paper (arXiv:2608.19652, Appendix F.1) | third-party text; not covered by the MIT licence of this package; the terms of its source were not checked | section 10 |

## 2. Wikidata — CC0 1.0

The state chains are taken from Wikidata statements for P108 (employer), P39 (position held), P54 (member of
sports team) and P551 (residence) that carry a start-time and an end-time qualifier; a chain is a filtered
subsequence of a person's statements, not the person's full record (`docs/DATASHEET.md`, section 4.1).
Wikidata content is released under
[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/); no attribution is required. Wikidata item ids
of the persons are not included in this package; the Wikidata items of the values, in
`data/reference/wikidata_links.jsonl`, are Wikidata content under CC0 1.0 like the values and dates.
Start dates that had year or month precision in Wikidata were given a
synthetic day; the affected states are listed in `data/reference/chain_date_precision.json`, and for the
held-out histories in `data/held_out_histories/reference/facts.json`.

CC0 settles copyright only. It says nothing about personal-data questions; see section 8.

## 3. STALE — CC BY 4.0: attribution and changes made

The borrowed sessions of every WikiState entry are derived from the STALE benchmark:

* Title: "STALE: Can LLM Agents Know When Their Memories Are No Longer Valid?" (2026)
* Authors: Hanxiang Chao, Yihan Bai, Rui Sheng, Tianle Li, Yushi Sun
* Source: <https://arxiv.org/abs/2605.06527>
* Licence: [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/)

**Changes made to the STALE material** (CC BY 4.0 asks that changes be indicated). The borrowed sessions in
this package are not the STALE sessions as published, and they are not in the STALE histories they came from:

1. **Selection.** Only the first five turns of a session are used. Sessions were excluded when an assistant
   turn states the user's value of the entry's slot, when the session is about the user's own career material,
   self-introduction or career plan, when a sentence announces a change of the user's own slot value, or when
   the session contains a real-name form of any subject of this dataset.
2. **Truncation.** Each turn was cut at 400 characters and trimmed back to the last full sentence.
3. **Sentence deletion.** Sentences that state the user's own value of the entry's slot were deleted from
   sessions that were kept.
4. **Re-assembly into other histories.** The sessions of one STALE history are not kept together. All STALE
   sessions were pooled, and every WikiState history was assembled from sessions drawn from that pool. Sessions
   that come from different STALE histories (written by different STALE users) therefore stand side by side in
   one WikiState history, and that history belongs to the state chain of a person who has nothing to do with
   the original speakers.
5. **Insertion of lines written for this dataset.** Lines that are not STALE text were inserted into borrowed
   user turns, replacing a run of middle sentences: the state line or the companion line of the entry, and
   hard-negative lines (new lines about someone else's change of the slot or about a first-person change of
   something else, and companion lines taken from other entries).
6. **De-duplication.** Each session that hosts a line is used once across all volumes, and no filler session
   is used twice within a volume.
7. **Sentence moves.** One or two non-initial sentences were moved from one filler user turn into another
   filler session of the same entry.
8. **Dates.** The session dates are assigned by this dataset; they are not STALE dates.

One more change was made in the further histories only (`data/further_histories/`), after these eight: in 17 of the
84 histories, 31 sentences in 20 filler sessions were removed, two of them rewritten (`docs/DATASHEET.md`,
section 3.6; `data/further_histories/reference/facts.json` lists the 17 histories).

Item 6 does not hold for the held-out histories (`data/held_out_histories/`). No session is used twice within
one of their histories, but 464 of the 9,149 borrowed sessions used as filler stand in two of the 30 histories,
324 of these 9,149 filler sessions are sessions that host a line in the 14K volume or in the formerly held-out
volume of the development phase, and a session that hosts one of their lines can be a filler session or a host
session of a volume (`docs/DATASHEET.md`, section 3.7). The `v30_build` note of each of their entries is the
generator's lineage note, the same as in the volumes; its words "each used once globally" and "de-duplicated"
describe the volumes, not these histories (counted by pool session, 464 sessions stand in two histories;
counted by the text of their turns, 14).

If you redistribute WikiState or a derivative, keep this attribution: "Distractor sessions remixed from STALE
(CC BY 4.0, https://arxiv.org/abs/2605.06527); modified." The per-entry `attribution` string in the corpus
carries a short form of the same notice.

In the held-out histories (`data/held_out_histories/`) the per-entry `attribution` string differs from that of
every other corpus file and names an "audited v2.3 filler pool". It was written on 2026-09-28, when the lines of
the hidden test set of the evidence-only set were rendered and each rendered entry got filler from the audited
filler pool of version 2.3 of the dataset; the generator that built the held-out histories keeps an entry's
attribution unchanged. The filler of the held-out histories does not come from that pool: as in the volumes, it
comes from the release's filler pool, sessions of STALE. Both pools are remixed from STALE (CC BY 4.0), so this
section and its attribution apply to the held-out histories as to the volumes.

Not verified: the STALE `LICENSE` file was not on the build machine. The title, the author list and the
licence statement above were taken from the paper's public record and have not been compared with the
upstream repository.

## 4. LongMemEval — MIT: notice

STALE states that part of its distractor sessions come from LongMemEval ("LongMemEval: Benchmarking Chat
Assistants on Long-Term Interactive Memory", ICLR 2025, <https://arxiv.org/abs/2410.10813>), which is
released under the MIT License. A part of the borrowed sessions in this package therefore originates in
LongMemEval. Measured lower bound: at least 26.7% / 27.3% / 28.5% of the probed filler user turns of the 14K / 42K /
104K volumes share their first 50 letters and digits (lower-cased, other characters dropped) with the start of
a turn in one LongMemEval file; turns with fewer than 40 such characters were not probed. This is a prefix
match on one file, not a verbatim comparison of whole turns; the true share is not known and may be much
larger.

The MIT License requires that the copyright notice and the permission notice stay with all copies or
substantial portions. They are reproduced here and in `data/third_party/LongMemEval_LICENSE`:

```
MIT License

Copyright (c) 2024 Di Wu

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

Not verified: the upstream original of this notice (the `LongMemEval_LICENSE` file shipped with STALE, and
the `LICENSE` file of the LongMemEval repository) was not on the build machine. The text above is the
standard MIT License text with the copyright line reported for the upstream repository; it has not been
compared word for word with the upstream file.

## 5. Upstream of LongMemEval: ShareGPT and UltraChat — check the terms yourself

The LongMemEval paper states that part of its filler sessions come from the public ShareGPT and UltraChat
conversation collections, and reports their licences as Apache 2.0 and MIT. We did not check the original
ShareGPT terms. The UltraChat repository says its data is for research and educational use. Text from these
collections may therefore be present in the borrowed sessions of this package. **Users are responsible for
checking the ShareGPT and UltraChat terms for their own use**; this file makes no statement about them.

## 6. Requests to users (requests, NOT licence conditions)

The following are requests. They are **not** conditions of any licence in this file, and they do not restrict
any right granted by CC0, CC BY 4.0 or MIT:

* Please do not try to re-identify the persons whose role histories the chains come from.
* Please do not use the data to infer anything about real people.
* Please do not use the data to train models.

They are written as requests on purpose: CC BY 4.0 does not allow a licensor to add restrictions for
recipients, and the borrowed sessions stay under CC BY 4.0 and MIT. This is our reading of the licences, not
legal advice. Whatever the use, the personal data in the package (section 8) and the upstream terms
(sections 3 to 5) remain for each user to assess.

## 7. Parts made for this dataset — CC BY 4.0

The announcing lines (state lines), the companion lines, the hard-negative lines, the questions, the golds,
the metadata files and the evidence-only set are released under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit as given under *How to cite* in
`wikistate/README.md`, link to the licence, and indicate changes.

The announcing lines and companion lines were rendered by a language model from the chain and later edited
by rule (openers, punctuation, pseudonyms). The terms that apply to model output have not been checked.

## 8. Privacy

* The chains are filtered subsequences of real Wikidata role histories of persons with at most five Wikidata
  sitelinks at collection time. Wikidata item ids of the persons, the legacy probe field, and names found in
  the session text were removed or replaced by pseudonyms. The sequence of values and dates is still in the
  data and can be looked up in Wikidata: re-identification is possible. `data/reference/wikidata_links.jsonl`
  names the Wikidata item of each value, which makes this lookup easier (`README.md`, *Wikidata links of the
  values*).
* Two of the 144 chains (`wikiP551004`, `wikiP551005`; 14K volume only) are characters of a novel, not
  persons (`docs/DATASHEET.md`, section 4.1). "14K volume only" is said of the three volumes: both are also
  among the further histories. For the others, whether each is a real person, a public
  figure, or alive, has not been checked one by one. No legal assessment is made here.
* The 30 chains of the held-out histories (`data/held_out_histories/`) are role histories of 30 further
  subjects of Wikidata statements, with person identifiers removed and names replaced in the same way; what
  this section says of the 144 chains holds for them. Whether each is a real person, a public figure, alive,
  or a character of a work of fiction has not been checked.
* The sessions are fictional and must not be read as statements by those people. Borrowed sessions were
  written by other users of other datasets and contain first-person health and religion statements that
  have nothing to do with the person of the chain. They were kept and are disclosed in `docs/DATASHEET.md`,
  section 9; they were not filtered.
* Questions, issues and removal requests: the issue tracker of the repository
  (https://github.com/jeremyz12/wikistate/issues). A removal request concerning a person behind a chain is
  answered within 14 days and leads to a new release without that chain (`docs/DATASHEET.md`, section 11).

## 9. Ledgers, per-question outputs, reader inputs and store texts of the reported runs

The files in `outputs/` hold text that was produced when the authors ran the reference design of
the paper and other systems on this release: ledger cards, answers and judge reasons written by language
models, scores, the items that the readers of the thirteen systems read and the text exports of the Mem0, Graphiti
and HippoRAG 2 stores that the store audit reads. `outputs/held_out/` holds the same kind of files for the comparison on the held-out histories
(`data/held_out_histories/`); what this section says applies to them.

* The text produced by the runs is released under
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), as far as the authors hold rights in it. The
  terms that apply to model output have not been checked (as in section 7).
* These files quote text of the corpus. A ledger card carries a span of a session turn; a reader trace, an answer or a judge reason may repeat text of the history; the rows of the thirteen systems hold answers and judge reasons; the items their readers read and the text exports of the Mem0, Graphiti and HippoRAG 2 stores that the store audit reads are in `outputs/systems/inputs/` and `outputs/systems/stores/`, and part of that text was written by the systems' models (memories, graph edges and entity summaries, extracted triples, facts and records, timeline lines). Quoted text keeps the licence of its source:
  announcing lines, companion lines and hard-negative lines CC BY 4.0 (section 7); borrowed session text
  STALE, CC BY 4.0, with the attribution and notices of sections 3 and 4; values and dates of the chains
  CC0 1.0 (section 2).
* The requests of section 6 and the privacy notes of section 8 apply to these files as they apply to the
  corpus. The files carry the same identifiers as the corpus (no Wikidata item id) and went through the
  same name and identifier scans.
* The ledgers turn what a history says into cards (entity, slot, value), and some cards were written from
  borrowed sessions that speak about health or religion. By a match of the slot name against two short word
  lists (the authors' own lists; false positives, such as a card about a pet's medication, were not
  removed), 18 / 82 / 173 cards at 14K / 42K / 104K concern health (in 13 / 23 / 30 of the 30 histories) and
  6 / 23 / 59 concern religion (in 4 / 11 / 25); 220 of the 273 health cards and 87 of the 88 religion cards
  name the user of the history as their entity. These cards restate what other people wrote in the borrowed
  sessions. They are not facts about the persons whose role histories the chains come from. The notes of
  section 8 on such statements apply to them. By the same match the ledgers of the held-out histories hold 198
  health cards (in 27 of the 30 histories) and 61 religion cards (in 24).

## 10. Third-party prompt in the code of the reference design

The reader prompt of Step 6 of the reference design was not written by the authors of this package. It is
the two-section prompt printed in Appendix F.1 of:

* Title: "Can Agent Memory Systems Track Evolving State?" (the StateMemBench paper, 2026)
* Authors: Xinyi Fan, Miri Liu, Ruozhen Yang, Siru Ouyang, Jiawei Han
* Source: <https://arxiv.org/abs/2608.19652>

It is used unchanged, as the authors of this package copied it from that appendix for their runs, and it
stands in three places: the constant `READER_PROMPT` of `qvf_reference/prompts.py`, the file
`qvf_reference/prompts/step6_reader_user_template.txt`, and section 7 of `docs/QVF_REFERENCE.md`.

* The MIT licence of this package (root `LICENSE`) does not cover this prompt, and this file grants no
  licence for it. It is quoted so that the reported runs can be replayed and checked.
* Not verified: the terms under which the source makes the prompt available were not checked, and the copy
  in this package was not compared character by character with the published appendix when the package was
  built. If you reuse the prompt, cite the source and check its terms yourself.
* The other two prompts of the reference design (Steps 2 and 4) were written by the authors of this package
  and are covered by the MIT licence of the code.
