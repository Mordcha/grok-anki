# Beat 13 — research (14 Notion items)

Date: 2026-09-20  
Repo: `/workspace/grok-anki` (`addon/` package `grok_anki_spike1`, **0.13.0-beat12**)  
Meter: SuperGrok  
Mode: **research only** — no product code in this packet.

Owner lock: `out/beat13-owner-lock.md`  
Prior Ship: Beat 12 @dbabe08 — Chart.js 4.4.8 in Tutor `QWebEngineView`, `printToPdf`, `grok_anki_web` sign-in, Lesson `PATH_CLIPBOARD_BARE`, no collection writes.

Color #13 **LOCKED**: This deck + Collection fill `#2d5a52` + soft border. Not the three prior color suggestions.

## How this was researched

Read current code, tests, and Beat 12 gates. Recommendations name **this repo’s files/APIs**, not a greenfield rewrite. Beat 12 four Ship graphs (pie + FSRS stability / retrievability / difficulty) stay Chart.js canvases; leftover Beat 11 SVG/PNG bars are what items 1/4 replace or constrain.

## Beat 12 surfaces that must not regress

| Surface | Where | Rule |
|---|---|---|
| Chart.js pie + 3 FSRS hists | `graphs.py` + `report_html._graphs_html` + `_CHART_BOOT` | Keep `CHART_RENDERER=chartjs`, vendored `addon/web/chart.umd.min.js` 4.4.8, no CDN |
| Data | `collect_graph_payload` → `mw.col._backend.graphs(search=..., days=365)` then CardRow fallback | Do not drop backend path |
| PDF | `report_pdf.print_report_pdf` → `QWebEnginePage.printToPdf` ~800px offscreen, `window.scrollTo(0,0)` | Do not print the skinny dock; md/json stay sidecars |
| Grok profile | `web_profile.PROFILE_DIRNAME=grok_anki_web` used only by `grok_pane.py` | Report stays `grok_anki_report` |
| Lesson | `open_grok.open_clipboard_bare` — copy prompt, **never** `?q=` with fronts | Mode B caps 100/200 unchanged |
| Menubar mnemonic | `TOOLS_MENU_MNEMONIC="&Grok Tutor"` | Keep access key G |
| No collection writes | no `notesInfo` / field dump / card generation | Jump (item 3) is the only grey area — see that item |

---

## 1. Fixed-size Chart.js cards (dock + PDF)

**Summary.** Pie/hist canvases currently grow with the parent. `.grok-hist-wrap` is `width: 100%` (`addon/web/report.css`). Chart.js boot uses `responsive: true` + `maintainAspectRatio: false` (`report_html._CHART_BOOT`). Dock at 620px or the 800px PDF webview therefore paints near-full-bleed hists. Opening the same HTML in a browser is worse (viewport-wide). Pie is already capped (`180px`, print `280px`) but hists are not.

**Recommended approach**

1. **CSS card, not Chart.js “fixed pixels”.** Keep `responsive: true` so the canvas fills the *card*, not the page. Add a `.grok-chart-card` wrapper in `report_html._graphs_html` (and the three leftover charts once item 4 lands).
2. **Concrete limits** in `addon/web/report.css` (inlined into HTML, so PDF sees them):

   | Card | Dock (screen) | PDF / `@media print` | Floor (narrow dock) |
   |---|---|---|---|
   | Pie wrap | `180×180`, `max-width: 180px` | `220×220` (not 280 — 280 already feels large vs Stats crop) | `140×140` at `max-width: 360px` |
   | Hist wrap | `max-width: 420px`, height `180px`, `margin: 0 auto` | `max-width: 480px`, height `200px` | height `160px`; horizontal scroll if ticks clip |
   | Page | `body.grok-report { max-width: 800px }` | already `width: 760px` | unchanged |

3. Chart.js options (same boot): keep `maintainAspectRatio: false`; set `animation: false` (PDF paint is a 1500ms timer in `report_pdf.CHART_PAINT_MS` — animation fights that); `resizeDelay: 50`. Do **not** switch to `responsive: false` with huge `width`/`height` attributes.
4. PDF path stays `report_pdf.print_report_pdf(..., width=800)`. The 800px offscreen view is the **page** width (Anki Stats `saveImage` pattern). Cards inside that page stay ≤480px, centered — that is what “PDF not full-bleed” means. `printToPdf` uses print CSS; set the same max-width on **screen** so a browser open of the HTML is not full-bleed either.

**Alternatives rejected**

- Print the dock webview as-is: Beat 12 already rejected this; dock is 128–320px.
- `responsive: false` + giant canvas: blurry or huge files; PDF and dock would disagree.
- CSS `transform: scale(...)`: blurry on printToPdf.
- Anki Svelte `/graphs` embed: Beat 12 owner reject.
- Raising pie print size to 280px further: already in CSS; owner now wants a *limit*, not more growth.

