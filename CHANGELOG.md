# Changelog

## 2026-09-20 (13c)

- Beat 13c FIX PASS: pie dock legend muted `#c0c0c0` + labels without counts (PDF HTML legend keeps counts); D/S `D9.4  S0.1d`; export skips Explorer reveal by default; nav ←→ bordered larger hit; no Report refresh on dock visibility/refocus; primary Export/This deck/Collection/Lesson fixed max-width centered. `0.14.2-beat13c`. Gate: `out/beat13c-fix.md`.

## 2026-09-20 (13b)

- Hotfix: import `MENU_SEPARATOR` in `tutor_menu` (owner Add-on Startup Failed NameError).

- Beat 13b FIX PASS: menubar toggles→divider→alpha; deck jump opens overview; pie legend counts for PDF; graph H2s; Subdecks/Tags header + D/S key + spaced D/S; Collection→deckBrowser; tag jump→Browser. `0.14.1-beat13b`. Gate: `out/beat13b-fix.md`.

## 2026-09-20

- Beat 13: Tutor UX — all **14** Notion items. Chart.js leftover three (tier mix / future due / due soon) + fixed-size cards; graphs at top; one expandable tree (no Strengths/Weaknesses H2, no “(listed under Subdecks)”); jump ↗️ `grok-anki:jump` + `nav_history` back/forward; This deck H2 leaf + muted *(includes subdecks)*; Anki-dark short scrollbar; due soon ≤10 soonest-first; collapsed rows (badge + D/S, 1–3 cols); Export `QFileDialog` each time + `last_export_dir` merge (AUTO skips dialog); Lesson `https://grok.com/?mode=auto` with **`PATH_CLIPBOARD_BARE`** still primary (never `?q=` with fronts); tabify Report\|Grok North, tab title **Report**, tips Undock / Close panel; This deck + Collection fill `#2d5a52`; menubar Collection / Export / Lesson / Report (alpha), Grok pane / Dock L/R, divider, This deck last. `&Grok Tutor` mnemonic. Pie/FSRS canvas ids unchanged. `grok_anki_web` unchanged. Jump `decks.select` writes Anki `curDeck` only (same as clicking a deck). AUTO `GROK_ANKI_BEAT13_*`. No note/field writes. No OE. Gate: `out/beat13-ux.md`. Research: `out/beat13-research.md`. `human_version` 0.14.0-beat13.
- Hotfix: Report dock `UnboundLocalError` — widget locals no longer shadow `nav_back()`/`nav_forward()` (`btn_back`/`btn_fwd`). Regression `tests/test_nav_button_shadow.py`.

- Beat 12: Anki-grade **Chart.js** graphs in a Tutor **QWebEngineView** + **PDF** export of the same HTML. Vendored Chart.js **4.4.8** (MIT) under `addon/web/` — no CDN. Renderer `chartjs`. Ship: Card counts **pie**, FSRS **stability / retrievability / difficulty** histograms (dark axes, labels, RdYlGn bins). Data prefers `mw.col._backend.graphs(search=..., days=365)`; fallback is CardRow/cluster aggregates. CSS/SVG table bars are **not** Ship for those four (Beat 11 leftover only). Export primary = `QWebEnginePage.printToPdf` (~800px offscreen); md/json sidecar. Menubar access key **&Grok Tutor**. Subdecks vs Weaknesses leaf dedupe. Report profile `grok_anki_report` (does not clobber `grok_anki_web`). Lesson `PATH_CLIPBOARD_BARE` unchanged. AUTO `GROK_ANKI_BEAT12_*`. No collection writes. No OE. Gate: `out/beat12-graphs.md`. `human_version` 0.13.0-beat12.

## 2026-09-19

- Beat 11: **Grok Tutor** is a top-level Anki menubar menu (after Help, AnKing pattern) — not Tools. Report HTML: **inline SVG** stacked/vbar charts (Card mix + Future due) + PNG data-URI twin for QTextBrowser; legend under the bar (swatch · name · count); **no in-segment labels**. User-facing cluster → **tags** / **subdecks** / **decks**. Strip shared / `Med::Endeavor::` tag heads; keep `Med::TOP200`. Strong/Watch/Weak **alert badges** wrap under the title. No orphan `)`; `<wbr>` only at `::`. Subdeck rows that restate the parent leaf are omitted. Prior beats used CSS table bars — those are not charts. AUTO `GROK_ANKI_BEAT11_*`. `PATH_CLIPBOARD_BARE` unchanged. Persistent `grok_anki_web` unchanged. No collection writes. No OE. Gate: `out/beat11-visual.md`. `human_version` 0.12.0-beat11.

