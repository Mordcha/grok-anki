# Beat 9 gate — Desktop UX fixes

Date: 2026-09-18
Repo: Mordcha/grok-anki
Code: `addon/` (package `grok_anki_spike1`, human_version **0.9.0-beat9**)
Meter: SuperGrok
Host: Bot Linux Anki 26.09.2 throwaway + unit tests. Desktop live prove still DESKTOP-L6JF65U.

Locks held: SCHEMA `grouping_key` / `collection_card_grouping_key` for Med:: when tags present. No collection writes. No card HTML / note fields off-box. No `.ankiaddon`. No OE. No Lesson generation / no Lesson button. Sanitizer still aggregates-only. Persistent `grok_anki_web` path **unchanged** (Beat 7 owner PASS — do not regress).

## What landed (Bot)

| # | Ask | Code |
|---|---|---|
| 1 | One timestamp only | Dock **title** `Grok Tutor report · HH:MM:SS`. Removed in-panel `_status` QLabel (`grok_anki_status`). Helper: `chrome.status_line`. |
| 2 | Narrow dock for real | `DOCK_MIN_WIDTH = 128` (Beat 8 was 200). Inner widgets `setMinimumWidth(0)` + Preferred/Ignored; QTextBrowser / QWebEngineView zero size-hint subclasses; tables `width="100%"`; WrapAnywhere. AUTO force-resize to ≤25% of `mw.width()`. |
| 3 | Dark-theme charts | `_h_bar` / `_stacked_bar` theme-aware. Dark: fill `#5c9ce6` (or palette accent), empty `#3a3a3a`, text `#e0e0e0`. Light: fill `#1565c0`, empty `#555555`. Never `#eeeeee` / white filled or empty bars. Collection + This deck share the helpers. |
| 4 | Toolbar | Primary: **Export**, **This deck**, **Collection**. Secondary title row: **Grok** (was Open Grok; opens/focuses embed), **Refresh** (small/flat). **Put back** when floating. No Lesson button. |
| 5 | Collection cap copy | Header: “Sampled up to N cards (hardest first) for speed — not every card in the collection.” `COLLECTION_CARD_CAP` **800 → 1500**. |

## Caps (Collection / This deck)

Documented in `addon/local_agg.py`. Scheduling columns + tags + deck name only. Collection SQL is `select id from cards order by lapses desc, ivl asc limit N` (hardest first). Not a free-form Browser dump of fields.

| Cap | Value | Role |
|---|---:|---|
| `CARD_CAP` | 200 | Per-query sample (legacy allowlist `build_report` + single-deck, no children) |
| `PER_CLUSTER_CAP` | 80 | Rows per subdeck / cluster when iterating children |
| `COLLECTION_CARD_CAP` | **1500** | Total card ids for a whole-collection scan (Beat 8 was 800). 1500 scheduling ints is still a cheap LIMIT — no fields/HTML, should not freeze. |
| `CLUSTER_CAP` | 40 | Max clusters shown (highest weakness_score / count kept) |

Collection **counts are sample counts** (capped), not full-collection `findCards` n. Header copy states that in plain English.

## Narrow prove (Bot AUTO)

Force `mw.resize(1280, 800)` then `resizeDocks` to `min(25% of mw, max(128, 20% of mw))`. Dump actual widths.

| Field | Bot throwaway |
|---|---|
| `mw_width` | 1280 |
| `dock_width` / `narrow_dock_width` | 256 |
| `dock_pct` / `narrow_pct` | **20.0** |
| `narrow_ok` | **1** (≤ 25.5%) |
| `grok_dock_width` | 256 |
| `grok_dock_min` / `dock_min_const` | 128 |

256/1280 = 20% ≤ ~25%. Content reflowed (header wraps; bars stay `width="100%"`).

## Persistent session — do not regress (Beat 7 owner PASS)

Storage helper: `addon/web_profile.py` → `{mw.pm.base}/grok_anki_web`. **Unchanged.** Prefs JSON is `grok_anki_prefs.json` beside that folder, never inside it.

## Result (Bot)