**Risk / Beat 12 regress.** Low if pie/FSRS canvas ids (`grok-chart-pie` etc.) and `grokDumpCharts` stay. AUTO crops in `report_panel._dump_chart_pngs` use those ids. Tests assert `<canvas id="grok-chart-pie">`. Visual: hists will look smaller in the 800px PDF than Beat 12 desktop PDF — that is the point.

**Open questions.** None.

---

## 2. One expandable tree (kill “(listed under Subdecks)”)

**Summary.** `format_report_html` currently emits, in order: optional `<h2>Subdecks</h2>` + per-child `<details open>` (`_subdeck_details`), then graphs, leftover bars, then `<h2>Strengths</h2>` / `<h2>Weaknesses</h2>`. `deduped_weaknesses` drops Weaknesses whose leaf was already listed under Subdecks and prints **`(listed under Subdecks)`** (`report_html.py` ~1128–1130). Tests lock that string (`tests/test_report_html.py`). Parent leftover whose leaf equals This-deck leaf is already omitted (Beat 11).

`build_deck_report` (`local_agg.py`) already has the data: parent **exact** cluster (`deck:"Name" -deck:"Name::*"`) + each child exact (or grouped `deck:"Name::*"` when the tree is huge). `rank_clusters` then splits the same objects into strengths vs weaknesses — duplicate listing, not duplicate queries.

**Recommended approach**

1. **One tree in HTML**, not a new aggregator. Keep `build_deck_report` queries. Add a Qt-free helper (in `report_html.py` or `local_agg.py`):

   `combined_cluster(clusters) -> Cluster` — rollup of sampled children+parent (sum `count`/`dueish`/horizon; weighted means). No extra `find_cards`. Honest: this is the sampled tree, not a second full `deck:"Name"` scan (`PER_CLUSTER_CAP=80` already applies per node).

2. **Markup** (works in QWebEngine without JS; PDF keeps carets):

   ```html
   <section class="grok-tree">
     <details class="grok-node grok-node-root" open>
       <summary>…collapsed row…</summary>
       <!-- parent combined detail -->
       <div class="grok-children">
         <details class="grok-node">…subdeck…</details>
       </div>
     </details>
   </section>
   ```

   Native `<details>` **is** the caret. Do not invent a JS tree widget.

3. **This deck with children** (`BREAKDOWN_SUBDECK`): root = combined stats of the scope; children = current `_subdeck_details` list (parent leftover still omitted). Jump ↗️ lives on child titles (item 3).
4. **Collection / leaf This deck** (no children): one list of clusters as the same `<details>` rows (item 9). Sort weak → watch → strong → new so the tree still *means* Strengths/Watch/Weaknesses without three H2s. Badge carries the tier. Optional `<details>` group headers (“Watch”, “Weak”) are extra chrome — skip unless the list is long; the badge is enough.
5. **Delete** `_section("Strengths"…)`, Weaknesses H2, and the `(listed under Subdecks)` branch. Keep `deduped_weaknesses` unused or delete once tests move. Markdown/JSON export (`export_report.format_export_markdown`) can keep Strengths/Weaknesses headings — that is a file, not the dock tree. (If Chief wants export to match, cheap follow-up.)

**Alternatives rejected**

- Second `deck:"Name"` query for “true” combined: extra scan, disagrees with capped children, not needed for a caret tree.
- Keep Subdecks H2 + only hide the placeholder: does not match “ONE expandable tree”.
- Nested tag `::` tree for Collection: schema tags are already the grouping key; faking a deck tree from tags is wrong (Deck schema).
- React/JS tree: QWebEngine already runs Chart.js; a second UI framework is scope.

**Risk / Beat 12 regress.** Medium-low. Beat 12 gate included “Subdecks vs Weaknesses leaf dedupe” — the *goal* stays (no duplicate Radiology row); the *placeholder copy* goes away. Tests `test_html_subdeck_details_sections` and `test_html_human_labels_and_framing` must change (`<h2>Strengths</h2>` / `(listed under Subdecks)`). Graphs ids unchanged if item 5 only moves the block.

**Open questions.** None. Collection without subdecks = flat expandable list, not a fake hierarchy.

---

## 3. Jump ↗️ + back/forward history

**Summary.** Subdeck titles are HTML in the report webview (`grok_anki_report` profile). There is **no** link interceptor today (`acceptNavigationRequest` unused; `javascript:` is forbidden by the sanitizer). `current_deck_name` only **reads** `col.decks`. This deck runs `_set_mode(MODE_DECK)` + `build_deck_report(src, name)` (`report_panel.py`). Grok pane (`grok_pane.py`) has a chrome row that is **hidden while docked** (`bar_w.setVisible(bool(dock.isFloating()))`).

**Recommended approach**

