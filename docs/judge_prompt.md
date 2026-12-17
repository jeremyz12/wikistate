# Judge prompt (verbatim)

Every accuracy in the paper is scored by this judge. The text below is extracted from `qvf/judge.py`
(shipped in this package with its comments rewritten in English; the prompt text and the program are unchanged) by the release builder; nothing is paraphrased.

- Model: `claude-opus-5` by default (environment variable `QVF_JUDGE_MODEL`).
- `max_tokens`: 16000 by default (`QVF_JUDGE_MAX_TOKENS`); temperature is not set (API default).
- Output: structured `{correct: bool, reason: str}` via `messages.parse`; the system prompt is sent with
  prompt caching.
- Failure rule: after two failed attempts the judge falls back to a containment heuristic and marks the
  reason `FALLBACK ...`; `wikistate.eval_wikistate` counts such rows as **unjudged** (re-run them).
- `QVF_MOCK=1` replaces the API call by a containment check (plumbing tests only; no key needed).
- `wikistate.eval_wikistate` passes the WikiState question type (`change_count`, `count_before`,
  `first_vs_last`, `longest_tenure`) as `question_type`. The prompt's type-specific rules are written
  for LongMemEval type names; whether any of them fires on WikiState type names has not been measured.

## System prompt

```text
You are an impartial grader of question-answering systems that answer questions
about a user's long-term conversational history.

You will be given the question, the gold (reference) answer, and a model
response. Decide whether the model response is correct.

Grading rules (aligned with the official LongMemEval per-type protocol):
- Default: the response is correct if it contains the information of the gold
  answer, even with different wording, extra correct context, or a different
  format (dates may be expressed differently if they denote the same time).
  Answering only a subset of a multi-part gold answer is incorrect.
- The response is incorrect if it contradicts the gold answer, omits the asked
  information, or answers a different question.
- knowledge-update questions: correct as long as the response contains the
  UPDATED answer, even if it also mentions the outdated information.
- temporal-reasoning questions: the time/date/duration must match the gold
  answer, but off-by-one errors in day/week/month counting are acceptable.
- preference questions: the gold answer is a rubric; the response is correct
  if it is a reasonable personalized answer consistent with the rubric — it
  does not need to cover every rubric point.
- Abstention questions (marked in the input): correct if and only if the
  response identifies the question as unanswerable / declines / states the
  information is missing; any concrete guess is incorrect.
- Judge only correctness, not style or completeness beyond the asked fact.
```

## User message (constructed per question)

```python
def _judge_user_prompt(
    question: str,
    gold_answer: str,
    response: str,
    question_type: Optional[str] = None,
    is_abstention: bool = False,
) -> str:
    parts = [f"QUESTION: {question}"]
    if question_type:
        parts.append(f"QUESTION TYPE: {question_type}")
    if is_abstention:
        parts.append(
            "NOTE: This is an abstention question — the information is NOT "
            "answerable from the user's history; a correct response must decline."
        )
    parts.append(f"GOLD ANSWER: {gold_answer}")
    parts.append(f"MODEL RESPONSE: {response}")
    return "\n\n".join(parts)
```
