# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT  (see LICENSE in the package root)
"""The adapters of systems_reference with stand-in libraries (no model, no network, no key, no third-party library).

    PYTHONDONTWRITEBYTECODE=1 python -m pytest tests/test_systems_reference_adapters.py -q -p no:cacheprovider

Each memory library and SDK is replaced by a small recorder that returns fixed items; the tests check what the adapters
send to the libraries and what they give the reader, in particular what each fix of the rerun and each uncut reading
changes (and that nothing else changes).
"""
from __future__ import annotations

import json
import sys
import types
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from systems_reference import common  # noqa: E402
from systems_reference.adapters import atma_style, bm25, convmemory_v3, engram, graphiti, hipporag2, letta_fs, mem0  # noqa: E402
from systems_reference.adapters import memorybank_style, timeline  # noqa: E402

SESSIONS = [{"date": f"19{90 + i}-0{1 + i % 9}-15", "turns": [str({"role": "user", "content": f"I work at Org{i}. " + "x" * 500}),
                                                             str({"role": "assistant", "content": "Noted."})]} for i in range(6)]


def fake_module(monkeypatch, name, **attrs):
    m = types.ModuleType(name)
    m.__dict__.update(attrs)
    m.__path__ = []
    monkeypatch.setitem(sys.modules, name, m)
    return m


class FakeAnthropic:
    calls: list = []

    def __init__(self, *a, **k):
        self.messages = NS(create=self.create)

    def create(self, **kw):
        FakeAnthropic.calls.append(kw)
        text = kw["messages"][0]["content"]
        if "timeline memo" in text:
            out = "[d] memo " + "m" * 400
        elif text.startswith("Extract the user's OWN standing states"):
            out = json.dumps([{"slot": "commute_time", "value": "20 min", "date": "1991-01-01"},
                              {"slot": "employer", "value": "Org1", "date": "1992-01-01"}])
        else:
            out = "answer"
        return NS(content=[NS(type="text", text=out)], usage=NS(input_tokens=1, output_tokens=1), stop_reason="end_turn")


@pytest.fixture
def sdk(monkeypatch):
    FakeAnthropic.calls = []
    fake_module(monkeypatch, "anthropic", Anthropic=FakeAnthropic)
    vec = lambda t: [float((hash(t) >> s) & 7) + 1.0 for s in (0, 3, 6, 9)]  # noqa: E731
    emb = NS(create=lambda model=None, input=None: NS(data=[NS(embedding=[len(t) % 7 + 1.0, 1.0, (len(t) * 3) % 5 + 1.0, 2.0]) for t in input]))
    fake_module(monkeypatch, "openai", OpenAI=lambda *a, **k: NS(embeddings=emb))
    monkeypatch.setattr(common.anthropic, "_mod", None)
    del vec
    return FakeAnthropic


def test_mem0_first_run_gets_twenty_items_and_the_rerun_the_first_ten(monkeypatch, tmp_path):
    seen = {}

    class Memory:
        @classmethod
        def from_config(cls, cfg):
            seen["cfg"] = cfg
            return cls()

        def add(self, messages, user_id=None):
            seen.setdefault("adds", []).append(messages[0]["content"])

        def search(self, query, *, top_k=20, filters=None, threshold=0.1, **kwargs):
            seen.setdefault("kwargs", []).append(kwargs)
            return {"results": [{"memory": f"memory {i}"} for i in range(top_k)]}
    fake_module(monkeypatch, "mem0", Memory=Memory)
    s = mem0.Mem0System(store_root=str(tmp_path / "store"))
    assert seen["cfg"]["llm"] == {"provider": "openai", "config": {"model": "gpt-4o-mini", "temperature": 0.1}}
    assert seen["cfg"]["vector_store"]["config"]["embedding_model_dims"] == 1536
    s.ingest("u", SESSIONS[:2])
    assert seen["adds"][0].startswith("(session date: 1990-01-15)\n") and len(seen["adds"][0].split("\n")[1]) == 400
    first, rerun = s.search("u", "q"), s.search_top_k("u", "q")
    assert seen["kwargs"] == [{"limit": 10}, {}]
    assert len(first) == 20 and rerun == first[:10] and first[0] == '- "memory 0"'


def test_engram_rerun_prints_days_where_the_first_run_printed_negative_seconds(monkeypatch):
    facts = [NS(text="user works_at Org0", valid_at=-6513955200.0, invalid_at=-6513868800.0), NS(text="user works_at Org1", valid_at=1.7e9, invalid_at=None)]
    obj = engram.EngramBTSystem(Path("."))
    obj.mem = NS(search=lambda query, user_id=None, top_k=None: NS(facts=facts))
    a, b = obj.search("u", "q"), obj.search_iso_dates("u", "q")
    assert b == ["- user works_at Org0 (valid_at: 1763-08-01) (invalid_at: 1763-08-02)", "- user works_at Org1 (valid_at: 2023-11-14)"]
    assert engram.fix_text("\n".join(a))[0] == "\n".join(b)
    assert engram.iso(0) == "1970-01-01" and engram.iso(-86400) == "1969-12-31"