1. **Jump link in HTML**, next to child titles (not the root):  
   `<a class="grok-jump" href="grok-anki:jump?deck=PA::Radiology" title="This deck">↗️</a>`  
   Escape the query with `urllib.parse.quote`. Put the link in `<summary>` with `onclick="event.stopPropagation()"` so it does not toggle `<details>`. Never `javascript:` / `anki:` / `pycmd`.
2. **Intercept in the report page**, not AnkiWebView. Subclass `QWebEnginePage` in `report_panel._make_report_webview` (or a tiny `report_page.py`): override `acceptNavigationRequest`; if scheme `grok-anki` and host/path `jump`, parse `deck`, return `False`, call Python. Leave `http(s)` and `file` alone (Chart.js `setHtml` base is `QUrl.fromLocalFile(chartjs_dir())`).
3. **Select + This deck.** Resolve `did` via `mw.col.decks.id_for_name(name)` (fallback `decks.id(name)`). Then `mw.col.decks.select(did)` and `_open_this_deck()`. Do **not** call extra `col.save()`. Refresh Deck Browser if visible (`mw.deckBrowser.refresh()` / `mw.reset()` only if already on that screen — do not yank the user out of review).
   - Honest: Anki `DeckManager.select` writes collection config `curDeck` / `activeDecks`. That is the same write as clicking a deck in the deck list. It is **not** a note/card/schema write. Treat as user-initiated navigation. If Chief later forbids even `curDeck`, fall back to setting addon `_scope` without `select()` — then Anki’s highlighted deck would lag the report.
4. **History** in Python (not the webview): `list[str]` of full deck names + index. Jump and This deck push (truncate forward). Back/forward pop and run the same select+refresh. Cap ~50.
5. **Buttons top-left of Grok.** Literal read: `grok_pane.py` always-visible thin bar (today it is floating-only). Two `QPushButton` `←` / `→`, objectNames `grok_anki_nav_back` / `grok_anki_nav_forward`, flat, grey `#9a9a9a`, disabled+grey `#5a5a5a` when that side of history is empty. Tooltip “Previous deck” / “Next deck”.
   - Shared module (e.g. `nav_history.py`) so Report This deck / jump / Grok buttons share one stack.
   - Also put the same two buttons on the Report `title_row` (currently Grok | stretch | Refresh). After item 12 tabify, history would otherwise be invisible on the Report tab — that is where jumps happen. Duplicate chrome, one history.

**Alternatives rejected**

- `QWebChannel`: heavier, another inject, not needed for one command.
- AnkiWebView `pycmd`: report is a plain `QWebEngineView` by design (Beat 12 isolated `grok_anki_report` profile). Do not switch the report to `AnkiWebView`.
- Only change addon scope, do not `select()`: contradicts “select that deck”.
- Browser-style webview back (`_view.history()`): that is grok.com history, not deck history.

**Risk / Beat 12 regress.** Medium. New page subclass must not break `setHtml(..., base)` or Chart.js file URLs. `select()` is the only collection-config write in the beat — document in CHANGELOG. Grok pane bar becoming visible while docked is a small layout change; keep Put back floating-only.

**Open questions.** None that block. `select()` = Anki current-deck write; proceed unless Chief forbids it.

---

## 4. Unify Tier mix, Future due, Due soon → Chart.js

**Summary.** Beat 12 Ship is only pie + three FSRS hists. Tier mix / Future due / Due soon are still Beat 11 leftover `inline-svg` + PNG data-URI + CSS `_h_bar` (`report_html._mix_chart`, `_vbar_chart`, `_h_bar`). Tests `test_html_future_due_is_vbar_svg` lock SVG. `graphs.payload_from_proto` already receives `GraphsResponse` (includes `future_due`) but **does not parse it**.

**Recommended approach**

1. **Extend `GraphPayload` / `to_chart_dict`** in `graphs.py` with three optional dicts: `tier_mix`, `future_due`, `due_soon`. Keep existing pie/FSRS keys so Beat 12 boot still works.
2. **Tier mix.** Chart.js doughnut (same pie card size, same legend-below pattern). Data: existing `tier_mix_counts` + `_TIER_COLOR` (`#2e7d32` / `#f9a825` / `#c62828` / `#616161`). Not a new backend call.
3. **Future due.** Prefer proto `resp.future_due` (map day-offset → count; `have_backlog` if present). Rebin for a **narrow dock**: do **not** draw 365 daily bars at 128px (Beat 12 research: tick density fails).  
   - Dock + default: 5 buckets already in `due_horizon_counts` (Overdue / Today / 1–7d / 8–30d / Later) as Chart.js **bar with axes** (dark ticks, `maxTicksLimit` 5, `_DUE_COLOR`). That is “Anki-style” at Tutor width.  
   - PDF 800px: same 5 buckets unless proto map is cheap to rebin to ~12–20 ticks (`maxTicksLimit: 8`). Dual-axis Reviews overlay is Anki Stats-specific — skip in this beat (Beat 12 owner already deferred Future due unless cheap).
