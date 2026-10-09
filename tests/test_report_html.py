from __future__ import annotations

import re

from addon.local_agg import (
    BREAKDOWN_DECK,
    BREAKDOWN_SCHEMA,
    BREAKDOWN_SUBDECK,
    COLLECTION_CARD_CAP,
    MODE_COLLECTION,
    MODE_DECK,
    CardRow,
    Cluster,
    Report,
    build_report,
    cluster_from_rows,
    collection_cap_header,
    rank_clusters,
)
from addon.report_html import (
    CHART_RENDERER,
    DARK_BARS,
    LIGHT_BARS,
    _h_bar,
    _stacked_bar,
    apply_bar_theme,
    card_mix_counts,
    combined_cluster,
    deduped_weaknesses,
    due_horizon_counts,
    due_load_bars,
    due_soon_heading,
    due_soon_top,
    format_lesson_html,
    format_pie_legend_label,
    format_report_html,
    html_looks_like_field_leak,
    html_without_vendored_js,
    is_near_white,
    palette_is_dark,
    stacked_bar_svg,
    tag_browser_search,
    tier_mix_counts,
    tree_heading,
    vbar_svg,
)
from addon.graphs import (
    CHARTJS_VERSION,
    SOURCE_BACKEND,
    SOURCE_FALLBACK,
    GraphPayload,
    chartjs_path,
    fallback_from_report,
    payload_from_proto,
    pie_from_clusters,
    rebin_days,
    rebin_percent_map,
)


def _row(**kw) -> CardRow:
    base = dict(queue=2, factor=2500, lapses=0, ivl=10, deck_name="PA", tags="Med::TOP200")
    base.update(kw)
    return CardRow(**base)


class FakeSource:
    def __init__(self, by_query: dict[str, list[CardRow]]) -> None:
        self._ids: dict[str, list[int]] = {}
        self._rows: dict[int, CardRow] = {}
        n = 1
        for q, rows in by_query.items():
            ids = []
            for row in rows:
                ids.append(n)
                self._rows[n] = row
                n += 1
            self._ids[q] = ids

    def find_cards(self, query: str) -> list[int]:
        return list(self._ids.get(query, []))

    def card_rows(self, ids: list[int]) -> list[CardRow]:
        return [self._rows[i] for i in ids]


def _pair_report() -> Report:
    weak = cluster_from_rows(
        "tag:Med::Endeavor::Cardiovascular",
        5,
        [_row(factor=1800, lapses=4, ivl=3, reps=6, tags="Med::Endeavor::Cardiovascular")] * 5,
    )
    strong = cluster_from_rows(
        "tag:Med::TOP200",
        5,
        [_row(factor=2600, lapses=0, ivl=20, reps=8, tags="Med::TOP200")] * 5,
    )
    strengths, weaknesses = rank_clusters([weak, strong])
    return Report(clusters=[weak, strong], strengths=strengths, weaknesses=weaknesses)


_LEAK = (
    "flds",
    "sfld",
    "notesInfo",
    "Front",
    "Back",
    "card HTML",
    "javascript:",
    "query=",
    "n=5/5",
    "Sample counts",
)


def test_html_human_labels_and_framing():
    html = html_without_vendored_js(format_report_html(_pair_report()))
    assert "grok-report" in html
    assert "Average ease" in html
    assert "Lapses" in html
    assert "Interval" in html
    assert "Due soon" in html
    assert "<h2>Strengths</h2>" not in html
    assert "<h2>Weaknesses</h2>" not in html
    assert "(listed under Subdecks)" not in html
    assert "class=\"grok-tree\"" in html or "grok-tree" in html
    assert "strong" in html
    assert "weak" in html
    assert "ease 250" not in html
    assert "ivl " not in html
    assert "score=" not in html
    for s in _LEAK:
        assert s not in html
    assert not html_looks_like_field_leak(html)


