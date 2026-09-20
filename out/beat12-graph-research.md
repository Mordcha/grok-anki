# Beat 12 — Anki Stats graph research (Chief, 2026-09-20)

## How Anki draws Stats today
- `aqt.stats.NewDeckStats` is a Qt dialog whos**Verdict: partial.** You can reuse Anki’s **data** and **PDF method** today. You cannot drop Anki Stats widgets into a 25–40% Tutor dock as first-class Python charts.

Anki 24+/Qt6 Stats is **not Graph.js and not matplotlib**. It is **Rust `GraphsContext` → protobuf `GraphsResponse` → SvelteKit `/graphs` page → D3 SVG** (axes, ticks, night-mode CSS, SVG `linearGradient` on Difficulty/Retrievability). Legacy Shift-click Stats is **Flot `plot.js` + jQuery** via `CollectionStats.report()`. Matplotlib died in Anki 1.x.

---

### Verdict — can we pull Anki Stats graphics directly?

- **Data: yes.** `StatsService.Graphs` (`proto/anki/stats.proto`) is the real API. Scope is an Anki **search string**, not a deck id.
- **Pixels: only by embedding the SvelteKit page.** `NewDeckStats.refresh()` is `self.form.web.load_sveltekit_page("graphs")`. There is no `aqt.graphs.Histogram()` widget.
- **Deck scope: yes, via search.** Default Stats uses current deck + subdecks. Pass `deck:current`, `deck:"Name"`, or `did:123`. Days: `365` / `0` = all history.
- **Python call (private, but this is the only hook):**
  `resp = mw.col._backend.graphs(search='deck:current', days=365)`
  Fields: `card_counts`, `reviews`, `future_due`, `intervals`, `eases`, `difficulty`, `retrievability`, `hours`, `buttons`, `added`, `stability`, `today`, `true_retention`, `fsrs`.
- **Do not use** `anki.stats.CollectionStats` for the 24+ look. That is the old Flot report.
- **PDF: yes, same as Stats.** `QWebEnginePage.printToPdf` after `window.scrollTo(0,0)` (`aqt/stats.py` `saveImage`).
- **Embed whole page in a dock: technically yes, product-no.** Page is an 800×800 dialog with search/period/deck chrome. Stats Plus (inject graphs into other screens) already broke across 23→25. At 25–40% width, full page is unreadable.

---

### Top 3 methods (best → worst)

**1) Ship path — backend `graphs()` + vendored Anki D3 renderer in your own `AnkiWebView` (AGPL)**
- **How:** Call `_backend.graphs(search=..., days=...)`. Vendor Anki’s graph TS (histogram, pie, axes, night CSS, gradient fills) into `addon/web/`, `setWebExports`, `stdHtml` / local files. No CDN. Dock hosts that webview. Export uses a **second offscreen webview at ~800px** then `printToPdf` (do not print the skinny dock).
- **Pros:** Same bins, labels, axes, pie+legend, D/R gradients, dark theme. You control layout for a narrow dock (stack 2–3 graphs, hide Stats chrome). Offline. PDF is real PDF. Matches Stats counts if you pass the same search/days.
- **Cons:** AGPL copy of Anki graph code; must pin/retest on Anki minors; `_backend.graphs` is not a public Collection API (dae warns against raw backend — still the only data path).
- **Do not:** CSS bars, Chart.js CDN, matplotlib, or “SVG without axes.”

**2) Embed SvelteKit `/graphs` in the dock (`load_sveltekit_page("graphs")`)**
- **How:** `QDockWidget` + `AnkiWebView`; set current deck then load `"graphs"`. Hide chrome with `webview_did_inject_style_into_page`. PDF = same webview `printToPdf`.
- **Pros:** Pixel-identical to Stats when it works; Anki owns rendering/theme; deck selector already exists.
- **Cons:** No subset API (you get the whole page). Chrome/search/period fight a Tutor dock. Qt 6.10 cache-bust bugs already bit Stats reload (`load_sveltekit_page` + `cache_bust`). Min width ~700px. Clicks (`browserSearch`) assume a dialog, not a dock. Fragile across 24.04 → 25/26 SvelteKit moves.

**3) Independent stack (bundled Chart.js / Plotly / matplotlib / QtCharts)**
- **How:** Same protobuf or raw SQL; draw yourself.
- **Pros:** Full layout control; MIT chart libs if you vendor them.
- **Cons:** You will fail the visual bar. D/R **gradient histograms**, dual-axis Future Due/Reviews, tick density, Fluent labels, and night-mode CSS are D3-specific. Matplotlib is **not** shipped with Anki 24+. Plotly is huge. This is what the prior CSS/SVG attempt already lost.

---

### Practical add-on constraints

- Offline: vendor JS/CSS under `web/`; `mw.addonManager.setWebExports(__name__, r"web/.*(js|css)")`. Never CDN.
- Dock ~25–40% width: one graph visible, rest scroll; pie ~180px + legend below (not beside); x-ticks every Nth; font ≥11px; test 320px and 480px.
- PDF: `printToPdf` only. Not markdown, not PNG-in-HTML. Render export at Stats width, not dock width. Scroll to top first (Anki dark-mode PDF bug).
- Threading: `graphs()` can be slow on large decks — run off UI thread (`QueryOp` / `run_in_background`), never on every keystroke.
- FSRS: show Difficulty/Retrievability/Stability only if `resp.fsrs`.
- Card mix: **`card_counts` pie + legend** (`including_inactive` vs `excluding_inactive`). Not a bar.

---

### Minimum graph set for a faithful first Ship

- Card Counts **pie + legend** (New / Learn / Relearn / Young / Mature / Suspended / Buried).
- Reviews: stacked bars + right-axis cumulative (Learn/Relearn/Young/Mature/Filtered).
- Future Due: left-axis bars + backlog/area + right axis.
- Intervals histogram with x/y axes.
- Card Difficulty + Card Retrievability: **gradient histograms**, 0–100, median/avg subtitle (FSRS).
- Optional beat-1: Hours, Answer Buttons, Added. Skip Calendar.

---

### Failure criteria (not Anki-grade — reject the beat)

- No x/y axes, ticks, or number line on non-pie charts.
- Card mix is not a pie with a legend.
- Difficulty/Retrievability are flat-color CSS bars (no SVG gradient across the domain).
- Light-theme ink on Anki night mode (must follow `--canvas` / `--fg` / Anki graph CSS).
- Counts/bins disagree with Stats for the same `search` + `days`.
- Network/CDN fetch to draw.
- Export is `.md` / HTML / screenshot-of-dock instead of PDF via `printToPdf`.
- At dock width, ticks overlap or labels clip (unreadable at 320px).
- Using `CollectionStats` / Flot and calling it 24+ Stats.

**Ship one beat:** path **1** — `_backend.graphs('deck:current', 365)` + vendored Anki D3 in a dock `AnkiWebView`; pie + D/R histograms + Reviews; PDF from an 800px offscreen clone of the same page. Path 2 only if you accept the full Stats page, not a Tutor panel.
