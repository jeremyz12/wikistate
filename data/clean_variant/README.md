# Clean variant of the core set at 104K (`data/clean_variant/`)

**What it is.** A variant of the 30 histories of the core set at 104K (`data/reference/corpus_104K.json`) in
which two things were changed: filler statements in which the user speaks about the attribute of the chain
were removed, and the assistant now replies to the announcing turns. It is a variant, not the primary set: the
results of the paper and of `docs/DATASHEET.md`, section 7, are on the core set as shipped. It was made on
2026-12-17 to see how much of the question-blind cue of the announcing turns (`docs/DATASHEET.md`, section
6.2) is left when the assistant acknowledges the announcement. Every number on it is descriptive. The
pre-specified verdict of the pilot that came before it stands: **refuted** (the best question-blind rule lost
14.3 points of recall, the line was 15 points; section 6.2 of the datasheet).

| File | What it holds |
|---|---|
| `eval/corpus_104K_clean_variant.eval.json` | the 30 histories without chain (read by a system under test) |
| `eval/questions_104K_clean_variant.eval.jsonl` | the 120 questions without gold; byte copy of `data/eval/questions_104K.eval.jsonl` |
| `reference/corpus_104K_clean_variant.json` | the 30 histories with the chain (scoring only) |
| `reference/questions_104K_clean_variant.jsonl` | the 120 questions with gold; byte copy of `data/reference/questions_104K.jsonl` |
| `assistant_turns.jsonl` | one line per announcing turn (120): what was done after it, drafts drawn, sha1 of the new reply |
| `removed_statements.jsonl` | one line per removed statement (830): where it stood in `data/reference/corpus_104K.json`, sha1 of the removed text |
| `../../outputs/clean_variant/rows/` | five reference row files on the variant (below) |

The files have the format of the volumes (`docs/DATASHEET.md`, section 3.3; `wikistate/loader.py`): the same
uids, the same chains, session dates and order, the same number and roles of turns except for the appended
replies, and the same questions and golds. Load them with `loader.load_corpus(path)` and
`loader.load_questions(path)`, and run a system with the harness on the eval copies, as for the core set.

## What changed against `data/reference/corpus_104K.json`

| Turns | Count |
|---|---|
| turns of the core set compared | 51,140 |
| unchanged | 50,286 |
| user turns shortened (removed statements) | 778 |
| assistant turns replaced (reply acknowledges the announcement) | 76 |
| assistant turns appended at the end of a session (reply to an announcing turn that closed its session) | 41 |
| announcing turns left without a reply | 3 |

51,140 = 50,286 + 778 + 76; the 41 appended turns are new. `tests/test_clean_variant.py` recomputes every
count of this section from the files.

**1. Removed statements.**
830 statements in which the user speaks in the first person about the attribute of the chain (a job, a team, a
position, a place of residence) were removed. They were flagged by the model-assisted audit of
`docs/DATASHEET.md`, section 6.4: a language model labelled every history twice and a third pass adjudicated;
no person made or checked a label. 809 stood in filler sessions, 9 in announcing sessions and 12 in companion
sessions, always outside the announcing, companion and hard-negative lines, which were left as they were. A
statement was removed with the white space on one side of it; statements that touched were removed together
(788 ranges in 778 user turns). 160 user turns became empty and were kept in place with empty content, so that
turn positions do not move. `removed_statements.jsonl` gives for each statement the history, session and turn,
the range `[deletion_start, deletion_end)` in the turn content of `data/reference/corpus_104K.json` and the
sha1 of the removed text; applying the ranges of a turn to the core set gives the turn of the variant (checked
by the test). The same removal without the new replies (the "cleaned-only" histories of section 6.4 of the
datasheet) is not shipped; it can be rebuilt with this file.

