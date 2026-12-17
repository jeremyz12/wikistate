# WikiState on the Web: Wikidata, schema.org, and what can be regenerated

This page says how the chains of WikiState relate to Wikidata and schema.org, which tools in `tools/`
work with them, what can and cannot be regenerated, and where the privacy limits are. It covers the
chains only (values and start dates); the conversational histories built around them are described in
`README.md` and `docs/DATASHEET.md`, section 4.

## 1. From Wikidata statements to chains

* **Source.** Every chain is a filtered subsequence of one Wikidata item's statements of one property:
  employer (P108), position held (P39), member of sports team (P54) or residence (P551). The property of a
  chain is the prefix of its `uid` (`wikiP108...`). There are 174 chains: 144 in the volumes
  (`data/reference/corpus_14K.json`) and 30 held out (`data/held_out_histories/reference/`), with 542 and
  150 states.
* **Qualifiers.** A state is a statement with a start-time (P580) and an end-time (P582) qualifier. The
  released chain keeps the value's English label and the start date; the end date was used by the rules but
  is not in the chain.
* **How the statements were read.** Through the public entity data interface (`Special:EntityData`), item
  by item, not from a dump. Statement ids and revision ids were not recorded at collection.
* **Rules.** `wikistate/chain_rules.py` holds the statement rules as code (collection, non-overlap, start
  before end, English label, eight states); `docs/DATASHEET.md`, section 4.1, gives what they left out
  (88 of 630 recorded statements).
* **Dates.** 231 of the 542 states and 47 of the 150 held-out states had year or month precision in
  Wikidata; their day was drawn inside that interval and is synthetic
  (`data/reference/chain_date_precision.json`; `data/held_out_histories/reference/facts.json`, key
  `chain_start_dates_with_a_synthetic_day`). Some dates stored as 1 January may be year precision and are
  not distinguishable. The calendar model (for example Julian for early dates) was not read; 7 states
  start before 1583.

## 2. Tools

| Tool | What it does | Network |
|---|---|---|
| `tools/wikidata_chain.py` | Given an item id and a property **that you supply**, reads that item's statements of the property (with P580 / P582 qualifiers, ranks, date precision and calendar model) and writes a chain in the package's format, applying the release's rules; for your own use it also records the statement ids and the revision id read | Only when you give `--user-agent`; otherwise reads local JSON files |
| `tools/chains_to_jsonld.py` | Exports the 174 released chains as JSON-LD: each state is a schema.org `Role` and, at the same time, a Wikidata statement node; the package ships its output as `data/reference/wikistate_chains.jsonld` | None |

Both use the standard library only and run under Python 3.9 or later; their tests
(`tests/test_wikidata_chain.py`, `tests/test_chains_to_jsonld.py`) run offline on invented ids.

### 2.1 `wikidata_chain.py`

```
python tools/wikidata_chain.py --item Q<n> --property P<n> \
    --user-agent "<your tool>/<version> (<your contact>)" -o chain.json
python tools/wikidata_chain.py --item Q<n> --property P<n> \
    --entity-file entity.json --labels-file labels.json -o chain.json
```

* **Your User-Agent, no default.** The Wikimedia User-Agent policy asks clients to identify themselves
  with a contact. The tool sends no User-Agent of its own and refuses to connect without `--user-agent`
  (or with an empty one or a common library default); it does not check that yours holds a contact.
  One run makes one request for the entity (`Special:EntityData/<item>.json`, or a given `--revision`) and
  one request per 50 values for English labels (`wbgetentities`).
* **Rules applied** (as code): value is an item; both qualifiers present with a value ("unknown value" and
  "no value" count as missing); dates as `YYYY-MM-DD` strings (`00` for an unknown month or day; the sign of
  a year is dropped, as in the release, and a date before the common era is flagged); sorted by start; a
  value once, at its earliest start; at least three statements collected; at most five sitelinks
  (`--max-sitelinks -1` turns this off); non-overlap; start before end; English label present and not used
  twice (as in the release, a label that starts with the capital letter Q counts as missing); at least
  three states; at most eight states.
