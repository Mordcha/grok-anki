from __future__ import annotations

from addon.local_agg import (
    BREAKDOWN_SUBDECK,
    MODE_DECK,
    CardRow,
    Cluster,
    Report,
    build_report,
    cluster_from_rows,
    rank_clusters,
)
from addon.report_html import (
    due_load_bars,
    format_report_html,
    html_looks_like_field_leak,
    tier_mix_counts,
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
    "<img",
    "javascript:",
    "data:image",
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
    html = format_report_html(report)
    assert "Tier mix" in html
    assert "Due soon by cluster" in html
    assert "bgcolor=" in html
    mix = tier_mix_counts(report.clusters)
    names = {n for n, _ in mix}
    assert "strong" in names
    assert "weak" in names
    bars = due_load_bars(report.clusters)
    assert bars
    assert all(0.0 <= v <= 1.0 for _, v in bars)
    assert "cdn." not in html.lower()
    assert "chart.js" not in html.lower()
    assert "http://" not in html.lower()
    assert "https://" not in html.lower()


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
    assert "PA::Radiology" in html
    assert "includes subdecks" in html
    assert "Library sample" not in html
    assert "query=" not in html
    assert not html_looks_like_field_leak(html)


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
    assert "<img" not in html
    assert "&lt;img" in html
    assert "src=" not in html or "&quot;" in html
    assert "card.png" in html  # escaped text, not a tag
    assert "<img src=" not in html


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