4. **Due soon.** Chart.js **horizontalBar** (`type: "bar", indexAxis: "y"`). Labels = compacted cluster names; values = `due_load` (or dueish count). Height `max(120, 22 * n)`. Cap/sort from item 8. Axes on; no in-bar text (Beat 11 letter-stack lesson).
5. **Boot.** Extend `_CHART_BOOT` with three `new Chart(...)` against `#grok-chart-tier` / `#grok-chart-future` / `#grok-chart-due-soon`. Add ids to `grokDumpCharts` for optional AUTO crops.
6. **Fallback.** If WebEngine is missing, `QTextBrowser` path may still need leftover SVG — keep the Python SVG helpers but stop calling them from `format_report_html` when `CHART_RENDERER==chartjs` (the live path).

**Alternatives rejected**

- Leave SVG for these three: contradicts “unify … to Chart.js”.
- Daily Future-due at dock width: unreadable (same failure Beat 12 listed).
- Plotly / Anki D3 vendor: Beat 12 chose Chart.js MIT; do not add a second lib.
- Dual-axis Future due + Reviews: not cheap; not in the 14.

**Risk / Beat 12 regress.** Low-medium. Payload/boot changes must not break pie/FSRS when the new dicts are empty. `html_looks_like_field_leak` allows `class="grok-chart"` canvases; no new `<img>`. Tests that require Future due SVG must flip to canvas.

**Open questions.** None.

---

## 5. Graphs at TOP of Tutor panel

**Summary.** Current `format_report_html` order: h1 → `_scope_line` → tier badges → **Subdecks tree** → `_graphs_html` (pie/FSRS) → leftover Tier mix / Future due / Due soon → Strengths / Weaknesses → Lesson.

**Recommended approach.** After item 6 header (H2 leaf + muted line + item 12 refresh time), emit **all** Chart.js cards (`_graphs_html` + the three from item 4), then the tree (item 2). One function `format_report_html` reorder; no new files.

Suggested body order:

1. Header (item 6) + refresh time (item 12)
2. Card counts pie, FSRS hists, Tier mix, Future due, Due soon
3. Expandable tree (item 2 / 9)
4. Lesson block (only after Lesson press)

**Alternatives rejected**

- Graphs above the H2 title: title would sit under a pie; worse.
- Keep Subdecks above graphs: that is the bug (owner wants graphs first).
- Sticky CSS `position: sticky` graphs: fights printToPdf and narrow scroll.

**Risk / Beat 12 regress.** Low. Canvas ids unchanged. Tests that split HTML on `<h3>Card counts</h3>` vs Subdecks (`test_html_subdeck_details_sections`) must use a new split (tree comes *after* graphs).

**Open questions.** None.

---

## 6. This deck H2: leaf prominent; *(includes subdecks)* muted under

**Summary.** `_scope_line` is a `<p>`: **This deck:** + `_deck_name_html` (already leaf via `leaf_deck_label`) + inline `<i>(includes&nbsp;subdecks)</i>`. Tests assert `"This deck:"` in HTML (`test_report_html.py`, export markdown, `format_report` plain text).

**Recommended approach.** Change `_scope_line` only for `MODE_DECK`:

```html
<h2 class="grok-deck-title" title="full::path">Takoboto Vocabulary N2 (almost there)</h2>
<p class="grok-deck-sub"><i>(includes subdecks)</i></p>
```

CSS: title 16–18px, `margin-bottom: 2px`; sub `color: var(--fg-subtle)`, 11–12px, no nowrap requirement if it sits on its own line. Omit the muted line when `breakdown != BREAKDOWN_SUBDECK` (leaf with no children). Collection: `<h2>Collection</h2>` + existing cap sentence as muted `<p>`. Drop competing `<h1>Grok Tutor report</h1>` (item 12 tab is already “Report”) or keep it as a visually smaller page label — prefer **drop h1** so the leaf is the hero.

Plain `format_report` / export markdown can stay `This deck: {leaf}` plus `Subdecks included` — those are files, not the dock. If we change them, update `test_deck_report.py` / `test_export_report.py` / `test_local_agg.py`.

**Alternatives rejected**

- Keep “This deck:” prefix in the H2: fights “leaf deck name prominent”.
- Put includes-subdecks in the H2 itself: that is today’s cramped line.

**Risk / Beat 12 regress.** Low. Tooltip full path stays (`title=`). Leaf helper stays `grouping.leaf_deck_label`.

**Open questions.** None.

---

## 7. Anki-dark short scrollbar