* **Not applied:** the selection probe (a model asked about the person without any history, datasheet
  section 4.2); the synthetic day (the release drew it seeded by the uid; how is not shipped, so dates keep
  `00` and the precision is recorded); the search for candidate persons; any check of what kind of entity
  the item is (the release did not check either).
* **Ranks.** The release did not read ranks, so deprecated statements were read like any other.
  `--ranks all` (default) does the same; `--ranks no-deprecated` skips them. Every state records its rank.
* **Output.** `uid`, `type`, `slot`, `chain` (`{"value", "date"}` per state), `attribution`, whether the
  chain passes the person-level rules (`kept`, `why_not_kept`), the rules applied and not applied, and a
  `wikidata` block: item, property, revision id and modification time read, sitelink count, `instance_of`
  ids, and per state the statement id, rank, value item id, start and end time strings with precision and
  calendar model; every statement read that is not a state is listed with the rule or reason that left it
  out.
* Any property with item values can be given; the slot name is then the property id. The output has no
  announcing lines: rendering a history is a separate step.

### 2.2 `chains_to_jsonld.py`

```
python tools/chains_to_jsonld.py -o chains.jsonld          # uses data/reference/wikidata_links.jsonl if present
python tools/chains_to_jsonld.py --links my_rows.jsonl --links-format rows -o chains.jsonld
python tools/chains_to_jsonld.py --check chains.jsonld
```

