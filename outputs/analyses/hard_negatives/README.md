# Hard negatives against length (core set, 104K)

The 104K histories of the core set are longer than those at 14K, and they also carry more hard-negative lines:
first-person statements about another person's change or about an earlier change of the same attribute,
which the long-volume build added for density (about 80 per history at 104K against 20 at 14K; 2,403 in the
30 histories). This comparison separates the two. On 2026-12-17 Claude Haiku 4.5 (temperature 0, output cap
800, the neutral prompt, the last 400,000 characters of the history; every announcing line stays inside that
window) read the 120 questions of the core set three times on one day; Claude Opus 5 judged the answers.

| Condition | Row file (`rows/`) | Correct (archived judge) |
|---|---|---|
| history unchanged (same-day control) | `haiku_full_history_104K_unchanged.jsonl` | 11 of 120 (9.2%) |
| all 2,403 hard-negative lines removed | `haiku_full_history_104K_no_hard_negatives.jsonl` | 19 of 120 (15.8%) |
| the 1,803 lines added for density removed, so that the count of the 14K history is left | `haiku_full_history_104K_hard_negatives_at_14K_count.jsonl` | 19 of 120 (15.8%) |
| for reference: the 14K volume, read of section 3.5 of `docs/DATASHEET.md` | `outputs/readers/haiku_full_history_14K.jsonl` | 54 of 120 (45.0%) |

The claim, written before the run, was that with the count of hard negatives held at the 14K level at least
half of the drop from 14K to 104K remains. It was **confirmed**: 81.4% of the drop remains (95% interval by
history 64.1% to 103.3%; of the 35.8 points from 14K to 104K, 6.7 come back when the count is held at the 14K
level). The two single differences against the control, +6.7 points each, are **not decidable** (exact
sign-flip test by history p = 0.136 and 0.154). An answer that declines counts as wrong.

`removed_lines.jsonl` lists every removed line (4,206 rows: 2,403 for the condition with all lines removed and
1,803 for the condition at the 14K count) by `uid`, `session_index`, `turn_index`, `char_start` and `chars` in
the turn content of `data/reference/corpus_104K.json` (as `wikistate.loader.decode_turn` returns it), with its
`type` as the build log of the 104K volume records it (`state_1p` 1,908 and `state_3p` 1,938 rows: a hard
negative in the first or the third person; `companion` 360 rows), `added_for_density` and the sha1 of the
line. With it the two edited corpora can be rebuilt from the package; they are not shipped. `char_start` was
not in the run record: it was found by the sha1 and the length of the line, once in each turn.

The row files have the form of `outputs/readers/`; their fields `condition` and `condition_text` name the
condition. In 59 rows (20, 20 and 19) the judge's verdict was taken from the cache of the trial of the run,
because the reader's answer was the same word for word; these rows have no `judge_api_calls`,
`judge_cache_read_tokens` and `judge_cache_write_tokens`. `tests/test_analyses_r7.py` checks the files and
recounts the numbers of this file.
