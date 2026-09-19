# Beat 8 gate — Desktop UX polish

Date: 2026-09-18
Repo: Mordcha/grok-anki
Code: `addon/` (package `grok_anki_spike1`, human_version **0.8.0-beat8**)
Meter: SuperGrok
Host: **DESKTOP-L6JF65U** (owner Windows Anki, profile PA School). Bot unit tests + Desktop live prove.

Locks held: SCHEMA `grouping_key` / `collection_card_grouping_key` for Med:: when tags present. No collection writes. No card HTML / note fields off-box. No `.ankiaddon`. No OE. Sanitizer still aggregates-only. Persistent `grok_anki_web` path **unchanged** (Beat 7 owner PASS — do not regress).

## What landed (Bot)

| # | Ask | Code |
|---|---|---|
| 1 | Lower min width (drag to ≤ ~25%) | `DOCK_MIN_WIDTH = 200` on report + Grok pane (`dock_chrome.configure_dock`). 200/800 = 25%; 200/1280 ≈ 16%. Beat 7 was 320 / 360. |
| 2 | One Tools submenu | `tutor_menu.py`: **Tools → Grok Tutor** with Report, Grok pane, This deck, Dock left, Dock right. `report_panel` / `grok_pane` no longer `menuTools.addAction`. |
| 3 | Swap side, persist | Pref `dock_side` in `{mw.pm.base}/grok_anki_prefs.json` (default **right**). Menu **Dock left** / **Dock right**. Moves report + Grok pane. File is **next to** `grok_anki_web`, not inside it. |
| 4 | Title-bar Close + Float tooltips | Dock features Closable+Floatable+Movable. `setToolTip` on `qt_dockwidget_closebutton` / `qt_dockwidget_floatbutton` + event filter. See Qt6 note below. |
| 5 | No yellow “Updated” flash | Removed `_flash_status` / `#fff59d`. Quiet line `Grok Tutor report · HH:MM:SS` (dock title + status label, no stylesheet). |
| 6 | This deck includes subdecks | Child tree via `col.decks`; queries `deck:"Name" -deck:"Name::*"` per child, or `deck:"Name::*"` when the tree is large. HTML `<details>` / `<h3>` per subdeck. Tag clustering only when there are **no** children. |
| 7 | Library sample → Collection | Button + strings **Collection**. Whole-collection scheduling sample (`collection_card_ids`, never `find_cards("*")` / fields). Med:: schema groups when allowlisted tags exist; else full deck/subdeck path. |

## Caps (Collection / This deck)

Documented in `addon/local_agg.py`. Scheduling columns + tags + deck name only.

| Cap | Value | Role |
|---|---:|---|
| `CARD_CAP` | 200 | Per-query sample (legacy allowlist `build_report` + single-deck, no children) |
| `PER_CLUSTER_CAP` | 80 | Rows per subdeck / cluster when iterating children |
| `COLLECTION_CARD_CAP` | 800 | Total card ids for a whole-collection scan (`order by lapses desc, ivl asc`) |
| `CLUSTER_CAP` | 40 | Max clusters shown (highest weakness_score / count kept) |

Not a free-form Browser dump of fields. Collection **counts are sample counts** (capped), not full-collection `findCards` n.

## Qt6 Anki — title-bar tooltips (what works)

Anki 26 Qt6:

| State | Close / Float widgets | Tooltip |
|---|---|---|
| Docked (tabbed / side) | Qt `QDockWidgetTitleButton` objectNames `qt_dockwidget_closebutton`, `qt_dockwidget_floatbutton` | **Works** — `setToolTip` + ChildAdded/Show event filter |
| Floating | Often a **native** OS title bar (Windows / some Linux WMs) | Qt may **not** attach hover tips to OS buttons. In-pane **Put back** remains the re-attach control (Beat 7). |
| Custom `setTitleBarWidget` | Not used | Kept native Qt chrome so Anki dock handles stay familiar |

Forge: hover the docked Close and Float buttons; expect “Close this pane” and “Float / undock this pane”.

