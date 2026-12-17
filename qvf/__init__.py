"""Judge-only subset of the QVF code base, shipped with the WikiState v3.0c release.

Only ``qvf.config`` (unchanged) and ``qvf.judge`` (program unchanged; its comments were rewritten
in English) are included, so that
``python -m wikistate.eval_wikistate --judge claude`` runs inside the release tree.
The reference design of the paper is shipped separately, in ``qvf_reference/``, which does not
import this package.
"""
