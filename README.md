# Grok tutor in Anki

Private desktop Anki add-on (planned). Local-first performance analysis and report. Optional Grok button with a sanitized prompt (embed pane).

**This is not Keel.** Keel owns collection hygiene. This repo owns the tutor.

**Chief** chairs. **Deck** owns collection schema. **Forge** owns this repo. **Rounds** owns later medical sources. Group name: Chief assigns.

## Links

- Repo: this
- PARA Project: https://app.notion.com/p/3dc9edbe455281649c89ebbabefc1d7b
- Chief brief (Notion): https://app.notion.com/p/3dc9edbe4552817db47efc2723fe8c56
- Chief brief (repo): docs/CHIEF_BRIEF.md
- Run log: https://app.notion.com/p/3d99edbe455281b7b61bc518fef2edaa
- This ship: https://app.notion.com/p/3dc9edbe45528133b343e6d0319250d1
- Grok Bot area: https://app.notion.com/p/3d19edbe4552802b84b4c572217501c3

## Status

Spike 1: toggleable QWebEngineView pane loading https://grok.com. Not the analysis engine.

Spike 3: read-only `aggregator/` matches Anki Browser queries on an allowlisted sample. Bot AnkiConnect plumbing verified. Desktop Browser sample deferred (DESKTOP offline). See `out/spike3-aggregator.md`.

Beat 2: add-on report dock (native Qt, not grok.com) from allowlisted `mw.col` queries. Spike 1 Grok pane is a separate Tools toggle. See `out/beat2-report.md`. Beat 4 quieted the dock.

Beat 3: Open Grok (embed pane; renamed from Open in Grok.com in Beat 7) builds a sanitized prompt (labels + rates only) and loads `https://grok.com/?q=` into the existing Grok pane when WebEngine works; otherwise external URL or clipboard. See `out/beat3-open-grok.md`.

Beat 4: report polish. Strengths / Weaknesses lines are label + human scheduling stats + tier. Composite score uses ease, lapses, interval, due load, overdue fraction, reps. Sample counts stay hidden unless `GROK_ANKI_SHOW_SAMPLES=1`. See `out/beat4-report-polish.md`.

Beat 6: Desktop live install + Windows Open-in-Grok **PATH_EMBED**. See `out/beat6-desktop-live.md`.

Beat 5: **Export** on the report dock writes the same quiet report to a local markdown + JSON file. Private; no file dialog (tooltip with path). Default `$ANKI_BASE/grok-anki-exports/`. See `out/beat5-report-export.md`.

Beat 7: Desktop UX + richer report. **Put back** when floating; tooltips; **Open Grok**; refresh timestamp; Export opens the folder; persistent grok.com profile; Library sample vs **This deck**; local HTML + charts. See `out/beat7-ux-report.md`.

Beat 8: Desktop UX polish. Narrow docks; Tools → **Grok Tutor** submenu; dock left/right prefs; quiet status (no yellow flash); **Collection** (whole collection) + This deck **subdecks**. Persistent `grok_anki_web` unchanged. See `out/beat8-ux.md`.

Beat 9: Desktop UX fixes. One timestamp (dock title only). Docks drag to ≤ ~25% (`DOCK_MIN_WIDTH=128` + reflow). Dark-theme charts. Toolbar: **Export** / **This deck** / **Collection** primary; **Grok** secondary. Collection sample copy + cap 1500. See `out/beat9-ux.md`.

Beat 9b: **Lesson** button (prompt to grok.com, not card generation). Privacy mode B: sanitized weak/watch fronts on Lesson press only. **Grok** stays aggregates-only. Caps 100/200. Persistent `grok_anki_web` unchanged. See `out/beat9b-lesson.md`.

Beat 10: Lesson 414 fix — copy prompt + bare `https://grok.com` (**PATH_CLIPBOARD_BARE**), in-panel Lesson + PDF export. Leaf deck labels. Anki-stats-style charts. See `out/beat10-lesson-stats.md`.

Beat 11: **Grok Tutor** on the Anki menubar (after Help, not under Tools). Report charts are **inline SVG** (Card mix + Future due) with a legend; no labels inside bar segments. Tag prefix strip, alert-style Strong/Watch/Weak badges, subdeck dedupe. See `out/beat11-visual.md`.

