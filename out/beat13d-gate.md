# Beat 13d gate — FIX PASS

Date: 2026-10-05 (America/Denver)
Repo: Mordcha/grok-anki
Code: `0.14.3-beat13d`
Meter: Bot (Bot-first local edits)
Tip: see git log after commit

## Six fixes
1. **Nav arrows larger, buttons not:** `NAV_BUTTON_QSS` padding `4px 6px` (matches Export/This deck/Collection/Lesson), `font-size: 16px` bold arrows; dropped `min-height/min-width: 28px`. `make_nav_buttons` min size `22×0`.
2. **Pie legend white again:** Chart.js pie `labels.color` `#e8e8e8` (was `#c0c0c0` in 13c). CSS `.grok-legend` / `.grok-pie-legend` (+ td) explicit `#e8e8e8`; HTML legend cell inline color.
3. **Bare Grok pane:** `grok_pane._ensure_dock` body is WebEngine only — removed nav / stretch / Put back toolbar. Put back remains on Report dock; Grok uses dock title-bar float chrome.
4. **Tag columns fit:** `.grok-tree-grid` 2-col at `min-width: 560px`, 3-col at `840px` (was 420 / 640).
5. **Export never closes Anki:** `mw.close` only when `GROK_ANKI_AUTO_CLOSE=1`. Not gated on `auto_beat13` / older AUTO flags. Interactive `export_current` (QFileDialog) never schedules close. Reveal stays opt-in (`GROK_ANKI_*_REVEAL=1`).
6. **Weak/new mix condensed:** `format_report_html` mix → `.grok-mix-grid` 2-col + italic `.grok-mix-hint`: *Weak / new counts are how many tag or deck groups land in that tier in this view.*

## Locks held
- No collection/note/field writes; Lesson `PATH_CLIPBOARD_BARE`; privacy Mode B; teal `#2d5a52`; Chart.js + PDF; `grok_anki_web` unchanged; `MENU_SEPARATOR` import stays.

## Bot
`.venv/bin/python -m pytest tests/ -q` → **219 passed**, 1 skipped.

## Desktop
ONE prove after push (owner Anki closed). Prove bats may set `GROK_ANKI_AUTO_CLOSE=1` when close is wanted.
