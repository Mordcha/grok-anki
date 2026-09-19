# Beat 11 gate — menubar + visual report

Date: 2026-09-19
Repo: Mordcha/grok-anki
Code: `addon/` (package `grok_anki_spike1`, human_version **0.12.0-beat11**)
Meter: SuperGrok
Host: Bot Linux Anki 26.09.2 throwaway + unit tests. Desktop live prove still DESKTOP-L6JF65U.

Locks held: SCHEMA `grouping_key` / `collection_card_grouping_key` for Med:: when tags present. No collection writes. No `.ankiaddon`. No OE. **Not** Anki card generation. Lesson **`PATH_CLIPBOARD_BARE` unchanged**. Sanitizer `build_prompt` still aggregates-only (**Grok** button). Persistent `grok_anki_web` path **unchanged**. Privacy mode B unchanged.

Owner refs: `out/owner-refs/beat11/` (01 Tools submenu — BAD; 02 AnKing menubar — TARGET; 03 Card mix letter-stack; 04 subdeck dup + tepid badges). Chart decision: `out/beat11-chart-decision.md`.

## Honest: prior “charts”

Beats 7–10 drew **HTML/CSS percentage bars inside QTextBrowser** (`<td bgcolor>` + in-segment `<font>` labels). Those were **not** charts. At dock ~25% width, QTextBrowser wrapped `Mature 19` letter-by-letter (shot 03). Beat 11 ships a named graphics renderer.

## Renderer (named)

**`CHART_RENDERER = "inline-svg"`** in `addon/report_html.py`.

- Pure-Python **SVG** stacked bar (Card mix, Tier mix) and **vertical bar** (Future due). Color rects only — **no `<text>` in the SVG**, no in-segment labels.
- Twin **PNG data-URI** (`<img class="grok-chart" src="data:image/png;base64,…">`) because Qt rich text **ignores raw `<svg>` tags**. No matplotlib, no Qt Charts, no CDN, no Chart.js.
- **Legend beneath**: color swatch + name + count (`grok-legend`). Tier mix legend uses Strong/Watch/Weak badges.
- Due soon stays a color bar **without** fill text; caption sits in a nowrap cell beside the bar.

Do not call CSS table bars “charts.”

## What landed

| # | Ask | Code |
|---|---|---|
| 1 | Top-level **Grok Tutor** menubar (after Help) | `addon/tutor_menu.py`: `mw.form.menubar` + insert after `menuHelp`. ObjectName `grok_anki_tutor_menu`. Not `menuTools.addMenu`. Actions unchanged. |
| 2 | Card mix: no in-segment text; legend under | `_mix_chart` SVG+PNG + `_legend_html` |
| 3 | Real graphics: Card mix + Future due | stacked SVG / vbar SVG; gate names `inline-svg` |
| 4 | cluster → tags / subdecks / decks | `due_soon_heading` / `grouping_noun`. No user-facing “cluster”. |
| 5 | Strip redundant tag prefixes | `compact_labels` / `strip_shared_label_prefix` next to `display_cluster_label`. Known head `Med::Endeavor::`. `Med::TOP200` kept. |
| 6 | Strong / Watch / Weak alert chips | `_tier_badge`: bgcolor + bold + padding; wraps **under** title (`<tr>`). Strong `#2e7d32`; Watch `#f9a825`; Weak `#c62828`. |
| 7 | No ugly wraps | WordWrap (not letter-wrap). `<wbr>` only at `::`. `(includes subdecks)` nowrap + `&nbsp;`. |
| 8 | Subdeck dedupe | Parent leftover whose leaf equals This-deck leaf is omitted. Inner block `show_title=False`. |

## Result (Bot)

