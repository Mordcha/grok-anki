"""Beat 13i: flat tags N5–N1 show in Collection and This deck.

Root cause locked here: the panel used one grouping key per card (longest
allowlisted tag, else a tag that contains '::', else the deck path). A flat
tag such as N5 never won that key, and a deck with subdecks did not consult
tags at all. Nothing was cached — restarting Anki could not surface them.
"""

from __future__ import annotations

import json
from pathlib import Path

from addon.chrome import HUMAN_VERSION
from addon.graphs import pie_from_clusters
from addon.grouping import (
    collection_card_grouping_key,
    compact_labels,
    deck_card_grouping_key,
    display_cluster_label,
)
from addon.local_agg import (
    BREAKDOWN_SUBDECK,
    CLUSTER_CAP,
    AnkiColSource,
    CardRow,
    build_collection_report,
    build_deck_report,
    cluster_from_rows,
    deck_exact_query,
    deck_find_query,
    format_report,
    select_listed_tag_clusters,
)
from addon.report_html import format_report_html
from addon.web_profile import PROFILE_DIRNAME

JLPT = ("N5", "N4", "N3", "N2", "N1")
ROOT = Path(__file__).resolve().parents[1]


def _row(**kw) -> CardRow:
    base = dict(
        queue=0,
        factor=0,
        lapses=0,
        ivl=0,
        reps=0,
        deck_name="Takoboto Vocabulary N5 (easy)",
        tags="",
    )
    base.update(kw)
    return CardRow(**base)


class DeckSource:
    def __init__(self, by_query, *, children=None) -> None:
        self._ids: dict[str, list[int]] = {}
        self._rows: dict[int, CardRow] = {}
        self._children = children or {}
        n = 1
        for query, rows in by_query.items():
            ids = []
            for row in rows:
                ids.append(n)
                self._rows[n] = row
                n += 1
            self._ids[query] = ids

    def find_cards(self, query: str) -> list[int]:
        return list(self._ids.get(query, []))

    def card_rows(self, ids) -> list[CardRow]:
        return [self._rows[i] for i in ids]

    def child_deck_names(self, parent: str) -> list[str]:
        return list(self._children.get(parent, []))


class CollectionSource:
    """Hardest-first sample is Med only. JLPT lives on the flat-tag supplement."""

    def __init__(self, supplement: dict) -> None:
        self._med = _row(
            tags="Med::TOP200",
            deck_name="PA::Radiology",
            queue=2,
            factor=1800,
            lapses=4,
            ivl=3,
            reps=6,
        )
        self.supplement = supplement

    def find_cards(self, query: str) -> list[int]:
        raise AssertionError(f"collection must not find_cards({query!r})")

    def collection_card_ids(self, cap: int) -> list[int]:
        return [1][:cap]

    def card_rows(self, ids) -> list[CardRow]:
        return [self._med for _ in ids]

    def supplement_flat_tag_groups(self):
        return self.supplement


def _jlpt_supplement() -> dict:
    out = {}
    for i, tag in enumerate(JLPT, start=1):
        out[tag] = (
            10 + i,
            [_row(tags=f"linguistics::japanese::common {tag}", deck_name="Vocab::N")],
        )
    return out


def test_version_and_web_profile_unchanged():
    assert HUMAN_VERSION == "0.14.11-beat13l"
    manifest = json.loads((ROOT / "addon/manifest.json").read_text(encoding="utf-8"))
    assert manifest["human_version"] == "0.14.11-beat13l"
    assert PROFILE_DIRNAME == "grok_anki_web"


def test_single_key_still_drops_flat_tags():
    """Schema key is unchanged. The panel list is a separate row."""
    tags = "linguistics::japanese::common N5"
    deck = "Takoboto Vocabulary N5 (easy)"
    assert deck_card_grouping_key(tags, deck) == "linguistics::japanese::common"
    assert collection_card_grouping_key(tags, deck) == "linguistics::japanese::common"
    assert deck_card_grouping_key("N5", deck) == deck


def test_prefix_strip_keeps_n5():
    labels = [
        "Med::Endeavor::Cardiovascular",
        "Med::Endeavor::Pulmonary",
        "N5",
        "N1",
    ]
    shown = [display_cluster_label(x) for x in labels]
    compacted = compact_labels(shown)
    assert "N5" in compacted
    assert "N1" in compacted


def test_short_flat_tags_survive_the_cluster_cap():
    clusters = []
    for i in range(50):
        clusters.append(
            cluster_from_rows(
                "collection",
                1000 - i,
                [_row(tags=f"FlatTopic{i:02d}")],
                label=f"FlatTopic{i:02d}",
            )
        )
    for tag in JLPT:
        clusters.append(
            cluster_from_rows("collection", 2, [_row(tags=tag)], label=tag)
        )
    chosen = select_listed_tag_clusters(clusters, limit=3)
    labels = {c.label for c in chosen}
    assert set(JLPT) <= labels
    assert len(chosen) == len(JLPT)
    wider = select_listed_tag_clusters(clusters, limit=CLUSTER_CAP)
    assert set(JLPT) <= {c.label for c in wider}