- Beat 10: Lesson 414 fix + leaf deck labels + Anki-stats-style report. **Lesson** no longer puts the prompt in `https://grok.com/?q=` (HTTP 414 with capped fronts). Path **`PATH_CLIPBOARD_BARE`**: copy full Lesson prompt, load bare `https://grok.com` in the existing QWebEngine pane, tooltip “paste Lesson (Ctrl+V)”. In-panel Lesson HTML from the same `build_lesson_prompt` content; **Export Lesson** PDF (Qt print-to-PDF, Helvetica fallback) in the report export dir. JS composer inject skipped (brittle DOM). Privacy B unchanged (weak/watch; 100/200 cap; fronts only on Lesson press). **Grok** still aggregates-only (`?q=` OK when small). Deck-path / `::` trees show **leaf** name only (`Takoboto Vocabulary N2 (almost there)`); `Med::` tag schemas stay hierarchical; full path is a muted `title=` tooltip. Charts: theme-aware tier mix, card mix (New/Learning/Young/Mature), future-due bars; optional FSRS difficulty/stability/retrievability when present on the card (read-only, no stats HTML scrape). AUTO `GROK_ANKI_BEAT10_*`. Persistent `grok_anki_web` unchanged. No collection writes. No OE. Gate: `out/beat10-lesson-stats.md`. `human_version` 0.11.0-beat10.

## 2026-09-18

- Beat 9b: Lesson unlock (prompt to grok.com, not Anki card generation). Toolbar primary **Export** / **This deck** / **Collection** / **Lesson**; **Grok** stays secondary aggregates-only embed (no card text). Lesson press builds a generic study-lesson prompt (do not copy fronts as an answer key) from the current report scope and opens it via existing `open_grok` **PATH_EMBED** first. Privacy mode B: sanitized fronts leave the box only on Lesson press — never Refresh / Export / Grok. Cards from clusters with tier **weak** or **watch** only; weakest-first; pool ≤300 → send ≤100 fronts, pool >300 → send ≤200. Per card: front / cloze text only (`card.question()` preferred, else note field 0); HTML/media stripped; no `notesInfo`, no full field dump, no tags dump beyond grouping label. Log `lesson_pool=N lesson_sent=M cap=K`. Module `addon/lesson.py`. AUTO `GROK_ANKI_BEAT9B_AUTO=1`. Persistent `grok_anki_web` unchanged. No collection writes. No OE. Gate: `out/beat9b-lesson.md`. `human_version` 0.10.0-beat9b.

- Beat 9: Desktop UX fixes. One timestamp (`Grok Tutor report · HH:MM:SS` on dock title only; in-panel status QLabel removed). Report + Grok pane `DOCK_MIN_WIDTH` **128** with inner reflow (QTextBrowser / WebEngine size hints, `width="100%"` tables) so the user can drag to ≤ ~25% (Bot AUTO 256/1280 = **20%**). Theme-aware `_h_bar` / `_stacked_bar` (dark fill `#5c9ce6`, empty `#3a3a3a`; light fill `#1565c0`, empty `#555`; never `#eeeeee` / white bars). Toolbar primary **Export** / **This deck** / **Collection**; **Grok** (was Open Grok) secondary, opens/focuses embed; **Refresh** small; **Put back** when floating. No Lesson button. Collection header: “Sampled up to N cards (hardest first) for speed — not every card in the collection.” `COLLECTION_CARD_CAP` 800→**1500**. Persistent `grok_anki_web` path unchanged. No collection writes. No OE. Gate: `out/beat9-ux.md`. `human_version` 0.9.0-beat9.

- Beat 8: Desktop UX polish. Report + Grok pane `setMinimumWidth` **200** (drag to ≤ ~25% of a typical window). Tools → one **Grok Tutor** submenu (Report, Grok pane, This deck, Dock left, Dock right). Dock side persists in `$ANKI_BASE/grok_anki_prefs.json` (default right; not inside `grok_anki_web`). Title-bar Close / Float tooltips via Qt dock features + `qt_dockwidget_*` buttons / event filter. Quiet status `Grok Tutor report · HH:MM:SS` (no yellow “Updated” flash). **Collection** replaces Library sample (whole-collection scheduling sample; Med:: schema else deck/subdeck path; CARD_CAP / PER_CLUSTER_CAP / COLLECTION_CARD_CAP / CLUSTER_CAP). **This deck** includes subdecks (`deck:"Name::*"` / child tree) with `<details>` breakdown. Persistent WebEngine profile path unchanged. No collection writes. No OE. Gate: `out/beat8-ux.md`. `human_version` 0.8.0-beat8.

