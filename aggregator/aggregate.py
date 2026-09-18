"""Count-only aggregation over allowlisted findCards queries."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Protocol


class CardCounter(Protocol):
    def find_cards_count(self, query: str) -> int: ...


def aggregate_counts(
    reader: CardCounter, queries: Sequence[str] | Iterable[str]
) -> list[dict[str, str | int]]:
    rows: list[dict[str, str | int]] = []
    for query in queries:
        q = (query or "").strip()
        if not q:
            raise ValueError("empty query refused")
        rows.append({"query": q, "count": reader.find_cards_count(q)})
    return rows
