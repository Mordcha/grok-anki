# Beat 13i gate — flat tags N5–N1

Date: 2026-10-24
Repo: Mordcha/grok-anki
Code: `0.14.8-beat13i`
Meter: Bot unit tests. **Unproven on real Anki** until the click-through below.

## Root cause

The panel did not keep a tag list. Each card contributed one grouping key:

- Collection: longest allowlisted tag (`Med::`, `UG::`, `linguistics::`, `CNC::`), else the deck path.
- This deck, no subdecks: longest tag that contains `::`, else the deck name.
- This deck, with subdecks: subdeck names only. Tags on the notes were not read for the tree.

`N5`, `N4`, `N3`, `N2`, and `N1` are flat (no `::`) and not on that allowlist, so they never became a row. A longer tag such as `linguistics::japanese::common` on the same note won the single key. Prefix-strip was not hiding them (they never became labels). Restarting Anki did not help: tags are read from `notes.tags` on each report. There is no saved tag list.

## What changed

Those tags are listed next to the existing key. On a parent deck they sit in a Tags block under Subdecks. Collection also reads flat tags that the hardest-first 1500-card sample can miss (scheduling columns + the tags column only). Short flat tags are kept even when the 40-row cap fills. Charts and Lesson still use the one weakness key, so card totals are not doubled and no card text is added. `grok_anki_web` is unchanged.

## Bot

`.venv/bin/python -m pytest tests/ -q` — **270 passed, 1 skipped** (2026-10-24, branch `cursor/n5-flat-tags-890b`).

## Owner click-through (Desktop and Laptop)

Do this on **DESKTOP-L6JF65U** and on the Laptop. Read only. Do not edit notes, tags, or decks. Do not press Lesson. Do not delete `grok_anki_web`.

1. Update the add-on folder from this build (`addon/` → `addons21/grok_anki_spike1`). Confirm `manifest.json` says `human_version` **0.14.8-beat13i**.
2. Restart Anki.
3. Select a Japanese vocab deck that has the new tags. Do a leaf (for example Takoboto Vocabulary N5) and the parent that contains the N-level subdecks (Vocabulary N#).
4. Open Grok Tutor and press **This deck**.
5. In the report tree, confirm **N5, N4, N3, N2, and N1** are visible. On the parent they are under Subdecks, in the Tags block. On the leaf they are under Tags. The tag ↗️ on N5 opens the Browser with only that tag (`tag:"N5"`). Repeat for N4, N3, N2, and N1.
6. Press **Collection**. Confirm the same five tags appear under Tags (together with the usual Med:: / linguistics:: rows).
7. Quit Anki, open it again, and repeat steps 4–6. The five tags still show.

Proof counts only after that click-through on the owner’s install. Until then this beat stays **unproven on real Anki**.
