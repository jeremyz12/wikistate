# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""One module per system.  Each class is the adapter class of the harness that ran, unchanged up to the substitutions
listed in EQUIVALENCE_MAP.json; the fixes of the rerun and the uncut readings of the first run, which ran as in-process
patches of these classes, are written out as plain methods next to the method they patched (see EQUIVALENCE_MAP.json
and config.READINGS for which method gave which reading).

    mem0              Mem0System            search (first run, 20 items), search_top_k (rerun, 10 items)
    graphiti          GraphitiKuzuSystem    search; skip_install_statements() was applied in every unit
    engram            EngramBTSystem        search (first run); search_iso_dates (the rerun's fix, not called: the rerun
                                            items are fix_text of the first-run inputs)
    hipporag2         install_import_shims, build_config, build_store, retrieve_items
    amem              AmemSystem            search (as configured), search_uncut (main reading)
    lgstore           LgStoreSystem         search, search_uncut
    txtai             TxtaiSystem           search, search_uncut
    bm25              Bm25System            first run: ingest + search / search_uncut;
                                            rerun: ingest_alnum + search_alnum / search_alnum_uncut
    convmemory_v3     ConvMemoryV3System    first run: search / search_uncut; rerun: search_valid_notes / search_valid_notes_uncut
    memorybank_style  MemoryBankStyle       first run: search / search_uncut; rerun: search_today / search_today_uncut
    atma_style        ATMAStyle             search (first run; also the 'unfixed ranking' of the rerun), search_whole_word (rerun)
    timeline          TimelineSystem        search
    letta_fs          materialize, FsTools, run_agent (first run), run_agent_final_note (rerun)

Third-party libraries are imported inside the methods, as in the harnesses.
"""
