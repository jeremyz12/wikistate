# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""Run table of the thirteen systems at 104K, transcribed in English from the run table of the systems runner and from the
run-time records of the first run (one record per system and history, 390 + 210 units).  This file only describes; the
equivalence check compares every field that the run table has (harness, adapter class, ingestion hook, environment,
persistence, unit patches, source, ingestion) with the run table that ran.

Versions are those recorded at run time, not those of any later installation.
"""
from __future__ import annotations

# Python environments of the runs (packages as recorded at run time)
ENVIRONMENTS = {
    "main": {"python": "3.14.5",
             "packages": {"anthropic": "0.121.0", "openai": "2.53.0", "litellm": "1.98.0", "mem0ai": "2.0.16", "graphiti-core": "0.29.3",
                          "txtai": "9.12.0", "rank-bm25": "0.2.2", "langgraph": "1.2.10", "langchain-openai": "1.4.3",
                          "chromadb": "1.5.9", "sentence-transformers": "6.0.0", "qdrant-client": "1.19.0", "torch": "2.9.1"},
             "graph_engine": "the module importable as 'kuzu' is a compatibility layer installed by cognee 1.5.3 over ladybug "
                             "0.19.0 (the audit recorded engine version 0.19.0 for all 30 Graphiti stores)"},
    "venv_engram": {"python": "3.12.10",
                 "packages": {"anthropic": "0.121.0", "openai": "2.54.0", "litellm": "1.99.0", "convmemory": "0.7.0",
                              "rank-bm25": "0.2.2", "chromadb": "1.5.9", "sentence-transformers": "6.0.1", "qdrant-client": "1.19.0",
                              "torch": "2.14.0", "engram_memory": "0.1.0 (editable install of ly-wang19/engram @baa789f3)"}},
    "venv_hipporag": {"python": "3.12.10",
                      "packages": {"anthropic": "0.121.0", "openai": "1.58.1", "hipporag": "2.0.0a3", "rank-bm25": "0.2.2",
                                   "sentence-transformers": "5.7.0", "torch": "2.5.1"}},
}

# environment variables set for every unit
RUN_ENV = {"PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8", "MEM0_TELEMETRY": "False", "HF_HUB_OFFLINE": "1",
           "TRANSFORMERS_OFFLINE": "1", "QVF_EMBED_BACKEND": "openai", "SEMAPHORE_LIMIT": "8"}
RUN_ENV_NOTES = {"SEMAPHORE_LIMIT": "graphiti-core's own fan-out limit (default 20) lowered to 8, because three Graphiti "
                                    "processes ran in parallel",
                 "HF_HUB_OFFLINE": "local models (all-MiniLM-L6-v2, the two ConvMemory models) were read from the local cache",
                 "QVF_EMBED_BACKEND": "read by no shipped adapter"}

# Every adapter ingests the sessions of a history in date order.  Eleven adapters ingest a session as one text, the date
# line plus the first 6 turns, each cut to 400 characters (this cuts nothing on the 104K volume); the timeline gets the
# turns with the date in its memo prompt, and Engram adds each turn with the session date as event time.  Every retrieving
# adapter asks for k = 10 items per question.
SYSTEMS = {
    "mem0": {"label": "Mem0", "kind": "official package", "harness": "H1", "adapter": "adapters.mem0.Mem0System", "hook": "ingest",
             "environment": "main", "persisted": True, "unit_patches": [],
             "source": "official mem0ai 2.0.16",
             "ingestion": "gpt-4o-mini (temperature 0.1) + text-embedding-3-small; local Qdrant path",
             "k": "10 asked (limit=10), 20 given in the first run; 10 (top_k=10) in the rerun", "item_cut": 300},
    "graphiti_kuzu": {"label": "Graphiti", "kind": "official package", "harness": "H3", "adapter": "adapters.graphiti.GraphitiKuzuSystem",
                      "hook": "ingest", "environment": "main", "persisted": True,
                      "unit_patches": ["adapters.graphiti.skip_install_statements"],
                      "source": "official graphiti-core 0.29.3 + three shims in the adapter",
                      "ingestion": "claude-haiku-4-5 (temperature 0) + text-embedding-3-small; embedded 'kuzu' engine",
                      "k": 10, "item_cut": 400},
    "engram_bt": {"label": "Engram", "kind": "official repository", "harness": "H3", "adapter": "adapters.engram.EngramBTSystem",
                  "hook": "ingest", "environment": "venv_engram", "persisted": False, "unit_patches": [],
                  "source": "official repository ly-wang19/engram @baa789f3",
                  "ingestion": "claude-haiku-4-5 (through litellm) + text-embedding-3-small; in memory", "k": 10, "item_cut": 400},
    "hipporag2": {"label": "HippoRAG 2", "kind": "official package", "harness": "H4", "adapter": "adapters.hipporag2", "hook": "HippoRAG.index",
                  "environment": "venv_hipporag", "persisted": True, "unit_patches": [],
                  "source": "official hipporag 2.0.0a3",
                  "ingestion": "gpt-4o-mini (OpenIE) + text-embedding-3-small; one save folder per history",
                  "k": 10, "item_cut": "400 as configured; none in the main reading"},
    "amem": {"label": "A-MEM", "kind": "official repository", "harness": "H2", "adapter": "adapters.amem.AmemSystem", "hook": "ingest",
             "environment": "main", "persisted": False, "unit_patches": [],
             "source": "official repository agiresearch/A-mem @ceffb860",
             "ingestion": "gpt-4o-mini + local all-MiniLM-L6-v2; in-memory chromadb",
             "k": 10, "item_cut": "400 as configured; none in the main reading"},
    "atma_style": {"label": "A-TMA-style", "kind": "authors' re-implementation", "harness": "H3", "adapter": "adapters.atma_style.ATMAStyle",
                   "hook": "ingest", "environment": "main", "persisted": False, "unit_patches": [],
                   "source": "re-implemented from its paper (section 4.3)",
                   "ingestion": "claude-haiku-4-5 (one state extraction per session) + text-embedding-3-small; in memory",
                   "k": 10, "item_cut": None},
    "timeline": {"label": "timeline (TReMu-style)", "kind": "authors' re-implementation", "harness": "H1",
                 "adapter": "adapters.timeline.TimelineSystem", "hook": "ingest", "environment": "main", "persisted": False,
                 "unit_patches": [], "source": "re-implemented after TReMu",
                 "ingestion": "claude-haiku-4-5 (one line per session); no retrieval, the whole timeline goes to the reader",
                 "k": "all lines", "item_cut": 300},
    "letta_fs": {"label": "Letta-FS", "kind": "authors' re-implementation", "harness": "H5", "adapter": "adapters.letta_fs",
                 "hook": "materialize", "environment": "main", "persisted": True, "unit_patches": [],
                 "source": "re-implemented after the Letta blog post (not Letta code)",
                 "ingestion": "no LLM; sessions written as files, a claude-haiku-4-5 agent with three file tools answers",
                 "k": "agent (at most 12 rounds)", "item_cut": "grep lines 300, tool results 20,000"},
    "bm25": {"label": "BM25", "kind": "baseline", "harness": "H2", "adapter": "adapters.bm25.Bm25System", "hook": "ingest",
             "environment": "main", "persisted": False, "unit_patches": [], "source": "rank_bm25 baseline", "ingestion": "none",
             "k": 10, "item_cut": "400 as configured; none in the main reading"},
    "lgstore": {"label": "lgstore", "kind": "official package", "harness": "H2", "adapter": "adapters.lgstore.LgStoreSystem",
                "hook": "ingest", "environment": "main", "persisted": False, "unit_patches": [],
                "source": "official langgraph InMemoryStore", "ingestion": "text-embedding-3-small",
                "k": 10, "item_cut": "400 as configured; none in the main reading"},
    "txtai": {"label": "txtai", "kind": "official package", "harness": "H2", "adapter": "adapters.txtai.TxtaiSystem", "hook": "ingest",
              "environment": "main", "persisted": False, "unit_patches": [], "source": "official txtai 9.12.0",
              "ingestion": "local all-MiniLM-L6-v2", "k": 10, "item_cut": "400 as configured; none in the main reading"},
    "memorybank_style": {"label": "MemoryBank-style", "kind": "authors' re-implementation", "harness": "H3",
                         "adapter": "adapters.memorybank_style.MemoryBankStyle", "hook": "ingest", "environment": "main",
                         "persisted": False, "unit_patches": [], "source": "re-implemented from its paper",
                         "ingestion": "text-embedding-3-small (no LLM)", "k": 10,
                         "item_cut": "400 as configured; none in the main reading"},
    "convmemory_v3": {"label": "ConvMemory v3", "kind": "official package", "harness": "H3",
                      "adapter": "adapters.convmemory_v3.ConvMemoryV3System", "hook": "ingest", "environment": "venv_engram",
                      "persisted": False, "unit_patches": [], "source": "official convmemory 0.7.0",
                      "ingestion": "local CPU reranker (no LLM)", "k": 10, "item_cut": "400 as configured; none in the main reading"},
}

# Which method produced which shipped reading.  first_run = the run of all thirteen systems; rerun = the run of the
# seven fixed adapters.  'uncut' readings were replayed from the retrieval of the as-configured run (same store, same
# ranking, items not cut); the neutral-prompt readings re-read the items of the system's main reading.
READINGS = {
    "mem0": {"first_run": {"as_configured": "search"}, "rerun": {"as_configured": "search_top_k"}},
    "graphiti_kuzu": {"first_run": {"as_configured": "search"}},
    "engram_bt": {"first_run": {"as_configured": "search"},
                  "rerun": {"as_configured": "fix_text of the first-run inputs (search_iso_dates, checked equal to it, was not called)"}},
    "hipporag2": {"first_run": {"as_configured": "retrieve_items(no_truncate=False)", "uncut": "retrieve_items(no_truncate=True)"}},
    "amem": {"first_run": {"as_configured": "search", "uncut": "search_uncut"}},
    "lgstore": {"first_run": {"as_configured": "search", "uncut": "search_uncut"}},
    "txtai": {"first_run": {"as_configured": "search", "uncut": "search_uncut"}},
    "bm25": {"first_run": {"as_configured": "ingest + search", "uncut": "ingest + search_uncut"},
             "rerun": {"as_configured": "ingest_alnum + search_alnum", "uncut": "ingest_alnum + search_alnum_uncut"}},
    "memorybank_style": {"first_run": {"as_configured": "search", "uncut": "search_uncut"},
                         "rerun": {"as_configured": "search_today", "uncut": "search_today_uncut"}},
    "convmemory_v3": {"first_run": {"as_configured": "search", "uncut": "search_uncut"},
                      "rerun": {"as_configured": "search_valid_notes", "uncut": "search_valid_notes_uncut"}},
    "atma_style": {"first_run": {"as_configured": "search"},
                   "rerun": {"as_configured": "search_whole_word", "unfixed_ranking": "search (on the rebuilt store)"}},
    "timeline": {"first_run": {"as_configured": "search"}},
    "letta_fs": {"first_run": {"as_configured": "run_agent"}, "rerun": {"as_configured": "run_agent_final_note"}},
}

# Main reading of each system in the paper's tables (the rerun replaces the first run of its seven systems).
MAIN_READING = {"mem0": ("rerun", "as_configured"), "graphiti_kuzu": ("first_run", "as_configured"),
                "engram_bt": ("rerun", "as_configured"), "hipporag2": ("first_run", "uncut"), "amem": ("first_run", "uncut"),
                "atma_style": ("rerun", "as_configured"), "timeline": ("first_run", "as_configured"),
                "letta_fs": ("rerun", "as_configured"), "bm25": ("rerun", "uncut"), "lgstore": ("first_run", "uncut"),
                "txtai": ("first_run", "uncut"), "memorybank_style": ("rerun", "uncut"), "convmemory_v3": ("rerun", "uncut")}

READER = {"model": "claude-haiku-4-5", "temperature": 0.0, "chat_prompt_max_tokens": 300, "neutral_prompt_max_tokens": 800,
          "letta_fs_max_tokens_per_round": {"first_run": 700, "rerun": 2000}, "judge": "claude-opus-5"}