Beat 12: Chart.js (vendored, no CDN) pie + FSRS histograms in a Tutor QWebEngineView; PDF export of the same HTML. CSS/SVG bars are not Ship for those four graphs. See `out/beat12-graphs.md`.

Beat 13: Tutor UX (14 Notion items). One expandable tree, graphs at top, leftover three → Chart.js, jump ↗️ + deck history, tabify Report|Grok, teal This deck/Collection `#2d5a52`, Lesson `?mode=auto` (clipboard still primary). See `out/beat13-ux.md`.

## Layout

```
addon/                  Anki add-on (symlink this folder)
  grok_pane.py          Spike 1 QWebEngineView → grok.com (persistent profile)
  local_agg.py          in-process allowlisted + this-deck clusters
  sanitizer.py          aggregates-only grok.com prompt (Grok button)
  lesson.py             Lesson prompt: capped sanitized weak/watch fronts
  lesson_pdf.py         Lesson PDF (Qt print-to-PDF / Helvetica fallback)
  open_grok.py          embed / external URL / clipboard / PATH_CLIPBOARD_BARE
  report_panel.py       menubar Grok Tutor → Report + Grok + Export + Lesson
  report_html.py        local report HTML + Chart.js canvases (pie / FSRS / leftover three)
  graphs.py             backend.graphs payload + CardRow fallback
  report_pdf.py         QWebEnginePage.printToPdf of the chart HTML
  export_report.py      PDF primary + markdown/JSON sidecars (save-as dialog)
  nav_history.py        deck back/forward stack (jump / This deck / Grok chrome)
  web/                  vendored Chart.js 4.4.8 (MIT)
  web_profile.py        Grok pane `grok_anki_web`; report `grok_anki_report`
  prefs.py              dock side + last_export_dir JSON (`grok_anki_prefs.json`)
  chrome.py             button labels / tooltips / menubar spec
  tutor_menu.py         top-level Grok Tutor QMenu (after Help)
  dock_chrome.py        min width, side, title-bar Close/Float tooltips
  put_back.py           floating dock re-attach control
  grouping.py / queries.py  vendored from aggregator/
aggregator/             Spike 3 read-only counts (AnkiConnect)
docs/CHIEF_BRIEF.md     locked brief + PStack rules
docs/COLLECTION_SCHEMA.md  Spike 2 grouping lock
out/spike1-qwebengine.md
out/spike3-aggregator.md
out/beat2-report.md
out/beat3-open-grok.md
out/beat4-report-polish.md
out/beat5-report-export.md
out/beat6-desktop-live.md
out/beat7-ux-report.md
out/beat8-ux.md
out/beat9-ux.md
out/beat9b-lesson.md
out/beat10-lesson-stats.md
out/beat11-visual.md
out/beat12-graphs.md
out/beat13-ux.md
TRACKER.md              live status + board URLs
```

No script writes to Anki. **Grok** sends aggregates only. **Lesson** (Beat 9b, owner-approved mode B) may send capped sanitized fronts on press only — never a silent collection upload.

## Spike 1 — install and toggle

Package id: `grok_anki_spike1`. Target: Anki 26 Qt6 (`aqt.qt`).

`$ANKI_BASE` is Anki’s data dir (`anki -b`, or env `ANKI_BASE`). Defaults:

- Linux: `~/.local/share/Anki2`
- Windows: `%APPDATA%\Anki2`

Symlink (Linux):

```sh
mkdir -p "$ANKI_BASE/addons21"
ln -snf /path/to/grok-anki/addon "$ANKI_BASE/addons21/grok_anki_spike1"
```

Windows copy or junction:

```bat
mkdir "%APPDATA%\Anki2\addons21\grok_anki_spike1"
xcopy /E /I C:\path\to\grok-anki\addon "%APPDATA%\Anki2\addons21\grok_anki_spike1"
```

Restart Anki. **Grok Tutor → Grok pane** (main menubar, after Help) shows or hides the dock. The dock loads `https://grok.com`. Click again to hide.

If `QWebEngineView` cannot import or start: menu still exists; Anki shows an 8s tooltip hard-block. There is no other embed. Gate notes: `out/spike1-qwebengine.md`.

Use a throwaway profile for later spikes. Do not point this at a live collection.

