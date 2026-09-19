I'll inspect the current Card mix bar and how Anki Qt6 add-ons render charts so the five options match this dock.The add-on already has a Card mix section; next I’ll read how that bar is drawn and how Anki Stats charts are built.I'll read the stacked-bar HTML, Anki Stats chart path, and the dock width constraints so the ranking is grounded.Anki’s own stats renderer and what this add-on can actually draw in Qt6 will decide which options are real.The wrap is `_stacked_bar` stuffing `Learning N` into QTextBrowser table cells. At `DOCK_MIN_WIDTH=128` (~25% width) Qt wraps those labels letter-by-letter. QTextBrowser cannot host real charts (no JS, no SVG). Anki 26 Stats is WebEngine + Svelte/D3 SVG, not CSS bars.

**1. Vendored Chart.js in local AnkiWebView / QWebEngine** — best
- Closest to Anki Stats: doughnut (Card mix), bar (Future due), line (reviews).
- `legend.position:'bottom'`, datalabels off, hover for counts — no text in slices.
- Ship `chart.umd.min.js` in the add-on; `file://` or inlined `stdHtml` — no CDN.
- Theme from `theme_manager.night_mode` + existing `_MIX_COLOR`; chart ~120px tall, legend wraps to one column.
- Cost: second WebEngine beside the Grok pane (already gated if WebEngine is missing).

**2. Python SVG + `QSvgWidget` + QLabel legend**
- Pie/bar/line as `viewBox` SVG; QtSvg already ships (Anki icons); sharp at 128px.
- Legend under the widget (swatch + name + n); never paint labels on thin slices.
- Do not put `<svg>` in QTextBrowser — Qt rich text ignores it. Split the dock: chart strip, then the existing browser for Strengths.
- Line axes are hand-rolled; no hover unless you add Qt mouse events.

**3. Custom `QPainter` widgets (no extra libs)**
- `paintEvent` pie + grouped bars + polyline; fills from `palette()` / night_mode.
- Legend `QWidget` under the chart; tooltips on hover.
- Always present on Anki Qt6 — no matplotlib, QtCharts, or WebEngine.
- Stats-like only if you draw ticks/grid yourself; lowest dependency risk.

**4. matplotlib PNG → `QLabel`**
- Anki 26 does **not** ship matplotlib/numpy; you’d vendor ~30MB or make it optional.
- Agg at 2× DPR, `legend` below the axes; must redraw on dock resize or it blurs.
- Looks like Anki 2.0 Stats, not current SVG Stats.

**5. Qt Charts (`QChartView`)** — worst
- API fits (QPieSeries, legend bottom, `ChartThemeDark`).
- `PyQt6.QtCharts` is usually **absent** from Anki’s PyQt → `ImportError` on owner boxes. Not a sole renderer.

Keep the `Learning N · Young N · Mature N` strip under the legend for accessibility. Do not put labels inside segments.
