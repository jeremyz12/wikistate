# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""Structured-output schemas of the two model steps that return records (needs pydantic).

* ``CatalogExtractionLean`` / ``LeanRecord``: output of Step 2, ten fields per card.  The field
  descriptions are the ones sent in the registered runs, character for character.  The prompt
  of Step 2 still names two fields of an older, larger record (rule 3); the schema of the
  registered runs did not have them, and this copy keeps both texts as they were sent.
* ``Verdict``: output of Step 4, one per audited card.

One text differs from the registered runs: the top-level description of
``CatalogExtractionLean`` (its docstring, which pydantic puts into the JSON schema).  In the
registered runs it was a one-line internal development note; here it is an English sentence
with the same content.  Everything else in the schema is pinned by a test.
``LeanRecord`` must not get a docstring: the registered schema had no description there.
"""
from __future__ import annotations

from typing import List, Literal

from pydantic import BaseModel, Field

CARD_FIELDS = ("record_id", "source_memory_id", "source_span", "entity", "slot", "value",
               "condition", "stated_date", "owner", "slot_class")
REQUIRED_CARD_FIELDS = CARD_FIELDS[:6]


class LeanRecord(BaseModel):
    record_id: str = Field(description="Unique id for this record, e.g. 'r1'.")
    source_memory_id: str = Field(
        description="memory_id of the retrieved memory this record comes from."
    )
    source_span: str = Field(
        description="VERBATIM contiguous substring of that memory's text stating the fact. "
        "Copy exactly \u2014 any paraphrase invalidates the record."
    )
    entity: str = Field(description="Entity of the fact, e.g. 'user'.")
    slot: str = Field(description="Slot name; use the same string as query_focus.slot for relevant records.")
    value: str = Field(description="The slot value stated by this span.")
    condition: str = Field(
        default="",
        description="If this value applies only under an explicit condition or "
        "context (at work, on weekends, when traveling ...), state it briefly; "
        "empty string otherwise.",
    )
    stated_date: str = Field(
        default="",
        description="When the TEXT ITSELF states when this state began or "
        "held (a year, month or date in the span or its sentence), copy it "
        "as YYYY, YYYY-MM or YYYY-MM-DD. For ranges ('from Jan, 1946 to "
        "Jan, 1949') use the START. Empty if the text states no date.",
    )
    owner: str = Field(
        default="",
        description="Who this state belongs to: 'user' when the text "
        "speaks in the first person (diary/chat voice), otherwise the "
        "person's name exactly as the text names them. Empty if unclear.",
    )
    slot_class: str = Field(
        default="",
        description="Normalized attribute category, EXACTLY one of: "
        "position | employer | team | residence | device | location | "
        "relationship | other:<short-noun> (e.g. other:diet).",
    )


class CatalogExtractionLean(BaseModel):
    """The full record contract minus the five fields the ledger does not read; field descriptions taken verbatim from the full contract."""
    records: List[LeanRecord] = Field(
        description="Every personal-state fact found in the memories."
    )


class Verdict(BaseModel):
    assertion_type: Literal["start", "restate", "plan", "hypothetical", "task",
                            "other_person", "ended", "unclear"] = Field(
        description="What the source text asserts about the card's slot/value.")
    entailed: bool = Field(description="Does the source text support that the speaker holds slot = value?")
    reason: str = Field(description="One short sentence quoting the decisive words.")