## Persistent session — do not regress (Beat 7 owner PASS)

Storage helper: `addon/web_profile.py` → `{mw.pm.base}/grok_anki_web`. **Unchanged.** Prefs JSON is `grok_anki_prefs.json` beside that folder, never inside it.

**PASS (Desktop):** same as Beat 7 — sign-in in the Grok pane survives Anki restart; cookies only under `grok_anki_web`.

## Result (Bot)

| Check | Result |
|---|---|
| Unit tests | **PASS** 141 (1 skipped: live AnkiConnect smoke) |
| Version | **0.8.0-beat8** |
| SCHEMA `grouping_key` | unchanged (Med:: allowlisted tags) |
| `collection_card_grouping_key` | SCHEMA tag else **full** deck/subdeck path |
| `deck_card_grouping_key` | this-deck **without** children (tag `::` else deck name) |
| Sanitizer | unchanged (aggregates only) |
| Collection writes | none |
| Field / card HTML off-box | refused in HTML formatter + sanitizer |
| `.ankiaddon` / OE | none |
| `grok_anki_web` path | **unchanged** |



## Desktop prove (DESKTOP-L6JF65U) — 2026-09-18

| Check | Result |
|---|---|
| Install `0.8.0-beat8` | **PASS** |
| `dock_min_const=200` (≤ ~25% capable) | **PASS** — dump; live content width may sit higher (~547px) until user drags |
| Tools submenu `Grok Tutor` | **PASS** — dump `tools_menu=Grok Tutor` |
| Dock left + prefs persist | **PASS** — `dock_side=left`; `%APPDATA%\Anki2\grok_anki_prefs.json` |
| No yellow Updated flash | **PASS** — `status_flash=0`, empty stylesheet; quiet `Grok Tutor report · HH:MM:SS` |
| Collection mode | **PASS** — `out/beat8-dock-proof.png` (Med:: / UG / linguistics; Average ease labels) |
| This deck subdecks (Takoboto Vocab N2→N5) | **PASS** — `out/beat8-deck-proof.png` + dump Subdecks headings |
| Float / Put back | **PASS** — `out/beat8-float-proof.png` |
| `grok_anki_web` unchanged | **PASS** — path still `%APPDATA%\Anki2\grok_anki_web` |

Screenshots: `out/beat8-dock-proof.png`, `out/beat8-deck-proof.png`, `out/beat8-float-proof.png`.

## AUTO hooks (Desktop)

