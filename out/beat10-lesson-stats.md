# Beat 10 gate — Lesson 414 fix + leaf deck labels + Anki-stats-style report

Date: 2026-09-19
Repo: Mordcha/grok-anki
Code: `addon/` (package `grok_anki_spike1`, human_version **0.11.0-beat10**)
Meter: SuperGrok
Host: Bot Linux Anki 26.09.2 throwaway + unit tests. Desktop live prove still DESKTOP-L6JF65U.

Locks held: SCHEMA `grouping_key` / `collection_card_grouping_key` for Med:: when tags present. No collection writes. No `.ankiaddon`. No OE. **Not** Anki card generation. Sanitizer `build_prompt` still aggregates-only (**Grok** button). Persistent `grok_anki_web` path **unchanged**. Privacy mode B: sanitized fronts off-box **only on Lesson press**.

Owner proofs: `out/owner-refs/lesson-414.png` (HTTP 414 from long `?q=` + full `::` deck path); `out/owner-refs/anki-stats-sample.pdf` (Stats look).

## Lesson delivery path (chosen)

| Constant | What it does |
|---|---|
| **`PATH_CLIPBOARD_BARE`** | **Primary.** Copy full Lesson prompt. Load **bare** `https://grok.com` in the existing QWebEngine pane (no query string). Tooltip **paste Lesson (Ctrl+V)**. `open_clipboard_bare` in `addon/open_grok.py`. **Never** `grok_prompt_url` / never `open_sanitized` on Lesson. |
| **`PATH_LESSON_PANEL`** | In-panel Lesson HTML from the same `build_lesson_prompt` content (dump flag `panel=`). Visible artifact so Lesson is not a dead 414 page. |
| JS inject | **Skipped.** grok.com composer DOM is not a stable contract. |

Dump: `path=PATH_CLIPBOARD_BARE`, `url=https://grok.com`, `url_has_q=0`, `url_len` ≤ 32, `lesson_pool` / `lesson_sent` / `cap`.

**Grok** button is unchanged: aggregates-only `open_sanitized` / `?q=` when the URL stays small.

**Export Lesson PDF:** written under the report export dir on Lesson press and again from **Export** when a lesson is in memory. Qt `QPdfWriter` / `QTextDocument.print` when Anki is running; tiny Helvetica PDF fallback (unit tests). Filename `grok-tutor-lesson-YYYYMMDD-HHMMSS.pdf`.

## Leaf-label rule

Helper: `leaf_deck_label` / `display_cluster_label` in `addon/grouping.py` (vendored `aggregator/grouping.py`).

- Deck-path / `::` **deck trees** → **leaf only** (e.g. `Takoboto Vocabulary N2 (almost there)`).
- Allowlisted **tag schemas** stay hierarchical: `Med::`, `UG::`, `linguistics::`, `CNC::` (e.g. `Med::TOP200`).
- Full path is a muted HTML `title=` tooltip only. Plain text / markdown use the leaf.

Applied in `format_report`, `format_report_html`, lesson cluster labels, export markdown/JSON `label`. Stored `cluster.label` (grouping key) is unchanged.

## Charts / metrics

Theme-aware CSS/HTML bars (existing dark fills; never `#eeeeee` / white).

- **Tier mix** stacked bar + `strong N · watch N · weak N` strip. Weaknesses split Watch / Weak.
- **Card mix** (Anki Stats spirit): New / Learning / Relearning / Young / Mature from `queue` + `ivl` (young &lt; 21d).
- **Future due** horizon bars: Overdue / Today / 1–7d / 8–30d / Later from `card.due` + `sched.today`.
- **Due soon by cluster** (existing).
- Cluster rows: Cards, Average ease, Lapses, Interval, Due soon; **Difficulty / Stability / Retrievability** when FSRS fields exist on the card (`memory_state` / `retrievability`). Read-only Anki Python API — **not** Stats HTML scrape.

## What landed

| # | Ask | Code |
|---|---|---|
| 1 | No Lesson `?q=` | `open_lesson` → `open_clipboard_bare`. Dump `url=https://grok.com`. |
| 2 | Visible Lesson | Report panel Lesson section + PDF. |
| 3 | Privacy B | Unchanged. Refresh / Grok never load fronts. |
| 4 | Leaf labels | `display_cluster_label` / `leaf_deck_label`. |
| 5 | Stats charts | `card_mix_counts` / `due_horizon_counts` + optional FSRS on `CardRow`. |

## Result (Bot)

| Check | Result |
|---|---|
| Unit tests | **PASS** 179 (1 skipped: live AnkiConnect smoke) |
| Version | **0.11.0-beat10** |
| Lesson URL never `?q=` with fronts | **PASS** |
| Grok path still aggregates `?q=` | **PASS** |
| Leaf labels; Med:: kept | **PASS** |
| Lesson PDF `%PDF` | **PASS** |
| Collection writes | none |
| `notesInfo` / field dump | none |
| `.ankiaddon` / OE / card generation | none |
| `grok_anki_web` path | **unchanged** |

