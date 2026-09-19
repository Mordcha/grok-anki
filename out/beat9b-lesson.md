# Beat 9b gate — Lesson unlock (prompt to grok.com)

Date: 2026-09-18
Repo: Mordcha/grok-anki
Code: `addon/` (package `grok_anki_spike1`, human_version **0.10.0-beat9b**)
Meter: SuperGrok
Host: Bot Linux Anki 26.09.2 throwaway + unit tests. Desktop live prove still DESKTOP-L6JF65U.

Locks held: SCHEMA `grouping_key` / `collection_card_grouping_key` for Med:: when tags present. No collection writes. No `.ankiaddon`. No OE. **Not** Anki card generation. Sanitizer `build_prompt` still aggregates-only (**Grok** button). Persistent `grok_anki_web` path **unchanged** (Beat 7 owner PASS — do not regress). Privacy mode B (owner yes): sanitized fronts off-box **only on Lesson press**.

## What landed (Bot)

| # | Ask | Code |
|---|---|---|
| 1 | Toolbar **Lesson** | Primary row: **Export** / **This deck** / **Collection** / **Lesson**. **Grok** stays secondary (aggregates-only embed, no card text). |
| 2 | Lesson press → grok.com | `build_lesson_prompt` + existing `open_sanitized` / **PATH_EMBED** first (same path selection as Grok). Scope = current report mode. |
| 3 | Privacy mode B | Fronts loaded only in `open_lesson` / `fronts_from_col`. Refresh / Export / Grok never call it. |
| 4 | Weak/watch + cap | Clusters with tier `weak` or `watch` only. Weakest-first. pool ≤300 → cap **100**; pool >300 → cap **200**. Log `lesson_pool=N lesson_sent=M cap=K`. |
| 5 | Fronts shape | Front / cloze text only. `strip_front_html`. Prefer `card.question()` (read-only renderer); else note field 0. Never `notesInfo`, never all fields, never answer side, no media files. |
| 6 | Prompt | Instruct Grok to write a **generic study lesson** — do not copy fronts as an answer key. Aggregates (reuse report) + `Weak/watch fronts (sanitized):`. |
| 7 | Module | `addon/lesson.py`: `build_lesson_prompt(report, front_loader) -> LessonResult`, `strip_front_html(html) -> str`. |
| 8 | Preview | Cheap tooltip after press: `Lesson: sending N fronts`. |

## Reading fields (Lesson path only)

Documented in `addon/lesson.py`. Does not write the collection.

1. Prefer Anki `card.question()` — question-side HTML, cloze already blanked. Template cache only.
2. Else `note.fields[0]` (Basic Front / cloze Text). Never remaining fields.
3. `strip_front_html`: drop tags, `<img>` / audio / `[sound:]`, mask `{{cN::answer}}` → `[...]`. Cap 500 chars/front.
4. Refuse leftover `src=` / `[sound:` / `javascript:` etc. Inequalities like `EF < 40%` are allowed (not sanitizer’s lone-`<` check).

Never `notesInfo`, never `select flds`, never a silent full-collection upload.

## Caps

| Pool (unique weak/watch cards enumerated) | Send at most |
|---|---:|
| ≤ 300 | **100** |
| > 300 | **200** |

Rank: lapses DESC, ivl ASC, factor ASC. `question()` is called only for the capped set.

## Result (Bot)

| Check | Result |
|---|---|
| Unit tests | **PASS** 166 (1 skipped: live AnkiConnect smoke) |
| Version | **0.10.0-beat9b** |
| Strip HTML / media / cloze | **PASS** |
| Cap 100 vs 200 | **PASS** (250→100, 350→200) |
| Only weak/watch | **PASS** (strong + new excluded) |
| Grok path never gets fronts | **PASS** (`sanitizer.build_prompt` has no fronts header; `open_in_grok` does not call `build_lesson_prompt`) |
| Lesson refuses HTML-ish media leftovers | **PASS** |
| Collection writes | none |
| `notesInfo` / field dump | none |
| `.ankiaddon` / OE / card generation | none |
| `grok_anki_web` path | **unchanged** |

## Bot throwaway prove — 2026-09-18

Anki 26.09.2, profile `out/anki-throwaway`, `DISPLAY=:2`. Smoke cards are **new** (no review signal) → pool 0 is expected. Cap/front selection is unit-tested; Desktop Med:: is the live weak/watch prove.