**Summary.** Report is Chromium inside `QWebEngineView`. Default overlay/native bar is a **tall light track** on Linux/Windows — not Anki night. `report.css` has no scrollbar rules. Qt stylesheets on `QWebEngineView` do **not** style Chromium scrollbars. `QTextBrowser` fallback (no WebEngine) uses Qt’s bar.

**Recommended approach**

1. **Page CSS** in `addon/web/report.css` (Anki night-shaped, thin):

   ```css
   html { scrollbar-width: thin; scrollbar-color: #5a5a5a #2c2c2c; }
   ::-webkit-scrollbar { width: 8px; height: 8px; }
   ::-webkit-scrollbar-track { background: #2c2c2c; }
   ::-webkit-scrollbar-thumb {
     background: #5a5a5a; border-radius: 8px; border: 2px solid #2c2c2c;
   }
   ::-webkit-scrollbar-thumb:hover { background: #6e6e6e; }
   ```

   Track = `--canvas` (`#2c2c2c`) so the bar does not read as a light column. 8px + 2px border ≈ Anki’s “short” thumb.

2. **QTextBrowser fallback** (report_panel): widget stylesheet `QScrollBar:vertical { width: 8px; background: #2c2c2c; }` + handle `#5a5a5a`, add/sub-line height 0.
3. Do **not** restyle the Grok pane (`grok.com` has its own CSS). Do not enable overlay scrollbars via Chromium flags.

**Alternatives rejected**

- Qt stylesheet on the webview: does not reach Chromium.
- `QWebEngineSettings.ShowScrollBars = False`: hides scroll, worse.
- Wide 16px Anki desktop bar: owner asked **short**, not a clone of the main window.

**Risk / Beat 12 regress.** None for graphs/PDF. Print CSS can hide scrollbars (`@media print { ::-webkit-scrollbar { display: none } }`).

**Open questions.** None.

---

## 8. Due soon by tags ≤10, soonest first

**Summary.** `due_load_bars` returns **all** clusters, original order, as `(label, due_load)` where `due_load = dueish/sampled`. Heading already uses `grouping_noun` → “Due soon by tags|subdecks|decks”. No cap, no sort. `CLUSTER_CAP=40` is the aggregator cap — leave it.

**Recommended approach.** New helper next to `due_load_bars` (e.g. `due_soon_top(clusters, limit=10)`):

- Filter `error is None` and `count > 0` and `due_load > 0` (or include overdue-only).
- Sort **soonest / most urgent first**: `(-overdue_frac, -due_today, -due_load, -due_week)`. `due_load` alone is “share in dueish queues”, not calendar soonest; horizon ints already exist on `Cluster`.
- Slice `[:10]`.
- Heading unchanged (`Due soon by tags` when `BREAKDOWN_SCHEMA`).

Chart.js (item 4) consumes this list. CSS `_h_bar` path dies with item 4.

**Alternatives rejected**

- Cap `CLUSTER_CAP` to 10: would starve the tree.
- Sort alphabetically: not “soonest”.
- Only apply on Collection/tags: the note says “by tags” because that is the Collection heading; same cap on subdecks/decks.

**Risk / Beat 12 regress.** None. Tests that `assert bars` still pass if the pair report has dueish rows; add an explicit “≤10 and sorted” unit.

**Open questions.** None.

---

## 9. Collapse row detail (badge + D/S; 1–3 cols)

**Summary.** `_cluster_block` always paints the full table (Cards, ease, lapses, interval, due soon, overdue, difficulty, stability, retrievability) with the badge **under** the title (Beat 11 wrap fix). No collapsed state. No grid.

**Recommended approach**

Collapsed `<summary>` (one line, nowrap-ish):

- name (`_label_html` / leaf)
- tier badge (`_tier_badge`)
- Difficulty + Stability only (`D 6.2` / `S 4.0d`; omit if 0)
- jump ↗️ if subdeck (item 3)

Expanded inner: today’s full `_cluster_block(..., show_title=False)`.

Layout CSS:

```css
.grok-tree-grid {
  display: grid;
  gap: 10px 12px;           /* spacing between rows */
  grid-template-columns: 1fr;
}
@media (min-width: 420px) { .grok-tree-grid { grid-template-columns: 1fr 1fr; } }
@media (min-width: 640px) { .grok-tree-grid { grid-template-columns: 1fr 1fr 1fr; } }
```

Dock 128–360px → 1 col; ~480px → 2; PDF 760–800px → 3. Nested subdecks stay a single column *inside* the parent `<details>` (a 3-col nested tree is unreadable); the **Collection / sibling** list is what grids 1–3.

Click-to-expand = native `<details>` (no extra JS). Default **collapsed** (unlike today’s `<details open>` on every subdeck). Root combined node can start `open`.

**Alternatives rejected**

- JS accordion: `<details>` already works in QWebEngine and printToPdf.
- Always 3 columns: broken at `DOCK_MIN_WIDTH=128`.
- Keep badge-under-title full table as the only view: contradicts the item.