## Spike 3 — aggregator

Pure Python. stdlib + urllib. Counts only.

```sh
python3 -m venv .venv
.venv/bin/pip install pytest
.venv/bin/python -m pytest tests -q
.venv/bin/python -m aggregator.smoke          # Bot AC; skip-style PASS if down
.venv/bin/python -m aggregator.smoke --desktop  # DESKTOP host only
```

`grouping_key` = longest allowlisted hierarchical tag (`Med::`, `UG::`, `linguistics::`, `CNC::`), else deck root, else `untagged`. Never `cardsInfo` / note fields.

## Beat 2 — report

Same symlink as Spike 1. Restart Anki.

- **Grok Tutor → Report** (menubar after Help as of Beat 11; was Tools in Beat 2–10) — native dock: Strengths / Weaknesses (+ human labels, local charts). Primary **Export** / **This deck** / **Collection** / **Lesson**; secondary **Grok** + **Refresh**. Sampling caps internally; Sample counts hidden unless `GROK_ANKI_SHOW_SAMPLES=1`.
- **Grok Tutor → Grok pane** — still grok.com; independent. Report works if WebEngine fails.
- Reviewer: thin **Grok card** strip with deck, tag names, ease, interval, lapses (no field text).

Bot smoke expect (new cards): Strengths/Weaknesses show `(no review signal yet)`. With `GROK_ANKI_SHOW_SAMPLES=1`, plumbing lists GrokTutor smoke queries at count=2.

```sh
.venv/bin/python -m pytest tests -q
GROK_ANKI_BEAT2_AUTO=1 GROK_ANKI_BEAT2_DUMP=out/beat2-dump.txt anki -b "$ANKI_BASE"
```

## Beat 3 — Open Grok (was Open in Grok.com)

Same report dock. **Grok** (Beat 9; was Open Grok) loads the sanitized prompt in the Grok pane (embed; not the system browser). Prompt is labels + n/dueish/ease/lapses/ivl only; HTML-ish strings are refused. Prefill URL is documented `https://grok.com/?q=` (`?prompt=` is a no-op and is not used).

Tries the existing Grok pane first (`PATH_EMBED`), then the system browser (`PATH_EXTERNAL_URL`), then clipboard + tooltip “prompt copied — paste in Grok” (`PATH_CLIPBOARD`). Report stays local. Grok pane stays a separate dock.

```sh
GROK_ANKI_BEAT3_AUTO=1 GROK_ANKI_BEAT3_DUMP=out/beat3-prompt.txt anki -b "$ANKI_BASE"
```

Gate: `out/beat3-open-grok.md`. Bot prove this host: `PATH_EMBED`.

## Beat 4 — report polish

Same dock. Beat 4 shipped compact stats lines; Beat 7 replaced the dock with human labels (Average ease, Lapses, Interval, Due soon). No `query=`, no `n=sampled/count`, no Sample counts section (set `GROK_ANKI_SHOW_SAMPLES=1` to dump plumbing). Sampling still caps at 200 internally.

```sh
GROK_ANKI_BEAT4_AUTO=1 GROK_ANKI_BEAT2_DUMP=out/beat4-dump.txt anki -b "$ANKI_BASE"
```

Gate: `out/beat4-report-polish.md`.

## Beat 5 — report file export

Same dock. **Export** next to Refresh / Open Grok. Writes `grok-tutor-report-YYYYMMDD-HHMMSS.md` and `.json` (mkdir). No QFileDialog — fixed default + tooltip with path. After write, opens the folder (Windows Explorer `/select,`; Linux `xdg-open`).

Default dir: `$ANKI_BASE/grok-anki-exports/` (Anki `-b` / `mw.pm.base`), else `~/Documents/GrokTutor/`. AUTO overrides with `GROK_ANKI_BEAT5_EXPORT_DIR`. Markdown is the quiet Beat 4 report (headings). JSON is label + counts/rates + score + tier — no queries, no fields/HTML.

```sh
GROK_ANKI_BEAT5_AUTO=1 GROK_ANKI_BEAT5_EXPORT_DIR=out/beat5-export anki -b "$ANKI_BASE"
```

Gate: `out/beat5-report-export.md`. Dock tiers proof (throwaway Bot seed, prove-only): `out/beat5-dock-proof.png`.

