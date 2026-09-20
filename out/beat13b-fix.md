# Beat 13b gate — FIX PASS

Date: 2026-09-20
Repo: Mordcha/grok-anki
Code: `0.14.1-beat13b`
Meter: SuperGrok
SoT: https://app.notion.com/p/3e19edbe455280569987d579b0c5669d
Prior: Beat 13 @8d39e88 / ceb3356

## Nine fixes
1. Menubar: checkable Report/Grok pane/Dock L/R → divider → alpha Collection/Export/Lesson/This deck
2. Deck jump: `decks.select` + `mw.onOverview()` / `moveToState("overview")`
3. Pie legend counts: `Mature (1,250)` via `format_pie_legend_label` + Chart.js legend labels + HTML `_pie_count_legend` for PDF
4. Graph section headers H2
5–7. Tree H2 (Subdecks/Tags/Decks) + muted D/S key + spaced `D 9.4  S 0.1d` (This deck + Collection)
8. Collection → `moveToState("deckBrowser")`
9. Tag jump amber `grok-anki:tag?tag=` → Browser `tag:"ExactTag"`

## Locks held
No note/field writes; PATH_CLIPBOARD_BARE; teal #2d5a52; Chart.js pie+FSRS; grok_anki_web.

## Bot
`.venv/bin/python -m pytest tests/ -q` → **207 passed**, 1 skipped.

## Desktop
Pending ONE prove via `cmd /c` bat + flag file (Forge).

## Hotfix — MENU_SEPARATOR (owner Startup Failed)

`tutor_menu.add_tutor_action` referenced `MENU_SEPARATOR` without importing it from `chrome`.
Fixed import + `tests/test_tutor_menu_separator.py`. Bot green.
