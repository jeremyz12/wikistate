# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""Value matcher of the store audit: a chain value 'is in' a text when one of its normalised forms (the value, short forms
that occur in the anchor sentence, common abbreviations, rule-made short forms) occurs in the normalised text.

Non-ASCII characters of the source are written as escapes; the constant values are those of the code that ran.  The
labels (needs, positions, arrival states) are English translations of the labels of that code, one to one.
"""
from __future__ import annotations

import re
import unicodedata

_FOLD = {'\u00df': "ss", '\u00f8': "o", '\u00d8': "o", '\u00e6': "ae", '\u00c6': "ae", '\u0111': "d", '\u0142': "l", '\u2019': "'", '\u2018': "'"}
_ORD = {"first": "1st", "second": "2nd", "third": "3rd", "fourth": "4th", "fifth": "5th", "sixth": "6th", "seventh": "7th",
        "eighth": "8th", "ninth": "9th", "tenth": "10th", "eleventh": "11th", "twelfth": "12th", "thirteenth": "13th",
        "fourteenth": "14th", "fifteenth": "15th", "sixteenth": "16th", "seventeenth": "17th", "eighteenth": "18th"}
_ART = {"the", "a", "an"}


def norm(s: str, ordinals: bool = True) -> str:
    """Lower case, accents and punctuation removed, articles dropped, hyphens equal to spaces; ordinal words become 1st, 2nd, ..."""
    s = "".join(_FOLD.get(ch, ch) for ch in str(s))
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch)).lower()
    s = re.sub('[-\u2010-\u2015/&:_]', " ", s)
    s = re.sub(r"['.]", "", s)
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    toks = [t for t in s.split() if t not in _ART]
    if ordinals:
        toks = [_ORD.get(t, t) for t in toks]
    return " " + " ".join(toks) + " "


# Short forms: the ALIAS short forms are contiguous parts of the chain's anchor sentence (Chain checks this);
# ALIAS_NOT_IN_ANCHOR holds common abbreviations that the anchor sentence does not contain.
ALIAS = {
    "Tsinghua University": ["Tsinghua"], 'Laboratoire de physique th\u00e9orique': ["Laboratoire de physique"],
    "Simon Fraser University": ["Simon Fraser"], "Karlsruhe Institute of Technology": ["Karlsruhe"], "Universiti Malaya": ["Malaya"],
    "University of Barcelona": ["Barcelona"], "National Center for Scientific Research": [], "Spanish National Research Council": ["Spanish National Research"],
    "International Agency for Research on Cancer": ["Agency for Research on Cancer"], "MRC Toxicology Unit": ["MRC Toxicology", "Toxicology Unit"],
    "China Agricultural University": ["China Agricultural"],
    "Stanford University School of Medicine": ["Stanford"], "TU Dresden": ["Dresden"], "State University of New York at Albany": ["Albany", "State University of New York"],
    "European Southern Observatory": ["European Southern"], "Max Planck Institute for Solar System Research": ["Max Planck"],
    "The Open University": ["Open University"], "University of Edinburgh": ["Edinburgh"],
    'Universidade Estadual da Para\u00edba': ['Estadual da Para\u00edba', 'Para\u00edba'], 'Universidade Federal do Vale do S\u00e3o Francisco': ['Vale do S\u00e3o Francisco'],
    'Paris Cit\u00e9 University': ['Paris Cit\u00e9'],
    "University of California, Irvine": ["Irvine"], "Duke University": ["Duke"], "RIKEN Brain Science Institute": ["RIKEN"],
    'Klinikum der Johann Wolfgang Goethe-Universit\u00e4t Frankfurt': ["Frankfurt", "Goethe"], "Leipzig University": ["Leipzig"],
    "University of Bonn": ["Bonn"], 'Universit\u00e4t Ulm Medizinische Fakult\u00e4t': ["Ulm"],
    "member of the Swedish Riksdag": ["Riksdag"], "Member of the Committee on the Labour Market": ["Labour Market"],
    "Member of the Committee on Environment and Agriculture": ["Environment and Agriculture"],
    "member of the First Chamber": ["First Chamber"],
    "Representative of the Parliamentary Assembly of the Council of Europe": ["Parliamentary Assembly", "Council of Europe"],
    "colonial governor of Guadeloupe": ["governor of Guadeloupe", "Guadeloupe"],
    "Team PCW": ["PCW"], "Selle Italia Ghezzi": ["Selle Italia"], "A.R. Monex Women's Pro Cycling Team": ["Monex"], "RusVelo Women's Team": ["RusVelo"],
    "Ceratizit Pro Cycling Team": ["Ceratizit"], "DAS-Hutchinson": ["Hutchinson"], "Mayenne-Monbana-MyPie": ["Mayenne"], "Lifeplus Wahoo": ["Lifeplus", "Wahoo"],
    "Health Mate-Ladies Team": ["Health Mate"], "Andy Schleck Cycles-Immo Losch": ["Andy Schleck"], "Carbonbike Giordana by Gen Z": ["Carbonbike"],
    "Watersley R&D Cycling Team": ["Watersley"], "AG Insurance-Soudal Team": ["AG Insurance", "Soudal"], "Hitec Products-Fluid Control": ["Hitec"],
    "OCBC Singapore Continental Cycling Team": ["OCBC"], "Terengganu Cycling Team": ["Terengganu"], "Team Jayco AlUla": ["Jayco"],
    "Cykling Odense": ["Odense"], "Hedensted Cykelklub": ["Hedensted"], 'Horsens Amat\u00f8r Cykleklub': ["Horsens"],
    "Team Kvickly Odder Junior": ["Kvickly"], "Team ColoQuick": ["ColoQuick"], "Airtox-Carl Ras": ["Airtox"],
    "S.C. Michela Fanini": ["Michela Fanini", "Fanini"], "Gauss RDZ Ormu": ["Gauss"], "Top Girls Fassa Bortolo": ["Top Girls", "Fassa Bortolo"],
    "Aromitalia Vaiano": ["Aromitalia"],
    "InstaFund La Prima": ["InstaFund"], "Denver Disruptors": ["Disruptors"], "Visit Dallas DNA Pro Cycling": ["Visit Dallas", "DNA Pro Cycling"],
    "Lyngby Cycle Club": ["Lyngby"], "Team ABC Junior": ["ABC Junior"], "Reffen CO:PLAY Giant Store": ["Reffen", "CO:PLAY"],
    "Isla de la Juventud": ["Juventud"], "Le Chesnay": ["Chesnay"], "Frampton on Severn": ["Frampton"], 'Breite Stra\u00dfe': [],
}
ALIAS_NOT_IN_ANCHOR = {   # common abbreviations (not in the anchor sentence)
    "United Kingdom": ["UK"], "National Center for Scientific Research": ["CNRS", "National Centre for Scientific Research"],
    "Spanish National Research Council": ["CSIC"], "International Agency for Research on Cancer": ["IARC"],
    "European Southern Observatory": ["ESO"], "Karlsruhe Institute of Technology": ["KIT"],
    "University of California, Irvine": ["UC Irvine"], "State University of New York at Albany": ["SUNY Albany"],
    'Sch\u00f6nberg': ["Schoenberg"],
}


def auto_alias(value: str):
    """Short forms generated by rule from the value itself (they also occur in the anchor sentence):
    'member of the Nth Parliament of X' -> 'Nth Parliament'; 'High Sheriff of X' -> 'Sheriff of X';
    'Member of the Nth Northern Ireland Assembly' -> 'Nth Northern Ireland Assembly'."""
    out = []
    m = re.search(r"(\d+(?:st|nd|rd|th)) Parliament", value)
    if m:
        out.append(f"{m.group(1)} Parliament")
    m = re.search(r"(\d+(?:st|nd|rd|th) Northern Ireland Assembly)", value)
    if m:
        out.append(m.group(1))
    m = re.search(r"High (Sheriff of .+)$", value)
    if m:
        out.append(m.group(1))
    return out


class Chain:
    def __init__(self, entry):
        self.uid = entry["uid"]; self.slot = entry["slot"]
        self.items = [(c["value"], c["date"], c.get("state_span", "")) for c in entry["chain"]]
        self.values = [v for v, _, _ in self.items]
        self.forms = {}       # value -> [normalized forms]
        self.alias_table = {}
        for v, _, span in self.items:
            al_in = list(ALIAS.get(v, [])) + auto_alias(v)
            al_out = list(ALIAS_NOT_IN_ANCHOR.get(v, []))
            nspan = norm(span)
            bad = [a for a in al_in if norm(a) not in nspan]
            assert not bad, f"alias not in anchor sentence: {v} -> {bad} | {span}"
            forms = []
            for f in [v] + al_in + al_out:
                nf = norm(f)
                if nf.strip() and nf not in forms:
                    forms.append(nf)
            self.forms[v] = forms
            self.alias_table[v] = {"anchor": span, "aliases_from_anchor": al_in, "aliases_not_in_anchor": al_out}

    def find(self, value, ntext):
        """Earliest position of the value (any of its forms) in the normalised text; -1 when absent."""
        best = -1
        for f in self.forms[value]:
            i = ntext.find(f)
            if i >= 0 and (best < 0 or i < best):
                best = i
        return best


def qspec(chain: Chain, qtype: str, question: str, gold):
    m = re.search(r"Today is (\d{4}-\d{2}-\d{2})", question)
    mb = re.search(r"before (\d{4}-\d{2}-\d{2})", question)
    if qtype == "count_before":
        ref = mb.group(1); prefix = [(v, d) for v, d, _ in chain.items if d < ref]
    else:
        ref = m.group(1) if m else "9999-12-31"; prefix = [(v, d) for v, d, _ in chain.items if d <= ref]
    pvals = [v for v, _ in prefix]
    post = [v for v in chain.values if v not in pvals]
    ok = True
    if qtype == "change_count":
        ok = int(gold) == len(pvals) - 1; required = list(dict.fromkeys(pvals)); need = 'all values'
    elif qtype == "count_before":
        ok = int(gold) == len(set(pvals)); required = list(dict.fromkeys(pvals)); need = 'all values'
    elif qtype == "first_vs_last":
        ok = bool(pvals) and pvals[0] in str(gold) and pvals[-1] in str(gold)
        required = list(dict.fromkeys([pvals[0], pvals[-1]])) if pvals else []; need = 'earliest + latest'
    else:
        g = str(gold); ok = g in pvals
        gi = pvals.index(g) if ok else -1
        required = [g] + ([pvals[gi + 1]] if ok and gi + 1 < len(pvals) else [])
        need = 'latest value only' if gi == len(pvals) - 1 else ('needs the earliest value' if gi == 0 else 'needs a middle value')
    return {"ref": ref, "prefix": pvals, "post_ref": post, "required": required, "gold_ok": ok, "need": need,
            "chain_len": len(chain.values), "prefix_len": len(pvals)}


def pos_label(v, spec):
    p = spec["prefix"]
    if v in spec["post_ref"]:
        return 'value after the reference time'
    if v not in p:
        return 'outside the chain'
    i = p.index(v)
    if len(p) == 1:
        return 'only value'
    return 'earliest value' if i == 0 else ('latest value' if i == len(p) - 1 else 'middle value')


def arrival(spec, chain: Chain, memtext, truncated: bool):
    nt = norm(memtext or "")
    miss = [v for v in spec["required"] if chain.find(v, nt) < 0]
    if not miss:
        state = 'arrived'
    elif truncated:
        state = 'undecidable (memtext truncated)'
    else:
        state = 'not arrived'
    # supplementary rule (approximate): when a value arrived, is its year nearby (450 normalised characters before, 150 after)?
    dates = {v: d for v, d, _ in chain.items}
    undated = []
    for v in spec["required"]:
        i = chain.find(v, nt)
        if i >= 0:
            y = dates[v][:4]
            ok = False
            for f in chain.forms[v]:
                for m in re.finditer(re.escape(f), nt):
                    if f" {y} " in nt[max(0, m.start() - 450): m.end() + 150] or f" {y}" in nt[max(0, m.start() - 450): m.end() + 150]:
                        ok = True; break
                if ok:
                    break
            if not ok:
                undated.append(v)
    return {"state": state, "missing": miss, "missing_pos": [pos_label(v, spec) for v in miss],
            "n_required": len(spec["required"]), "n_any_chain_value": sum(1 for v in chain.values if chain.find(v, nt) >= 0),
            "arrived_values_without_year_nearby": undated,
            "dated_state": (('values and years arrived' if not undated else 'values arrived, years not') if state == 'arrived' else state)}