**Risk / Beat 12 regress.** Low. Badge HTML stays. Tests that look for `"Average ease"` still pass in expanded markup (always in the HTML, just inside `<details>`). If a test looks at *visible* chrome only, dumps still contain the fields.

**Open questions.** None.

---

## 10. Export save-as dialog; remember last dir; confirm every time

**Summary.** Beat 5 explicitly **no QFileDialog**. `export_current` → `default_export_dir` (`$ANKI_BASE/grok-anki-exports/` or `~/Documents/GrokTutor/` or `GROK_ANKI_BEAT12_EXPORT_DIR`) → write timestamped pdf+md+json → `reveal_in_file_manager`. `prefs.save_prefs` currently **rewrites the whole JSON as `{"dock_side": ...}` only** — adding a key without a merge will wipe dock side or last dir.

**Recommended approach**

1. Interactive (not AUTO): `QFileDialog.getSaveFileName(mw, "Export Grok Tutor report", str(last_dir / timestamped_stem() + ".pdf"), "PDF (*.pdf)")`. Empty return = cancel, **no write**. User must click Save every time (do not add a “don’t ask again”).
2. Remember **directory only** in `grok_anki_prefs.json` as `last_export_dir`. File stays beside `grok_anki_web`, never inside it.
3. **Fix `prefs.py` to merge**: `load` → update keys → write `{dock_side, last_export_dir}`. Change `dock_chrome.set_global_dock_side` to load-merge-save so Export cannot clobber side and vice versa.
4. After confirm: write PDF to that path; md/json sidecars same stem; Lesson PDF if in memory (existing). Then reveal (existing), unless AUTO.
5. **AUTO / tests unchanged:** if `GROK_ANKI_BEAT12_EXPORT_DIR` (or older `BEAT5`…`BEAT11` env) or `_auto_env()`, skip the dialog and write to that dir. Bot prove must not hang on a modal.

**Alternatives rejected**

- `getExistingDirectory` then auto-name: owner wants Save confirm each time.
- Remember full filename and overwrite: contradicts confirm-each-time.
- `aqt.utils.getSaveFile` if it auto-appends without a modal on some platforms — prefer explicit `QFileDialog` parented to `mw`.

**Risk / Beat 12 regress.** Medium if AUTO is forgotten (CI would block on a dialog). Low if env short-circuit stays first in `export_current`. Prefs merge is mandatory or Beat 8 dock-side persistence breaks.

**Open questions.** None.

---

## 11. Lesson: enlarge/focus Grok, Auto mode, best-effort paste

**Summary.** `open_lesson` → `open_clipboard_bare` copies the prompt, loads **`https://grok.com`** (no `?q=`), tooltip “paste Lesson (Ctrl+V)”, `grok_pane.focus_pane()`. Tests lock `result.url == GROK_ORIGIN`, `len(url) <= LESSON_URL_MAX` (32), `"?q=" not in url`, path `PATH_CLIPBOARD_BARE`. Beat 10 skipped composer JS as brittle. Grok **button** stays aggregates-only `open_sanitized` (`?q=` OK when small).

Observed grok.com (2026-08-05 field guide, not official xAI): `https://grok.com/?mode=auto` switches the model control to Auto **without** a prompt param. `?model=` is a no-op. `?q=` still auto-submits and 414s on Lesson fronts.

**Recommended approach** (layered; each layer may fail):

1. **Keep `PATH_CLIPBOARD_BARE`.** Still copy the full prompt. Still never put fronts in `?q=`. Privacy B / caps unchanged.
2. **Auto via tiny URL, not a DOM click.** Load `https://grok.com/?mode=auto` (27 chars, under `LESSON_URL_MAX=32`). Still no `q=`. Update tests that assert exact `GROK_ORIGIN`; keep assertions `"?q=" not in url` and `len(url) <= 32`. Dump `url_has_q` already keys off `?q=`.
3. **Focus + enlarge.** `grok_pane.focus_pane()` (exists). After item 12 tabify: `grok_dock.raise_()` so the Grok tab is selected. `mw.resizeDocks([grok_dock], [max(current, int(mw.width()*0.40))], Horizontal)` to widen the tab stack. Do **not** float. Do **not** create a second profile.
4. **Best-effort paste JS** on the **Grok** page only (`grok_anki_web`), after `loadFinished` + ~800ms: focus `textarea, [contenteditable="true"]`; try `document.execCommand("paste")`; if composer still empty, `execCommand("insertText", false, prompt)` / `InputEvent` with a Python-injected string (truncate if huge). Enable `QWebEngineSettings.JavascriptCanAccessClipboard` + `JavascriptCanPaste` **on the Grok page only**, not the report page. Never auto-submit. Tooltip remains the Ctrl+V fallback.
5. If `?mode=auto` becomes a no-op, fallback JS: click a control whose text is `Auto` in the mode picker — last resort, logged, no crash.