def test_html_charts_tier_mix_and_due_load():
    report = _pair_report()
    html = format_report_html(report, dark=True)
    body = html_without_vendored_js(html)
    assert CHART_RENDERER == "chartjs"
    assert CHARTJS_VERSION == "4.4.8"
    assert "Tier mix" in html
    assert "Card counts" in html
    assert 'id="grok-chart-pie"' in html
    assert "<canvas" in html
    assert 'data-renderer="chartjs"' in html
    assert 'id="grok-chartjs"' in html
    assert "Future due" in html
    assert "Due soon by tags" in html
    assert "Due soon by cluster" not in html
    assert "cluster" not in due_soon_heading(report)
    assert "grok-chart" in html
    assert "grok-chart-card" in html
    assert 'id="grok-chart-tier"' in html
    assert 'id="grok-chart-future"' in html
    assert 'id="grok-chart-due-soon"' in html
    assert "class=\"grok-badge" in html or "grok-badge" in html
    assert "animation: false" in html or "animation:false" in html
    mix_cards = card_mix_counts(report.clusters)
    assert mix_cards
    names = {n for n, _ in mix_cards}
    assert "Young" in names or "Mature" in names
    mix = tier_mix_counts(report.clusters)
    names = {n for n, _ in mix}
    assert "strong" in names
    assert "weak" in names
    bars = due_load_bars(report.clusters)
    assert bars
    assert all(0.0 <= v <= 1.0 for _, v in bars)
    assert "cdn." not in body.lower()
    assert "cdn.jsdelivr" not in html.lower()
    assert "unpkg.com" not in html.lower()
    assert "https://cdn" not in html.lower()
    stripped = body.lower().replace('xmlns="http://www.w3.org/2000/svg"', "")
    assert "http://" not in stripped
    for svg in re.findall(r"<svg[\s\S]*?</svg>", html):
        assert "<text" not in svg
        assert "Mature" not in svg
        assert "Learning" not in svg
        assert "Young" not in svg
    assert not re.search(r'bgcolor="[^"]+"><font[^>]*>Mature', html)
    assert "Cardiovascular" in html
    assert "TOP200" in html
    assert "Med<wbr>::TOP200" in html or "Med::TOP200" in html
    # Card mix CSS/SVG stacked bar is not the Ship pie.
    pie_block = html.split("Card counts", 1)[1].split("<h2>", 1)[0]
    assert "<canvas" in pie_block
    assert 'data-chart="pie"' in pie_block
    assert "<h2>Card counts</h2>" in html
    assert "<h2>Tier mix</h2>" in html
    assert "<h3>Card counts</h3>" not in html
    assert "<h3>Tier mix</h3>" not in html


def test_html_future_due_is_chartjs_canvas():
    c = cluster_from_rows(
        "tag:Med::TOP200",
        4,
        [_row(factor=2500, lapses=0, ivl=25, reps=8, tags="Med::TOP200")] * 4,
    )
    c = Cluster(**{**c.__dict__, "due_overdue": 2, "due_today": 3, "due_week": 1})
    html = format_report_html(Report(clusters=[c], strengths=[c], weaknesses=[]), dark=True)
    assert "<h2>Future due</h2>" in html
    assert "<h3>Future due</h3>" not in html
    assert 'id="grok-chart-future"' in html
    future = html.split("<h2>Future due</h2>", 1)[1].split("<h2>", 1)[0]
    assert "<canvas" in future
    assert "<svg" not in future
    assert 'data-chart="future"' in future


def test_html_no_in_segment_labels_stacked_svg():
    svg = stacked_bar_svg([("Learning", 33, "#c9a227"), ("Mature", 19, "#1565c0")])
    assert "<svg" in svg
    assert "<rect" in svg
    assert "Learning" not in svg
    assert "Mature" not in svg
    v = vbar_svg([("Overdue", 2, "#c62828"), ("Today", 5, "#ef6c00")])
    assert "<svg" in v
    assert "Overdue" not in v
    assert "<text" not in v