| Check | Result |
|---|---|
| Install `0.10.0-beat9b` | **PASS** |
| Toolbar **Lesson** on primary row | **PASS** — dump `btn grok_anki_lesson Lesson visible=1` + `out/beat9b-dock-proof.png` |
| **Grok** secondary | **PASS** |
| Lesson → **PATH_EMBED** | **PASS** — `out/beat9b-dump.txt` `path=PATH_EMBED` |
| Log `lesson_pool=0 lesson_sent=0 cap=100` | **PASS** (new cards only; no silent upload) |
| Prompt: generic study lesson, no answer-key instruction, fronts `(none)` | **PASS** |
| `web_profile=…/grok_anki_web` | **PASS** — dump + `out/beat9b-web-dump.txt` |
| Prompt redaction helper | **PASS** (unit); Bot dump had no long fronts to truncate |

Screenshots: `out/beat9b-dock-proof.png`.
Dumps: `out/beat9b-dump.txt`, `out/beat9b-web-dump.txt`, `out/beat9b-anki.log`.

## AUTO hooks (Desktop)

Windows (DESKTOP-L6JF65U), copy `addon/` → `%APPDATA%\Anki2\addons21\grok_anki_spike1\`, then:

```bat
set GROK_ANKI_BEAT9B_AUTO=1
set GROK_ANKI_BEAT9B_MODE=collection
set GROK_ANKI_BEAT9B_DUMP=%USERPROFILE%\Documents\GrokTutor\beat9b-prove\beat9b-dump.txt
set GROK_ANKI_BEAT9B_PROOF=%USERPROFILE%\Documents\GrokTutor\beat9b-prove\beat9b-dock-proof.png
set GROK_ANKI_BEAT9B_WEB_DUMP=%USERPROFILE%\Documents\GrokTutor\beat9b-prove\beat9b-web-dump.txt
set GROK_ANKI_BEAT9B_PROOF_DELAY_MS=5000
"%LOCALAPPDATA%\Programs\Anki\anki.exe"
```

This-deck:

```bat
set GROK_ANKI_BEAT9B_MODE=deck
```

Dump includes: `path=`, `lesson_pool=N lesson_sent=M cap=K`, `web_profile=` (must still end in `grok_anki_web`), `version=`, `mode=`, button rows, then redacted prompt (front lines truncated). AUTO closes the main window so the run does not hang.

Linux Bot (throwaway profile):

```sh
GROK_ANKI_BEAT9B_AUTO=1 \
GROK_ANKI_BEAT9B_DUMP=out/beat9b-dump.txt \
GROK_ANKI_BEAT9B_WEB_DUMP=out/beat9b-web-dump.txt \
GROK_ANKI_BEAT9B_PROOF=out/beat9b-dock-proof.png \
anki -b "$ANKI_BASE"
```

## Desktop prove (Forge on DESKTOP-L6JF65U) — 2026-09-18

Profile: `PA School`. AUTO Collection → Lesson → PATH_EMBED. Artifacts: `out/beat9b-dump.txt`, `out/beat9b-dock-proof.png`, `out/beat9b-web-dump.txt` (Desktop copies; Bot throwaway still in `out/beat9b-anki.log`).

| Check | Result | Notes |
|---|---|---|
| Add-on manager version **0.10.0-beat9b** | **PASS** | dump `version=0.10.0-beat9b` |
| Primary **Export** / **This deck** / **Collection** / **Lesson** | **PASS** | `btn grok_anki_lesson Lesson visible=1` |
| **Grok** still secondary; aggregates-only | **PASS** | Lesson owns fronts; Grok path unchanged |
| **Lesson** Collection → PATH_EMBED + cap | **PASS** | `path=PATH_EMBED` · `lesson_pool=1500 lesson_sent=200 cap=200` (pool>300 → 200) |
| Fronts sanitized (plain / cloze; no HTML/img/sound) | **PASS** | dump Weak/watch fronts list |
| Cap weakest-first 100/200 | **PASS** | live: 1500→200 |
| `grok_anki_web` unchanged | **PASS** | `…\Anki2\grok_anki_web` |
| No collection writes / OE / new notes | **PASS** | code locks held |

This-deck scope + tooltip `Lesson: sending N fronts` covered by unit tests + AUTO (tooltip set in `open_lesson`); Collection prove is the live pool>0 gate.

## Follow-up (not this beat)

- Richer pre-send preview UI (count tooltip shipped; a confirm dialog was not).
- Optional This-deck Desktop AUTO (Collection prove is the pool>0 ship gate).

## Ship.

| Item | Bot | Desktop |
|---|---|---|
| Tests | 166 passed, 1 skipped | live AUTO |
| Version | 0.10.0-beat9b | **PASS** |
| Lesson + PATH_EMBED | throwaway pool=0 | **PASS** pool=1500 sent=200 cap=200 |
| Caps / weak+watch / Grok no fronts | unit | live Collection |
| Mode B fronts only on Lesson | code + tests | Lesson AUTO only |
| Persistent profile | unchanged | **PASS** `grok_anki_web` |
| AUTO hooks | `GROK_ANKI_BEAT9B_*` path+cap+redaction | run recipe; fill table above |