| Check | Result |
|---|---|
| Unit tests | **PASS** 147 (1 skipped: live AnkiConnect smoke) |
| Version | **0.9.0-beat9** |
| One timestamp | dock title only; `status_widget=0`; no `grok_anki_status` |
| Min width 128 + reflow | AUTO `narrow_pct=20.0` on 1280px window |
| Dark/light bars | no `#eeeeee`; unit tests both palettes; Bot live is light (`#555555` empty track) |
| Toolbar | **Grok** not Open Grok; primary Export / This deck / Collection; no Lesson |
| Collection header | “Sampled up to 1500 cards (hardest first)…” |
| `COLLECTION_CARD_CAP` | 1500 |
| SCHEMA `grouping_key` | unchanged |
| Sanitizer | unchanged (aggregates only) |
| Collection writes | none |
| Field / card HTML off-box | refused in HTML formatter + sanitizer |
| `.ankiaddon` / OE / Lesson | none |
| `grok_anki_web` path | **unchanged** |

## Bot throwaway prove — 2026-09-18

Anki 26.09.2, profile `out/anki-throwaway`, `DISPLAY=:2`.

| Check | Result |
|---|---|
| Install `0.9.0-beat9` | **PASS** |
| NARROW 256/1280 = 20% | **PASS** — dump `narrow_ok=1` |
| One timestamp (title only) | **PASS** — `dock_title=Grok Tutor report · HH:MM:SS`, `status_widget=0` |
| Toolbar Grok / Export / This deck / Collection | **PASS** — dump + `out/beat9-dock-proof.png` |
| Put back when floating | **PASS** — `out/beat9-float-proof.png` |
| Collection header copy | **PASS** — HTML + export md |
| This deck (no collection sample copy) | **PASS** — `out/beat9-deck-dump.txt` has `This deck`, no “Sampled up to” |
| Charts not `#eeeeee` | **PASS** — dump HTML `bgcolor="#555555"` empty / `#616161` new |
| `grok_anki_web` unchanged | **PASS** — `…/anki-throwaway/grok_anki_web` |

Screenshots: `out/beat9-dock-proof.png`, `out/beat9-float-proof.png`, `out/beat9-deck-proof.png`.



## Desktop prove (DESKTOP-L6JF65U) — 2026-09-18

| Check | Result |
|---|---|
| Install `0.9.0-beat9` | **PASS** |
| Narrow ≤25% | **PASS** — Collection `dock_pct=10.0` / `narrow_ok=1` (128/1280); deck `20.0%` |
| One timestamp | **PASS** — `status_widget=0`; dock title only |
| Toolbar **Grok** (not Open Grok) | **PASS** |
| Primary Export / This deck / Collection | **PASS** |
| No Lesson button | **PASS** |
| Collection header plain English | **PASS** — “Sampled up to 1500 cards (hardest first)…” |
| Dark charts (no `#eeeeee`) | **PASS** — fill `#93c5fd` / `#c62828`; empty `#3a3a3a` |
| This deck Takoboto Vocab N2→N5 | **PASS** — `out/beat9-deck-proof.png` |
| `grok_anki_web` unchanged | **PASS** — Cookies still present |

Screenshots: `out/beat9-dock-proof.png`, `out/beat9-deck-proof.png`, `out/beat9-float-proof.png`.

## AUTO hooks (Desktop)