def test_dark_bar_colors_not_near_white():
    assert is_near_white("#eeeeee")
    assert is_near_white("#ffffff")
    assert is_near_white("white")
    assert not is_near_white(DARK_BARS.fill)
    assert not is_near_white(DARK_BARS.empty)
    assert not is_near_white(LIGHT_BARS.fill)
    assert not is_near_white(LIGHT_BARS.empty)
    assert palette_is_dark(luma=40.0)
    assert not palette_is_dark(luma=220.0)
    for dark in (True, False):
        apply_bar_theme(dark=dark)
        for frac in (0.0, 0.4, 1.0):
            html = _h_bar("Med::Endeavor::Cardiovascular", frac, f"{frac:.0%}")
            assert "#eeeeee" not in html.lower()
            colors = re.findall(r'bgcolor="([^"]+)"', html, flags=re.I)
            assert colors
            for c in colors:
                assert not is_near_white(c), c
        stacked = _stacked_bar([("strong", 2, "#2e7d32"), ("weak", 1, "#c62828")])
        assert "#eeeeee" not in stacked.lower()
        assert "<font" not in stacked
        for c in re.findall(r'bgcolor="([^"]+)"', stacked, flags=re.I):
            assert not is_near_white(c), c
        svg = stacked_bar_svg([("strong", 2, "#2e7d32"), ("weak", 1, "#c62828")])
        assert "#eeeeee" not in svg.lower()
        for c in re.findall(r'fill="([^"]+)"', svg, flags=re.I):
            assert not is_near_white(c), c
    dark_html = format_report_html(_pair_report(), dark=True)
    assert "#eeeeee" not in dark_html.lower()
    light_html = format_report_html(_pair_report(), dark=False)
    assert "#eeeeee" not in light_html.lower()
    # Both Collection and This deck HTML use the same bar helpers.
    deck = Report(
        clusters=_pair_report().clusters,
        strengths=_pair_report().strengths,
        weaknesses=_pair_report().weaknesses,
        mode=MODE_DECK,
        scope="PA",
    )
    deck_html = format_report_html(deck, dark=True)
    assert "#eeeeee" not in deck_html.lower()
    assert 'width="100%"' in dark_html


def test_html_collection_header_cap_copy():
    html = format_report_html(_pair_report(), dark=True)
    copy = collection_cap_header()
    assert "Collection" in html
    assert str(COLLECTION_CARD_CAP) in html
    assert "hardest first" in html
    assert "not every card in the collection" in html
    assert copy in html
    assert "Library sample" not in html


def test_html_collection_vs_this_deck_scope():
    lib = format_report_html(_pair_report())
    assert "Collection" in lib
    assert "Library sample" not in lib
    deck = Report(
        clusters=_pair_report().clusters,
        strengths=_pair_report().strengths,
        weaknesses=_pair_report().weaknesses,
        mode=MODE_DECK,
        scope="Japanese Takoboto N2",
    )
    html = format_report_html(deck)
    assert "Japanese Takoboto N2" in html
    assert "grok-deck-title" in html
    assert "Library sample" not in html
    assert "<h2 class=\"grok-deck-title\">Collection</h2>" not in html


