# Beat 13j gate — one Tags header

Date: 2026-10-24
Repo: Mordcha/grok-anki
Code: `0.14.9-beat13j`
Meter: Bot unit tests. **Unproven on real Anki** until the click-through below.

## What changed

Collection and a leaf This deck were showing two sections both titled Tags. The first, under the D = difficulty, S = stability legend, is the grouping-key rows. The second is the extra tags added in 13i.

There is now one **Tags** header, with that legend still directly under it. **Tag groups** names the grouping-key rows. **Single tags** names the extra tags. The subheaders are 12px, normal weight, and the quiet text color. The primary header stays 15px with its underline. If a subsection has no rows, its subheader is omitted. On a parent deck the top header stays **Subdecks**; the extra tags there use **Single tags**.

Charts and Lesson still use the single weakness key. `grok_anki_web` is unchanged. No collection writes.

## Bot

`.venv/bin/python -m pytest tests/ -q` — **273 passed, 1 skipped** (2026-10-24, branch `cursor/tag-section-heads-890b`).

## Owner click-through (Desktop and Laptop)

Do this on **DESKTOP-L6JF65U** and on the Laptop. Read only. Do not edit notes, tags, or decks. Do not press Lesson. Do not delete `grok_anki_web`.

1. Quit Anki. Install `0.14.9-beat13j` over `%APPDATA%\Anki2\addons21\grok_anki_spike1` (replace code files; leave `meta.json`). Confirm `manifest.json` says `human_version` **0.14.9-beat13j**.
2. Restart Anki. Open Grok Tutor.
3. Press **Collection**. Under the legend there is one **Tags** header. **Tag groups** (smaller) lists the hierarchical keys such as `linguistics::japanese::common`. **Single tags** (smaller) lists N5 and the other tags that did not win the key. There is not a second section titled Tags.
4. Open a Japanese vocab leaf (Takoboto Vocabulary N5) and press **This deck**. Same two subheaders under **Tags**. N5 is under Single tags.
5. Open the parent Vocabulary N# and press **This deck**. The top header stays **Subdecks**. N5–N1 are under **Single tags**, not under a second Tags title.
6. If a view has only grouping keys and no extra tags, Tag groups and Single tags are absent and the primary header stands alone.