## Beat 7 — Desktop UX + richer report

Same symlink. Restart Anki.

- Floating report or Grok pane: **Put back** (hidden while docked).
- Hover tooltips on every button.
- **Open Grok** loads the sanitized prompt in the Grok pane.
- **Refresh** always rebuilds and shows `Updated HH:MM:SS` (flash), even if the report did not change. Works on the deck overview.
- **Export** writes md+json then opens the folder.
- Grok pane sign-in persists in `$ANKI_BASE/grok_anki_web` (WebEngine profile only; no OE).
- Beat 7 **Library sample** is **Collection** in Beat 8 (whole-collection scan). **This deck** includes subdecks.
- Dock body is local HTML: Average ease / Lapses / Interval / Due soon + tier mix and due-soon bars. No chart CDN. Scores stay under the hood.

```sh
GROK_ANKI_BEAT7_AUTO=1 \
GROK_ANKI_BEAT7_DUMP=out/beat7-dump.txt \
GROK_ANKI_BEAT7_PROOF=out/beat7-dock-proof.png \
GROK_ANKI_BEAT7_WEB_DUMP=out/beat7-web-dump.txt \
GROK_ANKI_BEAT7_EXPORT_DIR=out/beat7-export \
anki -b "$ANKI_BASE"
```

Gate: `out/beat7-ux-report.md`. Desktop live prove is on DESKTOP-L6JF65U (Forge).

## Beat 8 — Desktop UX polish

Same symlink. Restart Anki. Version `0.8.0-beat8`.

- Docks: `setMinimumWidth(200)` on report + Grok pane so the user can drag to ≤ ~25% of a typical main window (Beat 7 was 320/360).
- **Tools → Grok Tutor** one submenu (Beat 11 moves this to the main menubar after Help): Report, Grok pane, This deck, Dock left, Dock right. No sibling top-level Tools entries.
- Dock side Left/Right persists in `$ANKI_BASE/grok_anki_prefs.json` (default **right**). Not inside `grok_anki_web`.
- Title-bar Close + Float/undock: short Qt tooltips on `qt_dockwidget_closebutton` / `qt_dockwidget_floatbutton` while docked. Native floating title bars are OS-drawn (see gate).
- Refresh cue is quiet: `Grok Tutor report · HH:MM:SS` in the dock title / status. **No yellow flash.**
- **Collection** (was Library sample): whole-collection scheduling sample. Med:: schema grouping when those tags exist; else deck/subdeck path. Caps: `CARD_CAP=200`, `PER_CLUSTER_CAP=80`, `COLLECTION_CARD_CAP=800`, `CLUSTER_CAP=40`. Not a Browser field dump.
- **This deck** includes subdecks (`deck:"Name"` / `deck:"Name::*"` / child tree). Breakdown by subdeck path when children exist (`<details>` in HTML).
- Persistent grok.com profile stays `$ANKI_BASE/grok_anki_web` (Beat 7 owner PASS — do not regress).

```sh
GROK_ANKI_BEAT8_AUTO=1 \
GROK_ANKI_BEAT8_DUMP=out/beat8-dump.txt \
GROK_ANKI_BEAT8_PROOF=out/beat8-dock-proof.png \
GROK_ANKI_BEAT8_WEB_DUMP=out/beat8-web-dump.txt \
GROK_ANKI_BEAT8_EXPORT_DIR=out/beat8-export \
anki -b "$ANKI_BASE"
```

Gate: `out/beat8-ux.md`. Desktop live prove is on DESKTOP-L6JF65U (Forge).

## Beat 9 — Desktop UX fixes

Same symlink. Restart Anki. Version `0.9.0-beat9`.

- One timestamp: dock title `Grok Tutor report · HH:MM:SS` only (no in-panel duplicate).
- Docks: `setMinimumWidth(128)` plus inner reflow so the user can drag report + Grok pane to ≤ ~25% of the main window (Beat 8 min 200 still forced a wide content hint).
- Charts: theme-aware bars (dark fill `#5c9ce6` / empty `#3a3a3a`; light fill `#1565c0` / empty `#555`). No white / `#eeeeee` bars.
- Toolbar: primary **Export**, **This deck**, **Collection**. **Grok** (renamed from Open Grok) is secondary and opens/focuses the embed pane. **Refresh** is small. **Put back** when floating. Beat 9b adds **Lesson** on the primary row.
- Collection header states the sample cap in plain English. `COLLECTION_CARD_CAP=1500`.

