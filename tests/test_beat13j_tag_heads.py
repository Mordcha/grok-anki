"""Beat 13j: one Tags header, then Tag groups and Single tags."""

from __future__ import annotations

from pathlib import Path

from addon.local_agg import (
    BREAKDOWN_SCHEMA,
    MODE_COLLECTION,
    CardRow,
    Report,
    cluster_from_rows,
)
from addon.report_html import format_report_html

ROOT = Path(__file__).resolve().parents[1]


def _row() -> CardRow:
    return CardRow(
        queue=2,
        factor=2500,
        lapses=1,
        ivl=4,
        reps=2,
        deck_name="Vocab",
        tags="N5",
    )


def test_only_grouping_keys_hide_both_subheaders():
    group = cluster_from_rows(
        "linguistics::japanese::common",
        1,
        [_row()],
        label="linguistics::japanese::common",
    )
    report = Report(
        clusters=[group],
        strengths=[],
        weaknesses=[],
        mode=MODE_COLLECTION,
        breakdown=BREAKDOWN_SCHEMA,
    )
    html = format_report_html(report)
    assert html.count("<h2>Tags</h2>") == 1
    assert "Tag groups" not in html
    assert "Single tags" not in html
    assert "D = difficulty, S = stability" in html


def test_only_single_tags_hides_tag_groups():
    tag = cluster_from_rows("N5", 1, [_row()], label="N5")
    report = Report(
        clusters=[],
        strengths=[],
        weaknesses=[],
        tag_clusters=[tag],
        mode=MODE_COLLECTION,
        breakdown=BREAKDOWN_SCHEMA,
    )
    html = format_report_html(report)
    assert html.count("<h2>Tags</h2>") == 1
    assert "Tag groups" not in html
    assert '<h3 class="grok-tag-sub">Single tags</h3>' in html
    assert "grok-anki:tag?tag=N5" in html


def test_subheader_is_smaller_and_ships_in_the_page():
    css = (ROOT / "addon" / "web" / "report.css").read_text(encoding="utf-8")
    h2 = css.split("h2 {", 1)[1].split("}", 1)[0]
    sub = css.split("h3.grok-tag-sub {", 1)[1].split("}", 1)[0]
    assert "font-size: 15px" in h2
    assert "border-bottom" in h2
    assert "font-size: 12px" in sub
    assert "font-weight: 400" in sub
    assert "var(--fg-subtle)" in sub
    assert "border-bottom: none" in sub
    tag = cluster_from_rows("N5", 1, [_row()], label="N5")
    html = format_report_html(
        Report(
            clusters=[],
            strengths=[],
            weaknesses=[],
            tag_clusters=[tag],
            mode=MODE_COLLECTION,
            breakdown=BREAKDOWN_SCHEMA,
        )
    )
    style = html.split("<style>", 1)[1].split("</style>", 1)[0]
    assert "h3.grok-tag-sub" in style
    assert "font-size: 12px" in style.split("h3.grok-tag-sub", 1)[1].split("}", 1)[0]
