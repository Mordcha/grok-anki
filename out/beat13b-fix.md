# Beat 13b gate — FIX PASS (Bot green; Desktop HOLD)

Date: 2026-09-20
Repo: Mordcha/grok-anki @8969315 (code lineage @25ed7be)
Code: `0.14.1-beat13b`
Meter: SuperGrok
SoT: https://app.notion.com/p/3e19edbe455280569987d579b0c5669d

## Nine fixes (all in tip)

1. Menubar: checkable Report/Grok pane/Dock L/R → divider → alpha Collection/Export/Lesson/This deck
2. Deck jump: `decks.select` + `mw.onOverview()` / `moveToState("overview")`
3. Pie legend counts: Chart.js `grokPieGenerateLabels` + HTML `_pie_count_legend` → `Mature (1,250)`
4. Graph section headers H2
5–7. Tree H2 (Subdecks/Tags/Decks) + muted D/S key + spaced `D 9.4  S 0.1d` (This deck + Collection)
8. Collection → `moveToState("deckBrowser")`
9. Tag jump amber `#c9a227` `grok-anki:tag?tag=` → Browser `tag:"ExactTag"` (deck jump blue `#5c9ce6`)

## Bot

`.venv/bin/python -m pytest tests/ -q` → **210 passed**, 1 skipped (2026-09-20 re-audit under Desktop HOLD).

## Desktop

HOLD (owner). Prior prove dump already shows items 3–7+9 in HTML (`out/beat13b-dump.txt`). MENU_SEPARATOR live-verified VERIFY_OK. Further prove only if owner clears.

## Hotfix — MENU_SEPARATOR

Import in `tutor_menu` + `tests/test_tutor_menu_separator.py`.
