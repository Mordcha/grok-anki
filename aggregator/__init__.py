# Spike 3: read-only local aggregator. Schema: docs/COLLECTION_SCHEMA.md @8e640cb.
# No collection writes. No cardsInfo / notesInfo. No card HTML off-box.

from aggregator.aggregate import aggregate_counts
from aggregator.grouping import ALLOWLIST_PREFIXES, BOT_SMOKE_TAG, grouping_key
from aggregator.queries import sample_queries
from aggregator.reader import AnkiConnectReader

__all__ = [
    "ALLOWLIST_PREFIXES",
    "BOT_SMOKE_TAG",
    "AnkiConnectReader",
    "aggregate_counts",
    "grouping_key",
    "sample_queries",
]
