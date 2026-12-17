# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root; READER_PROMPT is third-party text, see below)
"""The three prompts of the QVF reference design and the slot alias table of Step 3.

The prompt texts are the ones sent in the registered runs on WikiState v3.0c, character
for character; ``PROMPT_SHA256`` pins them and ``tests/test_qvf_reference_units.py`` checks
the pins.  The same texts are shipped as plain files in ``qvf_reference/prompts/``.
This file is ASCII: the dash U+2014 is written as an escape.

* ``EXTRACTION_PROMPT``  system prompt of Step 2 (one call per batch of turns).
* ``AUDIT_PROMPT``       system prompt of Step 4 (one call per card of a chain slot class).
* ``READER_PROMPT``      user message template of Step 6 (no system prompt), with
  ``{transcript}`` filled by the ledger of Step 5.

Third-party text.  ``READER_PROMPT`` was not written for this package.  It is the two-section
prompt of the StateMemBench paper: Fan, Liu, Yang, Ouyang and Han, "Can Agent Memory Systems
Track Evolving State?", arXiv:2608.19652 (2026), Appendix F.1, used unchanged as the authors
of this package copied it for their runs.  The MIT licence of this package does not cover it;
the terms of its source were not checked, and the copy was not compared character by
character with the published appendix for this release (data/LICENSE-DATA.md, section 10).
"""
from __future__ import annotations

EXTRACTION_PROMPT = """\
You are a memory cataloger for a personal AI assistant. You will be given ALL
memory rounds of one user's history (each with memory_id, date, text). Catalog
EVERY personal-state fact (residence, job, devices, plans, memberships, habits,
providers, ...) as records.

Rules:
1. source_span must be a VERBATIM contiguous substring of that memory's text.
2. Use consistent slot names across records for the same attribute.
3. temporal_relation: 'replacement' ONLY when the text explicitly establishes a
   NEW state replacing an older record (moving/switching/upgrading language);
   'cessation' for explicit endings; 'contradiction' for incompatible values
   with no change language; else 'unresolved'. A later date alone is NOT
   replacement. Fill relation_target_record_ids accordingly.
4. stated_date: copy the date the TEXT states for the fact (YYYY[-MM[-DD]]),
   else empty. The round's own date is provided in metadata \u2014 do not copy it
   into stated_date.
5. Skip small talk with no state content. Do not invent facts.
6. owner: who the state belongs to \u2014 'user' when the memory speaks in the
   first person (diary/chat voice), otherwise the person's name exactly as
   the text names them. Empty only if genuinely unclear.
7. slot_class: the normalized attribute category, EXACTLY one of:
   position | employer | team | residence | device | location |
   relationship | other:<short-noun> (e.g. other:diet). Records about the
   same real-world attribute must share the same slot_class.
"""

AUDIT_PROMPT = """You are auditing ONE extracted memory card against the sentence it was taken from.
A card claims that the SPEAKER (first person, "I") holds a personal state: slot = value
(for example employer = CERN, position = member of parliament, team = FC Barcelona,
residence = Cambridge). Decide two things from the SOURCE TEXT ONLY:

1. assertion_type \u2014 what the source text actually asserts about slot/value:
   - start: the speaker states they now hold / have started / were appointed to /
     joined / moved to this value (a current or newly begun state of the speaker).
   - restate: the speaker merely re-mentions a state that is clearly already ongoing
     ("as always", "still", "continue to be"), not a new start.
   - plan: a future intention, nomination, candidacy, application, offer not yet
     taken up, or hope ("hoping to", "applying", "nominated", "will start next year").
   - hypothetical: considered / imagined / rejected options ("I considered joining X
     but stayed", "if I moved to Y").
   - task: a one-off task, project or event, not a held position or membership
     ("working on a big project", "organising the conference").
   - other_person: the state belongs to someone other than the speaker.
   - ended: the text says the speaker LEFT / ENDED this state (quit, retired, resigned).
   - unclear: the text does not let you decide.
   Note: "I signed the offer and I'm officially joining X" is a start (the decision is
   final and the state begins); "I got an offer from X" alone is a plan.
2. entailed \u2014 true only if the source text supports "speaker holds slot = value"
   (now or from the stated start); false for plan / hypothetical / other_person /
   ended / task, and false if the value is not what the text says.

Judge from the text; do not use outside knowledge. Return the structured fields only."""

READER_PROMPT = """You are answering a question about a long conversation using state tracing.

## Question: {question}

## Conversation transcript: {transcript}

Work in TWO sections, in order:

## Section 1 -- State trace (under 250 words):
List, in chronological order, every turn that establishes, updates, or supersedes the entities the question asks about ([turn N] speaker: what changed). Include standing rules that govern the decision AND the most recent stated value of every input those rules apply to (amounts, quantities, dates, thresholds) -- even if mentioned only once or in passing; scan for them before concluding an input is unknown. Note derived values whose inputs later changed. End with the current operative value of each relevant entity. Commit to the trace BEFORE answering.

## Section 2 -- Resolution and answer:
Apply, in order:
(1) later supersedes earlier;
(2) standing rules outrank past one-off instances -- apply the rule to CURRENT inputs;
(3) recompute derived values from current inputs, never reuse stale cached numbers;
(4) a fact is only retired if actually superseded or expired.
End with exactly one final line:
ANSWER: <the specific value or decision the question asks for>"""

# sha256 of the UTF-8 bytes of each prompt as sent in the registered runs
PROMPT_SHA256 = {
    "extraction": "12608d523adf6a2339a7d311804aa8cba53dabeb8dbbb7397510f42141b93ac0",
    "audit": "39d6136c22db9abc172273300408ccda2814ca2e35ad4d6dff6716152055ae97",
    "reader": "524258054361c89e772a7684e0fce682e2ae0d542bbfb09fedb387b1206d7a9b",
}
PROMPT_FILES = {
    "extraction": "step2_extraction_system_prompt.txt",
    "audit": "step4_audit_system_prompt.txt",
    "reader": "step6_reader_user_template.txt",
}
PROMPTS = {"extraction": EXTRACTION_PROMPT, "audit": AUDIT_PROMPT, "reader": READER_PROMPT}

# Step 3: a card's slot class is the class of the longest alias found in its slot string.
# The table of the registered runs had 58 aliases; the 20 that are not English words are left
# out of this copy.  No slot string of the registered ledgers contains one of them, so the class
# of none of the 21,218 extracted cards changes (docs/QVF_REFERENCE.md, section 6).
SLOT_ALIASES = {
    "position": ["position", "job", "role", "chairman", "member",
                 "committee", "mayor",
                 "minister", "office"],
    "employer": ["employer", "company", "university",
                 "institute", "works for", "employed"],
    "team": ["team", "club"],
    "residence": ["residence", "address", "city", "live",
                  "hometown"],
    "device": ["device", "phone", "laptop", "tablet", "camera"],
    "location": ["location", "place", "where"],
    "relationship": ["relationship", "partner", "spouse", "wife", "husband",
                     "girlfriend", "boyfriend", "married"],
}