**Alternatives rejected**

- `?q=` Lesson prompt: HTTP 414; Beat 10 lock.
- Rely on clipboard paste alone: Chromium often blocks `execCommand("paste")` without a user gesture — hence insertText fallback.
- Navigate grok.com with a bookmarklet / userscript store: extra surface, clobbers nothing we own but is more brittle than `?mode=auto`.
- Changing Grok **button** path: out of scope; stays aggregates `?q=`.

**Risk / Beat 12 regress.** Medium on the Grok pane (DOM/JS). Mitigate: paste/Auto failure must still leave clipboard filled and grok.com loaded — same Beat 10 UX. Do not touch `grok_anki_web` storage path. Report webview JS stays Chart.js-only.

**Open questions.** None that block. Auto is best-effort; clipboard remains the guarantee.

---

## 12. Report|Grok tabs at TOP; title “Report”; tips Undock / Close panel

**Summary.** Two sibling `QDockWidget`s (`grok_anki_report`, `grok_anki_spike1`) on the same side; Qt stacks them, **not** tabified. Report title is `Grok Tutor report · HH:MM:SS` via `status_line` + `_dock.setWindowTitle` (`chrome.STATUS_LINE_FMT`). That **is** the tab title if we tabify. Tips: `TIP_DOCK_CLOSE="Close this pane"`, `TIP_DOCK_FLOAT="Float / undock this pane"` (`dock_chrome.annotate_titlebar_buttons` on `qt_dockwidget_closebutton` / `floatbutton`). Tests lock those strings and `dock_title=Grok Tutor report · …`.

**Recommended approach**

1. **Tabify, do not merge webviews.** After both docks register (`report_panel._ensure_dock` + `grok_pane._ensure_dock`):

   ```python
   mw.tabifyDockWidget(report_dock, grok_dock)
   mw.setTabPosition(qt_area(side), QTabWidget.TabPosition.North)
   ```

   Call again from `dock_chrome.apply_side_to_dock` so left/right move keeps tabs. Profiles stay split (`grok_anki_report` vs `grok_anki_web`).

2. **Tab titles.** `DOCK_TITLE = "Report"` (not “Grok Tutor report”). Grok stays `GROK_DOCK_TITLE = "Grok"`. **Stop** putting the clock in `setWindowTitle`.
3. **Refresh time inside Report HTML** only: `<p class="grok-refresh">Refreshed 19:50:01</p>` under the H2 (item 6). Pass the timestamp into `format_report_html`. Refresh button stays in the Report toolbar (not in the tab).
4. **Tips** in `chrome.py`: `TIP_DOCK_FLOAT = "Undock"`, `TIP_DOCK_CLOSE = "Close panel"`. `dock_button_tooltip` already maps objectName substring `float` / `close`.
5. Raise Report tab on Report menu / This deck / Collection; raise Grok tab on Grok button / Lesson (item 11).

**Alternatives rejected**

- Single `QDockWidget` + inner `QTabWidget`: one Close/Float, but merges two WebEngine parents and risks profile mistakes; bigger regress vs Spike 1 isolation.
- Tabs on the bottom (`South`, Qt default for right docks): contradicts “at TOP”.
- Keep time in the tab: contradicts the item.

**Risk / Beat 12 regress.** Medium layout. First-open AUTO proof grabs may show the Grok tab if Lesson auto-runs (Beat 10 AUTO calls `open_lesson`). Explicitly `report_dock.raise_()` before `_grab_proof`. `menu_dump` / `dock_title=` dump string changes — update AUTO expectations.

**Open questions.** None.

---

## 13. DONE color: `#2d5a52` fill + soft border (This deck + Collection)

**Summary.** `_style_primary` is bold + `padding: 4px 6px` for Export / This deck / Collection / Lesson. No fill. Checkable This deck / Collection use a `QButtonGroup`. Owner lock: **this** color, not the three earlier suggestions.

**Recommended approach.** New `_style_mode_button` in `report_panel.py` (or a string in `chrome.py`):

```css
QPushButton#grok_anki_this_deck,
QPushButton#grok_anki_collection {
  background-color: #2d5a52;
  color: #e8e8e8;
  border: 1px solid rgba(232, 232, 232, 0.22);
  border-radius: 4px;
  padding: 4px 6px;
}
QPushButton#grok_anki_this_deck:checked,
QPushButton#grok_anki_collection:checked {
  border: 1px solid rgba(232, 232, 232, 0.40);
}
QPushButton#grok_anki_this_deck:hover,
QPushButton#grok_anki_collection:hover {
  background-color: #346860;
}
```

Export / Lesson stay current primary (bold, default Qt). Grok / Refresh / Put back stay secondary flat. Do not restyle the menubar.

