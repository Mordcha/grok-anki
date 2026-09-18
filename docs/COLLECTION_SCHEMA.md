# Collection schema — Mordcha/grok-anki (Spike 2)

**Owner:** Deck  
**Date:** 2026-09-18 (America/Denver)  
**SoT:** Desktop Anki + AnkiConnect `http://127.0.0.1:8765` (v6) when live  
**This packet:** schema from owner reference exports under `/workspace/anki/reference/` (decks/tags/gold, 2026-09-12) + live AnkiConnect workload snapshot **2026-09-13**. Desktop was **offline** in fleet on 2026-09-18 — no live recount this beat. Bot VM Anki / `GrokTutor::_smoke` / `Reliquary::_smoke` are **not** schema sources.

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

## 5. Sample counts (stale — Desktop offline 2026-09-18)

From **live AnkiConnect 2026-09-13** on DESKTOP (not re-verified today):

| Metric | Count |
|--------|------:|
| Total cards | 164,664 |
| Due | 4,922 (mostly overdue) |
| New | 157,061 |
| Decks | 6,068 |
| Models | 71 |
| Leeches (`lapses≥8`) | 29 |

Per-root due/new (same day): Linguistics 3813/99403 · PA 642/54342 (Radiology 511/44472) · UG 435/449.

**Browser vs AnkiConnect:** not re-run this beat (Desktop offline). Next verification beat: sample one allowlisted tag (`Med::Endeavor::Cardiovascular`) — `findCards` count vs Browser `tag:` search; gate = match within tolerance.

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

**Ship (schema doc)** with **blocked live recount** until Desktop reconnect. Weakness unit locked for v1 planning: hierarchical allowlisted tags, medical default `Med::`.