def test_html_subdeck_details_sections():
    c_parent = cluster_from_rows(
        'deck:"PA" -deck:"PA::*"',
        2,
        [_row(deck_name="PA", tags="Med::TOP200")] * 2,
        label="PA",
    )
    c_child = cluster_from_rows(
        'deck:"PA::Radiology" -deck:"PA::Radiology::*"',
        3,
        [_row(deck_name="PA::Radiology", factor=1800, lapses=3, ivl=4, reps=5)] * 3,
        label="PA::Radiology",
    )
    report = Report(
        clusters=[c_parent, c_child],
        strengths=[c_parent],
        weaknesses=[c_child],
        mode=MODE_DECK,
        scope="PA",
        breakdown=BREAKDOWN_SUBDECK,
    )
    html = format_report_html(report)
    assert "<details" in html
    assert "<summary" in html
    assert "Radiology" in html
    assert 'title="PA::Radiology"' in html
    assert "includes subdecks" in html or "includes&nbsp;subdecks" in html
    assert "Library sample" not in html
    assert "query=" not in html
    assert not html_looks_like_field_leak(html)
    assert "<h2>Subdecks</h2>" in html
    assert "D = difficulty, S = stability" in html
    assert "<h2>Strengths</h2>" not in html
    assert "<h2>Weaknesses</h2>" not in html
    assert "(listed under Subdecks)" not in html
    # Graphs sit ABOVE the tree. CSS `.grok-tree` is in <head>; match the body section.
    body = html.split("</head>", 1)[-1]
    pie_at = body.find('id="grok-chart-pie"')
    tree_at = body.find('class="grok-tree"')
    assert 0 < pie_at < tree_at
    # Charts at top of the body (after the deck header).
    header_at = body.find("grok-deck-title")
    assert 0 <= header_at < pie_at
    # Jump on the child, not javascript: / anki: / pycmd.
    assert "grok-anki:jump?deck=" in html
    assert "↗️" in html
    assert "javascript:" not in html
    assert "pycmd" not in html
    # Parent leftover (leaf == This deck) is omitted as a child.
    tree = html.split('class="grok-tree"', 1)[1]
    assert tree.count("Radiology") >= 1
    assert "<b>Radiology" not in tree.split("grok-children", 1)[-1][:400]
    assert deduped_weaknesses(report) == []
    assert html.count("Radiology") >= 1


def test_html_escapes_label_no_field_tag():
    c = Cluster(
        query="tag:Med::TOP200",
        label='<img src="card.png">Front',
        count=1,
        sampled=1,
        dueish=1,
        mean_ease=250.0,
        mean_lapses=0.0,
        mean_interval=10.0,
    )
    html = format_report_html(Report(clusters=[c], strengths=[c], weaknesses=[]))
    assert "&lt;img" in html
    assert "card.png" in html  # escaped text, not a tag
    assert "<img src=" not in html.replace("grok-chart", "")
    assert 'src="card.png"' not in html
    for tag in re.findall(r"<img\b[^>]*>", html, flags=re.I):
        assert "grok-chart" in tag.lower()
        assert "data:image/png;base64," in tag.lower()
    assert not html_looks_like_field_leak(html)


def test_html_leaf_deck_header_takoboto():
    scope = (
        "Linguistics 月::Japanese あ::Vocabulary N#::"
        "Takoboto Vocabulary N1 (advanced)::Takoboto Vocabulary N2 (almost there)"
    )
    c = cluster_from_rows(
        f'deck:"{scope}" -deck:"{scope}::*"',
        2,
        [_row(deck_name=scope, tags="")] * 2,
        label=scope,
    )
    report = Report(
        clusters=[c],
        strengths=[c],
        weaknesses=[],
        mode=MODE_DECK,
        scope=scope,
        breakdown=BREAKDOWN_SUBDECK,
    )
    html = format_report_html(report, dark=True)
    assert "Takoboto Vocabulary N2 (almost there)" in html
    assert 'title="' in html
    assert scope in html
    assert "#eeeeee" not in html.lower()
    assert "grok-deck-title" in html
    assert "includes subdecks" in html or "includes&nbsp;subdecks" in html
    # full tree is tooltip-only, not the visible This-deck text dump as the sole label
    assert html.count(scope) >= 1
    # Single subdeck that restates the parent leaf is collapsed.
    assert "<h2>Subdecks</h2>" in html
    assert "D = difficulty, S = stability" in html


def test_html_lesson_section_after_press():
    from addon.lesson import LessonResult

    report = _pair_report()
    lesson = LessonResult(
        prompt="x",
        pool=12,
        sent=2,
        cap=100,
        fronts=("alpha", "beta"),
        labeled_fronts=(("Med::watch", "alpha"), ("Med::watch", "beta")),
    )
    html = format_report_html(report, lesson=lesson, dark=True)
    assert "<h2>Lesson</h2>" in html
    assert "alpha" in html
    assert "beta" in html
    assert "cap 100" in html
    section = format_lesson_html(lesson)
    assert "Sanitized fronts" in section
    bare = format_report_html(report, dark=True)
    assert "<h2>Lesson</h2>" not in bare