| Check | Result |
|---|---|
| Unit tests | **PASS** 185 (1 skipped: live AnkiConnect smoke) |
| Version | **0.12.0-beat11** |
| Menubar parent | `grok_anki_tutor_menu` under menubar, not menuTools |
| Card mix SVG + legend, no Mature letter-stack | unit + dump |
| Future due vbar SVG | unit |
| Collection writes | none |
| `notesInfo` / field dump | none |
| `.ankiaddon` / OE / card generation | none |
| Lesson `PATH_CLIPBOARD_BARE` | **unchanged** |
| `grok_anki_web` path | **unchanged** |

## Bot throwaway prove

Anki 26.09.2, profile `out/anki-throwaway`, `DISPLAY=:2`. Smoke cards are **new** (no review signal) — Card mix may show New only; Desktop Med:: / Takoboto is the live mix + subdeck prove.

```sh
GROK_ANKI_BEAT11_AUTO=1 \
GROK_ANKI_BEAT11_DUMP=out/beat11-dump.txt \
GROK_ANKI_BEAT11_WEB_DUMP=out/beat11-web-dump.txt \
GROK_ANKI_BEAT11_PROOF=out/beat11-dock-proof.png \
GROK_ANKI_BEAT11_EXPORT_DIR=out/beat11-export \
anki -b "$ANKI_BASE"
```

| Check | Result | Notes |
|---|---|---|
| Install `0.12.0-beat11` | **PASS** | dump `version=0.12.0-beat11` |
| `menu_under_menubar=1` `menu_under_tools=0` | **PASS** | `menu_parent=menubar` `menu_parent_class=QMenuBar`. Proof: **Grok Tutor** after Help. |
| `chart_renderer=inline-svg` | **PASS** | dump |
| HTML has `<svg` + `grok-legend` + `grok-chart`; no in-segment Mature | **PASS** | 2 `<svg`; Card mix legend `New 2`; no Mature letter-stack (smoke cards are New) |
| Dock proof PNG shows image bars + legend | **PASS** | `out/beat11-dock-proof.png` — color bars + swatch legend, not text-in-segment |
| `Due soon by decks` (not cluster) | **PASS** | smoke grouping is deck path |
| `grok_anki_web` | **PASS** | `…/anki-throwaway/grok_anki_web` |

## Desktop prove (Forge on DESKTOP-L6JF65U) — 2026-09-19

Profile: `PA School`. AUTO Collection. Artifacts: `out/beat11-dump.txt`, `out/beat11-dock-proof.png`, `out/beat11-web-dump.txt` (Desktop copies also under `out/beat11-desktop-*`).

| Check | Result | Notes |
|---|---|---|
| Menubar **Grok Tutor** (not under Tools) | **PASS** | after Help; dump `menu_under_menubar=1` `menu_under_tools=0` |
| Version **0.12.0-beat11** | **PASS** | |
| Card mix SVG + legend (no letter-stack) | **PASS** | Learning/Young/Mature in legend under bar |
| Future due vbar + legend | **PASS** | Overdue / 1–7d / 8–30d |
| Renderer `inline-svg` | **PASS** | dump `chart_renderer=inline-svg` + `data-renderer` |
| Due soon by **tags** | **PASS** | heading + stripped `Cardiovascular::PericardialDisease` |
| Weak/Watch/Strong badges | **PASS** | red weak chip visible |
| `grok_anki_web` | **PASS** | |
| Lesson PATH_CLIPBOARD_BARE | unchanged | not re-proved this beat |


## Follow-up (not this beat)

- Hover tooltips on SVG slices (QTextBrowser cannot).
- Optional Chart.js in a local AnkiWebView if owner wants Stats-identical donuts.

## Ship.

| Item | Bot | Desktop |
|---|---|---|
| Tests | 185 passed, 1 skipped | live AUTO |
| Version | 0.12.0-beat11 | |
| Renderer | inline-svg | |
| Menubar | after Help | |
| Persistent profile | unchanged | `grok_anki_web` |
| AUTO hooks | `GROK_ANKI_BEAT11_*` | run recipe; fill table above |
