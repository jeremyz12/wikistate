# -*- coding: utf-8 -*-
"""Offline tests of tools/build_history.py on invented chains and an invented session pool.

No model, no network.  The package root is the parent of tests/ (or WIKISTATE_PACKAGE_ROOT).
"""
from __future__ import annotations

import importlib.util
import json
import os
import random
import sys
from datetime import date
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
TOOL = HERE.parent / "tools" / "build_history.py"


def _root() -> Path:
    for c in (os.environ.get("WIKISTATE_PACKAGE_ROOT"), str(HERE.parent)):
        if c and (Path(c) / "wikistate" / "loader.py").exists():
            return Path(c).resolve()
    pytest.skip("package root with wikistate/loader.py not found")


ROOT = _root()
sys.path.insert(0, str(ROOT))
from wikistate import loader as L  # noqa: E402

_spec = importlib.util.spec_from_file_location("build_history_under_test", TOOL)
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)  # type: ignore[union-attr]

# Invented chains: no real person, values invented.
CHAINS = [
    {"uid": "wikiP108_demo01", "slot": "employer", "chain": [
        {"value": "Harrowgate Mills", "date": "1990-03-00"},
        {"value": "Brennick Optical Works", "date": "1994-07-15"},
        {"value": "University of Lowmoor", "date": "1999-00-00"},
        {"value": "Tallis and Penrose", "date": "2004-11-02"}]},
    {"uid": "wikiP551_demo02", "slot": "residence", "chain": [
        {"value": "Quarrington", "date": "1971-05-01"},
        {"value": "Elmsby", "date": "1975-09-20"},
        {"value": "Port Calder", "date": "1983-02-11",
         "state_span": "Port Calder is where I live now, as of this morning"}]},
    {"uid": "demo_party03", "slot": "party", "noun": "political party", "chain": [
        {"value": "Greenvale League", "date": "2001-01-10"},
        {"value": "Northern Commons", "date": "2006-06-06"},
        {"value": "Union of the Fens", "date": "2012-12-12"}]},
]

TOPICS = ["a picnic", "the garden", "a birthday cake", "a train trip", "a new board game", "my bicycle",
          "a winter coat", "a pasta recipe", "the bird feeder", "a jigsaw puzzle", "a road trip", "a houseplant"]
ASKS = ["Can you suggest a few ideas?", "What would you recommend?", "Any tips for a beginner?",
        "How should I start?", "Is there a simple way to do it?"]


def _turn(role, content):
    return str({"role": role, "content": content})


def invented_pool(n=600, seed=5):
    """Five-turn sessions (user, assistant, user, assistant, user) of invented everyday chat."""
    r = random.Random(seed)
    sessions = []
    for i in range(n):
        t = r.choice(TOPICS)
        u = [f"I'm thinking about {t} for the weekend, number {i}. I want it to be fun. {r.choice(ASKS)}",
             f"Thanks, that helps a lot with {t}. I like the second idea best. It sounds easy enough. {r.choice(ASKS)}",
             f"One more question about {t}, item {i}. The weather may turn. {r.choice(ASKS)}"]
        a = [f"Here are some thoughts on {t}. Start small and keep it simple. Session {i} notes follow.",
             f"Glad it helps. For {t}, plan ahead and keep a short list. Reply {i}."]
        sessions.append({"date": "2000-01-01", "chain_index": None,
                         "turns": [_turn("user", u[0]), _turn("assistant", a[0]), _turn("user", u[1]),
                                   _turn("assistant", a[1]), _turn("user", u[2])]})
    # one session that the screen must keep out of a residence history
    sessions.append({"date": "2000-01-01", "chain_index": None, "turns": [
        _turn("user", "I moved to my new apartment last week and I love the light. Can you help me arrange it?"),
        _turn("assistant", "Of course. Start with the largest piece."),
        _turn("user", "Great, thanks. What about the plants?"),
        _turn("assistant", "Put them by the window."),
        _turn("user", "Perfect. I will try that.")]})
    return sessions


@pytest.fixture(scope="module")
def pool_file(tmp_path_factory):
    p = tmp_path_factory.mktemp("pool") / "pool.json"
    p.write_text(json.dumps(invented_pool()), encoding="utf-8")
    return p


def _build(tmp, pool_file, name="demo", **kw):
    args = dict(root=ROOT, pool_files=[str(pool_file)], seed="t1", target_chars=9000, length="14K")
    args.update(kw)
    return B.build(json.loads(json.dumps(CHAINS)), tmp, name, **args)


@pytest.fixture(scope="module")
def built(tmp_path_factory, pool_file):
    out = tmp_path_factory.mktemp("out")
    rep = _build(out, pool_file)
    return out, rep