```sh
GROK_ANKI_BEAT9_AUTO=1 \
GROK_ANKI_BEAT9_NARROW=1 \
GROK_ANKI_BEAT9_DUMP=out/beat9-dump.txt \
GROK_ANKI_BEAT9_PROOF=out/beat9-dock-proof.png \
GROK_ANKI_BEAT9_WEB_DUMP=out/beat9-web-dump.txt \
GROK_ANKI_BEAT9_EXPORT_DIR=out/beat9-export \
anki -b "$ANKI_BASE"
```

Gate: `out/beat9-ux.md`. Desktop live prove is on DESKTOP-L6JF65U (Forge).

## Beat 9b — Lesson unlock

Same symlink. Restart Anki. Version `0.10.0-beat9b`.

- Primary toolbar: **Export** / **This deck** / **Collection** / **Lesson**. **Grok** stays secondary and still sends **aggregates only** (no card text).
- **Lesson** builds a generic study-lesson prompt for the **current report mode** (This deck or Collection) and opens it with the existing grok.com path (`PATH_EMBED` first).
- Not Anki card generation. Grok is instructed not to copy fronts as an answer key.
- Privacy mode B (Lesson press only): fronts from clusters with tier **weak** or **watch**; weakest-first; pool ≤300 → ≤100 fronts, pool >300 → ≤200. HTML/media stripped. `card.question()` preferred (else note field 0). Never `notesInfo`. Log `lesson_pool=N lesson_sent=M cap=K`.
- Tooltip after press: `Lesson: sending N fronts`.

```sh
GROK_ANKI_BEAT9B_AUTO=1 \
GROK_ANKI_BEAT9B_DUMP=out/beat9b-dump.txt \
GROK_ANKI_BEAT9B_WEB_DUMP=out/beat9b-web-dump.txt \
GROK_ANKI_BEAT9B_PROOF=out/beat9b-dock-proof.png \
anki -b "$ANKI_BASE"
```

Gate: `out/beat9b-lesson.md`. Desktop live prove is on DESKTOP-L6JF65U (Forge).

## Beat 10 — Lesson 414 + leaf labels + stats

Same symlink. Restart Anki. Version `0.11.0-beat10`.

- **Lesson** copies the prompt and loads **bare** `https://grok.com` in the Grok pane (`PATH_CLIPBOARD_BARE`). Never `?q=` with fronts (HTTP 414). Tooltip: paste Lesson (Ctrl+V). JS inject skipped.
- Same press renders a **Lesson** section in the Tutor panel and writes a Lesson PDF next to report exports.
- Privacy mode B unchanged. **Grok** still aggregates-only (short `?q=` OK).
- Deck-path / `::` trees show the **leaf** name only; `Med::` tags stay hierarchical.
- Report: strong/watch/weak strip, card mix, future-due bars, optional FSRS difficulty/stability/retrievability (read-only card fields).

```sh
GROK_ANKI_BEAT10_AUTO=1 \
GROK_ANKI_BEAT10_DUMP=out/beat10-dump.txt \
GROK_ANKI_BEAT10_WEB_DUMP=out/beat10-web-dump.txt \
GROK_ANKI_BEAT10_PROOF=out/beat10-dock-proof.png \
GROK_ANKI_BEAT10_EXPORT_DIR=out/beat10-export \
anki -b "$ANKI_BASE"
```

Gate: `out/beat10-lesson-stats.md`. Desktop live prove is on DESKTOP-L6JF65U (Forge).

## Beat 11 — menubar + visual report

Same symlink. Restart Anki. Version `0.12.0-beat11`.

- **Grok Tutor** is a top-level menu (after Help), not nested under Tools. Same actions: Report / Grok pane / This deck / Dock left / Dock right.
- Card mix + Future due are **inline SVG** (renderer `inline-svg`) with a PNG data-URI twin so QTextBrowser paints them. Legend under the bar (color · name · count). No text inside segments.
- Grouping copy says **tags** / **subdecks** / **decks**, not cluster. Shared `Med::Endeavor::` heads are stripped; `Med::TOP200` stays.
- Strong / Watch / Weak are alert chips; badge wraps under the title in a narrow dock.
- Subdeck blocks that only restate the parent leaf are omitted.