Windows (DESKTOP-L6JF65U), copy `addon/` → `%APPDATA%\Anki2\addons21\grok_anki_spike1\`, then:

```bat
set GROK_ANKI_BEAT9_AUTO=1
set GROK_ANKI_BEAT9_NARROW=1
set GROK_ANKI_BEAT9_MODE=collection
set GROK_ANKI_BEAT9_DUMP=%USERPROFILE%\Documents\GrokTutor\beat9-prove\beat9-dump.txt
set GROK_ANKI_BEAT9_PROOF=%USERPROFILE%\Documents\GrokTutor\beat9-prove\beat9-dock-proof.png
set GROK_ANKI_BEAT9_FLOAT=1
set GROK_ANKI_BEAT9_FLOAT_PROOF=%USERPROFILE%\Documents\GrokTutor\beat9-prove\beat9-float-proof.png
set GROK_ANKI_BEAT9_WEB_DUMP=%USERPROFILE%\Documents\GrokTutor\beat9-prove\beat9-web-dump.txt
set GROK_ANKI_BEAT9_EXPORT_DIR=%USERPROFILE%\Documents\GrokTutor\beat9-prove\export
set GROK_ANKI_BEAT9_PROOF_DELAY_MS=5000
"%LOCALAPPDATA%\Programs\Anki\anki.exe"
```

This-deck:

```bat
set GROK_ANKI_BEAT9_MODE=deck
```

Dump includes: version, mode, `dock_side=`, `min_width=`, `dock_min_const=128`, `status_widget=0`, `dock_title=`, `mw_width=`, `dock_width=`, `dock_pct=`, `narrow_ok=`, `narrow_dock_width=` / `narrow_mw_width=` / `narrow_pct=`, `grok_dock_width=`, `web_profile=` path, each button objectName/text/tooltip/visible, then HTML.

Reveal is skipped under AUTO (`GROK_ANKI_BEAT9_REVEAL=1` to force). Beat 9 AUTO closes the main window after the grab so the run does not hang.

Linux Bot (throwaway profile):

```sh
GROK_ANKI_BEAT9_AUTO=1 \
GROK_ANKI_BEAT9_NARROW=1 \
GROK_ANKI_BEAT9_DUMP=out/beat9-dump.txt \
GROK_ANKI_BEAT9_PROOF=out/beat9-dock-proof.png \
GROK_ANKI_BEAT9_WEB_DUMP=out/beat9-web-dump.txt \
GROK_ANKI_BEAT9_EXPORT_DIR=out/beat9-export \
anki -b "$ANKI_BASE"
```

Screenshot paths (copy into repo `out/` after prove):

| Path | What |
|---|---|
| `out/beat9-dock-proof.png` | Docked Collection at ≤25% width; title timestamp only; Grok / Export / This deck / Collection |
| `out/beat9-float-proof.png` | Floating dock with **Put back** |
| `out/beat9-deck-proof.png` | This deck (no collection sample copy) |
| `out/beat9-dump.txt` | Chrome + HTML + width pct |
| `out/beat9-web-dump.txt` | Profile path (must still be `…/grok_anki_web`) |
| `out/beat9-export/` | AUTO md+json |

## Desktop prove (Forge on DESKTOP-L6JF65U) — FILL LATER

Profile: `PA School` (same as Beat 6–8 unless noted). Anki **dark** theme is the chart check.

| Check | PASS / FAIL | Notes |
|---|---|---|
| Add-on manager version **0.9.0-beat9** | | |
| Drag report dock to ≤ ~25% of main window (not stuck at 200) | | dump `dock_pct` / `narrow_pct` |
| Drag Grok pane to the same narrow width | | |
| One timestamp: dock title `Grok Tutor report · HH:MM:SS` — **no** in-panel duplicate | | |
| Primary buttons **Export** / **This deck** / **Collection** | | |
| **Grok** (not Open Grok); secondary; opens/focuses embed | | |
| **Refresh** secondary/small | | |
| **Put back** only when floating | | |
| No Lesson button | | |
| Dark charts: filled bar readable (blue/accent), empty track `#3a3a3a`/`#555`, **no** white/`#eeeeee` bars | | Collection + This deck |
| Collection header “Sampled up to 1500 cards (hardest first)…” | | |
| `grok_anki_web` still present; grok.com login survives restart | | **do not regress Beat 7 PASS** |
| Export still writes md+json; no query/fields | | |
| No collection writes; no card HTML off-box | | |

Copy AUTO artifacts into `out/` and tick the table.

## Ship.

| Item | Bot | Desktop still |
|---|---|---|
| Tests | 147 passed, 1 skipped | — |
| Version | 0.9.0-beat9 | confirm add-on manager |
| One timestamp (title only) | implemented + unit-tested + dump | live GUI |
| Min width 128 / reflow / ≤25% | AUTO 256/1280 = 20% | live drag on PA School |
| Dark-theme bars | unit-tested both palettes; Bot live light | **Anki dark** on Desktop |
| Toolbar Grok / primary Export·This deck·Collection | dump + screenshots | live |
| Collection cap 1500 + header copy | unit-tested + dump | live Med:: sample |
| Persistent profile path | **unchanged** (`grok_anki_web`) | confirm still signed-in |
| AUTO hooks | `GROK_ANKI_BEAT9_*` + NARROW width pct | run recipe; fill table above |