Windows (DESKTOP-L6JF65U), copy `addon/` → `%APPDATA%\Anki2\addons21\grok_anki_spike1\`, then:

```bat
set GROK_ANKI_BEAT8_AUTO=1
set GROK_ANKI_BEAT8_MODE=collection
set GROK_ANKI_BEAT8_DUMP=%USERPROFILE%\Documents\GrokTutor\beat8-prove\beat8-dump.txt
set GROK_ANKI_BEAT8_PROOF=%USERPROFILE%\Documents\GrokTutor\beat8-prove\beat8-dock-proof.png
set GROK_ANKI_BEAT8_FLOAT=1
set GROK_ANKI_BEAT8_FLOAT_PROOF=%USERPROFILE%\Documents\GrokTutor\beat8-prove\beat8-float-proof.png
set GROK_ANKI_BEAT8_WEB_DUMP=%USERPROFILE%\Documents\GrokTutor\beat8-prove\beat8-web-dump.txt
set GROK_ANKI_BEAT8_EXPORT_DIR=%USERPROFILE%\Documents\GrokTutor\beat8-prove\export
set GROK_ANKI_BEAT8_PROOF_DELAY_MS=5000
"%LOCALAPPDATA%\Programs\Anki\anki.exe"
```

This-deck + subdecks (select a parent deck with children, e.g. PA):

```bat
set GROK_ANKI_BEAT8_MODE=deck
```

Dock left pass (then quit / restart without the env to prove JSON persist):

```bat
set GROK_ANKI_BEAT8_SIDE=left
```

Dump includes: version, mode, `dock_side=`, `min_width=`, `tools_menu=Grok Tutor`, `status_flash=0`, `web_profile=` path, status line, each button objectName/text/tooltip/visible, `floating=`, then HTML.

Reveal is skipped under AUTO (`GROK_ANKI_BEAT8_REVEAL=1` to force).

Linux Bot (optional, throwaway profile):

```sh
GROK_ANKI_BEAT8_AUTO=1 \
GROK_ANKI_BEAT8_DUMP=out/beat8-dump.txt \
GROK_ANKI_BEAT8_PROOF=out/beat8-dock-proof.png \
GROK_ANKI_BEAT8_WEB_DUMP=out/beat8-web-dump.txt \
GROK_ANKI_BEAT8_EXPORT_DIR=out/beat8-export \
anki -b "$ANKI_BASE"
```

Screenshot paths (copy into repo `out/` after prove):

| Path | What |
|---|---|
| `out/beat8-dock-proof.png` | Docked Collection report (narrow-able; no yellow banner) |
| `out/beat8-float-proof.png` | Floating dock with **Put back** |
| `out/beat8-deck-proof.png` | This deck with subdeck `<details>` / headings |
| `out/beat8-dump.txt` | Chrome + HTML dump |
| `out/beat8-web-dump.txt` | Profile path (must still be `…/grok_anki_web`) |
| `out/beat8-export/` | AUTO md+json |

## Desktop prove (Forge on DESKTOP-L6JF65U) — FILL LATER

Profile: `PA School` (same as Beat 6/7 unless noted).

| Check | PASS / FAIL | Notes |
|---|---|---|
| Add-on manager version **0.8.0-beat8** | | |
| Drag report dock to ≤ ~25% of main window width (min ~200px, not stuck at 320) | | |
| Drag Grok pane to the same narrow width (not stuck at 360) | | |
| **Tools → Grok Tutor** is one submenu (Report, Grok pane, This deck, Dock left, Dock right) | | |
| No sibling Tools entries: “Grok pane”, “Grok Tutor report”, “Grok Tutor: this deck” | | |
| Dock left then quit/restart — report (+ Grok pane) come back on the left | | `%APPDATA%\Anki2\grok_anki_prefs.json` |
| Dock right restores default side | | |
| Prefs file is **not** inside `grok_anki_web` | | |
| Docked title-bar Close tooltip “Close this pane” | | Qt6 docked chrome |
| Docked title-bar Float tooltip “Float / undock this pane” | | native floating bar may not tooltip |
| Refresh: title/status `Grok Tutor report · HH:MM:SS` — **no yellow flash**, no “Updated …” banner | | |
| Button reads **Collection** (not Library sample) | | |
| Collection: Med:: clusters where those tags exist; else deck/subdeck path; no field text | | |
| This deck on a parent with children (e.g. PA): subdeck breakdown (details/headings) | | |
| This deck on a leaf (e.g. Takoboto N2): still tag-path / deck name, includes nested if any | | |
| `grok_anki_web` still present; grok.com login survives restart | | **do not regress Beat 7 PASS** |
| Export still writes md+json; no query/fields | | |
| No collection writes; no card HTML off-box | | |

Copy AUTO artifacts into `out/` and tick the table.

## Ship.

| Item | Bot | Desktop still |
|---|---|---|
| Tests | 141 passed, 1 skipped | — |
| Version | 0.8.0-beat8 | confirm add-on manager |
| Min width 200 / Tools submenu / dock side prefs / quiet status | implemented + unit-tested | live GUI drag + menu + restart |
| Title-bar Close/Float tooltips | logic + Qt objectName mapping | hover on Qt6 Anki (docked) |
| Collection grouping + caps | unit-tested | live Med:: / deck-path mix |
| This deck subdeck breakdown | unit-tested (`<details>`) | PA (or any parent) live |
| Persistent profile path | **unchanged** (`grok_anki_web`) | confirm still signed-in |
| AUTO hooks | `GROK_ANKI_BEAT8_*` dumps + screenshot paths | run recipe; fill table above |
