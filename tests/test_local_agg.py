from __future__ import annotations

import pytest

from addon.local_agg import (
    CARD_CAP,
    MODE_DECK,
    AnkiColSource,
    CardRow,
    Report,
    build_report,
    cluster_from_rows,
    cluster_tier,
    format_card_meta,
    format_cluster_line,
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


def test_new_cards_have_no_review_signal(monkeypatch):
    monkeypatch.delenv("GROK_ANKI_SHOW_SAMPLES", raising=False)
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
    assert "Sample counts" not in text
    assert "no review signal" in text
    assert "query=" not in text
    assert "n=2/2" not in text
    assert "cards evaluated" not in text
    assert "deck:GrokTutor::_smoke" not in text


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
        reps = 7
        due = 12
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
    assert rows[0].reps == 7
    assert rows[0].due == 12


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
    assert c.due_load == 3 / 5
    assert c.overdue_frac == 0.0


def test_mean_reps_from_card_rows():
    rows = [_row(reps=4), _row(reps=8)]
    c = cluster_from_rows("tag:Med::TOP200", 2, rows)
    assert c.mean_reps == 6.0


def test_overdue_frac_uses_today_and_day_queues_only():
    rows = [
        _row(queue=2, due=10),
        _row(queue=2, due=50),
        _row(queue=0, due=1),
        _row(queue=1, due=5),
    ]
    c0 = cluster_from_rows("tag:Med::TOP200", 4, rows)
    assert c0.overdue_frac == 0.0
    assert c0.due_load == 0.75  # queues 1,2,2 dueish; 0 is not
    c1 = cluster_from_rows("tag:Med::TOP200", 4, rows, today=40)
    # only queue=2 due=10 is a past collection-day; learn due=5 is a unix ts, ignored
    assert c1.overdue_frac == 0.25
    assert c1.due_load == 0.75


def test_overdue_from_source_clock():
    class ClockSource(FakeSource):
        def collection_today(self) -> int:
            return 40

    rows = [_row(queue=2, due=10), _row(queue=2, due=50)]
    src = ClockSource({"tag:Med::TOP200": rows})
    report = build_report(src, queries=["tag:Med::TOP200"])
    assert report.clusters[0].overdue_frac == 0.5


def test_anki_col_source_today_int_only():
    class Col:
        class sched:
            today = 33

    assert AnkiColSource(Col()).collection_today() == 33

    class NoSched:
        pass

    assert AnkiColSource(NoSched()).collection_today() is None


def test_card_mix_and_fsrs_optional():
    rows = [
        _row(queue=0, ivl=0),
        _row(queue=1, ivl=1),
        _row(queue=3, ivl=2),
        _row(queue=2, ivl=5),
        _row(queue=2, ivl=40),
    ]
    c = cluster_from_rows("tag:Med::TOP200", 5, rows)
    assert c.n_new == 1
    assert c.n_learn == 1
    assert c.n_relearn == 1
    assert c.n_young == 1
    assert c.n_mature == 1
    assert c.mean_difficulty == 0.0
    fsrs = cluster_from_rows(
        "tag:Med::TOP200",
        2,
        [
            _row(difficulty=0.4, stability=12.0, retrievability=0.9),
            _row(difficulty=0.6, stability=8.0, retrievability=0.7),
        ],
    )
    assert fsrs.mean_difficulty == pytest.approx(0.5)
    assert fsrs.mean_stability == pytest.approx(10.0)
    assert fsrs.mean_retrievability == pytest.approx(0.8)
    line = format_cluster_line(fsrs)
    assert "Difficulty 0.50" in line
    assert "Stability 10.0d" in line
    assert "Retrievability 80%" in line


def test_due_horizon_buckets():
    rows = [
        _row(queue=2, due=90),
        _row(queue=2, due=100),
        _row(queue=2, due=105),
        _row(queue=2, due=120),
        _row(queue=2, due=200),
    ]
    c = cluster_from_rows("tag:Med::TOP200", 5, rows, today=100)
    assert c.due_overdue == 1
    assert c.due_today == 1
    assert c.due_week == 1
    assert c.due_month == 1
    assert c.due_later == 1
    from addon.report_html import due_horizon_counts, format_report_html

    html = format_report_html(
        Report(clusters=[c], strengths=[c], weaknesses=[]),
        dark=True,
    )
    assert "Future due" in html
    assert "Overdue" in html
    buckets = due_horizon_counts([c])
    assert buckets[0] == ("Overdue", 1)


def test_format_report_leaf_deck_scope():
    scope = (
        "Linguistics::Japanese::Vocabulary N#::"
        "Takoboto Vocabulary N1 (advanced)::Takoboto Vocabulary N2 (almost there)"
    )
    c = cluster_from_rows(
        'deck:"x"',
        1,
        [_row(deck_name=scope, tags="")],
        label=scope,
    )
    text = format_report(
        Report(
            clusters=[c],
            strengths=[c],
            weaknesses=[],
            mode=MODE_DECK,
            scope=scope,
        )
    )
    assert "This deck: Takoboto Vocabulary N2 (almost there)" in text
    assert "Takoboto Vocabulary N1 (advanced)::" not in text


def test_format_cluster_line_has_no_plumbing():
    c = cluster_from_rows("tag:Med::TOP200", 5, [_row(reps=3)] * 5)
    line = format_cluster_line(c)
    assert line.startswith("Med::TOP200")
    assert "query=" not in line
    assert "n=" not in line
    assert "sampled" not in line
    assert "cards evaluated" not in line
    assert "Average ease 250" in line
    assert "Lapses 0.00" in line
    assert "Interval 10d" in line
    assert "Due soon 100%" in line
    assert "Reviews 3.0" in line
    assert line.endswith("strong") or " strong" in line or line.endswith("watch")


def test_format_report_hides_sample_counts(monkeypatch):
    monkeypatch.delenv("GROK_ANKI_SHOW_SAMPLES", raising=False)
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
    src = FakeSource(
        {
            weak.query: [_row(factor=1800, lapses=4, ivl=3, tags="Med::Endeavor::Cardiovascular")]
            * 5,
            strong.query: [_row(factor=2600, lapses=0, ivl=20, tags="Med::TOP200")] * 5,
        }
    )
    text = format_report(build_report(src, queries=[weak.query, strong.query]))
    assert "Sample counts" not in text
    assert "query=" not in text
    assert "n=5/5" not in text
    assert "cards evaluated" not in text
    assert "Med::TOP200" in text
    assert "Med::Endeavor::Cardiovascular" in text
    assert "Strengths" in text
    assert "Weaknesses" in text


def test_format_report_samples_when_env(monkeypatch):
    monkeypatch.setenv("GROK_ANKI_SHOW_SAMPLES", "1")
    rows = [_row(queue=0, factor=0, lapses=0, ivl=0, tags="grok-smoke", deck_name="GrokTutor::_smoke")] * 2
    text = format_report(
        build_report(
            FakeSource({"deck:GrokTutor::_smoke": rows}),
            queries=["deck:GrokTutor::_smoke"],
        )
    )
    assert "Sample counts" in text
    assert "query=deck:GrokTutor::_smoke" in text
    assert "n=2/2" in text


def test_weakness_score_uses_ease_lapses_ivl_due_load():
    base_rows = [_row(queue=0, factor=2500, lapses=0, ivl=20, reps=8)]
    base = cluster_from_rows("tag:Med::TOP200", 1, base_rows)
    more_lapses = cluster_from_rows(
        "tag:Med::TOP200", 1, [_row(queue=0, factor=2500, lapses=3, ivl=20, reps=8)]
    )
    lower_ease = cluster_from_rows(
        "tag:Med::TOP200", 1, [_row(queue=0, factor=1800, lapses=0, ivl=20, reps=8)]
    )
    shorter_ivl = cluster_from_rows(
        "tag:Med::TOP200", 1, [_row(queue=0, factor=2500, lapses=0, ivl=2, reps=8)]
    )
    more_due = cluster_from_rows(
        "tag:Med::TOP200", 1, [_row(queue=2, factor=2500, lapses=0, ivl=20, reps=8)]
    )
    overdue = cluster_from_rows(
        "tag:Med::TOP200",
        1,
        [_row(queue=2, factor=2500, lapses=0, ivl=20, reps=8, due=1)],
        today=10,
    )
    assert weakness_score(more_lapses) > weakness_score(base)
    assert weakness_score(lower_ease) > weakness_score(base)
    assert weakness_score(shorter_ivl) > weakness_score(base)
    assert weakness_score(more_due) > weakness_score(base)
    assert weakness_score(overdue) > weakness_score(more_due)
    assert cluster_tier(base) == "strong"
    assert cluster_tier(more_lapses) == "watch"
    assert cluster_tier(
        cluster_from_rows(
            "tag:Med::TOP200",
            1,
            [_row(factor=1800, lapses=4, ivl=3, reps=6, tags="Med::TOP200")],
        )
    ) == "weak"


def test_new_cluster_tier_and_zero_score():
    c = cluster_from_rows(
        "deck:GrokTutor::_smoke",
        2,
        [_row(queue=0, factor=0, lapses=0, ivl=0, reps=0)] * 2,
    )
    assert cluster_tier(c) == "new"
    assert weakness_score(c) == 0.0


def test_anki_col_source_missing_reps_is_zero():
    class Card:
        queue = 2
        factor = 2500
        lapses = 0
        ivl = 5
        nid = 1
        did = 1

        def note(self):
            raise AssertionError("must not load note object")

    class Col:
        def get_card(self, cid):
            return Card()

        class db:
            @staticmethod
            def scalar(sql, *args):
                return " Med::TOP200 "

        class decks:
            @staticmethod
            def name(did):
                return "PA"

    rows = AnkiColSource(Col()).card_rows([1])
    assert rows[0].reps == 0
    assert rows[0].due is None
