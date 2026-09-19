# Beat 7 gate — Desktop UX + richer report

Date: 2026-09-18
Repo: Mordcha/grok-anki
Code: `addon/` (package `grok_anki_spike1`, human_version **0.7.0-beat7**)
Meter: SuperGrok
Host: **DESKTOP-L6JF65U** (owner Windows Anki, profile PA School). Bot unit tests + Desktop live prove.

Locks held: SCHEMA `grouping_key` for Med:: library sample. No collection writes. No card HTML / note fields off-box. No `.ankiaddon`. No OE. Sanitizer still aggregates-only.

## What landed (Bot)

| # | Ask | Code |
|---|---|---|
| 1 | Put back when floating | `put_back.py` on report dock + Grok pane. Hidden while docked. |
| 2 | Tooltips on every button | `chrome.py` `REPORT_BUTTONS`. |
| 3 | Open Grok (embed, not browser) | Button **Open Grok**. Prefill still `PATH_EMBED` first. |
| 4 | Refresh never silent | Status `Updated HH:MM:SS` + dock title + 500ms flash. Rebuilds even if unchanged. Works with collection open (overview or dock). |
| 5 | Export opens folder | Windows `explorer /select,<file>` (`os.startfile` fallback). Linux `xdg-open` dir. Tooltip still has path. AUTO skips reveal unless `GROK_ANKI_BEAT7_REVEAL=1`. |
| 6 | Persistent grok.com session | `QWebEngineProfile("grok_anki")` storage = `$ANKI_BASE/grok_anki_web` (`mw.pm.base`). Force persistent cookies. No Python/OE cookie read. |
| 7 | This deck vs Library sample | Dock buttons + Tools → **Grok Tutor: this deck**. This deck query is only `deck:"Name"` for `mw.col.decks.current()` / selected. Clusters: longest tag path with `::`, else full deck name. Library sample = old allowlist. |
| 8–10 | Rich report + charts | `QTextBrowser` local HTML. Labels: Average ease, Lapses, Interval, Due soon. Tiers as words. Charts: tier mix stacked bar + due-soon-by-cluster bars. No CDN. Strengths / Weaknesses kept. |

## Result (Bot)

| Check | Result |
|---|---|
| Unit tests | **PASS** 113 (1 skipped: live AnkiConnect smoke) |
| Version | **0.7.0-beat7** |
| SCHEMA `grouping_key` | unchanged (Med:: library sample) |
| `deck_card_grouping_key` | this-deck only |
| Sanitizer | unchanged (aggregates only; no new rates in prompt) |
| Collection writes | none |
| Field / card HTML off-box | refused in HTML formatter + sanitizer |
| `.ankiaddon` / OE | none |

## Persistent session — how to prove PASS / FAIL

Storage helper: `addon/web_profile.py` → `{mw.pm.base}/grok_anki_web`.

**PASS (Desktop):**

1. Open **Tools → Grok pane**. Sign in on grok.com inside the pane (not a system browser).
2. Confirm folder exists: `%APPDATA%\Anki2\grok_anki_web` (or `anki -b` base). Expect WebEngine files (Cookies / Local Storage / cache) **inside that tree only**.
3. Quit Anki fully. Restart. Open Grok pane again — still signed in.
4. Repo grep: no OE, no `cookiesInfo`, no Python cookie scrape.

**FAIL:**

- Signed out after restart.
- `grok_anki_web` missing or empty after the pane has loaded.
- Login only works in the system browser (`PATH_EXTERNAL_URL`).
- Cookies copied out via OE or add-on Python.

Bot cannot complete steps 1–3 (no grok.com login on this host). Path helper unit-tested.



## Desktop prove (DESKTOP-L6JF65U) — 2026-09-18

