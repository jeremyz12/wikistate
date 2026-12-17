# Building histories for new chains (`tools/build_history.py`, experimental)

**Experimental.** With template announcing sentences the announcing turns can be found by a pattern (506 of 542
when the 14K chains were rebuilt; *Cues* below), and the default pool of borrowed sessions is the filler of the
released volumes, so built histories are not an independent test set; whether the builder follows the release
construction cannot be checked from the package, since the release builders are not shipped. Report results on
built histories separately and say that they were built with this tool.

The builder turns a chain into a history in the format of this package, with questions of all five types and
an evaluation copy without golds. It runs without a model, a key or a network, uses the standard library only,
and imports the gold formulas from `wikistate/loader.py`. **It is not the release pipeline and its histories
are not released WikiState histories.** The outputs say so: the `build` field of each reference entry,
`produced_by` and `release_pipeline: false` in the metadata file, and the `attribution` string, which the eval
copy keeps (the eval copy has the package's eval keys only, so it has no `build` field). Use it to extend the benchmark (new chains, other attributes,
other filler, other lengths) or to repair a history, and report results on built histories separately.

```
python tools/build_history.py --chain my_chains.json --out-dir built --name mine --length 104K --seed 1
```

**Input.** One object or a list, in the chain format of the package:
`{"uid": "...", "slot": "employer", "chain": [{"value": "...", "date": "YYYY-MM-DD"}, ...]}`; three to eight
states, increasing dates, no value twice. A month or day of `00` gets a day drawn inside its interval and is
listed in the metadata; states given with the same year or month are drawn together as sorted distinct days
of it, so a year-precision date says nothing about the day and golds near such a change rest on the draw.
`state_span` (optional) is used verbatim as the announcing sentence if it contains the value. Any `slot`
works; `noun` sets the word used in the questions, and for an attribute other than the four of the package
the screen of borrowed sessions looks for the slot name and the noun (add more words with `--screen-regex`).
The template sentences are plain and sometimes awkward ("appointed ... yesterday"). `--pool` takes session files of the
package format; by default, every non-announcing session of the shipped reference corpora is the pool, one
copy per source session (11,629 sessions; 8,659 to 11,142 pass the screen, by attribute). A run uses each
session once, which at 104K is enough for 24 to 30 histories of one attribute; `--reuse-across-histories`
lets histories share sessions (never twice within one history). If the pool cannot fill a history to 95% of
its target length, or cannot host every line, the builder stops with an error and writes nothing. A chain
written by `tools/wikidata_chain.py` keeps the uid `wiki<P>-<item id>`, so the Wikidata item of the person
is carried into the uids and question ids of the built files: give such a chain a uid of your
own before you share histories built from it (the uid also seeds the draws, so the built questions change).

**Output** (`--out-dir`): `reference/corpus_<name>.json`, `reference/questions_<name>.jsonl` (four types),
`reference/questions_<name>_value_on_date.jsonl`, the same three under `eval/` without gold or position fields,
and `reference/build_<name>.meta.json` (parameters, pool files with sha256, and for every session its kind,
borrowed source, and the turn and character offset of every placed line). Before writing, the builder checks
every gold with `wikistate.loader.check_golds`, that each announcing sentence stands in its own session and
nowhere else, and that every line is where the metadata says; it stops if any check fails, before any file is
written. Score answers with the package scorer, giving the built corpus (the value-on-date file has no corpus
of its own name beside it):

```
python -m wikistate.eval_wikistate --judge match --pred answers.jsonl --questions built/reference/questions_mine.jsonl --corpus built/reference/corpus_mine.json
python -m wikistate.eval_wikistate --judge match --pred answers.jsonl --questions built/reference/questions_mine_value_on_date.jsonl --corpus built/reference/corpus_mine.json
```

## Steps, and how they relate to the release

The release builder is not shipped, so the "Release" column below cannot be checked from the package alone;
it describes the authors' builder, whose constants (openers, frames, densities, move shares) the builder copies.

