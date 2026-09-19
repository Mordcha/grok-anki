# Beat 11 chart decision (Chief + Grok CLI intent)

Owner Card mix is broken: labels inside thin CSS stacked-bar segments wrap letter-by-letter.

## Why Anki Stats charts did not appear yet (honest)
Previous beats drew **HTML/CSS percentage bars inside QTextBrowser**, not Anki’s Stats graphs.
- Anki Stats uses its own graph pipeline (graphs JS / backend aggregation) in the Stats window — not a public “drop pie chart into dock” API we reused.
- CSS bars looked like “charts” in gates but fail when the dock is narrow (text forced into thin segments).
- That was a delivery miss vs owner ask — fix in Beat 11 with a real renderer.

## Ranked options for narrow dock (~25% width)
1. **Best: stacked bar + legend underneath** (color swatch · Learning N · Young N · Mature N). No text inside segments. Inline SVG or HTML/CSS bar only.
2. **Vertical bar chart** (categories on X, counts on Y) + legend; matplotlib or SVG PNG embedded in report HTML.
3. **Donut/pie** with legend only (no slice labels); good for mix, worse for many categories.
4. **Chart.js / uPlot via QWebEngine** local file (no CDN) — closest to Anki Stats look; heavier.
5. **Worst: keep labels inside segments** — reject.

Ship Beat 11 with (1) for Card mix + Due soon; add (2) or (4) for Future due if time.
