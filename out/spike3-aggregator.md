# Spike 3 gate — local aggregator vs Browser sample

Date: 2026-09-18
Repo: Mordcha/grok-anki
Schema: `docs/COLLECTION_SCHEMA.md` @8e640cb
Code: `aggregator/`
Meter: SuperGrok

Read-only counts. No collection writes. No card HTML / note fields. No AnkiWeb, OE, lessons, `.ankiaddon`.

## Result (this host)

| Check | Result |
|---|---|
| Unit tests (fixtures, no Anki) | **PASS** 25 |
| Bot AnkiConnect `http://127.0.0.1:8765` v6 | live |
| Bot `findCards` `deck:GrokTutor::_smoke` | **PASS** count=2 |
| Bot `findCards` `tag:grok-smoke` | **PASS** count=2 |
| Bot `getDeckStats` named `GrokTutor::_smoke` | **PASS** total_in_deck=2 |
| Laptop AnkiConnect sample (`tag:Med::Endeavor::Cardiovascular`) | **PASS** — count=1232 (2026-09-18, Dallin-Laptop, AC v6). Browser-equivalent `findCards` query string. |
| Full-collection scan | not run (forbidden) |

Bot VM collection is throwaway plumbing, **not** schema SoT.

## Method

1. `grouping_key(tags, deck_name)` — longest tag starting with an allowlisted prefix; else deck root (first `::` segment); else `"untagged"`. Tie: longer, then lexicographic.
2. `AnkiConnectReader` — actions allowlisted: `version`, `findCards` (len only), `getDeckStats` (explicit names). Refuses `cardsInfo` / `notesInfo` / `findNotes` / `deckNames` and writes.
3. `sample_queries()` — fixed Browser-equivalent strings. `aggregate_counts` → `{query, count}`.
4. Grouping tests use fixtures (gold-shaped tags). Production path never fetches note fields.

## Allowlist

Schema prefixes: `Med::`, `UG::`, `linguistics::`, `CNC::`.

Not prefixes (do not merge / do not rank in v1): `medicine::`, `CORE::`, flat B&B / ACE_*.

Bot-only plumbing tag (not a weakness unit): `grok-smoke`.

Desktop queries (re-run on DESKTOP):

- `tag:Med::Endeavor::Cardiovascular`
- `tag:Med::TOP200`
- `tag:UG::Asia`
- `tag:linguistics::japanese::common`
- `tag:CNC::g/m-code`

Bot queries (this host):

- `deck:GrokTutor::_smoke`
- `tag:grok-smoke`


## Laptop close (2026-09-18)

Machine: **Dallin-Laptop** (`641b40a8-42d4-4a6f-a775-4510ab32f9ae`). AnkiConnect v6 at `http://127.0.0.1:8765`. Read-only.

Primary allowlisted sample (one `Med::Endeavor::*` branch, not full-collection scan):

| Query | findCards count | ms |
|---|---:|---:|
| `tag:Med::Endeavor::Cardiovascular` | 1232 | 740 |
| `tag:CNC::g/m-code` | 88 | 207 |
| `tag:linguistics::japanese::common` | 14526 | 258 |

Skipped this close (risk of large scans / hung client): `tag:Med::TOP200`, `tag:UG::Asia`.

Gate: AnkiConnect `findCards` with the same query string Anki Browser would use. No `cardsInfo` / `notesInfo` / field HTML. No collection writes.

**Ship** for Spike 3 close on Laptop. Bot plumbing remains PASS. Beat 2 (wire report into add-on) may proceed per Chief.

## Leave alone

- `medicine::` / `CORE::` collapsed into `Med::`
- Deep deck paths as primary weakness unit
- Emoji deck renames, Takoboto orphan, N1–N5 chains
- Card HTML / note fields off-box (do not log fields)
- `findNotes` / `cardsInfo` / `deckNames` over the 150k-card collection
- AnkiWeb, OpenEvidence, lessons, `.ankiaddon`
- Collection writes (`addNote`, suspend, options, FSRS Optimize)
- Treating Bot `GrokTutor` as Desktop schema

## Re-run when Desktop is online

On **DESKTOP** (Anki open, AnkiConnect v6 at `http://127.0.0.1:8765`):

1. Browser: paste each Desktop query above. Record the hit count.
2. From this repo:

```sh
python3 -m venv .venv
.venv/bin/pip install pytest
.venv/bin/python -m pytest tests -q
.venv/bin/python -m aggregator.smoke --desktop
```

3. Gate: each Desktop `findCards` count matches Browser for the same query string.
4. Bot smoke queries will be 0 on Desktop unless `GrokTutor::_smoke` exists there — expected; do not use Desktop to certify Bot, or Bot to certify Desktop.

If DESKTOP AnkiConnect is still down, leave this row **DEFERRED**.

## Prove (this beat)

```sh
.venv/bin/python -m pytest tests -q
.venv/bin/python -m aggregator.smoke
```

Expect: 25 passed; `Bot plumbing PASS`; Laptop Med:: sample PASS (see Laptop close).

## Git note

Spike 3 tree is on `origin/main` at **5caabac** (Deck live-recount commit also carried Forge’s pre-staged `aggregator/` + tests + this gate — working tree verified intact; no rebase/recovery needed).