def _files(out, name="demo"):
    return {
        "corpus": out / "reference" / f"corpus_{name}.json",
        "questions": out / "reference" / f"questions_{name}.jsonl",
        "vod": out / "reference" / f"questions_{name}_value_on_date.jsonl",
        "eval_corpus": out / "eval" / f"corpus_{name}.eval.json",
        "eval_questions": out / "eval" / f"questions_{name}.eval.jsonl",
        "eval_vod": out / "eval" / f"questions_{name}_value_on_date.eval.jsonl",
        "meta": out / "reference" / f"build_{name}.meta.json",
    }


def test_output_loads_with_the_package_loader(built):
    out, _ = built
    f = _files(out)
    corpus = L.load_corpus(f["corpus"])
    ev = L.load_eval_corpus(path=f["eval_corpus"])
    qs = L.load_questions(f["questions"])
    eq = L.load_eval_questions(path=f["eval_questions"])
    assert [e["uid"] for e in corpus] == [c["uid"] for c in CHAINS]
    assert ev == [L.eval_projection(e) for e in corpus]
    assert all(set(e) == L.EVAL_ENTRY_KEYS for e in ev)
    assert all(set(s) == L.EVAL_SESSION_KEYS for e in ev for s in e["sessions"])
    assert eq == [{k: q[k] for k in ("uid", "qid", "qtype", "question")} for q in qs]
    for e in corpus:
        dates = [s["date"] for s in e["sessions"]]
        assert dates == sorted(dates)
        for s in e["sessions"]:
            assert len(s["turns"]) == 5
            for t in L.iter_turns(s):
                assert t.shape == "strdict" and not t.truncated
            assert all(len(t) <= 400 for t in s["turns"])


def test_golds_pass_the_loader_recomputation(built):
    out, rep = built
    f = _files(out)
    corpus = L.load_corpus(f["corpus"])
    qs = L.load_questions(f["questions"])
    g = L.check_golds(corpus, qs)
    assert g["ok"] == g["total"] == 4 * len(CHAINS) and not g["mismatches"]
    assert sorted({q["qtype"] for q in qs}) == sorted(L.QTYPES)
    assert all(L.qtype_of(q["qid"]) == q["qtype"] for q in qs)


def test_value_on_date_questions(built):
    out, _ = built
    f = _files(out)
    corpus = {e["uid"]: e for e in L.load_corpus(f["corpus"])}
    vod = L.load_questions(f["vod"])
    ev = L.load_eval_questions(path=f["eval_vod"])
    assert len(vod) == sum(len(c["chain"]) for c in CHAINS)
    for q in vod:
        ch = corpus[q["uid"]]["chain"]
        gold = [c["value"] for c in ch if c["date"] <= q["reference_date"]][-1]
        assert q["gold"] == gold == ch[q["state_index"]]["value"]
        assert q["reference_date"] in q["question"] and q["today"] in q["question"]
        assert q["today"] >= corpus[q["uid"]]["sessions"][-1]["date"]
    assert ev == [{k: q[k] for k in ("uid", "qid", "qtype", "question")} for q in vod]


def test_announcing_lines_are_where_the_metadata_says(built):
    out, _ = built
    f = _files(out)
    corpus = L.load_corpus(f["corpus"])
    meta = json.loads(f["meta"].read_text(encoding="utf-8"))
    for e, m in zip(corpus, meta["entries"]):
        n, ok = L.anchors_in_own_session(e)
        assert n == ok == len(e["chain"])
        seen = set()
        for sm in m["sessions"]:
            s = e["sessions"][sm["session_index"]]
            assert s["date"] == sm["date"]
            for ln in sm.get("lines", []):
                content = L.decode_turn(s["turns"][ln["turn"]])[1]
                assert content[ln["start"]:ln["start"] + len(ln["line"])] == ln["line"]
            if sm["kind"] == "state":
                ci = sm["of_chain_index"]
                assert s["chain_index"] == ci
                content = L.decode_turn(s["turns"][sm["state_span_turn"]])[1]
                assert content[sm["state_span_start"]:sm["state_span_end"]] == e["chain"][ci]["state_span"]
                assert s["date"] == e["chain"][ci]["date"]
                assert e["chain"][ci]["value"] in e["chain"][ci]["state_span"]
                seen.add(ci)
            else:
                assert s["chain_index"] is None
            if sm["kind"] == "companion":
                assert s["date"] == e["chain"][sm["of_chain_index"]]["date"]
        assert seen == set(range(len(e["chain"])))
    # a given state_span is used verbatim
    assert corpus[1]["chain"][2]["state_span"] == CHAINS[1]["chain"][2]["state_span"]


