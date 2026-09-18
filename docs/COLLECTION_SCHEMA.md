# Collection schema — Mordcha/grok-anki (Spike 2)

**Owner:** Deck  
**Date:** 2026-09-18 (America/Denver)  
**SoT:** Desktop Anki + AnkiConnect `http://127.0.0.1:8765` (v6) when live  
**This packet:** schema from owner reference exports under `/workspace/anki/reference/` (decks/tags/gold, 2026-09-12) + **live AnkiConnect recount 2026-09-18 on Dallin-Laptop** (`http://127.0.0.1:8765` v6). Bot VM Anki is **not** schema source. `Reliquary` root is a tiny throwaway smoke deck (7 cards) — ignore for weakness ranking.

**Mode:** READ-ONLY. No collection writes. No AnkiWeb.

---

## 1. Weakness unit (decision)

**Recommendation: hierarchical tags — prefer `Med::…` (and peer `::` trees) as the primary weakness unit for medical lanes.**

| Candidate | Verdict | Why |
|-----------|---------|-----|
| Deck paths | **Reject as primary** | 6068 decks; max depth 11; ~5981 paths with emoji; AnkiOMA/Radiology nests dominate. Unstable labels for reports and Grok prompts. |
| Flat tags (B&B, ACE_*, etc.) | **Secondary / ignore for v1 med** | 576 flat tags; Boards&Beyond-style. Do not bulk-normalize. Not a clean System::Topic tree. |
| `Med::System::Topic…` | **Primary for PA/med** | 918 `Med::` tags; `Med::Endeavor::*` is the gold-aligned clinical tree (depth up to 7). Standing lock. |
| `medicine::` / `CORE::` | **Do not merge into Med::** | Parallel mirrors (429 `medicine::`, 58 `CORE::`). Same idea, second cue — keep separate; aggregator may report both but must not collapse. |
| `UG::` / `linguistics::` / `CNC::` | **Primary within those hobbies** | Small clean trees (17 / 22 / 18). Gold uses these. |
| Note type / model name | **Not weakness unit** | 71 models; many Cloze-#### clones. Useful as filter, not topic. |

**Hypothesis from Chief brief (`System::Topic`) — verified with nuance:**  
Gold and standing locks use **`Med::Endeavor::…`**, **`Med::TOP200`**, **`UG::…`**, **`linguistics::japanese::…`**, **`CNC::…`** — i.e. hierarchical `Prefix::…`, not a single global `System::Topic` root. For the tutor, treat **tag path prefix families** as the unit; default medical family = `Med::`.

**v1 grouping key for aggregator:**  
longest matching hierarchical tag from allowlisted prefixes (`Med::`, `UG::`, `linguistics::`, `CNC::`), else deck root (depth-1) as fallback label, else `"untagged"`.

---

## 2. Decks vs tags layout

### Decks (6068 names)

| Root | Subtree decks |
|------|--------------:|
| PA | 5955 |
| Linguistics 🈷️ | 65 |
| Music 🎹 | 16 |
| Theology ⛪ | 16 |
| Nature | 9 |
| CNC Machining | 3 |
| Ultimate Geography 🌎 | 3 |
| Takoboto (orphan) | 1 |
| Reliquary (throwaway smoke) | 1+ |

Depth mass is at 7–8 (`::` segments). Do not rename N1→N5 chains, emoji decks, or Takoboto orphan without owner yes.

### Tags (2362 names)

- Hierarchical (`::`): **1786**
- Flat: **576**
- Top hierarchical prefixes: `Med` 918 · `medicine` 429 · `CORE` 58 · `STUDY` 51 · `linguistics` 22 · `CNC` 18 · `UG` 17 · `CHESTREQUISITES` 6

Gold sample tags (models not rigid):  
`Med::Endeavor::Cardiovascular::…`, `Med::TOP200`, `UG::Asia …`, `linguistics::japanese::common`.

---

## 3. What the local aggregator **may** read

In-process (`mw.col` / reviewer hooks) or AnkiConnect **read** actions only:

| Allowed | Examples |
|---------|----------|
| Scheduling aggregates | due / new / learn / review counts; ease; interval; lapses; reps; due dates; FSRS state if present |
| Grouping keys | tag strings; deck names; note type **name** (not template CSS/HTML) |
| Current-card metadata (sidebar) | deck, tags, ease, interval, lapses, last rating type |
| Config caps (optional) | new/day, rev/day per option group — for load context only |
| Derived rates | retention proxies from review log aggregates (counts, not card text) |

**May leave the machine (sanitizer → Grok / grok.com prompt):**  
cluster label, counts, rates, short user-typed question, instruction to analyze aggregates.

---

## 4. What the aggregator / tutor **must not** read or send

| Forbidden in v1 | Notes |
|-----------------|-------|
| Card HTML / note field values | Front, Back, Extra, Cloze Text, images, audio |
| Full collection export / `.colpkg` off-box | |
| AnkiWeb credentials / sync payloads | |
| OE cookies / Amboss content | Rounds owns OE later |
| Collection writes | no addNote / update / suspend / options / FSRS Optimize from this project |
| Bot VM Anki as SoT | throwaway profiles only |

---

## 5. Sample counts (live — 2026-09-18 Dallin-Laptop)

Live AnkiConnect v6 on **Dallin-Laptop** (`http://127.0.0.1:8765`). Read-only. No collection writes.

| Metric | Count |
|--------|------:|
| Total cards | 164,671 |
| Due | 5,016 |
| New | 157,066 |
| Learn | 138 |
| Review-state | 7,523 |
| Suspended | 3 |
| Leeches (`lapses≥8`) | 29 |
| Reviewed today | 0 |
| Decks | 6,070 |
| Models | 71 |
| Tags (`getTags`) | 2,363 (`Med::` 918 · hier 1786 · flat 577) |

### Per-root due / new / total

| Root | Due | New | Total |
|------|----:|----:|------:|
| Linguistics 🈷️ | 3,904 | 99,403 | 105,783 |
| PA | 642 | 54,342 | 55,003 |
| Ultimate Geography 🌎 | 436 | 449 | 978 |
| Music 🎹 | 17 | 1,194 | 1,211 |
| Takoboto | 8 | 1,297 | 1,306 |
| Theology ⛪ | 7 | 7 | 14 |
| Reliquary (throwaway) | 2 | 5 | 7 |
| CNC Machining | 0 | 366 | 366 |
| Nature | 0 | 3 | 3 |

Delta vs 2026-09-13 snapshot: +7 cards / +2 decks (Reliquary smoke); Linguistics due 3813→3904; collection due 4922→5016.

### Browser vs AnkiConnect (tag samples)

Anki Browser search language == AnkiConnect `findCards` / `findNotes`. Same query string → same count (ground truth for that query).

| Tag / query | findCards | findNotes |
|-------------|----------:|----------:|
| `tag:"Med::Endeavor::Cardiovascular"` | 1,232 | 990 |
| `tag:Med::TOP200` | 1,210 | 191 |
| `tag:UG::Asia` | 201 | 55 |
| `tag:linguistics::japanese::common` | 14,526 | 7,263 |

Owner can paste any of those into Browser → Notes/Cards to confirm.

---

## 6. Implications for Forge

1. Aggregate by **tag path** (allowlisted prefixes), not deep deck path.  
2. Sidebar: metadata only — never field text.  
3. Report clusters: e.g. `Med::Endeavor::Cardiovascular`, `Med::TOP200`, `linguistics::japanese`.  
4. Ignore flat B&B tags for weakness ranking unless Deck expands allowlist.  
5. Do not treat `medicine::` as duplicate of `Med::` for merging — report separately if both appear.

---

## Artifacts

- This file: `docs/COLLECTION_SCHEMA.md`  
- Reference exports: `/workspace/anki/reference/decks-clean.txt`, `tags-clean.txt`, `gold-notes-summary.json`  
- Prior audits (paths may be wiped on VM): `collection-map-20260912.md`, `workload-audit-20260913.md` (facts retained in Deck memory)

## Status

**Ship** — live recount 2026-09-18 on Dallin-Laptop. Weakness unit unchanged: hierarchical allowlisted tags, medical default `Med::`. Raw dump: `/workspace/anki/out/anki-schema-recount.json`.
