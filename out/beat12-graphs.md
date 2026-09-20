# Beat 12 gate — Chart.js graphs + PDF

Date: 2026-09-20
Repo: Mordcha/grok-anki
Code: `addon/` (package `grok_anki_spike1`, human_version **0.13.0-beat12**)
Meter: SuperGrok
Host: Bot Linux Anki 26.09.2 throwaway + unit tests. Desktop live prove DESKTOP-L6JF65U.

Locks: No collection writes. No `.ankiaddon`. No OE. Lesson **`PATH_CLIPBOARD_BARE`** unchanged. Grok pane profile **`grok_anki_web`** unchanged. Report webview uses separate profile **`grok_anki_report`**.

Owner lock: `out/beat12-owner-lock.md`. Research: `out/beat12-graph-research.md` (Stack A Chart.js chosen; Anki Svelte embed rejected).

## Honest: CSS/SVG bars ≠ Ship

Beat 11 `inline-svg` / CSS table bars are **not** Ship for Card counts / Stability / Retrievability / Difficulty. Beat 12 replaces those four with **Chart.js** canvases in a Tutor **QWebEngineView**.

## Renderer

| Item | Value |
|---|---|
| Renderer | **`chartjs`** (`CHART_RENDERER`) |
| Library | Chart.js **4.4.8** MIT — `addon/web/chart.umd.min.js` (vendored, no CDN) |
| Surface | QWebEngineView `grok_anki_report_web` + `setHtml` |
| Data | Prefer `mw.col._backend.graphs(search=..., days=365)`; fallback CardRow aggregates |
| PDF | `QWebEnginePage.printToPdf` (~800px offscreen) — primary Export; md/json sidecar |

## Ship graphs

1. Card counts **pie** + legend  
2. Stability histogram (FSRS when `resp.fsrs`)  
3. Retrievability histogram (RdYlGn bins)  
4. Difficulty histogram (RdYlGn bins)  

Proof crops: `out/beat12-pie.png`, `out/beat12-stability.png`, `out/beat12-retrievability.png`, `out/beat12-difficulty.png`. PDF: `out/beat12-graphs.pdf` / `out/beat12-export/*.pdf`.

## Also Ship

- Menubar mnemonic **`&Grok Tutor`** (`menu_mnemonic=1`, access key G)
- Subdecks vs Weaknesses leaf dedupe
- Export tooltip: PDF with graphs first

## Bot result

| Check | Result |
|---|---|
| Unit tests | **PASS** 195 (1 skipped) |
| Version | **0.13.0-beat12** |
| Dump `chart_renderer=chartjs` | **PASS** |
| `graphs_source=backend.graphs` | **PASS** (throwaway may have empty FSRS bins) |
| `pdf_method=printToPdf` | **PASS** |
| `menu_mnemonic=1` | **PASS** |
| `web_profile=…/grok_anki_web` | **PASS** (Grok pane) |
| `report_profile=…/grok_anki_report` | **PASS** |

## Desktop prove (Forge on DESKTOP-L6JF65U) — 2026-09-20

Profile: `PA School`. AUTO Collection.

| Check | Result | Notes |
|---|---|---|
| Version **0.13.0-beat12** | **PASS** | |
| `chart_renderer=chartjs` 4.4.8 | **PASS** | dump |
| Card counts pie | **PASS** | `out/beat12-pie.png` |
| Stability / Retrievability / Difficulty | **PASS** | Desktop crops |
| PDF `printToPdf` with graphs | **PASS** | `out/beat12-export/grok-tutor-report-desktop.pdf` (274 KB) |
| Menubar `&Grok Tutor` | **PASS** | `menu_mnemonic=1` |
| `grok_anki_web` / `grok_anki_report` | **PASS** | separate profiles |
| Dock proof | **PASS** | `out/beat12-dock-proof.png` |

## Ship.
