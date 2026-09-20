from __future__ import annotations

import pytest

from addon.local_agg import (
    BREAKDOWN_SUBDECK,
    MODE_DECK,
    MODE_LIBRARY,
    CardRow,
    build_deck_report,
    build_report,
    current_deck_name,
    format_report,
    deck_children_query,
    deck_exact_query,
    deck_find_query,
    list_child_deck_names,
)
from addon.report_html import format_report_html


def _row(**kw) -> CardRow:
    base = dict(
        queue=2,
        factor=2500,
        lapses=0,
        ivl=10,
        deck_name="Japanese Takoboto N2",
        tags="",
    )
    base.update(kw)
    return CardRow(**base)


class FakeSource:
    def __init__(
        self,
        by_query: dict[str, list[CardRow]],
        *,
        children: dict[str, list[str]] | None = None,
    ) -> None:
        self.seen: list[str] = []
        self._ids: dict[str, list[int]] = {}
        self._rows: dict[int, CardRow] = {}
        self._children = children or {}
        n = 1
        for q, rows in by_query.items():
            ids = []
            for row in rows:
                ids.append(n)
                self._rows[n] = row
                n += 1
            self._ids[q] = ids

    def find_cards(self, query: str) -> list[int]:
        self.seen.append(query)
        return list(self._ids.get(query, []))

    def card_rows(self, ids: list[int]) -> list[CardRow]:
        return [self._rows[i] for i in ids]

    def child_deck_names(self, parent: str) -> list[str]:
        return list(self._children.get(parent, []))


def test_deck_find_query_quotes_name():
    assert deck_find_query("Japanese Takoboto N2") == 'deck:"Japanese Takoboto N2"'
    assert deck_find_query("GrokTutor::_smoke") == 'deck:"GrokTutor::_smoke"'


def test_deck_find_query_refuses_broad_and_quotes():
    with pytest.raises(ValueError, match="empty"):
        deck_find_query("  ")
    with pytest.raises(ValueError, match="broad"):
        deck_find_query("*")
    with pytest.raises(ValueError, match="broad"):
        deck_find_query("deck:*")
    with pytest.raises(ValueError, match="quotes"):
        deck_find_query('foo"bar')


def test_build_deck_report_groups_by_hierarchical_tag():
    q = 'deck:"Japanese Takoboto N2"'
    rows = [
        _row(tags="linguistics::japanese::common"),
        _row(tags="linguistics::japanese::common"),
        _row(tags=""),
    ]
    src = FakeSource({q: rows, "tag:Med::TOP200": [_row(tags="Med::TOP200", deck_name="PA")]})
    report = build_deck_report(src, "Japanese Takoboto N2")
    assert report.mode == MODE_DECK
    assert report.scope == "Japanese Takoboto N2"
    assert src.seen == [q]
    labels = {c.label for c in report.clusters}
    assert labels == {"linguistics::japanese::common", "Japanese Takoboto N2"}
    assert all(c.query == q for c in report.clusters)
    assert "Med::TOP200" not in labels


def test_build_deck_report_not_library_allowlist():
    src = FakeSource(
        {
            "tag:Med::TOP200": [_row(tags="Med::TOP200", deck_name="PA")],
            'deck:"Japanese Takoboto N2"': [_row(tags="", deck_name="Japanese Takoboto N2")],
        }
    )
    report = build_deck_report(src, "Japanese Takoboto N2")
    assert len(report.clusters) == 1
    assert report.clusters[0].label == "Japanese Takoboto N2"
    assert report.clusters[0].count == 1


def test_library_build_report_still_refuses_arbitrary_deck_query():
    with pytest.raises(ValueError, match="allowlisted"):
        build_report(
            FakeSource({}),
            queries=['deck:"Japanese Takoboto N2"'],
        )


def test_library_mode_default():
    src = FakeSource({"tag:UG::Asia": []})
    report = build_report(src, queries=["tag:UG::Asia"])
    assert report.mode == MODE_LIBRARY
    assert report.scope == ""


def test_build_deck_report_empty_deck():
    report = build_deck_report(FakeSource({}), "Japanese Takoboto N2")
    assert report.clusters[0].count == 0
    assert report.clusters[0].label == "Japanese Takoboto N2"
    assert report.mode == MODE_DECK