def test_convmemory_notes_are_empty_in_the_first_run_and_read_in_the_rerun(monkeypatch):
    class Model:
        def rerank(self, query, mems, top_k=10, **kw):
            assert kw == {"validity_mode": "context"} and top_k == 10
            return [NS(text=m["text"], validity={"status": "possibly_outdated", "context_note": "later: " + "n" * 300}) for m in mems[:3]]
    obj = convmemory_v3.ConvMemoryV3System(Path("."))
    obj.model, obj._validity = Model(), "context"
    obj.stores["u"] = [{"id": f"s{i}", "text": common.sess_text(s)} for i, s in enumerate(SESSIONS)]
    a, au = obj.search("u", "q"), obj.search_uncut("u", "q")
    b, bu = obj.search_valid_notes("u", "q"), obj.search_valid_notes_uncut("u", "q")
    assert all(x.endswith(" [validity: ]") for x in a + au)
    assert all(convmemory_v3.split_note(x)["status"] == "possibly_outdated" for x in b + bu)
    assert [convmemory_v3.strip_note(x) for x in b] == [convmemory_v3.strip_note(x) for x in a]
    assert [len(convmemory_v3.strip_note(x)) for x in a] == [402] * 3 and all(len(convmemory_v3.strip_note(x)) > 402 for x in au)
    assert len(convmemory_v3.split_note(b[0])["note"]) == 200


def test_memorybank_query_date_before_and_after_the_fix(sdk):
    obj = memorybank_style.MemoryBankStyle(Path("."))
    obj.ingest("u", SESSIONS)
    q_before = "How many different employer values did I have before 1992-06-01? (strictly before that date)"
    assert common._q_date(q_before).year == 1992 and memorybank_style.today(q_before) is None
    assert memorybank_style.today("(Today is 1995-02-03.) Who?").year == 1995
    assert len(obj.search("u", q_before)) == len(obj.search_today("u", q_before)) == 6
    assert all(len(x) == 402 for x in obj.search("u", q_before)) and all(len(x) > 402 for x in obj.search_uncut("u", q_before))


def test_atma_keyword_rule_substring_versus_whole_word(sdk):
    q = "(today is 2000-01-01.) how many times did i change my employer?"
    assert atma_style.slot_kw("employer", q) and not atma_style.slot_kw("commute_time", q)
    assert "time" in q   # the first-run rule (substring) gives commute_time the bonus
    obj = atma_style.ATMAStyle(Path("."))
    obj.ingest("u", SESSIONS[:2])
    assert len(obj.stores["u"]["recs"]) == 4
    assert {r["status"] for r in obj.stores["u"]["recs"]} == {"active", "superseded"}
    a, b = obj.search("u", q), obj.search_whole_word("u", q)
    assert sorted(a) == sorted(b) and all(x.startswith("- [") for x in a)


def test_bm25_tokenizers():
    pytest.importorskip("rank_bm25")
    pytest.importorskip("numpy")
    assert bm25.tok_alnum("Employer? (session date: 2015-08-12)") == ["employer", "session", "date", "2015", "08", "12"]
    s = bm25.Bm25System()
    s.ingest("u", SESSIONS)
    t = bm25.Bm25System()
    t.ingest_alnum("u", SESSIONS)
    assert len(s.search("u", "Org3?")) == len(t.search_alnum("u", "Org3?")) == 6
    assert t.search_alnum("u", "org3")[0].startswith("- (session date: 1993")
    assert all(len(x) == 402 for x in s.search("u", "org")) and all(len(x) > 402 for x in s.search_uncut("u", "org"))


def test_timeline_memo_request_and_cut(sdk):
    obj = timeline.TimelineSystem()
    obj.ingest("u", SESSIONS[:2])
    kw = sdk.calls[0]
    assert kw["model"] == "claude-haiku-4-5" and kw["max_tokens"] == 200 and kw["temperature"] == 0.0
    assert "Use the session date 1990-01-15 unless the text states another date." in kw["messages"][0]["content"]
    assert [len(x) for x in obj.search("u", "q")] == [302, 302]


def test_graphiti_install_statements_are_skipped(monkeypatch):
    seen = []

    class Connection:
        def __init__(self, db):
            pass

        def execute(self, query, *a, **k):
            seen.append(query)
            return "done"
    fake_module(monkeypatch, "kuzu", Connection=Connection)
    graphiti.skip_install_statements()
    c = Connection(None)
    assert c.execute("INSTALL FTS;") is None and c.execute("LOAD EXTENSION FTS;") == "done"
    assert seen == ["LOAD EXTENSION FTS;"]


