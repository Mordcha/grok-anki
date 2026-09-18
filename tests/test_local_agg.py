from __future__ import annotations

import pytest

from addon.local_agg import (
    CARD_CAP,
    AnkiColSource,
    CardRow,
    build_report,
    cluster_from_rows,
    format_card_meta,
    format_report,
    has_review_signal,
    rank_clusters,
    weakness_score,
)
from addon.queries import BOT_SMOKE_QUERIES, DESKTOP_SAMPLE_QUERIES


def _row(**kw) -> CardRow:
    base = dict(queue=2, factor=2500, lapses=0, ivl=10, deck_name="PA", tags="Med::TOP200")
    base.update(kw)
    return CardRow(**base)


class FakeSource:
    def __init__(self, by_query: dict[str, list[CardRow]]) -> None:
        self.by_query = by_query
        self.seen_row_ids: list[list[int]] = []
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
        self.seen_row_ids.append(list(ids))
        return [self._rows[i] for i in ids]


def test_cluster_label_uses_grouping_key():
    rows = [
        _row(tags="Med::Endeavor::Cardiovascular", deck_name="PA::x"),
        _row(tags="Med::Endeavor::Cardiovascular grok-smoke", deck_name="PA"),
    ]
    c = cluster_from_rows("tag:Med::Endeavor::Cardiovascular", 2, rows)
    assert c.label == "Med::Endeavor::Cardiovascular"
    assert c.count == 2
    assert c.sampled == 2
    assert c.dueish == 2
    assert c.mean_ease == 250.0


def test_smoke_label_is_deck_root_not_flat_tag():
    rows = [
        _row(queue=0, factor=0, lapses=0, ivl=0, tags=" grok-smoke ", deck_name="GrokTutor::_smoke")
    ]
    c = cluster_from_rows("tag:grok-smoke", 2, rows)
    assert c.label == "GrokTutor"
    assert c.dueish == 0
    assert c.mean_ease == 0.0


def test_rank_higher_lapses_lower_ease_is_weaker():
    weak = cluster_from_rows(
        "tag:Med::Endeavor::Cardiovascular",
        5,
        [_row(factor=1800, lapses=4, ivl=3, tags="Med::Endeavor::Cardiovascular")] * 5,
    )
    strong = cluster_from_rows(
        "tag:Med::TOP200",
        5,
        [_row(factor=2600, lapses=0, ivl=20, tags="Med::TOP200")] * 5,
    )
    strengths, weaknesses = rank_clusters([weak, strong])
    assert weaknesses[0].query == "tag:Med::Endeavor::Cardiovascular"
    assert strengths[0].query == "tag:Med::TOP200"
    assert weakness_score(weak) > weakness_score(strong)


def test_new_cards_have_no_review_signal():
    c = cluster_from_rows(
        "deck:GrokTutor::_smoke",
        2,
        [_row(queue=0, factor=0, lapses=0, ivl=0, tags="grok-smoke", deck_name="GrokTutor::_smoke")]
        * 2,
    )
    assert not has_review_signal([c])
    text = format_report(
        build_report(
            FakeSource({c.query: [_row(queue=0, factor=0, lapses=0, ivl=0, tags="grok-smoke", deck_name="GrokTutor::_smoke")] * 2}),
            queries=["deck:GrokTutor::_smoke"],
        )
    )
    assert "Grok Tutor report" in text
    assert "Strengths" in text
    assert "Weaknesses" in text
    assert "Sample counts" in text
    assert "no review signal" in text
    assert "deck:GrokTutor::_smoke" in text
    assert "n=2/2" in text


def test_build_report_caps_at_200():
    rows = [_row() for _ in range(250)]
    src = FakeSource({"tag:Med::TOP200": rows})
    report = build_report(src, queries=["tag:Med::TOP200"])
    c = report.clusters[0]
    assert c.count == 250
    assert c.sampled == CARD_CAP == 200
    assert len(src.seen_row_ids[0]) == 200


def test_build_report_zero_count_cluster():
    src = FakeSource({})
    report = build_report(src, queries=["tag:UG::Asia"])
    c = report.clusters[0]
    assert c.count == 0
    assert c.sampled == 0
    assert c.label == "UG::Asia"
    assert report.strengths == []
    assert report.weaknesses == []


def test_empty_query_refused():
    with pytest.raises(ValueError, match="empty"):
        build_report(FakeSource({}), queries=["  "])


def test_non_allowlisted_query_refused():
    with pytest.raises(ValueError, match="allowlisted"):
        build_report(FakeSource({}), queries=["*"])
    with pytest.raises(ValueError, match="allowlisted"):
        build_report(FakeSource({}), queries=["deck:*"])


def test_desktop_and_bot_queries_are_allowlisted():
    src = FakeSource({})
    report = build_report(src)
    qs = [c.query for c in report.clusters]
    assert qs[: len(DESKTOP_SAMPLE_QUERIES)] == list(DESKTOP_SAMPLE_QUERIES)
    assert qs[-len(BOT_SMOKE_QUERIES) :] == list(BOT_SMOKE_QUERIES)


def test_find_cards_error_is_cluster_error_not_raise():
    class Boom:
        def find_cards(self, query: str):
            raise RuntimeError("nope")

        def card_rows(self, ids):
            raise AssertionError("should not load rows")

    report = build_report(Boom(), queries=["tag:CNC::g/m-code"])
    assert report.clusters[0].error == "RuntimeError"
    assert "error=RuntimeError" in format_report(report)


def test_anki_col_source_refuses_broad_query():
    src = AnkiColSource(object())
    with pytest.raises(ValueError, match="refusing"):
        src.find_cards("*")
    with pytest.raises(ValueError, match="refusing"):
        src.find_cards("  ")


def test_anki_col_source_reads_tags_not_fields():
    sqls: list[str] = []

    class Card:
        queue = 2
        factor = 2500
        lapses = 1
        ivl = 10
        nid = 9
        did = 1

        def note(self):
            raise AssertionError("must not load note object")

        def question(self):
            raise AssertionError("must not render question")

    class Col:
        def get_card(self, cid):
            return Card()

        class db:
            @staticmethod
            def scalar(sql, *args):
                sqls.append(sql)
                return " Med::TOP200 "

        class decks:
            @staticmethod
            def name(did):
                return "PA::x"

    rows = AnkiColSource(Col()).card_rows([1])
    assert "flds" not in sqls[0].lower()
    assert "sfld" not in sqls[0].lower()
    assert "tags" in sqls[0].lower()
    assert rows[0].tags.strip() == "Med::TOP200"
    assert rows[0].deck_name == "PA::x"
    assert rows[0].factor == 2500


def test_format_card_meta_no_field_text():
    text = format_card_meta(
        "GrokTutor::_smoke",
        " grok-smoke ",
        ease=0,
        ivl=0,
        lapses=0,
        last_rating=3,
    )
    assert "deck: GrokTutor::_smoke" in text
    assert "tags: grok-smoke" in text
    assert "ease: 0" in text
    assert "lapses: 0" in text
    assert "last: Good" in text
    assert "Front" not in text
    assert "Back" not in text


def test_dueish_only_learn_review_queues():
    rows = [
        _row(queue=0),
        _row(queue=1),
        _row(queue=2),
        _row(queue=3),
        _row(queue=-1),
    ]
    c = cluster_from_rows("tag:Med::TOP200", 5, rows)
    assert c.dueish == 3
