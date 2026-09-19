from __future__ import annotations

import re

from addon.local_agg import (
    BREAKDOWN_SUBDECK,
    COLLECTION_CARD_CAP,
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
    due_horizon_counts,
    due_load_bars,
    due_soon_heading,
    format_lesson_html,
    format_report_html,
    html_looks_like_field_leak,
    is_near_white,
    palette_is_dark,
    stacked_bar_svg,
    tier_mix_counts,
    vbar_svg,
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
    html = format_report_html(_pair_report())
    assert "Grok Tutor report" in html
    assert "Average ease" in html
    assert "Lapses" in html
    assert "Interval" in html
    assert "Due soon" in html
    assert "<h2>Strengths</h2>" in html
    assert "<h2>Weaknesses</h2>" in html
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
    assert CHART_RENDERER == "inline-svg"
    assert "Tier mix" in html
    assert "Card mix" in html
    assert "Future due" in html
    assert "Due soon by tags" in html
    assert "Due soon by cluster" not in html
    assert "cluster" not in due_soon_heading(report)
    assert 'data-renderer="inline-svg"' in html
    assert "<svg" in html
    assert "grok-chart" in html
    assert "grok-legend" in html
    assert "class=\"grok-badge" in html or "grok-badge" in html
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
    assert "cdn." not in html.lower()
    assert "chart.js" not in html.lower()
    assert "https://" not in html.lower()
    stripped = html.lower().replace('xmlns="http://www.w3.org/2000/svg"', "")
    assert "http://" not in stripped
    # No in-segment letter-stack: SVG has no text nodes; old font-in-cell gone.
    for svg in re.findall(r"<svg[\s\S]*?</svg>", html):
        assert "<text" not in svg
        assert "Mature" not in svg
        assert "Learning" not in svg
        assert "Young" not in svg
    assert not re.search(r'bgcolor="[^"]+"><font[^>]*>Mature', html)
    assert "Cardiovascular" in html
    assert "TOP200" in html
    assert "Med<wbr>::TOP200" in html or "Med::TOP200" in html


def test_html_future_due_is_vbar_svg():
    c = cluster_from_rows(
        "tag:Med::TOP200",
        4,
        [_row(factor=2500, lapses=0, ivl=25, reps=8, tags="Med::TOP200")] * 4,
    )
    c = Cluster(**{**c.__dict__, "due_overdue": 2, "due_today": 3, "due_week": 1})
    html = format_report_html(Report(clusters=[c], strengths=[c], weaknesses=[]), dark=True)
    assert "<h3>Future due</h3>" in html
    assert 'alt="Future due"' in html
    assert 'height="72"' in html
    future = html.split("<h3>Future due</h3>", 1)[1].split("<h3>", 1)[0]
    assert "<svg" in future
    assert "<rect" in future
    assert "Overdue" in future
    assert "Today" in future
    for svg in re.findall(r"<svg[\s\S]*?</svg>", future):
        assert "Overdue" not in svg
        assert "<text" not in svg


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
    assert DARK_BARS.fill in dark_html or DARK_BARS.empty in dark_html
    assert "#eeeeee" not in dark_html.lower()
    light_html = format_report_html(_pair_report(), dark=False)
    assert LIGHT_BARS.empty in light_html or LIGHT_BARS.fill in light_html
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
    assert "This deck:" in html
    assert "Japanese Takoboto N2" in html
    assert "Library sample" not in html
    assert "<b>Collection</b>" not in html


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
    assert "<summary>" in html
    assert "Subdecks" in html
    assert "Radiology" in html
    assert 'title="PA::Radiology"' in html
    assert "includes subdecks" in html or "includes&nbsp;subdecks" in html
    assert "Library sample" not in html
    assert "query=" not in html
    assert not html_looks_like_field_leak(html)
    # Parent leftover (leaf == This deck) is omitted; child title is not repeated
    # as heading + immediate inner title.
    assert "<h2>Subdecks</h2>" in html
    sub = html.split("<h2>Subdecks</h2>", 1)[1]
    sub = sub.split("<h3>Tier mix</h3>", 1)[0]
    assert sub.count("<h3>") == 1
    after_h3 = sub.split("</h3>", 1)[-1]
    assert "<b>Radiology" not in after_h3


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
    assert "This deck:" in html
    assert "includes subdecks" in html or "includes&nbsp;subdecks" in html
    # full tree is tooltip-only, not the visible This-deck text dump as the sole label
    assert html.count(scope) >= 1
    # Single subdeck that restates the parent leaf is collapsed.
    assert "<h2>Subdecks</h2>" not in html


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
    # Badge sits in a following row, not shoved off the title line.
    assert re.search(r"<b>.*</b></td></tr>\s*<tr><td>.*grok-badge", html, flags=re.S)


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
    html = format_report_html(report)
    assert "(no review signal yet)" in html
    assert "deck:GrokTutor::_smoke" not in html
    assert "query=" not in html
    assert "Front" not in html