def test_html_badges_and_prefix_strip():
    html = format_report_html(_pair_report(), dark=True)
    assert 'class="grok-badge' in html
    assert 'bgcolor="#2e7d32"' in html  # strong
    assert 'bgcolor="#c62828"' in html  # weak
    assert "white-space:nowrap" in html
    # Known Med::Endeavor:: head stripped in lists; short Med::TOP200 kept.
    assert "Cardiovascular" in html
    assert "TOP200" in html
    assert "Med<wbr>::TOP200" in html or "Med::TOP200" in html
    # Collapsed summary carries the badge (not a separate Strengths H2).
    assert "grok-summary" in html
    assert "grok-badge" in html


def test_html_due_soon_subdecks_heading():
    c_child = cluster_from_rows(
        'deck:"PA::Radiology" -deck:"PA::Radiology::*"',
        3,
        [_row(deck_name="PA::Radiology", factor=1800, lapses=3, ivl=4, reps=5)] * 3,
        label="PA::Radiology",
    )
    report = Report(
        clusters=[c_child],
        strengths=[],
        weaknesses=[c_child],
        mode=MODE_DECK,
        scope="PA",
        breakdown=BREAKDOWN_SUBDECK,
    )
    html = format_report_html(report)
    assert "Due soon by subdecks" in html
    assert "Due soon by cluster" not in html
    assert "Due soon by tags" not in html


def test_html_no_review_signal():
    rows = [
        _row(queue=0, factor=0, lapses=0, ivl=0, tags="grok-smoke", deck_name="GrokTutor::_smoke")
    ] * 2
    report = build_report(
        FakeSource({"deck:GrokTutor::_smoke": rows}),
        queries=["deck:GrokTutor::_smoke"],
    )
    html = html_without_vendored_js(format_report_html(report))
    assert "(no review signal yet)" in html
    assert "deck:GrokTutor::_smoke" not in html
    assert "query=" not in html
    assert "Front" not in html


def test_chartjs_vendored_no_cdn():
    path = chartjs_path()
    assert path.is_file()
    text = path.read_text(encoding="utf-8")
    assert "Chart.js v4.4.8" in text
    assert "cdn.jsdelivr" not in text
    assert "unpkg.com" not in text
    license_txt = (path.parent / "LICENSE-chartjs.txt").read_text(encoding="utf-8")
    assert "MIT" in license_txt


def test_html_chartjs_canvases_from_mock_graphs():
    payload = GraphPayload(
        source=SOURCE_BACKEND,
        fsrs=True,
        pie=(("New", 2, "#6baed6"), ("Mature", 5, "#31a354")),
        stability=(("1–2d", 3), ("7–13d", 8)),
        retrievability=((0, 1), (5, 2), (90, 10), (95, 4)),
        difficulty=((0, 12), (55, 3), (95, 6)),
        retrievability_avg=62.0,
        difficulty_avg=56.0,
        stability_median=7.0,
        knowledge_cards=12.0,
        knowledge_notes=6.0,
        search='deck:"PA"',
    )
    html = format_report_html(_pair_report(), graphs=payload, dark=True)
    assert 'data-renderer="chartjs"' in html
    assert 'id="grok-chart-pie"' in html
    assert 'id="grok-chart-stability"' in html
    assert 'id="grok-chart-retrievability"' in html
    assert 'id="grok-chart-difficulty"' in html
    assert 'id="grok-chartjs"' in html
    assert "grokDumpCharts" in html
    assert "backend.graphs" in html
    assert "Average retrievability" in html
    assert "Median difficulty" in html
    body = html_without_vendored_js(html)
    assert "cdn." not in body.lower()
    assert "<canvas" in body
    # CSS stacked Card mix is gone.
    assert "<h3>Card mix</h3>" not in html
    assert "<h2>Card counts</h2>" in html
    assert "<h2>Card stability</h2>" in html
    assert "<h2>Card retrievability</h2>" in html
    assert "<h2>Card difficulty</h2>" in html
    assert "generateLabels" in html
    assert "toLocaleString" in html


