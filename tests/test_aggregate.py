import pytest

from aggregator.aggregate import aggregate_counts
from aggregator.queries import BOT_SMOKE_QUERIES, DESKTOP_SAMPLE_QUERIES, sample_queries


class FakeReader:
    def __init__(self, counts: dict[str, int]) -> None:
        self.counts = counts
        self.seen: list[str] = []

    def find_cards_count(self, query: str) -> int:
        self.seen.append(query)
        return self.counts[query]


def test_aggregate_counts_returns_query_and_count():
    reader = FakeReader(
        {
            "tag:Med::Endeavor::Cardiovascular": 17,
            "tag:Med::TOP200": 4,
        }
    )
    rows = aggregate_counts(
        reader,
        ["tag:Med::Endeavor::Cardiovascular", "tag:Med::TOP200"],
    )
    assert rows == [
        {"query": "tag:Med::Endeavor::Cardiovascular", "count": 17},
        {"query": "tag:Med::TOP200", "count": 4},
    ]


def test_sample_queries_include_desktop_and_bot():
    qs = sample_queries()
    assert qs[: len(DESKTOP_SAMPLE_QUERIES)] == list(DESKTOP_SAMPLE_QUERIES)
    assert qs[-len(BOT_SMOKE_QUERIES) :] == list(BOT_SMOKE_QUERIES)


def test_sample_queries_can_omit_bot_smoke():
    assert sample_queries(include_bot_smoke=False) == list(DESKTOP_SAMPLE_QUERIES)


def test_empty_query_refused():
    with pytest.raises(ValueError, match="empty"):
        aggregate_counts(FakeReader({}), ["  "])
