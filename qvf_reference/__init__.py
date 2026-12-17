# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""QVF, the reference design evaluated on WikiState v3.0c: a standalone copy of the code that ran.

Six steps (the numbering of the paper's figure "QVF in six steps"):

    1  split into batches              write.history_payload, write.split_into_batches   code
    2  extract cards                   write._catalog, write.extract_cards               model
    3  keys and value normalization    write._apply_card_keys, write._apply_valnorm      code
    4  type audit and filter           write.audit_cards, write.keep_by_type             model, code
    5  ledger, one line per card       read.render_card_ledger                           code
    6  reader, two-section prompt      read.build_request, read.call_reader,
                                       read.parse_answer                                 model, code

``prompts`` holds the three prompts and the alias table, ``schema`` the structured-output
schemas (pydantic), ``llm`` the live client, the stub and the cost meter, ``verify`` the replay
of the registered runs through the code steps, ``paths`` the file layout.  ``python -m
qvf_reference`` is the command line.  ``docs/QVF_REFERENCE.md`` describes all of it, including
what differs from the registered runs.

This package does not import ``qvf`` (the judge module of the release) and reads no key file.
"""
__version__ = "wikistate_v30c_r9"