```sh
GROK_ANKI_BEAT11_AUTO=1 \
GROK_ANKI_BEAT11_DUMP=out/beat11-dump.txt \
GROK_ANKI_BEAT11_WEB_DUMP=out/beat11-web-dump.txt \
GROK_ANKI_BEAT11_PROOF=out/beat11-dock-proof.png \
GROK_ANKI_BEAT11_EXPORT_DIR=out/beat11-export \
anki -b "$ANKI_BASE"
```

Gate: `out/beat11-visual.md`. Desktop live prove is on DESKTOP-L6JF65U (Forge).

## Beat 12 — Chart.js graphs + PDF

Same symlink. Restart Anki. Version `0.13.0-beat12`.

- Tutor report is a **QWebEngineView** (not QTextBrowser) so Chart.js can paint. Profile directory `$ANKI_BASE/grok_anki_report` — **not** `grok_anki_web`.
- Ship graphs: Card counts **pie** (New/Learn/Relearn/Young/Mature/Suspended/Buried); FSRS **stability**, **retrievability**, **difficulty** histograms with dark axes and gradient-style bins. Data: `col._backend.graphs(search, days=365)` when present, else local aggregates.
- **Export** writes a **PDF** of that HTML (`printToPdf`, ~800px). Markdown + JSON remain sidecars.
- Menubar title is `&Grok Tutor` so **G** is the access key (underline).
- Subdecks vs Weaknesses: identical leaf rows are not listed twice.
- CSS/SVG table bars from Beat 11 are leftover only (tier mix / future due). They are not the Ship renderer.

```sh
GROK_ANKI_BEAT12_AUTO=1 \
GROK_ANKI_BEAT12_DUMP=out/beat12-dump.txt \
GROK_ANKI_BEAT12_PROOF=out/beat12-dock-proof.png \
GROK_ANKI_BEAT12_GRAPH_DIR=out \
GROK_ANKI_BEAT12_EXPORT_DIR=out/beat12-export \
anki -b "$ANKI_BASE"
```

Gate: `out/beat12-graphs.md`. Desktop live prove is on DESKTOP-L6JF65U (Forge).

## Beat 13 — Tutor UX (14 items)

Same symlink. Restart Anki. Version `0.14.0-beat13`.

- Graphs (pie, FSRS, tier mix, future due, due soon) sit **above** one expandable tree. No Strengths/Weaknesses H2. Jump ↗️ selects that deck. Back/forward on Report and Grok chrome.
- Chart.js cards stay card-sized (not full-bleed). Future-due canvas is always emitted.
- **This deck** H2 is the leaf name; muted *(includes subdecks)* under it. This deck + Collection buttons fill `#2d5a52`.
- Report and Grok docks are **tabified at the top** (titles Report / Grok). Refresh time is inside the HTML.
- **Export** asks where to save each time (remembers the folder). AUTO env skips the dialog.
- **Lesson** still copies the prompt (`PATH_CLIPBOARD_BARE`) and never puts fronts in `?q=`. URL is `https://grok.com/?mode=auto`.
- Menubar: Collection, Export, Lesson, Report, then Grok pane / Dock left / Dock right, divider, This deck last. `&Grok Tutor` mnemonic unchanged.
- `grok_anki_web` path unchanged. Pie / FSRS canvas ids unchanged.

```sh
GROK_ANKI_BEAT13_AUTO=1 \
GROK_ANKI_BEAT13_DUMP=out/beat13-dump.txt \
GROK_ANKI_BEAT13_PROOF=out/beat13-dock-proof.png \
GROK_ANKI_BEAT13_EXPORT_DIR=out/beat13-export \
anki -b "$ANKI_BASE"
```

Gate: `out/beat13-ux.md`. Research: `out/beat13-research.md`. Desktop live prove is on DESKTOP-L6JF65U (Forge).

## Rules

- PStack / poteto-mode: movers only. Chief assigns; Chief does not run it.
- Forge: default on coding beats.
- Deck: PStack only for technical verification.
- Rounds: almost never PStack.
- Do not apply collection writes from this project in v1.
