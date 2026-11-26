# Beat 13k gate — readable panel, pie legend, nav arrows, title buttons

Date: 2026-11-24
Repo: Mordcha/grok-anki
Code: `0.14.10-beat13k`
Meter: Bot unit tests. **Landed in-repo, unproven in real Anki.** Proof is the owner clicking through on the Desktop and the Laptop, not these tests and not the legend preview.

## What changed

1. Report text was fixed CSS pixels (body 13px, captions and Chart.js 11px). That is fine on a large desktop and too small on a laptop. The report view zooms by a screen factor: 1.0 on a ~27" desktop, higher on a smaller denser panel (capped at 1.40). The toolbar uses the same factor. A large desktop should not look blown up.
2. The card-count pie legend is three entries per line, under the pie, not scrunched inside the chart. Names only (New, Learn, …). Counts stay on the PDF.
3. Back and forward arrows sit in the middle of their buttons, both ways.
4. Close and Undock are easier to see. Close is a dull crimson. Undock matches the other panel buttons. The top title row stays the same height.

`grok_anki_web` is unchanged. The Grok page itself is unchanged. No collection writes.

## Bot

`.venv/bin/python -m pytest tests/ -q` — **279 passed, 1 skipped** (2026-11-24, branch `cursor/panel-readability-3ddb`). Not a substitute for Anki.

## Owner click-through (Desktop and Laptop)

Do this on **DESKTOP-L6JF65U** and on the Laptop. Read only. Do not edit notes, tags, or decks. Do not press Lesson. Do not delete `grok_anki_web`.

1. Quit Anki. Install `0.14.10-beat13k` over `%APPDATA%\Anki2\addons21\grok_anki_spike1` (replace code files; leave `meta.json`). Confirm `manifest.json` says `human_version` **0.14.10-beat13k**.
2. Restart Anki. Open Grok Tutor. On the Laptop, report text, the tag tree, and the toolbar should be readable without the Desktop copy becoming huge.
3. Card counts: the legend under the pie is three names per line (New, Learn, Relearn, then Young, Mature, Suspended, then Buried if it is present). It is not one cramped row inside the pie.
4. The back and forward arrows sit in the center of their buttons.
5. Close (top right) is a dull red/crimson and easy to see. Undock sits beside it and matches the panel. The title row is not taller than before.
6. Do not press Lesson. Do not press Grok if you want to leave the web profile untouched. Closing the panel should still close it.