def test_output_says_it_is_not_the_release_pipeline(built):
    out, _ = built
    f = _files(out)
    meta = json.loads(f["meta"].read_text(encoding="utf-8"))
    assert meta["produced_by"] == "tools/build_history.py" and meta["release_pipeline"] is False
    assert "not by the release pipeline" in meta["note"]
    for e in L.load_corpus(f["corpus"]):
        assert "not by the release pipeline" in e["build"]
        assert "chain file" in e["attribution"]


def test_coarse_dates_get_a_day_inside_their_interval(built):
    out, _ = built
    corpus = L.load_corpus(_files(out)["corpus"])
    ch = corpus[0]["chain"]
    assert ch[0]["date"].startswith("1990-03-") and ch[0]["date"] != "1990-03-00"
    assert ch[2]["date"].startswith("1999-") and "-00" not in ch[2]["date"]
    assert all(date.fromisoformat(a["date"]) < date.fromisoformat(b["date"]) for a, b in zip(ch, ch[1:]))
    meta = json.loads(_files(out)["meta"].read_text(encoding="utf-8"))
    assert [r["chain_index"] for r in meta["entries"][0]["drawn_days"]] == [0, 2]


def test_states_given_the_same_year_are_spread_over_it():
    import random as _r
    chain = [{"value": f"Place {c}", "date": "2000-00-00"} for c in "ABCDEFGH"]
    for seed in range(20):
        dates, recs = B.concretize(chain, _r.Random(seed))
        ds = [date.fromisoformat(x) for x in dates]
        assert all(a < b for a, b in zip(ds, ds[1:])) and all(x.year == 2000 for x in ds)
        assert len(recs) == 8 and not any(x.month == 2 and x.day == 29 for x in ds)
        assert len({x.month for x in ds}) >= 3          # not pushed to the end of the year, one day apart
    two = [{"value": "A", "date": "2004-00-00"}, {"value": "B", "date": "2005-03-00"},
           {"value": "C", "date": "2005-03-00"}, {"value": "D", "date": "2005-03-31"}]
    for seed in range(20):
        dates, _ = B.concretize(two, _r.Random(seed))
        assert dates[0].startswith("2004-") and dates[1] < dates[2] < "2005-03-31" and dates[3] == "2005-03-31"
        assert dates[1].startswith("2005-03-") and dates[2].startswith("2005-03-")


def test_deterministic_for_a_seed(tmp_path, pool_file, built):
    out1, _ = built
    out2 = tmp_path / "again"
    _build(out2, pool_file)
    for k, p in _files(out1).items():
        assert p.read_bytes() == _files(out2)[k].read_bytes(), k
    out3 = tmp_path / "other"
    _build(out3, pool_file, seed="t2")
    assert _files(out1)["corpus"].read_bytes() != _files(out3)["corpus"].read_bytes()


def test_screen_keeps_out_a_session_about_the_users_own_residence(built):
    out, _ = built
    corpus = L.load_corpus(_files(out)["corpus"])
    text = " ".join(t.content for s in corpus[1]["sessions"] for t in L.iter_turns(s))
    assert "I moved to my new apartment" not in text


def test_assistant_replies_option(tmp_path, pool_file, built):
    out0, _ = built
    for e in L.load_corpus(_files(out0)["corpus"]):
        for i, c in enumerate(e["chain"]):
            s = [x for x in e["sessions"] if x["chain_index"] == i][0]
            turns = list(L.iter_turns(s))
            k = [t.index for t in turns if c["state_span"] in t.content][0]
            if k + 1 < len(turns):
                assert c["value"] not in turns[k + 1].content
    out = tmp_path / "replies"
    _build(out, pool_file, replies="announcing")
    corpus = L.load_corpus(_files(out)["corpus"])
    assert L.check_golds(corpus, L.load_questions(_files(out)["questions"]))["mismatches"] == []
    for e in corpus:
        for i, c in enumerate(e["chain"]):
            s = [x for x in e["sessions"] if x["chain_index"] == i][0]
            turns = list(L.iter_turns(s))
            k = [t.index for t in turns if c["state_span"] in t.content][0]
            assert turns[k + 1].role == "assistant" and c["value"] in turns[k + 1].content
            assert len(s["turns"][k + 1]) <= 400


def test_bad_chains_are_refused(tmp_path, pool_file):
    bad = [
        {"uid": "wikiP108_bad1", "slot": "employer", "chain": [{"value": "A Co", "date": "2000-01-01"},
                                                                {"value": "B Co", "date": "2001-01-01"}]},
        {"uid": "wikiP108_bad2", "slot": "employer", "chain": [{"value": "A Co", "date": "2000-01-01"},
                                                                {"value": "B Co", "date": "2001-01-01"},
                                                                {"value": "A Co", "date": "2002-01-01"}]},
        {"uid": "wikiP108_bad3", "slot": "employer", "chain": [{"value": "A Co", "date": "2003-01-01"},
                                                                {"value": "B Co", "date": "2001-01-01"},
                                                                {"value": "C Co", "date": "2002-01-01"}]},
    ]
    for b in bad:
        with pytest.raises(ValueError):
            B.build([b], tmp_path / b["uid"], "x", root=ROOT, pool_files=[str(pool_file)], target_chars=5000)


