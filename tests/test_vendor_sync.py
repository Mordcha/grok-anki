"""Vendored addon copies must stay aligned with aggregator/ SoT."""

from addon import grouping as addon_grouping
from addon import queries as addon_queries
from aggregator import grouping as agg_grouping
from aggregator import queries as agg_queries


def test_grouping_constants_match():
    assert addon_grouping.ALLOWLIST_PREFIXES == agg_grouping.ALLOWLIST_PREFIXES
    assert addon_grouping.BOT_SMOKE_TAG == agg_grouping.BOT_SMOKE_TAG
    assert addon_grouping.UNTAGGED == agg_grouping.UNTAGGED


def test_grouping_key_matches_aggregator():
    cases = [
        (["Med::TOP200", "Med::Endeavor::Cardiovascular"], "PA"),
        (["grok-smoke"], "GrokTutor::_smoke"),
        (["medicine::cardio"], "PA::Radiology::Chest"),
        ([], ""),
    ]
    for tags, deck in cases:
        assert addon_grouping.grouping_key(tags, deck) == agg_grouping.grouping_key(
            tags, deck
        )
        assert addon_grouping.deck_card_grouping_key(
            tags, deck
        ) == agg_grouping.deck_card_grouping_key(tags, deck)
        assert addon_grouping.collection_card_grouping_key(
            tags, deck
        ) == agg_grouping.collection_card_grouping_key(tags, deck)
        assert addon_grouping.leaf_deck_label(deck) == agg_grouping.leaf_deck_label(deck)
        assert addon_grouping.display_cluster_label(
            tags[0] if tags else deck
        ) == agg_grouping.display_cluster_label(tags[0] if tags else deck)
    sample = [
        "Med::Endeavor::Cardiovascular",
        "Med::Endeavor::Pulmonary",
        "Med::TOP200",
    ]
    assert addon_grouping.compact_labels(sample) == agg_grouping.compact_labels(sample)
    assert addon_grouping.KNOWN_REDUNDANT_HEADS == agg_grouping.KNOWN_REDUNDANT_HEADS
    assert addon_grouping.SHORT_FLAT_TAG_MAX == agg_grouping.SHORT_FLAT_TAG_MAX
    jlpt = "N5 linguistics::japanese::common N5 N1"
    assert addon_grouping.note_tag_list(jlpt) == agg_grouping.note_tag_list(jlpt)
    assert addon_grouping.note_tag_list(jlpt) == [
        "N5",
        "linguistics::japanese::common",
        "N1",
    ]
    assert addon_grouping.is_flat_tag("N5") and not addon_grouping.is_flat_tag(
        "linguistics::japanese::common"
    )
    assert addon_grouping.is_short_flat_tag("N5")
    assert not addon_grouping.is_short_flat_tag("linguistics::japanese::common")


def test_query_lists_match():
    assert addon_queries.DESKTOP_SAMPLE_QUERIES == agg_queries.DESKTOP_SAMPLE_QUERIES
    assert addon_queries.BOT_SMOKE_QUERIES == agg_queries.BOT_SMOKE_QUERIES
    assert addon_queries.sample_queries() == agg_queries.sample_queries()
    assert addon_queries.sample_queries(
        include_bot_smoke=False
    ) == agg_queries.sample_queries(include_bot_smoke=False)