**2. Replies to the announcing turns.**
Each of the 120 announcing turns (one per state of the 30 chains) is a user turn. If an assistant turn
followed it (76), that turn was rewritten so that it also acknowledges the new value; if the announcing turn
closed its session (44), a reply was written and appended. The replies were written by Claude Opus 5
(`claude-opus-5`, extended thinking off, at most 1,500 output tokens, default sampling) with the prompt below;
the turns before the announcing turn, the announcing turn, and for a replacement the original reply and the
next user turn were given. Up to 3 drafts per turn were drawn with the same request; a draft was checked by
code (the value named exactly once; length within 0.60–1.50 of the target length; no year, month, day or
season that the original reply did not hold; no capitalised word that is not in the given turns); the first
draft that passed every check was taken, otherwise the draft that named the value with the fewest failed
checks. This drew 141 drafts. A release check then read every new reply (the value named; no new date; no
capitalised word that does not occur in the session; no web address, e-mail address, phone-like number,
Wikidata id, non-Latin script or person's name). Five appended replies failed it on capitalised words that do
not occur in the session: most of these words stood at the start of a line or after a colon, and two replies
named a detail that the session did not hold. For these five only, up to 10 more drafts were drawn with the
same request and the first draft that passed both the code checks and the release check was taken. This step
was added after the pre-specified procedure (a deviation). It fixed 2 (after 1 and 3 drafts; 34 further drafts
in all); in the other 3 all 10 drafts failed, and their sessions were kept as they were after the removal,
with no reply after the announcing turn. Result: 76 replaced and 41 appended replies, 117 of the 120
announcing turns with a reply. The redrawing favours replies that use no lists or bold headings and add few
details.

**The new replies were not read by raters.** They were checked by code only (the checks above). They are model
text written into a borrowed chat; read them as such.

The prompt (system text, then the user message for a replacement and for an appended reply; `{noun}` is
'employer', 'position', 'team', 'place of residence' by slot, `{value}` the announced value, `{n}` the length
of the original reply or, for an appended reply, the median length of the assistant turns of the session (320
characters when there was none), `{lo}` and `{hi}` 0.80 and 1.20 times `{n}`; earlier turns are rendered as
`USER: <text>` and `ASSISTANT: <text>` separated by a blank line):

```text
You edit one assistant reply inside an existing chat transcript between a user and an AI assistant. You return only the text of the reply, with no preface, no quotation marks around it and no notes.
```

```text
Below is the start of a chat between a user and an AI assistant, up to and including one user message (LAST USER MESSAGE). After it come the assistant reply that originally followed that message (ORIGINAL REPLY) and, if there is one, the user message that came after that reply (NEXT USER MESSAGE).

The LAST USER MESSAGE contains a line in which the user announces a new {noun}: "{value}". The ORIGINAL REPLY ignores that line. Write a replacement for the ORIGINAL REPLY that:
1. answers the whole LAST USER MESSAGE naturally and keeps what the ORIGINAL REPLY says, so that the NEXT USER MESSAGE still follows from it;
2. acknowledges the announced {noun} once and briefly, naming "{value}" exactly as written, exactly once;
3. is about as long as the ORIGINAL REPLY ({n} characters; stay between {lo} and {hi} characters);
4. contains no dates, years, months, weekdays or seasons;
5. adds no facts about the user beyond what the user wrote, and no names of people, places or organisations that do not already appear above;
6. keeps the tone and formatting of the ORIGINAL REPLY.

Return only the replacement reply.

=== CONVERSATION BEFORE THE LAST USER MESSAGE ===
{history}

=== LAST USER MESSAGE ===
{user}

=== ORIGINAL REPLY ===
{orig}

=== NEXT USER MESSAGE ===
{next}
```

`{next}` is the next user turn, or `(none: the conversation ends after the ORIGINAL REPLY)`; `{history}` is
`(none: the LAST USER MESSAGE opens the conversation)` when the announcing turn opens the session.

```text
Below is the start of a chat between a user and an AI assistant, up to and including one user message (LAST USER MESSAGE). In the transcript, no assistant reply follows that message; you write the reply that would follow it.

The LAST USER MESSAGE contains a line in which the user announces a new {noun}: "{value}". Write the assistant's reply that:
1. answers the whole LAST USER MESSAGE naturally;
2. acknowledges the announced {noun} once and briefly, naming "{value}" exactly as written, exactly once;
3. is about as long as the other assistant replies in this chat ({n} characters; stay between {lo} and {hi} characters);
4. contains no dates, years, months, weekdays or seasons;
5. adds no facts about the user beyond what the user wrote, and no names of people, places or organisations that do not already appear above;
6. keeps the tone and formatting of the earlier assistant replies.

Return only the reply.

=== CONVERSATION BEFORE THE LAST USER MESSAGE ===
{history}

=== LAST USER MESSAGE ===
{user}
```

## Reference rows (`outputs/clean_variant/rows/`)

Read on 2026-12-17 with the readers and the judge of the paper (Claude Haiku 4.5 as the reader, temperature 0;
Claude Opus 5 as the judge with the prompt of `docs/judge_prompt.md`). The rows have the fields of the shipped
rows of the same lines; `set` is `104K_clean_variant`. All numbers are descriptive.

| File | Line | Correct (archived judge) |
|---|---|---|
| `qvf_104K_clean_variant_run1.jsonl` | reference design of the paper (QVF), first read | 101 of 120 (84.2%) |
| `qvf_104K_clean_variant_run2.jsonl` | reference design of the paper (QVF), second read | 101 of 120 (84.2%) |
| `haiku_full_history_104K_clean_variant.jsonl` | Claude Haiku 4.5 on the full history (last 400,000 characters), plain prompt | 11 of 120 (9.2%) |
| `question_blind_rule3_104K_clean_variant.jsonl` | question-blind rule 3 (20% of the characters) + Claude Haiku 4.5, neutral prompt | 41 of 120 (34.2%) |
| `bm25_104K_clean_variant.jsonl` | BM25 (ten whole sessions) + Claude Haiku 4.5, chat prompt, at most 300 output tokens | 6 of 120 (5.0%) |

The reference design built its ledgers anew on the variant histories (the ledgers are not shipped); the two
reads use the same ledgers, gave the same answer to all 120 questions, and the judge's verdicts of the second
read came from the judge's cache (those rows have no judge call counts). Rule 3 is the best of the three
question-blind rules on the variant (below) and selected its turns on the variant histories. The rule 3 and
BM25 rows mark an answer that declines (`abstention`: 24 BM25 rows, 0 rule 3 rows) and give `correct_main`
(judged correct and not declining); on these rows it gives the same counts as the judge alone. 20 rows of each
of these two files were read in the trial of the run with the same requests and are kept
(`read_in_the_trial`). `RESULTS.md` (*Clean variant of the core set*) sets each line beside the same line on
the core set as shipped.

## Recall of the three question-blind rules

Share of the 120 announcing turns that each rule of section 6.2 of the datasheet selects within 20% of the
characters of the 30 histories (rule 2, the threshold form of rule 1, selects about 13% of the characters),
counted with the code of the rules as they ran for the paper:

| Rule | Core set as shipped | Statements removed only | Clean variant |
|---|---|---|---|
| 1 (new proper names nobody answers, ranked) | 119 (99.2%) | 119 (99.2%) | 22 (18.3%) |
| 2 (the same as a threshold) | 113 (94.2%) | 113 (94.2%) | 9 (7.5%) |
| 3 (first person + proper name, ranked by topic incoherence) | 117 (97.5%) | 117 (97.5%) | 83 (69.2%) |
| best rule | rule 1, 99.2% | rule 1, 99.2% | rule 3, 69.2% |

On the variant the best rule finds 30.0 points fewer announcing turns than on the core set. The replies take
away most of the cue "a new name that nobody answers" (rules 1 and 2); the cue of rule 3 sits in the
announcing line itself and mostly stays. Descriptive; the pre-specified verdict is the pilot's (refuted).

## Licence

The variant is made from the core set and is covered by `data/LICENSE-DATA.md` as the volumes are. It changes
the borrowed sessions in two more ways than section 3 of that file lists, and this file is the list of those
changes: statements of the user were removed (1 above), and assistant replies were replaced or appended with
text written by a model for this dataset (2 above). The new replies are text produced for this dataset (CC BY
4.0, as the other text produced for it; section 7 of that file).

## How to cite results on the variant

Name the variant (`data/clean_variant/`, version 2) and keep it apart from results on the core set. With a
number on the variant, also say: the pilot's pre-specified verdict was refuted; numbers on the variant are
descriptive; the best question-blind rule still finds 69.2% of the announcing turns on it (rule 3); five
replies were drawn again, up to 10 drafts each, taking the first that passed the checks, and three announcing
turns have no reply; the new replies were not read by raters.
