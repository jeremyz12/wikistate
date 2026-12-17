# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""The thirteen comparison systems of WikiState v3.0c at 104K: a standalone copy of the adapter code that ran.

    config          the run table: library and version, environment, ingestion models, k, item cut, readings
    common          shared helpers of the adapters (session text, dates, embeddings) and the reader prompt
    readers         the reader requests: chat prompt (first run and rerun) and neutral prompt
    adapters.*      one module per system; each fix of the rerun and each uncut reading is a plain method
    audit.*         the model-free store audit (value matcher, rules, three-step split, command line)
    verify          zero-cost checks of the shipped reader inputs, rows and store exports
    stats           the paired tests, Holm corrections and intervals of the system comparisons, from the shipped rows

The adapters are copied from the harness modules that ran.  Docstrings and comments are rewritten in English;
key loading, local paths and the usage counters outside the adapters are left out; every other statement is
unchanged up to the substitutions listed in EQUIVALENCE_MAP.json (next to this file), which are checked down to the
syntax tree.  Code that has no origin (the field new_code of the map: among it the request helpers, the loader of the
store exports and the command line of the audit, verify, config and parts of stats) is not compared.
docs/SYSTEMS_REFERENCE.md describes the configuration, the prompts and what surrounded the runs.

Importing this package calls no model and reads no file.  Third-party libraries are imported only inside the
adapter methods that use them.  This package does not import ``qvf``.
"""
__version__ = "wikistate_v30c_r9"