| Step | Builder | Release |
|---|---|---|
| Chain | taken as given; coarse dates get a drawn day | same rule; chains from the collection, rules in `wikistate/chain_rules.py` |
| Announcing sentence | `state_span` if given, else a first-person template per attribute | written by a language model from the person's real name, checked by code |
| Announcing line | opener from the release's shared opener pool + sentence + short reaction | the rendered message, edited by rule |
| Companion lines | 3 per state, from 30 fixed everyday remarks | the other messages of the rendered session |
| Embedding | first sentence kept, a run of middle sentences replaced; host turn matched to the pool's turn shapes; every stored turn ≤ 400 characters | same method |
| Borrowed sessions | screened with the release's wide screen for new borrowings (first person + attribute noun; "your" + attribute noun; career-material topics) | selection, cutting and sentence rules on STALE (`data/LICENSE-DATA.md`, section 3) |
| Hard negatives | per state a third-person change of the attribute (values of the shipped chains) and a first-person change of something else, opener mirrored; per companion line one more remark; density 0 / 0.26 / 0.26 of filler sessions | same frames and density; the companion-style lines were borrowed from other histories |
| Sentence moves, dates, order | moves in 45% / 85% of filler sessions; filler in same-day clusters, month-day of a shipped state date, 15% of clusters before the first state; sorted by date | same rules |
| Length | turn-content characters: median of the released volume (46,719 / 145,322 / 397,310) or `--target-chars` | aligned to the source volume |
| Questions | the release's reference-date rules and rejection rule, draws seeded by `--question-seed` and the uid | same rules, seeded by an internal uid |
| Value on date | one per state (none for a state that lasts a single day); date uniform inside the state's period, or 30–720 days after the last change | items of the evidence-only set |

**Distance from the released histories** (rebuilding the 144 chains of the 14K volume and the 30 of the 104K
volume, with their released announcing sentences; measured with version 1.0 of the builder, before the fixes of
version 1.1, which change the output bytes; these figures were not measured again): no entry is byte-identical (0 of 144, 0 of 30); chains and
state-session dates match in every case; no announcing turn is identical (0 of 542, 0 of 120); median
turn-content characters are 1.005 and 1.000 times the released ones, sessions 1.18 and 1.11 times (shorter
borrowed sessions); same-day sessions per state 4.05 against 4.02 and 4.27 against 4.19; the shares of
non-announcing sessions before the first state are 21% against 22% and 19% against 19%. The question step
reproduces the rules exactly but not the released draws: these were seeded by internal ids that are not
shipped, so with the shipped uids 1 of 576 released questions comes out identical.

**Cues.** Template sentences are easy to find: on the 144 rebuilt chains, a rule that matches the builder's
templates flags 506 of 542 announcing turns and no other user turn. Give your own `state_span` sentences, in
varied wording, when the task should include finding the evidence. As in the release, borrowed assistant turns
never react to the announcement (0 of 542 name the value). `--assistant-replies announcing` adds a template
reply naming the value after each announcing line; `all` also replies after companion and hard-negative lines.
On our re-implementation of the datasheet's first question-blind rule (section 6.2; it gives 72.1% on the
released 14K volume, not the 97.6% of the datasheet's implementation), recall within 20% of the characters
falls from 74.0% to 14.6% (`announcing`) and 14.2% (`all`). The replies are template text, and the cue left in
the announcing line itself (datasheet, section 6.2) is not addressed.

**Left out**, because it needs files with the persons' names or Wikidata item ids, a model, or the STALE
source file: collecting statements and selecting persons (sitelinks, the probe), rendering lines with a model,
pseudonymising names and excluding sessions with real-name forms, rebuilding the pool from STALE, and the
v3.0c sentence rules that cut single sentences (the builder drops whole sessions instead). The default pool is
the release's own filler, already pseudonymised and cleaned for the attribute of its history; it also holds
the release's hard-negative and companion lines and the residual same-attribute statements of section 6.4.
Histories built from it share text with the released volumes and are not independent of them.

**Licence.** Borrowed text keeps the licences of `data/LICENSE-DATA.md` (STALE, CC BY 4.0, with the eight
changes listed there; LongMemEval, MIT); the builder's templates, questions and golds are CC BY 4.0; the code
is MIT. Tests: `tests/test_build_history.py` (invented chains and pool; offline).