* **Pattern.** Each chain is a `Dataset` node (`identifier` = the release uid) `about` a `Person` that is a
  blank node with no `@id`, name or identifier. The person carries its roles twice, by the schema.org
  property and by the Wikidata `p:` property, so that each role is both a schema.org `Role` and a Wikidata
  statement node (`wikibase:Statement`):

  | Property | schema.org property | Role type | Value type |
  |---|---|---|---|
  | P108 employer | `worksFor` | `EmployeeRole` | `Organization` |
  | P54 member of sports team | `memberOf` | `OrganizationRole` | `SportsTeam` |
  | P39 position held | `hasOccupation` | `Role` | `Occupation` (approximate: a position held, such as a seat in a parliament, is not an occupation; schema.org has no closer term for a dated office) |
  | P551 residence | `homeLocation` | `Role` | `Place` |

  A role has `startDate`, `endDate`, `position` (0-based order in the chain), the value node with `name`
  (the English label as released) and `sameAs`, and the Wikidata terms `ps:<P>` (the value item),
  `pq:P580` and `pq:P582` (start and end time as `xsd:dateTime`, with an unknown month or day written as
  `01`, the way Wikidata's RDF writes them). `additionalProperty` says whether the start day is synthetic
  and, if so, the precision in Wikidata. `position` and `additionalProperty` are used on a role outside
  the domains schema.org lists for them; schema.org treats domains as guidance, and a validator may warn.
* **Slots.** `sameAs` and `ps:<P>` (value item IRI), `endDate` and `pq:P582` are `null` unless a links file
  gives them (`endDate` only when the end is known to the day). `pq:P580` is filled from the links file
  when it gives a start, and otherwise from the released date when the day is not synthetic (the released
  date is then the Wikidata day); JSON-LD processors drop `null`.
* **Calendar.** The calendar model of a statement was not recorded, and dates are the strings of
  Wikidata's JSON; `startDate` is the released date unchanged. Wikidata's RDF writes `pq:` times converted
  to the Gregorian calendar, so `pq:P580` and `pq:P582` are left out for years before 1583, where a
  statement is almost always Julian (3 states whose day is not synthetic). A Julian-calendar statement of
  a later year would still differ from Wikidata's RDF by 10 to 13 days.
* **Links file.** By default the tool reads the links file that the package ships,
  `data/reference/wikidata_links.jsonl` (`--links-format release`): one JSON line per chain with `uid`,
  `property` (the property IRI) and `states`, each state with `chain_index`, `value`, `start_date`,
  `synthetic_day`, `date_precision` and `value_item` (`README.md`, *Wikidata links of the values*). Every
  chain must have its line with all its states, and `property`, `value`, `start_date` and `synthetic_day`
  must agree with the release; only `value_item` is taken into the export. This file has no start or end
  time read from Wikidata, so with it `pq:P580` is filled as without a links file and `endDate` and
  `pq:P582` stay empty: the export adds no end date. The tool's own format (`--links-format rows`) has one
  JSON line per state with `uid`, `chain_index` (0-based; or `position`, 1-based) and `value_item` (or
  `value_iri` / `value_qid`); optional `start`, `end`, `property` and `label`, of which `property` and
  `label` are checked against the release; rows need not cover every state. No other key is read in
  either format.
* **Context.** The context is inline and closed (`@vocab` schema.org; prefixes `wd`, `wdt`, `p`, `ps`, `pq`,
  `wikibase`, `xsd`), so the file can be processed without fetching anything. `--check` verifies, as far as
  the standard library allows, that every term and prefix expands to an absolute IRI, no term is undefined,
  blank nodes are defined once and every reference is defined, dates are valid, and no person node has an
  identifier. It is not a JSON-LD processor.
* **The shipped export.** `data/reference/wikistate_chains.jsonld` is the output of the first command above on
  this package, written when the package was built; `tests/test_chains_to_jsonld.py` checks that it equals
  what the tool writes. It has 174 chains and 692 roles, 692 of them with the Wikidata item of their value and
  0 with an end date, and 13,125 triples as the tool's `to_triples` counts them; without a links file the tool
  writes 11,741 triples and no Wikidata item IRI other than the four property IRIs. These counts were taken by
  the build of this release. Like the links file, the export is released under CC0 1.0
  (`data/LICENSE-DATA.md`, section 2, for the links file).

## 3. What can and cannot be regenerated

| Can | Cannot |
|---|---|
| A chain, under the release's rules, for any item and any item-valued property you choose (`wikidata_chain.py`), with statement ids and the revision read | The released chains from Wikidata: person ids are withheld, Wikidata has changed since collection, and 13 chains were re-read from revision history after their collection file was overwritten (datasheet section 4.1) |
| Golds for a chain and a reference date (`wikistate/loader.py`, `wikistate/README.md`) | The synthetic days of the release (the seeding is not shipped) and the selection probe (a model call) |
| The JSON-LD export of the released chains with their value IRIs (shipped as `data/reference/wikistate_chains.jsonld`; the tool writes it again) | Statement ids or revision ids for the released chains: they were not recorded at collection (a revision was read later for 13 chains and is withheld), and a statement id begins with the person's item id |
| A check of the released values against current Wikidata, item by item, using the value IRIs of the links file | A dump date: no dump was used |

## 4. Privacy limits

* **Withheld:** the item ids of the persons, and with them statement ids (a Wikidata statement id begins
  with the item id of its subject) and revision ids. Neither tool adds them to anything derived from the
  release; `chains_to_jsonld.py` never reads a person or statement id from the links file, and the person
  node is a blank node.
* **Still possible:** the sequence of values and start dates is a quasi-identifier; re-identification is
  possible from the released labels alone (`README.md`, *Privacy notice*). Value item IRIs make it easier:
  with them a chain can be matched to its subject by a single query. Please do not try to re-identify the
  persons, do not infer anything about real people from the data, and do not use the data to train models
  (requests, not licence conditions: `data/LICENSE-DATA.md`, section 6).
* **Your own chains:** `wikidata_chain.py` writes the item id, statement ids and revision id of the item
  you give, for your own records. If the item is a living person, treat the output as personal data; the
  sitelink limit of the release selects little-known persons.
* Two released chains are characters of a novel (`wikiP551004`, `wikiP551005`); the 30 held-out chains
  were not checked for this (datasheet sections 3.7 and 4.1).