- Beat 7: Desktop UX + richer report. Undocked **Put back**; tooltips on every button; **Open Grok** (embed, not browser); Refresh always shows **Updated HH:MM:SS**; Export opens Explorer / `xdg-open`; persistent `QWebEngineProfile` under `$ANKI_BASE/grok_anki_web`; **Library sample** vs **This deck** (`deck:"Name"` only); QTextBrowser HTML + local CSS bars (tier mix, due soon). No collection writes. No OE. Gate: `out/beat7-ux-report.md`. `human_version` 0.7.0-beat7.

- Beat 6: Desktop (DESKTOP-L6JF65U) private add-on install + live Med:: smoke. Open-in-Grok **PATH_EMBED** on Windows Anki (no code patch). Dock shows weak/watch on real clusters; Export md+json. Gate: `out/beat6-desktop-live.md`.

- Beat 5: local report file export. Dock **Export** writes timestamped `.md` + `.json` (quiet Strengths/Weaknesses; JSON = label/counts/rates/score/tier). No query/fields/HTML. No QFileDialog — default `$ANKI_BASE/grok-anki-exports/` else `~/Documents/GrokTutor/`. AUTO: `GROK_ANKI_BEAT5_EXPORT_DIR`. No collection writes. Not `.ankiaddon`.
- Gate: `out/beat5-report-export.md`. `human_version` 0.5.0-beat5.
- Dock tiers proof (throwaway Bot seed, prove-only, not schema SoT): `out/beat5-dock-proof.png` + `out/beat5-dock-dump.txt`. Strengths `strong`; Weaknesses `weak` + `watch`. No version bump.

- Beat 4: report polish. Composite `weakness_score` (lapses + ease gap + short ivl + due_load + overdue_frac + lapse density). Dock lines are label + human stats + tier; Sample counts hidden unless `GROK_ANKI_SHOW_SAMPLES=1`. CardRow reads `reps` and `due` (scheduling ints only). No collection writes. No export.
- Gate: `out/beat4-report-polish.md`. `human_version` 0.4.0-beat4.

- Beat 3: “Open in Grok.com” on the Grok Tutor report dock. `sanitizer.build_prompt` from cluster labels + n/dueish/ease/lapses/ivl only; refuses HTML-ish strings. Prefill URL is documented `https://grok.com/?q=` (not `?prompt=`). Tries existing QWebEngine Grok pane, then external URL, then clipboard. Report stays local. No collection writes.
- Gate: `out/beat3-open-grok.md`. `human_version` 0.3.0-beat3.

- Beat 2: `addon/` local report dock (Tools → Grok Tutor report). In-process `mw.col.find_cards` on allowlisted queries only, cap 200 for scheduling stats. Strengths/weaknesses from lapses/ease. Vendored `grouping.py` / `queries.py`. Reviewer strip: deck/tags/ease/ivl/lapses only.
- Spike 1 Grok pane remains a separate Tools toggle. Report does not use QWebEngineView.
- Gate: `out/beat2-report.md`. `human_version` 0.2.0-beat2.

- Spike 3 close: Laptop AnkiConnect allowlisted `tag:Med::Endeavor::Cardiovascular` count=1232 (Browser-equivalent). Gate updated.

- Spike 3: `aggregator/` read-only local counts. `grouping_key` per `docs/COLLECTION_SCHEMA.md` @8e640cb. AnkiConnectReader: `version` / `findCards` count / named `getDeckStats` only. No `cardsInfo` / `notesInfo`.
- Unit tests (fixtures). Live Bot smoke **PASS** (`GrokTutor::_smoke` / `grok-smoke` = 2). Desktop Browser sample **deferred**.
- Gate: `out/spike3-aggregator.md`.

## 2026-09-17

- Spike 1: `addon/` (`grok_anki_spike1`) — Tools menu toggles a `QDockWidget` with `QWebEngineView` loading https://grok.com.
- Import/construct failure → Anki tooltip hard-block. No other embed.
- Gate: `out/spike1-qwebengine.md` + `out/spike1-gui-proof.png`. Linux Anki 26.09.2 load + live throwaway dock **PASS**. Not aggregator / collection IO.

## 2026-09-15

- Private repo created.
- PARA Project + Chief brief + Tutor Runs + Run log entry filed.
- No add-on code.

## 2026-10-24 (13i)

- Beat 13i: Collection and This deck list flat tags such as N5, N4, N3, N2, and N1. The panel was keeping one key per card (longest allowlisted `::` tag, or the deck path when the deck has subdecks), so a short tag on the note never became a row. There is no saved tag list; each report reads `notes.tags` again. Charts and Lesson still use the single weakness key (no double-count, no card text). `grok_anki_web` unchanged. `0.14.8-beat13i`. Gate: `out/beat13i-gate.md`. Placed at the end of this file so it merges with the 13d–13h changelog block.