def test_graphiti_search_items():
    obj = graphiti.GraphitiKuzuSystem(Path("."))
    edges = [NS(fact="f" * 500, valid_at=datetime(1990, 1, 1, tzinfo=timezone.utc), invalid_at=None)] * 12
    obj.g = NS(search=None)

    async def search(query, group_ids=None, num_results=10):
        assert num_results == 10 and group_ids == ["u"]
        return edges
    obj.g.search = search
    import asyncio
    out = obj.search("u", "q")
    obj._loop.close()
    asyncio.set_event_loop(None)
    assert len(out) == 10 and out[0] == "- " + "f" * 400 + " (valid_at: 1990-01-01)"


def test_hipporag_shims_and_items(monkeypatch, tmp_path):
    import multiprocessing
    orig_manager = multiprocessing.Manager
    seen = {}

    class BaseConfig:
        pass

    class HippoRAG:
        def __init__(self, global_config=None):
            seen["cfg"] = dict(vars(global_config))

        def index(self, docs):
            seen["docs"] = docs

        def retrieve(self, queries=None, num_to_retrieve=None):
            return [NS(docs=seen["docs"][:num_to_retrieve])]
    fake_module(monkeypatch, "hipporag", HippoRAG=HippoRAG)
    fake_module(monkeypatch, "hipporag.information_extraction")
    oie = fake_module(monkeypatch, "hipporag.information_extraction.openie_openai", ThreadPoolExecutor=None)
    fake_module(monkeypatch, "hipporag.utils")
    fake_module(monkeypatch, "hipporag.utils.config_utils", BaseConfig=BaseConfig)
    monkeypatch.delitem(sys.modules, "vllm", raising=False)
    hipporag2.install_import_shims()
    assert sys.modules["vllm"].LLM is object and multiprocessing.Manager is orig_manager
    assert oie.ThreadPoolExecutor.keywords == {"max_workers": 4}
    hr = hipporag2.build_store(tmp_path / "u", SESSIONS)
    assert seen["cfg"]["llm_name"] == "gpt-4o-mini" and seen["cfg"]["embedding_model_name"] == "text-embedding-3-small"
    assert seen["cfg"]["openie_mode"] == "online" and seen["cfg"]["retrieval_top_k"] == 10
    q = {"qid": "q", "question": "where?"}
    cut, uncut = hipporag2.retrieve_items(hr, q, False), hipporag2.retrieve_items(hr, q, True)
    assert len(cut) == 6 and [x[:402] for x in uncut] == cut and all(len(x) == 402 for x in cut)


def test_letta_fs_agent_first_run_and_rerun(tmp_path):
    d = letta_fs.materialize("u", SESSIONS, tmp_path)
    assert sorted(p.name for p in d.glob("*.md"))[0] == "s000__1990-01-15.md"
    tools = letta_fs.FsTools(d)
    assert "s005__1995-06-15.md" in tools.list_files() and tools.grep_files("(").startswith("invalid regular expression")
    assert tools.read_file("missing.md").startswith("no such file")

    class Agent:
        def __init__(self):
            self.calls = []
            self.messages = NS(create=self.create)

        def create(self, **kw):
            self.calls.append({"max_tokens": kw["max_tokens"], "tools": "tools" in kw,
                               "last": json.loads(json.dumps(kw["messages"][-1], default=str))})
            if "tools" in kw:
                blk = NS(type="tool_use", id="t", name="list_files", input={}, model_dump=lambda: {"type": "tool_use", "id": "t", "name": "list_files", "input": {}})
                return NS(content=[blk], usage=NS(input_tokens=1, output_tokens=1), stop_reason="tool_use")
            return NS(content=[NS(type="text", text="done")], usage=NS(input_tokens=1, output_tokens=1), stop_reason="end_turn")
    a, b = Agent(), Agent()
    ra, rb = letta_fs.run_agent(a, letta_fs.FsTools(d), "q"), letta_fs.run_agent_final_note(b, letta_fs.FsTools(d), "q")
    assert ra["agent_rounds"] == rb["agent_rounds"] == 12 and ra["answer"] == rb["answer"] == "done"
    assert {c["max_tokens"] for c in a.calls} == {700} and {c["max_tokens"] for c in b.calls} == {2000}
    assert not a.calls[-1]["tools"] and not b.calls[-1]["tools"]
    assert a.calls[-1]["last"]["content"][-1]["type"] == "tool_result"
    assert b.calls[-1]["last"]["content"][-1] == {"type": "text", "text": letta_fs.LETTA_FINAL_NOTE}
    assert letta_fs.unfinished("Let me check the files:") and not letta_fs.unfinished("Two employers.")
    full = letta_fs.full_input([{"role": "user", "content": "q"}, {"role": "assistant", "content": [{"type": "tool_use", "input": {}}]},
                                {"role": "user", "content": [{"type": "tool_result", "content": "x"}]}])
    assert full == "<user>\nq\n\n<assistant>\n[tool_use] {}\n\n<user>\n[tool_result] x"
