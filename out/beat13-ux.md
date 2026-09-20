# Beat 13 gate — Tutor UX (14 Notion items)

Date: 2026-09-20
Repo: Mordcha/grok-anki
Code: `addon/` (package `grok_anki_spike1`, human_version **0.14.0-beat13**)
Meter: SuperGrok
Host: Bot unit tests. Desktop live prove still DESKTOP-L6JF65U (Forge).

Owner lock: `out/beat13-owner-lock.md`. Research: `out/beat13-research.md` (14 items vs Beat 12 codebase; locked defaults, no Chief round-trip). Prior Ship: Beat 12 @dbabe08.

Locks held: No note/field collection writes. No `.ankiaddon`. No OE. Lesson **`PATH_CLIPBOARD_BARE`** (clipboard is the guarantee; `?mode=auto` is extra). Grok pane profile **`grok_anki_web`** unchanged. Report profile **`grok_anki_report`**. Chart.js pie + FSRS canvas ids unchanged. Color lock This deck + Collection fill **`#2d5a52`**.

## Research pointer

Follow `out/beat13-research.md` exactly. Beat 12 four Ship graphs (pie + FSRS stability / retrievability / difficulty) stay Chart.js canvases (`grok-chart-pie` / `grok-chart-stability` / `grok-chart-retrievability` / `grok-chart-difficulty`). Leftover Beat 11 SVG/PNG bars are what items 1/4 replace or constrain.

## What landed (14)

| # | Ask | Code |
|---|---|---|
| 1 | Fixed-size Chart.js cards (dock + PDF) | `.grok-chart-card` / `.grok-hist-wrap` max-width 420px dock, 480 print; pie 180×180; `body.grok-report` max-width 800px; `_CHART_BOOT` `animation: false` |
| 2 | One expandable tree | `<section class="grok-tree">` + native `<details>`. No Subdecks / Strengths / Weaknesses H2. No `(listed under Subdecks)`. `combined_cluster` rollup. Collection = flat list weak→watch→strong |
| 3 | Jump ↗️ + back/forward | `grok-anki:jump?deck=…` + `acceptNavigationRequest`; `nav_history.py`; ← → on Report title row and Grok chrome (`grok_anki_nav_back` / `grok_anki_nav_forward`) |
| 4 | Unify leftover three → Chart.js | Tier mix doughnut `#grok-chart-tier`; Future due bar `#grok-chart-future` (always emitted, zero buckets OK); Due soon horizontal `#grok-chart-due-soon` |
| 5 | Graphs at TOP | `format_report_html`: header → Chart.js cards → tree → Lesson |
| 6 | This deck H2 leaf + muted sub | `<h2 class="grok-deck-title">` leaf; `<p class="grok-deck-sub"><i>(includes subdecks)</i></p>` when `BREAKDOWN_SUBDECK` |
| 7 | Anki-dark short scrollbar | `report.css` 8px track `#2c2c2c` / thumb `#5a5a5a`; QTextBrowser `TEXT_SCROLL_QSS` |
| 8 | Due soon ≤10 soonest first | `due_soon_top(clusters, limit=10)` by overdue / today / due_load / week |
| 9 | Collapse row (badge + D/S; 1–3 cols) | `<summary class="grok-summary">` name + badge + D/S; `.grok-tree-grid` 1/2/3 cols |
| 10 | Export save-as; remember dir | Interactive `QFileDialog.getSaveFileName`; `last_export_dir` merged in `grok_anki_prefs.json`. AUTO env skips dialog |
| 11 | Lesson Auto + focus + paste | `https://grok.com/?mode=auto` (27 chars); still **no `?q=`** with fronts; `PATH_CLIPBOARD_BARE`; enlarge/focus Grok tab; best-effort paste JS on Grok page only |
| 12 | Report\|Grok tabs at TOP | `tabifyDockWidget` + `TabPosition.North`; tab titles **Report** / **Grok**; refresh time in HTML (`grok-refresh`); tips **Undock** / **Close panel** |
| 13 | Color `#2d5a52` | `MODE_BUTTON_QSS` on This deck + Collection only |
| 14 | Menubar alpha + This deck last | Collection, Export, Lesson, Report, Grok pane, Dock L/R, divider, **This deck**. `&Grok Tutor` mnemonic kept |

## Beat 12 surfaces that must not regress

| Surface | Rule | This beat |
|---|---|---|
| Pie + 3 FSRS canvas ids | Keep `grok-chart-pie` etc. | **unchanged** |
| Chart.js 4.4.8 vendored | no CDN | **unchanged** |
| PDF `printToPdf` ~800px | cards inside, not full-bleed | CSS card max-width |
| `grok_anki_web` | Grok pane only | **unchanged** |
| Lesson `PATH_CLIPBOARD_BARE` | never `?q=` with fronts | **unchanged**; URL may be `?mode=auto` |
| Menubar `&Grok Tutor` | access key G | **unchanged** |
| No note/field writes | jump `decks.select` is curDeck only | documented |

## Bot result

| Check | Result |
|---|---|
| Unit tests | **PASS** 200 (1 skipped: live AnkiConnect smoke) |
| Version | **0.14.0-beat13** |
| Future-due canvas always (`id="grok-chart-future"`) | **PASS** |
| Graphs before tree | **PASS** |
| No Strengths/Weaknesses H2 / no `(listed under Subdecks)` | **PASS** |
| Jump `grok-anki:jump` | **PASS** |
| Lesson URL no `?q=`; `?mode=auto` allowed | **PASS** |
| Prefs merge `last_export_dir` | **PASS** |
| `nav_history` stack | **PASS** |
| `PATH_CLIPBOARD_BARE` | **unchanged** (clipboard still primary) |
| Pie / FSRS canvas ids | **unchanged** |
| `grok_anki_web` | **unchanged** |
| Collection writes (notes/fields) | none |

```sh
.venv/bin/python -m pytest tests/ -q
```

## Desktop prove (Forge on DESKTOP-L6JF65U)

Done — see Ship section below. AUTO:

```sh
GROK_ANKI_BEAT13_AUTO=1 \
GROK_ANKI_BEAT13_DUMP=out/beat13-dump.txt \
GROK_ANKI_BEAT13_PROOF=out/beat13-dock-proof.png \
GROK_ANKI_BEAT13_EXPORT_DIR=out/beat13-export \
anki -b "$ANKI_BASE"
```

Expect: tabify Report\|Grok North; teal This deck + Collection; graphs then tree; jump ↗️; Lesson `?mode=auto` + clipboard; PDF cards not full-bleed.

## Ship (Bot). Desktop prove pending Forge.

## Desktop prove (DESKTOP-L6JF65U) — Ship

Date: 2026-09-20 (MDT)
Commit: **8d39e88** (nav_back hotfix @a000f1f + AUTO flag @1392e8c+)
Version: **0.14.0-beat13**

| Check | Result |
|---|---|
| UnboundLocalError nav_back | **GONE** — `btn_back`/`btn_fwd` locals; nav buttons in dump |
| Dock proof | `out/beat13-dock-proof.png` (from Documents/GrokTutor/beat13-prove) |
| Dump | `out/beat13-dump.txt` — chartjs 4.4.8, printToPdf, menubar Grok Tutor |
| PDF export | printToPdf present under beat13-prove/export/ |
| Pie/FSRS graph crops | present (beat12-*.png names from shared dump helper) |
| No collection note writes | held |

Launch notes: Windows Anki launcher drops env on single-instance; prove uses `%APPDATA%\Anki2\grok_anki_beat13_auto.flag` + `cmd /c` bat only (never ShellExecute on `&`-chained paths).