def test_leaf_this_deck_lists_n5_through_n1():
    deck = "Takoboto Vocabulary N5 (easy)"
    q = deck_find_query(deck)
    tags = "linguistics::japanese::common " + " ".join(JLPT)
    src = DeckSource({q: [_row(tags=tags, deck_name=deck)]})
    report = build_deck_report(src, deck)
    assert {c.label for c in report.clusters} == {"linguistics::japanese::common"}
    listed = {c.label for c in report.tag_clusters}
    assert set(JLPT) <= listed
    assert "grok-smoke" not in listed
    html = format_report_html(report)
    plain = format_report(report)
    for tag in JLPT:
        assert f"grok-anki:tag?tag={tag}" in html
        assert tag in plain
    assert "query=" not in html
    assert "flds" not in html
    assert html.count("<h2>Tags</h2>") == 1
    assert '<h3 class="grok-tag-sub">Tag groups</h3>' in html
    assert '<h3 class="grok-tag-sub">Single tags</h3>' in html
    assert ">Tags</h3>" not in html
    tree = html.split('<section class="grok-tree">', 1)[1]
    assert tree.index("<h2>Tags</h2>") < tree.index("D = difficulty, S = stability")
    assert tree.index("D = difficulty, S = stability") < tree.index(">Tag groups<")
    assert tree.index(">Tag groups<") < tree.index(
        "tag=linguistics%3A%3Ajapanese%3A%3Acommon"
    ) < tree.index(">Single tags<")
    assert tree.index(">Single tags<") < tree.index("grok-anki:tag?tag=N5")
    # Charts stay on the one weakness key (no double-count).
    assert report.clusters[0].n_new == 1
    assert sum(n for _lab, n, _c in pie_from_clusters(report.clusters)) == 1
    assert report.tag_clusters[0].n_new == 1


def test_parent_this_deck_lists_tags_beside_subdecks():
    parent = "Vocabulary N#"
    n5 = parent + "::Takoboto Vocabulary N5 (easy)"
    n1 = parent + "::Takoboto Vocabulary N1 (advanced)"
    src = DeckSource(
        {
            deck_exact_query(parent): [
                _row(deck_name=parent, tags="linguistics::japanese::common")
            ],
            deck_exact_query(n5): [
                _row(deck_name=n5, tags="linguistics::japanese::common N5 N4")
            ],
            deck_exact_query(n1): [
                _row(deck_name=n1, tags="linguistics::japanese::common N1 N2 N3")
            ],
        },
        children={parent: [n5, n1]},
    )
    report = build_deck_report(src, parent)
    assert report.breakdown == BREAKDOWN_SUBDECK
    labels = {c.label for c in report.clusters}
    assert labels == {parent, n5, n1}
    assert "N5" not in labels
    listed = {c.label for c in report.tag_clusters}
    assert set(JLPT) <= listed
    html = format_report_html(report)
    assert "<h2>Subdecks</h2>" in html
    assert '<h3 class="grok-tag-sub">Single tags</h3>' in html
    assert "Tag groups" not in html
    assert ">Tags</h3>" not in html
    for tag in JLPT:
        assert f"grok-anki:tag?tag={tag}" in html
    assert "query=" not in html
    assert "flds" not in html


def test_collection_lists_jlpt_tags_missing_from_hardest_sample():
    src = CollectionSource(_jlpt_supplement())
    report = build_collection_report(src)
    assert {c.label for c in report.clusters} == {"Med::TOP200"}
    listed = {c.label for c in report.tag_clusters}
    assert set(JLPT) <= listed
    assert "grok-smoke" not in listed
    html = format_report_html(report)
    assert html.count("<h2>Tags</h2>") == 1
    assert '<h3 class="grok-tag-sub">Tag groups</h3>' in html
    assert '<h3 class="grok-tag-sub">Single tags</h3>' in html
    assert ">Tags</h3>" not in html
    tree = html.split('<section class="grok-tree">', 1)[1]
    assert tree.index(">Tag groups<") < tree.index("tag=Med%3A%3ATOP200") < tree.index(">Single tags<")
    assert "Med::TOP200" in html
    for tag in JLPT:
        assert f"grok-anki:tag?tag={tag}" in html
    assert "query=" not in html
    assert "flds" not in html
    # Med pie is not inflated by the extra tag rows.
    assert sum(n for _lab, n, _c in pie_from_clusters(report.clusters)) == 1


def test_tag_list_is_read_each_time_not_cached():
    deck = "Takoboto Vocabulary N3 (intermediate)"
    q = deck_find_query(deck)
    src = DeckSource({q: [_row(tags="N3", deck_name=deck)]})
    first = build_deck_report(src, deck)
    assert any(c.label == "N3" for c in first.tag_clusters)
    src._rows[1] = _row(tags="N4", deck_name=deck)
    second = build_deck_report(src, deck)
    assert any(c.label == "N4" for c in second.tag_clusters)
    assert all(c.label != "N3" for c in second.tag_clusters)


def test_supplement_sql_is_scheduling_and_tags_only():
    sqls: list[str] = []

    class Db:
        @staticmethod
        def all(sql):
            sqls.append(sql)
            return [
                [11, 0, 0, 0, 0, 0, None, " N5 N4 "],
                [12, 2, 2500, 1, 4, 2, 3, " N1 linguistics::japanese::common "],
                [13, 2, 2500, 3, 10, 5, 1, " B&B Med::TOP200 "],
                [14, 2, 2500, 0, 1, 1, 1, " grok-smoke "],
                [15, 2, 1800, 2, 8, 4, 2, " N2 N3 "],
            ]

    class Col:
        db = Db()

    groups = AnkiColSource(Col()).supplement_flat_tag_groups()
    blob = " ".join(sqls).lower()
    assert "tags" in blob
    assert "flds" not in blob
    assert "sfld" not in blob
    assert "insert " not in blob
    assert "update " not in blob
    for tag in JLPT:
        assert tag in groups
        total, rows = groups[tag]
        assert total >= 1
        assert rows
        assert rows[0].deck_name == ""
    assert "grok-smoke" not in groups
    assert "Med::TOP200" not in groups
    assert "linguistics::japanese::common" not in groups
