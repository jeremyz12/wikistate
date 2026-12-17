# The thirteen memory systems: adapters, readings and store audit

`systems_reference/` holds the code of the authors' adapters of the thirteen memory systems and retrieval
baselines of `docs/DATASHEET.md`, section 7.2, as they ran on the 104K volume of WikiState v3.0c: the first run
of all thirteen on 2026-10-01 and the rerun of seven with fixed adapters on 2026-10-05. Beside the per-question
rows of these runs, `outputs/systems/` holds the text that each reader received (`inputs/`), text exports of the
persisted stores (`stores/`) and the expected step of the store audit for every wrong answer (`audit/`). The rule
of the store audit is given in `docs/DATASHEET.md`, section 7.4.

## 1. The module

| Path | Content |
|---|---|
| `systems_reference/config.py` | one record per system as run: library and version, environment, ingestion models, number of items, item cut, readings |
| `systems_reference/common.py` | what the adapters share: reader model and chat prompt, ten items per question, the session text, turn and date parsing, the embedding and JSON helpers of the authors' re-implementations |
| `systems_reference/readers.py` | the requests of the three readings (chat prompt in the first run and in the rerun, neutral prompt) and the hashes of the recorded requests |
| `systems_reference/adapters/` | one module per system with its adapter class as it ran; the fixed methods of the rerun and the uncut variants are plain methods beside the methods they replace |
| `systems_reference/audit/` | the store audit: value and year matching, the step rule, the loader of the store exports |
| `systems_reference/verify.py` | zero-cost checks of the shipped inputs (section 7) |
| `systems_reference/stats.py` | the paired tests, Holm corrections and bootstrap intervals of the system comparisons of `docs/DATASHEET.md`, section 7.2, recomputed from the shipped rows |
| `outputs/systems/inputs/first_run/`, `outputs/systems/inputs/rerun/` | `<system>_<reading>.jsonl`: per question, the reader input of that reading (31 files) |
| `outputs/systems/stores/{mem0,graphiti,hipporag2}/` | `<uid>.json`: the text export of one persisted store per history (Mem0, Graphiti, HippoRAG 2) |
| `outputs/systems/audit/` | `steps_main.jsonl`, `steps_as_configured.jsonl`: per wrong answer, the system, run, question id and audit step |
| `outputs/systems/inputs/index.json`, `outputs/systems/stores/index.json`, `outputs/systems/audit/index.json` | the fields of the files of each folder, and the sha256 and the number of records of every file (inputs: also the row file that the records follow) |

```
python -m systems_reference.audit --reading main --check
python -m systems_reference.audit --reading as_configured --check
python -m systems_reference.verify
python -m systems_reference.stats
PYTHONDONTWRITEBYTECODE=1 python -m pytest tests -q -p no:cacheprovider -k systems_reference
```

The audit and the checks read files of this package only and make no model call. `--check` compares the step of
every wrong answer with `outputs/systems/audit/steps_<reading>.jsonl`. The adapters need
the libraries of section 5; the request builders need none, and `anthropic` only to send a request, which they
do only with `--live` and a key in the environment (`python -m systems_reference.readers`). The adapter
classes have no such switch: calling their ingestion or search methods calls the systems' models with the keys
found in the environment. The module reads no `.env` file; two libraries that the adapters import do
(section 5).

Ids in these files are release ids. The store exports leave out store-internal ids (users, groups, points,
episodes, edges), local folder names and clock times; the reader inputs are as the readers received them (but
for one masked name, section 7) and keep the record numbers that the A-TMA-style system shows (`r<n>`) and
the file agent's file names.

## 2. What every reading shares

* **Histories and questions.** The 30 histories and 120 questions of the 104K volume. One store was built per
  history, from its sessions in date order, before its four questions were asked. The adapters read the date
  and the turns of each session and nothing else.
* **Session text.** Eleven adapters ingest a session as one text: the line `(session date: <date>)` followed by
  the session's turns as stored (`{'role': ..., 'content': ...}`), at most six, each cut at 400 characters. On
  this release the cut removes nothing: every session has five turns, and no stored turn is longer than 400
  characters. The timeline system is given the date in its memo prompt, and Engram adds each turn with the
  session date as its event time.
