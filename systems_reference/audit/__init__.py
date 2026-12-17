# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""Model-free store audit of the system runs at 104K: for every wrong answer, the earliest step at which a value the
question needs was lost (writing, retrieval, reading; not separable when the store cannot be read).

    match        the value matcher (normalisation, chain values and their short forms, question spec, arrival)
    store_audit  the audit rules: store views, per-value write check, per-question categories, summaries
    steps        the three-step rule, the audit pipeline, the row join and the table of the thirteen systems
    __main__     python -m systems_reference.audit --reading main|as_configured [--check]

The rules were written for an earlier volume and reused unchanged.  The audit script of this volume was frozen after
the first run had been scored and before the audit itself first ran.
"""
