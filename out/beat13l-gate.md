# Beat 13l gate — Report toolbar Undock / Close, no title line

Date: 2026-11-27
Repo: Mordcha/grok-anki
Code: `0.14.11-beat13l`
Meter: Bot unit tests. **Landed in-repo, unproven in real Anki.** Proof is the owner clicking through on the Desktop and the Laptop, not these tests.

## What changed

1. The Report dock's native title line is gone. That line was the word "Report" plus Undock and Close at about 18×14 px. The tab next to Grok still says **Report**.
2. The row that already had Back, Forward, and Grok now also has Refresh beside Grok, then a gap, then Put back (only while floating), Undock, and Close.
3. Undock and Close are the same width and height as Back and Forward. Close is dull crimson `#7a3a42`. Undock is the dark panel face `#3a3a3a`. Glyphs are centered.
4. Dragging the empty part of that row floats the panel (Qt's dock drag) and can drop it back onto Anki. Undock floats, and pressing it again docks. Put back docks while the panel is floating. Close still closes the panel.
5. The Grok dock still uses its own title bar and the native Undock / Close buttons. `grok_anki_web` is unchanged.

No collection writes.

## Bot

`.venv/bin/python -m pytest tests/ -q` — see the PR for the count. Not a substitute for Anki.

## Owner click-through (Desktop and Laptop)

Do this on **DESKTOP-L6JF65U** and on the Laptop. Read only. Do not edit notes, tags, or decks. Do not press Lesson.

1. Quit Anki. Install `0.14.11-beat13l` over `%APPDATA%\Anki2\addons21\grok_anki_spike1` (replace code files; leave `meta.json`). Confirm `manifest.json` says `human_version` **0.14.11-beat13l**.
2. Restart Anki. Open the Report. There should be no "Report" label row above the buttons. The top row is Back, Forward, Grok, Refresh, then Undock and Close at the right, about the same size as Back and Forward. Close is dull red. Undock is dark gray.
3. Undock. The panel becomes its own window. Drag the empty part of that button row to move it, then drop it back on Anki, or press Undock again, or press Put back. It should dock again.
4. Close closes the Report and it stays closed until you open it from the menu.
5. Switch to the Grok tab. Its title bar is still there, with its own Undock and Close. Do not press Grok if you want to leave the web profile untouched. Do not press Lesson.