def test_build_deck_report_caps_and_sched_only():
    rows = [
        _row(factor=1800, lapses=3, ivl=4, reps=5, tags="linguistics::japanese::N2")
        for _ in range(12)
    ]
    src = FakeSource({'deck:"Japanese Takoboto N2"': rows})
    report = build_deck_report(src, "Japanese Takoboto N2", cap=10)
    c = report.clusters[0]
    assert c.count == 10
    assert c.sampled == 10
    assert c.label == "linguistics::japanese::N2"
    assert c.mean_lapses > 0
    assert c.mean_ease > 0


def test_current_deck_name_from_current_dict():
    class Col:
        class decks:
            @staticmethod
            def current():
                return {"name": "Japanese Takoboto N2"}

    assert current_deck_name(Col()) == "Japanese Takoboto N2"


def test_current_deck_name_from_get_current_name():
    class Col:
        class decks:
            @staticmethod
            def get_current_name():
                return "PA"

    assert current_deck_name(Col()) == "PA"


def test_current_deck_name_from_selected():
    class Col:
        class decks:
            @staticmethod
            def selected():
                return 7

            @staticmethod
            def name(did):
                assert did == 7
                return "Takoboto (orphan)"

    assert current_deck_name(Col()) == "Takoboto (orphan)"


def test_current_deck_name_missing():
    class Col:
        pass

    with pytest.raises(ValueError, match="no current deck"):
        current_deck_name(Col())


def test_deck_children_and_exact_queries():
    assert deck_children_query("PA") == 'deck:"PA::*"'
    assert deck_exact_query("PA") == 'deck:"PA" -deck:"PA::*"'
    assert deck_find_query("PA") == 'deck:"PA"'


def test_this_deck_breaks_down_by_subdeck_not_tags_alone():
    parent_q = deck_exact_query("PA")
    child_q = deck_exact_query("PA::Radiology")
    src = FakeSource(
        {
            parent_q: [_row(deck_name="PA", tags="Med::TOP200")],
            child_q: [
                _row(
                    deck_name="PA::Radiology",
                    tags="Med::Endeavor::Cardiovascular",
                    factor=1800,
                    lapses=3,
                    ivl=4,
                    reps=5,
                )
            ],
            'deck:"PA"': [_row(deck_name="PA")],
        },
        children={"PA": ["PA::Radiology"]},
    )
    report = build_deck_report(src, "PA")
    assert report.mode == MODE_DECK
    assert report.breakdown == BREAKDOWN_SUBDECK
    assert list_child_deck_names(src, "PA") == ["PA::Radiology"]
    assert parent_q in src.seen
    assert child_q in src.seen
    labels = {c.label for c in report.clusters}
    assert labels == {"PA", "PA::Radiology"}
    assert "Med::TOP200" not in labels
    html = format_report_html(report)
    assert "<details" in html
    assert "PA::Radiology" in html
    assert "Radiology" in html
    assert "grok-tree" in html
    assert "grok-anki:jump" in html
    assert "<h2>Subdecks</h2>" in html
    assert "D = difficulty, S = stability" in html
    assert "Library sample" not in html
    plain = format_report(report)
    assert "This deck: PA" in plain
    assert "Subdecks included" in plain
    assert "Library sample" not in plain


def test_anki_col_source_child_deck_names():
    class Name:
        def __init__(self, name):
            self.name = name

    class Col:
        class decks:
            @staticmethod
            def all_names_and_ids():
                return [
                    Name("PA"),
                    Name("PA::Radiology"),
                    Name("PA::Radiology::Chest"),
                    Name("Japanese Takoboto N2"),
                ]

    from addon.local_agg import AnkiColSource

    src = AnkiColSource(Col())
    kids = src.child_deck_names("PA")
    assert kids == ["PA::Radiology", "PA::Radiology::Chest"]
    assert src.child_deck_names("Japanese Takoboto N2") == []


def test_this_deck_large_tree_uses_children_wildcard():
    children = [f"PA::d{i}" for i in range(5)]
    child_q = deck_children_query("PA")
    rows = [
        _row(deck_name=f"PA::d{i}", tags="") for i in range(5)
    ]
    src = FakeSource(
        {
            deck_exact_query("PA"): [_row(deck_name="PA", tags="")],
            child_q: rows,
        },
        children={"PA": children},
    )
    report = build_deck_report(src, "PA", cluster_cap=3)
    assert report.breakdown == BREAKDOWN_SUBDECK
    assert child_q in src.seen
    assert any(c.label.startswith("PA::") for c in report.clusters)