def test_fallback_payload_from_report_bins():
    report = _pair_report()
    payload = fallback_from_report(report)
    assert payload.source == SOURCE_FALLBACK
    pie = pie_from_clusters(report.clusters)
    assert pie
    assert any(lab in {"Young", "Mature", "New"} for lab, _n, _c in pie)


class _Counts:
    def __init__(self, **kw):
        self.newCards = kw.get("newCards", 0)
        self.learn = kw.get("learn", 0)
        self.relearn = kw.get("relearn", 0)
        self.young = kw.get("young", 0)
        self.mature = kw.get("mature", 0)
        self.suspended = kw.get("suspended", 0)
        self.buried = kw.get("buried", 0)


class _CardCounts:
    def __init__(self, excl, incl=None):
        self.excluding_inactive = excl
        self.including_inactive = incl or excl


class _Eases:
    def __init__(self, mapping, average=0.0):
        self.eases = mapping
        self.average = average


class _Intervals:
    def __init__(self, mapping):
        self.intervals = mapping


class _Retr:
    def __init__(self, mapping, average=0.0, sum_by_card=0.0, sum_by_note=0.0):
        self.retrievability = mapping
        self.average = average
        self.sum_by_card = sum_by_card
        self.sum_by_note = sum_by_note


class _GraphsResp:
    def __init__(self):
        self.fsrs = True
        self.card_counts = _CardCounts(
            _Counts(newCards=4, learn=1, young=10, mature=20, suspended=2)
        )
        self.difficulty = _Eases({0: 5, 55: 3, 96: 2}, average=56.0)
        self.retrievability = _Retr({10: 2, 90: 8, 99: 1}, average=62.0, sum_by_card=9.1)
        self.stability = _Intervals({3: 4, 14: 6, 400: 1})


def test_payload_from_mock_backend_proto():
    payload = payload_from_proto(_GraphsResp(), search="deck:current")
    assert payload.source == SOURCE_BACKEND
    assert payload.fsrs
    labels = [lab for lab, _n, _c in payload.pie]
    assert "New" in labels
    assert "Mature" in labels
    assert "Suspended" in labels
    assert payload.retrievability
    assert payload.difficulty
    assert payload.stability
    html = format_report_html(_pair_report(), graphs=payload)
    assert 'data-chart="pie"' in html
    assert 'data-chart="retrievability"' in html
    assert 'data-chart="difficulty"' in html
    assert 'data-chart="stability"' in html


def test_pie_legend_counts_with_thousands_commas():
    assert format_pie_legend_label("Mature", 1250) == "Mature (1,250)"
    assert format_pie_legend_label("New", 4) == "New (4)"
    payload = GraphPayload(
        source=SOURCE_BACKEND,
        fsrs=False,
        pie=(("New", 4, "#6baed6"), ("Mature", 1250, "#31a354")),
        stability=(),
        retrievability=(),
        difficulty=(),
    )
    html = format_report_html(_pair_report(), graphs=payload, dark=True)
    assert "Mature (1,250)" in html
    assert "New (4)" in html
    assert "grok-pie-legend" in html
    assert "generateLabels" in html
    assert "toLocaleString" in html
    assert "en-US" in html


def test_tag_browser_search_escapes():
    assert tag_browser_search("Med::TOP200") == 'tag:"Med::TOP200"'
    assert tag_browser_search('weird "quote"') == r'tag:"weird \"quote\""'
    assert tag_browser_search("a\\b") == r'tag:"a\\b"'