**Alternatives rejected**

- The three prior suggestions (not in-repo; owner lock forbids them).
- Also painting Export/Lesson teal: item says This deck + Collection only.
- Anki palette `Highlight`: can be near-white (Beat 9 already guards that for bars).

**Risk / Beat 12 regress.** None functional. Visual only on two buttons.

**Open questions.** None.

---

## 14. Menubar: Collection / Export / Lesson / Report (alpha); This deck last behind a divider

**Summary.** Top-level **Grok Tutor** (`tutor_menu.py`, after Help) currently inserts via `TOOLS_MENU_ACTIONS`:

`Report`, `Grok pane`, `This deck`, `Dock left`, `Dock right`

Collection / Export / Lesson exist only as **dock toolbar** buttons. `ordered_insert_index` + `add_tutor_action` keep that order. Tests lock the 5-item list (`test_chrome.py`).

**Recommended approach**

1. Add `MENU_COLLECTION`, `MENU_EXPORT`, `MENU_LESSON` in `chrome.py`. Wire `QAction`s in `report_panel.setup` to existing ` _set_mode(MODE_COLLECTION)`, `export_current`, `open_lesson`.
2. New `TOOLS_MENU_ACTIONS` (insert order):

   ```
   Collection
   Export
   Lesson
   Report
   Grok pane
   Dock left
   Dock right
   ──────────   (QMenu.addSeparator)
   This deck
   ```

   Alphabetical **among the four named items**. Do **not** drop Grok pane / Dock left / Dock right (not in the Notion line, still required chrome). This deck last, after a real separator (`tutor_menu.add_tutor_action` needs a separator API, or add it once in `setup` after the dock-side actions).
3. Keep `&Grok Tutor` mnemonic. Keep `FORBIDDEN_TOOLS_TOP_LEVEL`. Keep parent = menubar, not Tools.

**Alternatives rejected**

- Also alphabetize “Grok pane” into the four: would sit between Export and Lesson and was not asked.
- Remove Dock left/right from the menu: no other UI would set side except the menu.
- Put This deck in alpha (“This deck” after Report): contradicts “at bottom behind horizontal divider”.

**Risk / Beat 12 regress.** Low. `test_tools_submenu_structure` / `ordered_insert_index` tests must update. Access key G on the **menu title** stays.

**Open questions.** None. Grok pane + Dock left/right stay in the menu above the divider.

---

## Cross-cutting build order (for the later code beat)

Not this packet. Suggested DAG so Chart.js and Lesson do not thrash:

| Wave | Items | Why |
|---|---|---|
| A | 13, 7, 12, 14 | Chrome-only; 12 before 11 (Lesson raises a tab) |
| B | 6, 5, 1, 4, 8 | Header + graph order + card size + leftover → Chart.js + due-soon cap |
| C | 9, 2, 3 | Collapsed rows → one tree → jump links need titles |
| D | 10, 11 | Export dialog (prefs merge); Lesson Auto/paste/enlarge |

Version for that beat: `0.14.0-beat13`. This research packet does **not** bump `HUMAN_VERSION`.

## Files the later beat will touch (preview)

| File | Items |
|---|---|
| `addon/web/report.css` | 1, 5, 6, 7, 9 |
| `addon/report_html.py` | 1, 2, 3, 4, 5, 6, 8, 9, 12 |
| `addon/graphs.py` | 4, 8 |
| `addon/report_panel.py` | 3, 10, 11, 12, 13, 14 |
| `addon/grok_pane.py` | 3, 11, 12 |
| `addon/chrome.py` | 12, 13, 14 |
| `addon/tutor_menu.py` | 14 |
| `addon/dock_chrome.py` | 12, 14 (tabify on side change) |
| `addon/open_grok.py` | 11 (`?mode=auto`) |
| `addon/prefs.py` | 10 (merge + `last_export_dir`) |
| `addon/export_report.py` | 10 |
| `addon/report_pdf.py` | 1 (optional `animation:false` already in boot) |
| `tests/test_chrome.py`, `test_report_html.py`, `test_prefs.py`, `test_open_grok.py`, `test_export_report.py` | matching |

Do **not** touch `web_profile.PROFILE_DIRNAME`, Lesson caps, `sanitizer.build_prompt`, or `CHARTJS_VERSION` unless Chart.js itself is upgraded (it should not be).

## True blockers for Chief

**None.** Proceed on these defaults:

- Item 3 `decks.select()` writes Anki `curDeck` (same as clicking a deck). Not a note/field write.
- Item 11 Auto + paste are best-effort; clipboard + `PATH_CLIPBOARD_BARE` remain the guarantee.
- Item 14 keeps Grok pane / Dock left / Dock right above the divider.

No other ambiguity requires a Chief round-trip before the code beat.
