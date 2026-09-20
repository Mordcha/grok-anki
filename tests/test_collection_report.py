"""Collection mode grouping + caps. Scheduling aggregates only."""

from __future__ import annotations

from addon.grouping import collection_card_grouping_key, grouping_key
from addon.local_agg import (
    BREAKDOWN_DECK,
    BREAKDOWN_SCHEMA,
    CLUSTER_CAP,
    COLLECTION_CARD_CAP,
    MODE_COLLECTION,
    PER_CLUSTER_CAP,
    AnkiColSource,
    CardRow,
    build_collection_report,
    collection_cap_header,
    format_report,
)
from addon.report_html import format_report_html


def _row(**kw) -> CardRow:
    base = dict(queue=2, factor=2500, lapses=0, ivl=10, deck_name="PA", tags="Med::TOP200")
    base.update(kw)
    return CardRow(**base)


class FakeSource:
    def __init__(self, rows: list[CardRow]) -> None:
        self._rows = {i + 1: r for i, r in enumerate(rows)}
        self.seen_caps: list[int] = []
        self.seen_row_ids: list[list[int]] = []

    def find_cards(self, query: str) -> list[int]:
        raise AssertionError(f"collection scan must not find_cards({query!r})")

    def collection_card_ids(self, cap: int) -> list[int]:
        self.seen_caps.append(int(cap))
        return list(self._rows)[:cap]

    def card_rows(self, ids: list[int]) -> list[CardRow]:
        self.seen_row_ids.append(list(ids))
        return [self._rows[i] for i in ids]


def test_collection_groups_med_schema_not_deck_root():
    rows = [
        _row(tags="Med::Endeavor::Cardiovascular", deck_name="PA::Radiology::Chest"),
        _row(tags="Med::Endeavor::Cardiovascular", deck_name="PA::Radiology::Chest"),
        _row(tags="Med::TOP200", deck_name="PA::x"),
    ]
    report = build_collection_report(FakeSource(rows))
    assert report.mode == MODE_COLLECTION
    labels = {c.label for c in report.clusters}
    assert labels == {"Med::Endeavor::Cardiovascular", "Med::TOP200"}
    assert report.breakdown == BREAKDOWN_SCHEMA
    assert "PA" not in labels
    assert "PA::Radiology::Chest" not in labels


def test_collection_falls_back_to_deck_subdeck_path():
    rows = [
        _row(tags="grok-smoke", deck_name="Japanese::N2::ch1"),
        _row(tags="", deck_name="Japanese::N2::ch1"),
        _row(tags="B&B", deck_name="Takoboto (orphan)"),
    ]
    report = build_collection_report(FakeSource(rows))
    labels = {c.label for c in report.clusters}
    assert labels == {"Japanese::N2::ch1", "Takoboto (orphan)"}
    assert grouping_key(["grok-smoke"], "Japanese::N2::ch1") == "Japanese"
    assert collection_card_grouping_key(["grok-smoke"], "Japanese::N2::ch1") == (
        "Japanese::N2::ch1"
    )
    assert report.breakdown == BREAKDOWN_DECK


def test_collection_schema_wins_over_deck_path_on_same_card():
    assert (
        collection_card_grouping_key(["Med::TOP200"], "PA::Radiology") == "Med::TOP200"
    )


def test_collection_caps_ids_and_clusters():
    rows = [
        _row(tags=f"Med::T{i:03d}", deck_name=f"PA::d{i}") for i in range(60)
    ]
    src = FakeSource(rows)
    report = build_collection_report(
        src, cap=25, per_cluster_cap=2, cluster_cap=8
    )
    assert src.seen_caps[0] == 25
    assert len(src.seen_row_ids[0]) == 25
    assert len(report.clusters) <= 8
    assert all(c.sampled <= 2 for c in report.clusters)


def test_collection_html_says_collection_not_library():
    rows = [_row(), _row(tags="Med::TOP200", factor=1800, lapses=4, ivl=3, reps=6)]
    report = build_collection_report(FakeSource(rows))
    html = format_report_html(report)
    assert "Collection" in html
    assert "Library sample" not in html
    assert "query=" not in html
    assert "flds" not in html
    assert collection_cap_header() in html
    assert "<h2>Tags</h2>" in html
    assert "D = difficulty, S = stability" in html
    assert "grok-anki:tag?tag=" in html
    assert "grok-tag-jump" in html
    assert "grok-anki:jump?deck=" not in html
    plain = format_report(report)
    assert collection_cap_header() in plain
    assert "hardest first" in plain


def test_collection_documented_caps():
    assert COLLECTION_CARD_CAP == 1500
    assert PER_CLUSTER_CAP == 80
    assert CLUSTER_CAP == 40
    assert COLLECTION_CARD_CAP >= 200
    copy = collection_cap_header()
    assert "1500" in copy
    assert "hardest first" in copy
    assert "not every card in the collection" in copy
    assert collection_cap_header(800).startswith("Sampled up to 800")


def test_anki_col_source_collection_ids_sql_no_fields():
    sqls: list[str] = []

    class Col:
        class db:
            @staticmethod
            def list(sql, *args):
                sqls.append(sql)
                return [11, 12]

    ids = AnkiColSource(Col()).collection_card_ids(5)
    assert ids == [11, 12]
    blob = " ".join(sqls).lower()
    assert "flds" not in blob
    assert "sfld" not in blob
    assert "cards" in blob
    assert "limit" in blob
    assert "lapses" in blob or "id from cards" in blob