## Bot throwaway prove — 2026-09-19

Anki 26.09.2, profile `out/anki-throwaway`, `DISPLAY=:2`. Smoke cards are **new** (no review signal) → pool 0 is expected. Cap/front selection is unit-tested; Desktop Med:: / Takoboto is the live weak/watch + leaf-path prove.

| Check | Result |
|---|---|
| Install `0.11.0-beat10` | **PASS** |
| Lesson → **PATH_CLIPBOARD_BARE** | **PASS** — `path=PATH_CLIPBOARD_BARE` |
| `url=https://grok.com` `url_has_q=0` | **PASS** — `url_len=16` |
| In-panel Lesson section | **PASS** — `panel=PATH_LESSON_PANEL` |
| Leaf labels if deck path present | unit + Desktop |
| `web_profile=…/grok_anki_web` | **PASS** |

Screenshots: `out/beat10-dock-proof.png`.
Dumps: `out/beat10-dump.txt`, `out/beat10-web-dump.txt`, `out/beat10-anki.log`.

## AUTO hooks (Desktop)

Windows (DESKTOP-L6JF65U), copy `addon/` → `%APPDATA%\Anki2\addons21\grok_anki_spike1\`, then:

```bat
set GROK_ANKI_BEAT10_AUTO=1
set GROK_ANKI_BEAT10_MODE=collection
set GROK_ANKI_BEAT10_DUMP=%USERPROFILE%\Documents\GrokTutor\beat10-prove\beat10-dump.txt
set GROK_ANKI_BEAT10_PROOF=%USERPROFILE%\Documents\GrokTutor\beat10-prove\beat10-dock-proof.png
set GROK_ANKI_BEAT10_WEB_DUMP=%USERPROFILE%\Documents\GrokTutor\beat10-prove\beat10-web-dump.txt
set GROK_ANKI_BEAT10_EXPORT_DIR=%USERPROFILE%\Documents\GrokTutor\beat10-prove\export
set GROK_ANKI_BEAT10_PROOF_DELAY_MS=5000
"%LOCALAPPDATA%\Programs\Anki\anki.exe"
```

This-deck (Takoboto leaf prove):

```bat
set GROK_ANKI_BEAT10_MODE=deck
```

Dump includes: `path=`, `url=`, `url_len=`, `url_has_q=`, `panel=PATH_LESSON_PANEL`, `lesson_pool=N lesson_sent=M cap=K`, `web_profile=` (must still end in `grok_anki_web`), `version=`, `mode=`, button rows, redacted prompt, HTML (leaf labels / Lesson section). AUTO closes the main window.

Linux Bot (throwaway profile):

```sh
GROK_ANKI_BEAT10_AUTO=1 \
GROK_ANKI_BEAT10_DUMP=out/beat10-dump.txt \
GROK_ANKI_BEAT10_WEB_DUMP=out/beat10-web-dump.txt \
GROK_ANKI_BEAT10_PROOF=out/beat10-dock-proof.png \
GROK_ANKI_BEAT10_EXPORT_DIR=out/beat10-export \
anki -b "$ANKI_BASE"
```

## Desktop prove (Forge on DESKTOP-L6JF65U) — 2026-09-19

Profile: `PA School`. AUTO Collection → Lesson. Artifacts: `out/beat10-dump.txt`, `out/beat10-dock-proof.png`, `out/beat10-web-dump.txt`, `out/beat10-export/` (+ Desktop copies under `out/beat10-desktop-*`).

| Check | Result | Notes |
|---|---|---|
| Add-on **0.11.0-beat10** | **PASS** | dump `version=` |
| Lesson **PATH_CLIPBOARD_BARE**, no 414 | **PASS** | `path=PATH_CLIPBOARD_BARE` `url=https://grok.com` `url_has_q=0` `url_len=16` |
| Cap / pool | **PASS** | `lesson_pool=1500 lesson_sent=200 cap=200` |
| In-panel Lesson + PDF | **PASS** | `panel=PATH_LESSON_PANEL`; Desktop `grok-tutor-lesson-*.pdf` |
| Tier / future-due charts | **PASS** | dump HTML has Tier mix; dark theme |
| Leaf deck labels | **PASS** (unit) | Takoboto leaf unit tests; Collection clusters keep Med::/UG:: schema |
| `grok_anki_web` | **PASS** | `…\Anki2\grok_anki_web` |
| No collection writes / OE | **PASS** | locks held |


## Follow-up (not this beat)

- JS inject into grok.com composer if they publish a stable hook.
- Richer FSRS histograms when more per-card memory_state is cheap.

## Ship.

| Item | Bot | Desktop |
|---|---|---|
| Tests | 179 passed, 1 skipped | live AUTO |
| Version | 0.11.0-beat10 | |
| Lesson path | PATH_CLIPBOARD_BARE | |
| Leaf labels / charts | unit + throwaway | Takoboto This-deck |
| Persistent profile | unchanged | `grok_anki_web` |
| AUTO hooks | `GROK_ANKI_BEAT10_*` | run recipe; fill table above |