| Check | Result |
|---|---|
| Install `0.7.0-beat7` → `%APPDATA%\Anki2\addons21\grok_anki_spike1\` | **PASS** |
| Put back when floating | **PASS** — `out/beat7-float-proof.png` (`Put back` visible=1) |
| Put back hidden when docked | **PASS** — library dump `visible=0` |
| Tooltips / Open Grok / Refresh Updated cue | **PASS** — dump status `Updated HH:MM:SS` |
| Export md+json + Explorer reveal | **PASS** — files under `Documents\GrokTutor\beat7-prove\export\`; `GROK_ANKI_BEAT7_REVEAL=1` |
| This deck = Takoboto N2 | **PASS** — `out/beat7-deck-proof.png` + `out/beat7-deck-dump.txt` (mode=deck, This deck: …Takoboto N2) |
| Library sample rich HTML + charts | **PASS** — `out/beat7-dock-proof.png` (watch 1 / weak 3; Average ease labels) |
| Persistent WebEngine profile | **PASS (storage)** — `%APPDATA%\Anki2\grok_anki_web\` with Cookies, Local Storage, IndexedDB `https_grok.com_*`. No OE scrape. |
| Sign-in survives restart | **PARTIAL** — profile wiring + storage files present; owner should confirm still signed-in after one manual grok.com login in-pane. |

Screenshots in repo: `out/beat7-dock-proof.png`, `out/beat7-float-proof.png`, `out/beat7-deck-proof.png`.

## AUTO hooks (Desktop)

Windows (DESKTOP-L6JF65U), copy `addon/` → `%APPDATA%\Anki2\addons21\grok_anki_spike1\`, then:

```bat
set GROK_ANKI_BEAT7_AUTO=1
set GROK_ANKI_BEAT7_MODE=library
set GROK_ANKI_BEAT7_DUMP=%USERPROFILE%\Documents\GrokTutor\beat7-prove\beat7-dump.txt
set GROK_ANKI_BEAT7_PROOF=%USERPROFILE%\Documents\GrokTutor\beat7-prove\beat7-dock-proof.png
set GROK_ANKI_BEAT7_FLOAT=1
set GROK_ANKI_BEAT7_FLOAT_PROOF=%USERPROFILE%\Documents\GrokTutor\beat7-prove\beat7-float-proof.png
set GROK_ANKI_BEAT7_WEB_DUMP=%USERPROFILE%\Documents\GrokTutor\beat7-prove\beat7-web-dump.txt
set GROK_ANKI_BEAT7_EXPORT_DIR=%USERPROFILE%\Documents\GrokTutor\beat7-prove\export
set GROK_ANKI_BEAT7_PROOF_DELAY_MS=5000
"%LOCALAPPDATA%\Programs\Anki\anki.exe"
```

This-deck pass (select Japanese Takoboto N2, or any current deck, first):

```bat
set GROK_ANKI_BEAT7_MODE=deck
```

Dump includes: version, mode, `web_profile=` path, status line, each button objectName/text/tooltip/visible, `floating=`, then HTML.

Screenshot paths (copy into repo `out/` after prove):

| Path | What |
|---|---|
| `out/beat7-dock-proof.png` | Docked rich report (charts + Strengths/Weaknesses) |
| `out/beat7-float-proof.png` | Floating dock with **Put back** visible |
| `out/beat7-dump.txt` | Chrome + HTML dump |
| `out/beat7-web-dump.txt` | Profile path |
| `out/beat7-export/` | AUTO md+json |

Linux Bot (optional, throwaway profile):

```sh
GROK_ANKI_BEAT7_AUTO=1 \
GROK_ANKI_BEAT7_DUMP=out/beat7-dump.txt \
GROK_ANKI_BEAT7_PROOF=out/beat7-dock-proof.png \
GROK_ANKI_BEAT7_WEB_DUMP=out/beat7-web-dump.txt \
GROK_ANKI_BEAT7_EXPORT_DIR=out/beat7-export \
anki -b "$ANKI_BASE"
```

Reveal is skipped under AUTO (`GROK_ANKI_BEAT7_REVEAL=1` to force).

## Desktop prove (Forge on DESKTOP-L6JF65U) — FILL LATER

Profile: `PA School` (same as Beat 6 unless noted).

| Check | PASS / FAIL | Notes |
|---|---|---|
| Put back visible when report dock floating; hidden when docked | | |
| Put back visible when Grok pane floating; hidden when docked | | |
| Put back re-attaches without Anki View / dock menus | | |
| Tooltip on Refresh, Open Grok, Export, Library sample, This deck, Put back | | |
| Button reads **Open Grok** (not Open in Grok.com); embed not browser | | |
| Refresh on deck overview rebuilds | | |
| Second Refresh while already current shows **Updated HH:MM:SS** (not silent) | | |
| Export writes md+json **and** Explorer opens to the file/folder | | |
| `grok_anki_web` created; grok.com login survives Anki restart | | see PASS/FAIL above |
| Library sample still Med:: / schema allowlist | | |
| This deck on **Japanese Takoboto N2** (or current) uses `deck:"…"` only | | |
| This deck clusters by tag `::` path else deck name; no note fields | | |
| Rich labels (Average ease, Lapses, Interval, Due soon); tiers as words | | |
| Charts: tier mix + due-soon-by-cluster; no network CDN | | |
| Strengths / Weaknesses still the frame | | |
| No collection writes; no card HTML off-box | | |

Copy AUTO artifacts into `out/` and tick the table.

## Ship.

| Item | Bot | Desktop still |
|---|---|---|
| Tests | 113 passed, 1 skipped | — |
| Version | 0.7.0-beat7 | confirm add-on manager |
| Put back / tooltips / Open Grok / refresh cue / Explorer | implemented + unit-tested | live GUI + Explorer |
| Persistent profile path | helper + mkdir on pane load | grok.com login across restart |
| This deck vs Library sample | unit-tested | Takoboto N2 (or current) live |
| Rich HTML + local charts | unit-tested (no field leak) | QTextBrowser on Windows Anki |
| AUTO hooks | env dumps + screenshot paths | run recipe; fill table above |
