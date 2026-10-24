# TRACKER

| Item | State |
|---|---|
| Repo | https://github.com/Mordcha/grok-anki |
| Notion project | https://app.notion.com/p/3dc9edbe455281649c89ebbabefc1d7b |
| **Chief brief** | https://app.notion.com/p/3dc9edbe4552817db47efc2723fe8c56 |
| Chief brief (repo) | docs/CHIEF_BRIEF.md |
| Tutor Runs | https://app.notion.com/p/7c7413fdb42547aa88094fa7859acc3c |
| Run log | https://app.notion.com/p/3d99edbe455281b7b61bc518fef2edaa |
| This ship | https://app.notion.com/p/3dc9edbe45528133b343e6d0319250d1 |
| Group name | **Chief assigns** |
| PStack | Forge default on code; Deck only for technical verification; Chief does not run it |
| v1 | analysis + report only |
| Lessons / OE | Lesson *prompt* landed Beat 9b (not card generation). OE still phase 2 |
| **Spike 1** | **Landed in-repo** (2026-09-17). `addon/` Tools toggle → `QWebEngineView` → https://grok.com. Linux Anki 26.09.2: import + load **PASS**; live throwaway GUI dock **PASS** (`out/spike1-gui-proof.png`). Windows not run. Gate: `out/spike1-qwebengine.md`. Not the analysis engine. |
| **Spike 2** | **Schema + live recount** (2026-09-18). `docs/COLLECTION_SCHEMA.md`. Weakness unit = hierarchical allowlisted tags (`Med::` primary). Live AnkiConnect recount on Dallin-Laptop (164671 cards / 6070 decks). |
| **Spike 3** | **Landed** (2026-09-18). `aggregator/` read-only findCards counts. grouping_key per schema @8e640cb. Bot AC plumbing **PASS** (`deck:GrokTutor::_smoke`=2, `tag:grok-smoke`=2). **Laptop Med:: sample PASS** (Cardiovascular=1232 @2026-09-18); Desktop live closed in Beat 6. Gate: `out/spike3-aggregator.md`. |
| **Beat 2** | **Landed in-repo** (2026-09-18). Add-on report dock: allowlisted `mw.col` clusters + strengths/weaknesses. Spike 1 Grok pane stays a separate Tools toggle. Bot smoke prove target: `GrokTutor::_smoke` / `tag:grok-smoke`. Gate: `out/beat2-report.md`. |
| **Beat 3** | **Landed in-repo** (2026-09-18). “Open in Grok.com” from Grok Tutor report dock. Sanitizer → allowlisted aggregates only. Prefill `https://grok.com/?q=`. Embed into Spike 1 pane first; external URL / clipboard fallback. Gate: `out/beat3-open-grok.md`. |
| **Beat 4** | **Landed in-repo** (2026-09-18). Report polish: composite cluster score (ease/lapses/ivl/due_load/overdue/reps), quiet dock (no Sample counts / query= / n=sampled/count). Gate: `out/beat4-report-polish.md`. |
| **Beat 5** | **Landed in-repo** (2026-09-18). Report file export: dock **Export** writes quiet md+json (labels + scheduling aggregates only). No QFileDialog; default `$ANKI_BASE/grok-anki-exports/` (else `~/Documents/GrokTutor/`). Dock tiers proof: `out/beat5-dock-proof.png`. Gate: `out/beat5-report-export.md`. |
| **Beat 6** | **Prove Ship** (2026-09-18). Desktop DESKTOP-L6JF65U live install + Open-in-Grok **PATH_EMBED**. Real Med:: dock weak/watch. Gate: `out/beat6-desktop-live.md`. Prove-only (no code patch). |
| **Beat 7** | **Landed in-repo** (2026-09-18). Desktop UX + richer report. Put back, tooltips, Open Grok, refresh cue, export reveals folder, persistent WebEngine profile, This deck vs Library sample, local HTML+charts. Bot tests PASS. Desktop prove later on DESKTOP-L6JF65U. Gate: `out/beat7-ux-report.md`. |
| **Beat 8** | **Landed in-repo** (2026-09-18). Desktop UX polish. Narrow docks (~200px), Tools → **Grok Tutor** submenu, dock left/right prefs (`grok_anki_prefs.json`), title-bar Close/Float tooltips, quiet status (no yellow flash), **Collection** (whole-collection sample) + This deck **subdecks**. Persistent `grok_anki_web` unchanged (owner PASS — do not regress). Gate: `out/beat8-ux.md`. |
| **Beat 9** | **Landed in-repo** (2026-09-18). Desktop UX fixes. One timestamp (dock title only). `DOCK_MIN_WIDTH=128` + reflow so docks drag to ≤ ~25% (Bot AUTO 256/1280 = 20%). Dark-theme charts (no `#eeeeee`/white bars). Toolbar: primary Export / This deck / Collection; **Grok** (not Open Grok) secondary; Refresh small; Put back when floating. No Lesson button. Collection header copy + `COLLECTION_CARD_CAP` 800→1500. `grok_anki_web` unchanged. Gate: `out/beat9-ux.md`. |
| **Beat 9b** | **Landed in-repo** (2026-09-18). Lesson unlock: toolbar **Lesson** (primary row with Export / This deck / Collection). Prompt to grok.com via PATH_EMBED; no Anki card generation. Privacy mode B (owner yes): sanitized weak/watch fronts on Lesson press only; Grok stays aggregates-only. Caps 100/200. `addon/lesson.py`. `grok_anki_web` unchanged. Gate: `out/beat9b-lesson.md`. `human_version` 0.10.0-beat9b. |
| **Beat 10** | **Landed in-repo** (2026-09-19). Lesson 414 fix: **PATH_CLIPBOARD_BARE** (copy + bare grok.com, never long `?q=`). In-panel Lesson + Export Lesson PDF. Leaf deck labels. Anki-stats-style card mix / future-due / optional FSRS. Gate: `out/beat10-lesson-stats.md`. `human_version` 0.11.0-beat10. |
| **Beat 11** | **Landed in-repo** (2026-09-19). Top-level **Grok Tutor** menubar (after Help). Inline-SVG Card mix + Future due (PNG data-URI for QTextBrowser); legend, no in-segment text. cluster→tags/subdecks; prefix strip; alert badges; wrap + subdeck dedupe. Gate: `out/beat11-visual.md`. `human_version` 0.12.0-beat11. |
| **Beat 12** | **Landed in-repo** (2026-09-20). Stack A **Chart.js** (vendored 4.4.8 MIT) in a Tutor QWebEngineView. Pie + FSRS stability/retrievability/difficulty. PDF via `printToPdf`. Menubar `&Grok Tutor`. Subdecks/Weaknesses dedupe. Report profile `grok_anki_report`; `grok_anki_web` unchanged. Gate: `out/beat12-graphs.md`. `human_version` 0.13.0-beat12. |
| **Beat 13c** | **Building** → Bot green then ONE Desktop prove. |
| **Beat 13b** | **Ship** (2026-09-20). Menubar/jump/pie-legend/H2/D-S/Collection/tag-jump + `MENU_SEPARATOR` import. Desktop prove green @25ed7be (`out/beat13b-desktop-prove.md`, dump+dock PNG). Notion: https://app.notion.com/p/3e19edbe455281d58642cf1cbae9f0cf. `0.14.1-beat13b`. |
| **Beat 13** | **Landed in-repo** (2026-09-20). 14 Notion items: Chart.js leftover three + card size, one tree, jump+history, graphs at top, teal This deck/Collection `#2d5a52`, tabify Report\|Grok, Lesson `?mode=auto` with `PATH_CLIPBOARD_BARE`. Desktop prove **Ship** @8d39e88. Gate: `out/beat13-ux.md`. Research: `out/beat13-research.md`. `human_version` 0.14.0-beat13. |
| Spike 4 | not this beat |
| Last change | 2026-09-20 Beat 13c FIX PASS building (`0.14.2-beat13c`) |
| **Beat 13i** | **Landed in-repo, unproven on real Anki** (2026-10-24). Flat tags N5–N1 show in Collection and This deck. The old single grouping key (longest allowlisted `::` tag, or subdeck path) dropped them; nothing was cached. Gate: `out/beat13i-gate.md`. `human_version` 0.14.8-beat13i. Proof waits on a Desktop/Laptop click-through. |