@pytest.mark.skipif(not (ROOT / "data" / "reference" / "corpus_14K.json").exists(),
                    reason="shipped corpora not present")
def test_relative_pool_path_from_the_package_root(tmp_path, monkeypatch):
    # the documented command is run from the package root, where the pool paths are relative paths that exist
    monkeypatch.chdir(ROOT)
    rep = B.build([json.loads(json.dumps(CHAINS[0]))], tmp_path / "rel", "rel", root=ROOT,
                  pool_files=["data/reference/corpus_14K.json"], seed="t1", target_chars=9000)
    meta = json.loads(Path(rep["paths"]["meta"]).read_text(encoding="utf-8"))
    assert meta["pool"]["files"][0]["path"] == "data/reference/corpus_14K.json"


def test_pool_too_small_for_the_length_is_an_error_and_writes_nothing(tmp_path, pool_file):
    with pytest.raises(RuntimeError, match="too small for the length"):
        B.build([json.loads(json.dumps(CHAINS[0]))], tmp_path / "short", "short", root=ROOT,
                pool_files=[str(pool_file)], seed="t1", target_chars=10_000_000)
    assert not (tmp_path / "short").exists() or not any((tmp_path / "short").rglob("*.json*"))


def test_screen_of_another_attribute_uses_its_noun(tmp_path):
    sessions = invented_pool(200)
    sessions.append({"date": "2000-01-01", "chain_index": None, "turns": [
        _turn("user", "My school has a new head teacher and I am not sure about her. What should I ask?"),
        _turn("assistant", "Ask about homework and clubs."), _turn("user", "Good idea. Anything else?"),
        _turn("assistant", "Ask about class sizes."), _turn("user", "Thanks, I will.")]})
    p = tmp_path / "pool_school.json"
    p.write_text(json.dumps(sessions), encoding="utf-8")
    ch = {"uid": "demo_school04", "slot": "educated_at", "noun": "school", "chain": [
        {"value": "Hollin Grammar", "date": "1960-09-01"}, {"value": "Pressick College", "date": "1966-09-01"},
        {"value": "Wendle Academy", "date": "1970-09-01"}]}
    rep = B.build([ch], tmp_path / "school", "s", root=ROOT, pool_files=[str(p)], seed="t1", target_chars=60000)
    corpus = L.load_corpus(rep["paths"]["corpus"])
    text = " ".join(t.content for s in corpus[0]["sessions"] for t in L.iter_turns(s))
    assert "My school has a new head teacher" not in text


def test_companion_remarks_never_contain_a_value(tmp_path, pool_file):
    ch = {"uid": "demo_corner05", "slot": "residence", "chain": [
        {"value": "Corner", "date": "1990-01-01"}, {"value": "Kettle Row", "date": "1995-01-01"},
        {"value": "Brindle", "date": "2000-01-01"}]}
    for seed in ("c1", "c2", "c3"):
        rep = B.build([ch], tmp_path / seed, "c", root=ROOT, pool_files=[str(pool_file)], seed=seed,
                      target_chars=9000)
        meta = json.loads(Path(rep["paths"]["meta"]).read_text(encoding="utf-8"))
        for sm in meta["entries"][0]["sessions"]:
            for ln in sm.get("lines", []):
                if ln["type"] in ("companion", "hard_negative_companion"):
                    assert "corner" not in ln["line"].lower() and "kettle row" not in ln["line"].lower()


@pytest.mark.skipif(not (ROOT / "data" / "reference" / "corpus_14K.json").exists(),
                    reason="shipped corpora not present")
def test_with_the_shipped_sessions(tmp_path):
    rep = B.build([CHAINS[0]], tmp_path, "shipped", root=ROOT,
                  pool_files=[str(ROOT / "data" / "reference" / "corpus_14K.json")], seed="t3", length="14K")
    assert rep["checks"]["golds_recomputed_ok"] == rep["checks"]["questions"] == 4
    assert rep["checks"]["anchors_in_own_session"] == 4
    corpus = L.load_corpus(rep["paths"]["corpus"])
    chars = sum(len(t.content) for s in corpus[0]["sessions"] for t in L.iter_turns(s))
    assert 0.9 * B.LENGTHS["14K"] <= chars <= 1.1 * B.LENGTHS["14K"]
    assert rep["stats"]["hard_negative_3p"] == rep["stats"]["hard_negative_1p"] == 4