def test_tree_headers_and_ds_spacing():
    weak = cluster_from_rows(
        "tag:Med::Endeavor::Cardiovascular",
        5,
        [_row(factor=1800, lapses=4, ivl=3, reps=6, tags="Med::Endeavor::Cardiovascular")] * 5,
    )
    weak = Cluster(
        **{
            **weak.__dict__,
            "mean_difficulty": 9.4,
            "mean_stability": 0.1,
        }
    )
    report = Report(
        clusters=[weak],
        strengths=[],
        weaknesses=[weak],
        mode=MODE_COLLECTION,
        breakdown=BREAKDOWN_SCHEMA,
    )
    assert tree_heading(report) == "Tags"
    html = format_report_html(report)
    assert "<h2>Tags</h2>" in html
    assert "D = difficulty, S = stability" in html
    assert "D9.4  S0.1d" in html
    assert "D 9.4" not in html
    assert "D9.4S0.1d" not in html
    assert "grok-anki:tag?tag=" in html
    assert "grok-tag-jump" in html
    assert "grok-anki:jump?deck=" not in html

    deck = Report(
        clusters=[weak],
        strengths=[],
        weaknesses=[weak],
        mode=MODE_DECK,
        scope="PA",
        breakdown=BREAKDOWN_DECK,
    )
    assert tree_heading(deck) == "Decks"
    deck_html = format_report_html(deck)
    assert "<h2>Decks</h2>" in deck_html
    assert "D = difficulty, S = stability" in deck_html

    sub = Report(
        clusters=[weak],
        strengths=[],
        weaknesses=[weak],
        mode=MODE_DECK,
        scope="PA",
        breakdown=BREAKDOWN_SUBDECK,
    )
    assert tree_heading(sub) == "Subdecks"


def test_rebin_percent_and_days():
    bins = rebin_percent_map({0: 2, 3: 1, 97: 4, 100: 1})
    by = dict(bins)
    assert by[0] == 3
    assert by[95] == 5
    days = rebin_days({0: 1, 8: 2, 400: 3})
    labs = [lab for lab, _n in days]
    assert any("7" in lab or "8" in lab or "14" in lab for lab in labs)
    assert days[-1][1] >= 3


def test_pie_dock_legend_white_and_label_only():
    from pathlib import Path as _P

    src = (_P(__file__).resolve().parents[1] / "addon" / "report_html.py").read_text(
        encoding="utf-8"
    )
    # Pie Chart.js legend must be white again (13c had muted #c0c0c0).
    assert 'generateLabels: grokPieGenerateLabels' in src
    pie_leg = src.split("generateLabels: grokPieGenerateLabels", 1)[0]
    pie_leg = pie_leg[pie_leg.rfind("legend:") :]
    assert "color: grokFg" in pie_leg
    assert 'color: "#c0c0c0"' not in pie_leg
    # Custom generateLabels must set fontColor or Chart.js draws black text.
    assert "fontColor: grokFg" in src
    assert "getComputedStyle(document.body).color" in src
    assert 'text: String(lab || "")' in src
    css = (_P(__file__).resolve().parents[1] / "addon" / "web" / "report.css").read_text(
        encoding="utf-8"
    )
    assert "display: none" in css.split(".grok-pie-legend", 1)[1][:200]
    assert ".grok-legend" in css
    assert "color: #e8e8e8" in css


def test_mix_badges_two_col_with_italic_hint():
    html = format_report_html(_pair_report(), dark=True)
    assert 'class="grok-mix"' in html
    assert 'class="grok-mix-grid"' in html
    assert "grok-mix-hint" in html
    assert "Weak / new counts are how many tag or deck groups" in html
    assert "<i>" in html
    assert "grok-badge" in html


def test_ds_collapsed_no_space_after_letter():
    from addon.report_html import _ds_collapsed_text
    from addon.local_agg import Cluster

    c = Cluster(
        query="q",
        label="x",
        count=1,
        sampled=1,
        dueish=0,
        mean_ease=200.0,
        mean_lapses=0.0,
        mean_interval=1.0,
        mean_difficulty=9.4,
        mean_stability=0.1,
    )
    assert _ds_collapsed_text(c) == "D9.4  S0.1d"


def test_match_nav_height_pins_to_reference():
    import importlib, sys, types
    from pathlib import Path as _P
    src = (_P(__file__).resolve().parents[1] / "addon" / "report_panel.py").read_text(encoding="utf-8")
    assert "match_nav_height(btn_back, btn_fwd, grok_btn)" in src
    assert "b.setFixedHeight(h)" in src