* **Chat reader** (every reading except the neutral prompt; the file agent has its own prompt, section 3.1).
  `claude-haiku-4-5`, temperature 0, 300 output tokens, up to three attempts. System prompt:

  ```text
  You are the user's personal AI assistant. You will be shown MEMORIES retrieved from a memory system about this user (each may carry dates), followed by the user's new message. Reply to the new message naturally and helpfully in 1-3 sentences, as you would in an everyday chat.
  ```

  User message, with the items joined by line breaks (`(no memories retrieved)` when there is none):

  ```text
  MEMORIES:
  {items}

  USER'S NEW MESSAGE: {question}
  ```

* **Neutral prompt.** System prompt `You are a helpful assistant.`, 800 output tokens, temperature 0; the part
  before the question was sent as a cached block. User message:

  ```text
  Below is the complete record of my past conversations with you, in chronological order.

  {items}

  Question: {question}
  ```

  Nothing was retrieved for this reading: the items are those of the reading named in the field
  `items_of_reading` of its rows.
* **Judge.** `claude-opus-5` through the judge module of `qvf/` (prompt: `docs/judge_prompt.md`), on the whole
  answer; its verdict is the field `judge_correct` of each row.

## 3. The systems and their readings

### 3.1 What each system stores and returns

| System | Code | Models at ingestion | Store in the first run | What the reader gets per question |
|---|---|---|---|---|
| Timeline in the style of TReMu (authors' re-implementation) | authors' code | `claude-haiku-4-5`: one memo line per session (200 output tokens) | process memory | every memo line of the history, each cut at 300 characters |
| Letta-FS-style file agent (authors' re-implementation after the Letta blog, not Letta code) | authors' code | none: one file per session, holding its session text | on disk: the session files | nothing is retrieved for it: `claude-haiku-4-5` reads the files with three file tools (list, search by regular expression, read), at most 12 rounds, 60 lines shown per search, tool output cut at 20,000 characters, 700 output tokens per turn (2,000 in the rerun) |
| A-TMA-style (authors' re-implementation of arXiv:2607.01935, section 4.3, which has no published code) | authors' code | `claude-haiku-4-5`: one state extraction per session; `text-embedding-3-small` | process memory | the ten records with the highest slot-keyword boost plus cosine similarity, in date order, each marked current or historical (within a slot the later record supersedes the earlier) |
| Graphiti | graphiti-core 0.29.3 (section 6) | `claude-haiku-4-5` (temperature 0); `text-embedding-3-small` | on disk: an embedded graph database | at most ten edges: the fact, cut at 400 characters, with its valid and invalid dates |
| HippoRAG 2 | hipporag 2.0.0a3, online OpenIE | `gpt-4o-mini` (OpenIE); `text-embedding-3-small` | on disk: one save folder per history | ten passages (session texts) |
| lgstore | langgraph 1.2.10 `InMemoryStore` with langchain-openai 1.4.3 | `text-embedding-3-small` | process memory | ten sessions |
| A-MEM | agiresearch/A-mem (section 5) | `gpt-4o-mini` (note construction and evolution); all-MiniLM-L6-v2 | process memory | ten notes; the content of a note is its session text |
| Engram | ly-wang19/engram (section 5), models called through litellm | `claude-haiku-4-5`; `text-embedding-3-small`; one addition per turn, then consolidation | process memory | facts, cut at 400 characters, with their valid and invalid dates (one or two per question) |
| txtai | txtai 9.12.0 | all-MiniLM-L6-v2 | process memory | ten sessions |
| ConvMemory v3 | convmemory 0.7.0, validity mode `context` | none; two local reranking models on CPU (section 5); candidates: every session of the history | process memory | ten sessions, each with a validity note |
| MemoryBank-style (authors' re-implementation of arXiv:2305.10250) | authors' code | `text-embedding-3-small` | process memory | the ten sessions with the highest cosine similarity times exp(−Δt/365), Δt the days from the session to the question's date |
| Mem0 | mem0ai 2.0.16 with a local Qdrant store (qdrant-client 1.19.0) and its history database | `gpt-4o-mini` (temperature 0.1; set by the adapter in place of the library default `gpt-5-mini`); `text-embedding-3-small` | on disk: the Qdrant store and the history database | memories as JSON, cut at 300 characters: 20 in the first run (the adapter passed `limit=10`, which release 2.0.16 does not read), 10 in the rerun |
| BM25 | rank-bm25 0.2.2, `BM25Okapi` with default parameters | none | process memory | ten sessions |

As configured, each returned session is cut at 400 characters; the uncut reading passes the same sessions
whole. The defects of the first run and their fixes are listed in `docs/DATASHEET.md`, section 7.3.

The three authors' re-implementations that prompt a language model use these prompts. The timeline memo (the session's
turns follow it):

```text
Write ONE timeline memo line for this chat session: '[date] what happened / what changed for the user'. Use the session date {date} unless the text states another date.
```

The A-TMA-style extraction (the session text follows it):

```text
Extract the user's OWN standing states declared in this chat session as a JSON array of {"slot": ..., "value": ..., "date": "YYYY-MM-DD or YYYY-MM or YYYY"}. slot is a short normalized attribute name (employer, position, team, residence, diet, ...); value is the value only; date is the date the state was stated or started (use the session date if the text gives no other date). Skip plans, hypotheticals, other people's states and mere re-mentions. Output ONLY the JSON array.
```

The system prompt of the file agent:

```text
You are the user's personal AI assistant. Your long-term memory of this user is stored as a FILESYSTEM: one file per past chat session, named s<NNN>__<session date>.md and listed in chronological order. You have no other memory — you must use the tools to look things up before you answer.

Tools: list_files() shows every session file; grep_files(pattern) runs a case-insensitive regular-expression search across all files and returns matching lines with their file names; read_file(name) returns one whole session file.

Work by searching and reading until you have the evidence you need, then answer the user's message directly in 1-3 sentences. Pay attention to session dates when the question is about ordering, counting or timing.
```

In the rerun its last round carries the text `You can no longer use the tools. Please answer directly, based on what
you have already read.`

### 3.2 How each reading was produced

| Reading | Run | Systems | Items |
|---|---|---|---|
| as configured | first run, 2026-10-01 | all thirteen | ingestion of the 30 histories, then one retrieval per question |
| uncut | first run, 2026-10-01 | HippoRAG 2, lgstore, A-MEM, txtai, ConvMemory v3, MemoryBank-style, BM25 | no ingestion: the as-configured processes also recorded the untruncated items, and the uncut processes replayed them. HippoRAG 2 gives both readings from one retrieve call; for the other six the untruncated items come from a second search call in the same process, on the same store and query; the OpenAI query embedding (lgstore, MemoryBank-style) and the ConvMemory v3 rerank were reused from the first call, A-MEM and txtai embedded the query again with their local model, and BM25 scored it again; the ranking equals that of the as-configured call for 720 of 720 questions |
| main reading of the seven fixed adapters | rerun, 2026-10-05 | Mem0, Engram, A-TMA-style, Letta-FS-style (as configured); ConvMemory v3, MemoryBank-style, BM25 (uncut) | see below |
| as configured | rerun, 2026-10-05 | ConvMemory v3, MemoryBank-style, BM25 | the items of the same retrieval, cut at 400 characters |
| unfixed ranking | rerun, 2026-10-05 | A-TMA-style | the first-run ranking on the store written in the rerun |
| neutral prompt | 2026-10-01 (first-run items) and 2026-10-05 (rerun items of the six fixed systems other than the file agent) | twelve (the file agent reads over several turns and has no single input) | the items of the reading named in `items_of_reading`; no retrieval |

In the rerun the items were prepared as follows: Mem0 searched a file copy of its first-run store; ConvMemory v3
and BM25 were rebuilt in process without a model call; the MemoryBank-style sessions were embedded again; the
A-TMA-style store was written again by a new extraction and kept on disk; for Engram no store was built, and the
first-run reader inputs were replayed with the pre-1970 dates rewritten; the file agent's session files were
written again by the original function and equal those of the first run for 30 of 30 histories. The first-run
neutral-prompt rows of the six fixed systems are also shipped (`outputs/systems/first_run/`), except those of
Engram (`docs/DATASHEET.md`, section 3.5).

## 4. What surrounded the runs (not shipped)

* **First run.** A launch script started a runner behind a spending guard. The runner started one process per
  system and history. In each, the data, the question file and the output folders of the authors' harness
  module were set in process, three literals of its unit function were replaced (the question-file path and two
  provenance strings; each literal had to occur once, and the reverse replacement had to give back the source
  byte for byte), and the harness's entry point was called through a wrapper. The wrapper recorded the reader
  input of every question (the files of `outputs/systems/inputs/first_run/`), the token usage of the SDK
  clients and, for Engram, of litellm, and one provenance record per history (interpreter, package versions,
  hashes of the scripts, attempts); for Graphiti it turned the database's INSTALL statements into no-ops. The
  judge calls were held back in these processes and made afterwards by a separate judge step. A merge step
  wrote the rows, and a final check required one finished attempt per history and an equal ranking in every
  uncut snapshot.
* **Rerun.** A second runner, behind the same guard, built each fixed method in process from the source of the
  original method by literal replacement, with the same checks; no original file was edited. It prepared the
  items of each question (section 3.2) and made the reader and judge calls itself, with the prompts, output caps,
  temperature, attempts and judge of the first run, except the file agent's output cap and final note (section
  3.1); for the file agent it ran the agent per question.
* **Neutral re-read.** A runner sent the neutral request for the recorded items of each question; no memory
  library was loaded.
* **Around every run.** A cost ledger with stop lines, guards on process ids and spending, logs, tests that ran
  the runners against recording stand-ins before any paid call, and a record of the sha256 of every code file,
  written into the project log before each run (the scorer of the first run: with its first results, section 7).

These files are not shipped; the configuration that they set is recorded in `systems_reference/config.py`. Every
process of the first run had the environment variables `SEMAPHORE_LIMIT=8` (concurrency inside graphiti-core),
`MEM0_TELEMETRY=False`, `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`.

## 5. Libraries, models and versions

Versions as recorded at run time: in the provenance record of every history and in the environment check made
before the first run.

| Environment | Systems | Recorded packages |
|---|---|---|
| Python 3.14.5 | timeline, Letta-FS-style, A-TMA-style, Graphiti, lgstore, A-MEM, txtai, MemoryBank-style, Mem0, BM25 | anthropic 0.121.0, openai 2.53.0, mem0ai 2.0.16, qdrant-client 1.19.0, graphiti-core 0.29.3, langgraph 1.2.10, langchain-openai 1.4.3, txtai 9.12.0, chromadb 1.5.9, sentence-transformers 6.0.0, torch 2.9.1, rank-bm25 0.2.2, litellm 1.98.0; the graph engine of section 6 |
| Python 3.12.10 | Engram, ConvMemory v3 | anthropic 0.121.0, openai 2.54.0, litellm 1.99.0, convmemory 0.7.0, sentence-transformers 6.0.1, torch 2.14.0 |
| Python 3.12.10 | HippoRAG 2 | hipporag 2.0.0a3, openai 1.58.1, anthropic 0.121.0, sentence-transformers 5.7.0, torch 2.5.1 |

Repositories, at the commits that the runs used:

* A-MEM: <https://github.com/agiresearch/A-mem>, commit `ceffb860f0712bbae97b184d440df62bc910ca8d`.
* Engram: <https://github.com/ly-wang19/engram>, commit `baa789f393d17927dfc53d82715a9980a4408b9d`, installed in
  editable mode in the Python 3.12.10 environment of Engram and ConvMemory v3.

| Model | Used by |
|---|---|
| `claude-haiku-4-5` | every reader; ingestion of Graphiti, Engram, A-TMA-style and timeline; the file agent |
| `claude-opus-5` | the judge |
| `gpt-4o-mini` | Mem0 (temperature 0.1), HippoRAG 2 (OpenIE), A-MEM |
| `text-embedding-3-small` | Mem0, Graphiti, Engram, HippoRAG 2, lgstore, A-TMA-style, MemoryBank-style |
| `sentence-transformers/all-MiniLM-L6-v2` (local) | A-MEM, txtai |
| `Purdy0228/ConvMemory-LoCoMo-MPNet`, `Purdy0228/ConvMemory-v3-Validity-Context` (local, CPU) | ConvMemory v3 |

The local models were read from a local cache. fastembed and spaCy were not installed, so the optional keyword
search and entity extraction of Mem0 were off in both runs.

**Key files.** `systems_reference` holds no key-loading code and does not import `qvf/`, whose `config.py`
calls `load_dotenv()`. Two of the libraries call it when they are imported: graphiti-core (in
`graphiti_core.graphiti`, `graphiti_core.helpers` and `graphiti_core.driver.driver`), and litellm, which
Engram uses, unless the environment variable `LITELLM_MODE` is `PRODUCTION`. Each call looks for a `.env` file
in the folder of the library and in every parent folder of it (in an interactive session or under a debugger the
search starts at the working folder instead); with the libraries installed in a virtual environment inside a
project folder, a `.env` file of that project is read.

## 6. The Graphiti engine

graphiti-core 0.29.3 ran through its `KuzuDriver`, with one database file per history, `AnthropicClient`
(`claude-haiku-4-5` as model and small model, temperature 0), `OpenAIEmbedder` (`text-embedding-3-small`) and
`max_coroutines=1`. Each session was added as one message episode (its session text, with the session date as
reference time), with up to three tries; no episode failed in the 30 histories. A question asks `Graphiti.search`
for ten results.

The engine was LadybugDB 0.19.0: in the environment of the run, `import kuzu` loaded a compatibility module
installed with cognee 1.5.3 that re-exports it (the `ladybug` package); the store audit recorded the engine
version 0.19.0 for all 30 stores. The PyPI package `kuzu` is another engine.

The adapter adds three shims around the driver: it sets the driver's `_database` attribute, which release 0.29.3
does not set; it replaces `execute_query` by `_execute_query_keep_none`, adapted from the driver's own method
(Apache License 2.0; root `LICENSE`, licence text in `LICENSE-Apache-2.0.txt`), which passes parameters whose
value is `None` as NULL instead of dropping them; and it loads the full-text-search extension on the driver's
connection and creates the full-text indices that graphiti-core defines for Kuzu. The INSTALL statements of the extension were turned into no-ops (the
extension was in the engine's local extension cache).

## 7. How the shipped code and inputs are tied to the runs

The adapters ran from the authors' harness modules, which also hold systems that no printed result uses. The
classes, methods, functions and constants that produced the printed results were copied out of them. The build
of this package accepts the copy only under these conditions:

1. **Origin files.** Every file that code was copied from has the sha256 recorded in the project log before its
   run (first run, rerun, neutral re-read, store audit), except the scorer of the system runs, from which most of
   `stats.py` was copied: it was recorded with its first results on 2026-10-01 (its decision rules were recorded
   before the first run). The hashes stored with the outputs recompute from these files: the script hashes of
   the 600 provenance records of the first run and the runner hashes of the 2,040 rows of the rerun and of the
   1,440 rows of the neutral re-read of 2026-10-01 (1,320 shipped; the 120 rows of Engram are left out,
   `docs/DATASHEET.md`, section 3.5).
2. **Patches.** The fixes of the rerun and the uncut variants ran as replacements of literals in the source of
   the original methods, except Engram's fixed search: the preparation of the rerun built it and checked it
   against `fix_text` on five synthetic facts, but the rerun made the Engram items with `fix_text` over the
   first-run reader inputs (section 3.2), without calling it. Each is rebuilt from the original source and its literals: every literal occurs once,
   the reverse replacement gives back the original byte for byte, and the rebuilt sources of the 13 methods
   patched in the rerun have the sha256 recorded before the rerun.
3. **Syntax trees.** Every class, method, function and constant copied from an origin file (159 units, 17
   patched methods, 7 fragments) has the syntax tree of its origin, or of the rebuilt patched source, after the
   normalisation in `systems_reference/EQUIVALENCE_MAP.json` (field `normalisation`): docstrings are dropped;
   names, definitions and parameters are renamed; listed sub-expressions and one import are substituted; one
   statement is dropped; two parameters exist on one side only; string labels (the non-English labels of
   the audit and internal labels such as output keys) are mapped one to one to English labels. Code that ran inside a harness's `main()` (the reader request, the order of the sessions, the
   retrieve call of HippoRAG 2 and its item format, the neutral request) is compared as syntax-tree fragments;
   each origin statement between the kept ones is kept or listed as omitted with its reason. Every name that
   the copied code reads from its module is bound to the same origin definition as in the code that ran,
   except where the map says otherwise: five names bound to another definition with the same value, one
   lazily imported module, the store-audit module, which stands for its origin module, and one parameter that
   the caller filled with a module (`systems_reference/EQUIVALENCE_MAP.json`, field `bindings`, with
   `origin_arguments`). The 36 entries of the field `new_code` have no origin and are not compared: the loader
   of the store exports is checked by `python -m systems_reference.audit --check`, and the statistics by the
   package test that recomputes the numbers of `docs/DATASHEET.md`, section 7.2.
4. **Side-by-side run.** The original and the shipped adapters run in two processes in which key loading is
   stubbed, network connections are refused, and the SDK clients and library constructors are replaced by
   recorders that return fixed text and vectors. On two histories the recorded requests (model, output tokens,
   temperature, system prompt, messages, tools), the configurations passed to the libraries and the returned
   items are equal. BM25 with both tokenizers and the file agent's tools run without stand-ins.
5. **Data.** Every shipped input equals byte for byte the reader input recorded at the reader call and, for the
   rows of the rerun and of the neutral re-read, the hash recorded with the row, except that in two Engram
   records one placeholder name is masked and their `memtext_sha256` is the hash of the masked text
   (`docs/DATASHEET.md`, section 7.4). With the shipped prompt constants the request hashes recorded with the rows are reproduced: 1,920 rows of the rerun (the file
   agent's 120 rows record no request hash) and the 1,440 recorded neutral rows of 2026-10-01 (1,320 shipped). The store exports were
   written by the store readers of the original audit, run on copies of the stores. The shipped audit, run on
   the exports, rows, inputs and chains of this package, reproduces the step of every wrong answer and both
   totals.
6. **Repeatability.** A second build is byte-identical to the first.

`python -m systems_reference.verify` and `tests/test_systems_reference_*.py` repeat what needs no original file:
inputs and rows match one to one; the uncut items are session texts, and the as-configured items are the same
items, in the same order, cut at 400 characters; the Engram inputs of the rerun are the first-run inputs with
the dates rewritten; the ten Mem0 items of the rerun are the first ten of the twenty of the first run; the
ConvMemory v3 items without their notes are the first-run items; BM25 retrieval is recomputed when rank-bm25
0.2.2 is installed; the file agent's tool results are recomputed from the histories; and the audit reproduces
`outputs/systems/audit/`.

**Differences from the code that ran.**

* The fixed methods of the rerun and the uncut variants, which ran as in-process replacements, are written out
  as plain methods.
* Key loading at import, paths of the authors' machine and the import of the judge module are removed; the
  verdicts are in the rows.
* The A-MEM repository is given by the environment variable `AMEM_REPO`; the folder of the file agent's session
  files is a parameter; the store folder of Mem0 is resolved against the working folder.
* The import-time shims of HippoRAG 2 (a stand-in module for vLLM, whose offline path the online OpenIE mode
  does not use; a stand-in for multiprocessing's `Manager` during the import; four threads for OpenIE) are
  gathered in one function.
* The no-op of Graphiti's INSTALL statements, applied by the wrapper in the runs, is part of the adapter module.
* Code outside the adapters that only counted calls or usage is removed: the usage meter of the harness of
  Graphiti, Engram, the A-TMA-style system, MemoryBank-style and ConvMemory v3, and the counters around the OpenIE and
  embedding calls of the HippoRAG 2 harness. Counting inside the adapters is kept as it ran, among it the pass-through
  counter of `AmemSystem.ingest`, which only reads `response.usage`.
* The audit reads the shipped store exports in place of the native stores. The guards of the original audit (on
  folders it would not open and on network connections) are removed.
* Comments and docstrings are in English.

## 8. Limits

* **Not reproducible bit for bit.** Ingestion and reading call hosted models, whose outputs vary at temperature
  0; embeddings come from a hosted API; vectors and native stores are not shipped. A rerun of an adapter that calls a
  hosted model builds a new store and can return other items; BM25 calls no model, and its items are
  recomputed exactly (section 7). What `systems_reference.verify` and the package tests repeat (section 7)
  can be recomputed offline.
* **Stores of the first run.** Nine stores stayed in process memory. The timeline store survives as its reader
  inputs, and the text of the six stores that keep raw session text is the session text; the extractions of
  Engram and of the A-TMA-style system in the first run cannot be rebuilt.
* **Reader prompt.** The rows hold no hash of the first-run system prompt; that it is the shipped constant rests
  on the identity of the code. The user message template is confirmed by the recording, which took each reader
  input out of the `MEMORIES` part of the user message of the 2,280 first-run requests of the chat reader (for
  the file agent it recorded the whole input of the last call).
* **Scope.** The code covers the 104K runs of `docs/DATASHEET.md`, section 7.2. The system runs at 14K and 42K
  and the deeper-retrieval runs that the paper reports used these adapters on other volumes or with more
  items; the rows of the seven systems at 14K and 42K, in their main readings, are in
  `outputs/core_additions/systems/` (`docs/DATASHEET.md`, section 3.8); their inputs, and the rows and inputs
  of the deeper-retrieval runs, are not in this package.
* **Repositories.** On 2026-10-15 the working trees of both repositories had no tracked change against the
  named commits; whether they had one at run time was not recorded.
