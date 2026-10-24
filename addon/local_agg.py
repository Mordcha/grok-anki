"""In-process allowlisted cluster stats. Scheduling attrs only. No note fields.

Uses mw.col.find_cards + card queue/factor/lapses/ivl/reps/due + notes.tags (SQL
tags column only) + deck name. Never notesInfo, never flds/sfld, never card HTML.
"""

from __future__ import annotations

import os
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Protocol

from .grouping import (
    BOT_SMOKE_TAG,
    collection_card_grouping_key,
    deck_card_grouping_key,
    display_cluster_label,
    grouping_key,
    is_flat_tag,
    is_short_flat_tag,
    leaf_deck_label,
    note_tag_list,
)
from .queries import sample_queries

# Caps (scheduling samples only — never note fields / card HTML).
# CARD_CAP: per-query sample for allowlisted build_report + single-deck scan.
# PER_CLUSTER_CAP: rows per subdeck / cluster when iterating children.
# COLLECTION_CARD_CAP: total card ids for a whole-collection scan
#   (ORDER BY lapses DESC, ivl ASC — hardest first). Beat 8 was 800; 1500 is
#   still a cheap LIMIT on scheduling columns only (no fields / HTML).
# CLUSTER_CAP: max clusters shown (largest / weakest kept).
CARD_CAP = 200
PER_CLUSTER_CAP = 80
COLLECTION_CARD_CAP = 1500
CLUSTER_CAP = 40
MODE_LIBRARY = "library"
MODE_COLLECTION = "collection"
MODE_DECK = "deck"
BREAKDOWN_SUBDECK = "subdeck"
BREAKDOWN_SCHEMA = "schema"
BREAKDOWN_DECK = "deck"
COLLECTION_SCAN_QUERY = "collection"
# anki.consts: QUEUE_TYPE_LRN=1, REV=2, DAY_LEARN_RELEARN=3
DUEISH_QUEUES = frozenset({1, 2, 3})
# due is collection-relative day only for review / day-learn. Learn (1) is unix ts.
DAY_DUE_QUEUES = frozenset({2, 3})
# Anki Stats: young reviews have interval < 21 days.
YOUNG_IVL = 21

# Composite score cutoffs (see weakness_score / out/beat4-report-polish.md).
STRONG_MAX = 2.0
WATCH_MAX = 5.0


@dataclass(frozen=True)
class CardRow:
    queue: int
    factor: int
    lapses: int
    ivl: int
    deck_name: str = ""
    tags: str | Sequence[str] = ""
    reps: int = 0
    due: int | None = None
    difficulty: float | None = None
    stability: float | None = None
    retrievability: float | None = None


class CardSource(Protocol):
    def find_cards(self, query: str) -> Sequence[int]: ...
    def card_rows(self, ids: Sequence[int]) -> list[CardRow]: ...


@dataclass(frozen=True)
class Cluster:
    query: str
    label: str
    count: int
    sampled: int
    dueish: int
    mean_ease: float
    mean_lapses: float
    mean_interval: float
    mean_reps: float = 0.0
    due_load: float = 0.0
    overdue_frac: float = 0.0
    error: str | None = None
    n_new: int = 0
    n_learn: int = 0
    n_relearn: int = 0
    n_young: int = 0
    n_mature: int = 0
    mean_difficulty: float = 0.0
    mean_stability: float = 0.0
    mean_retrievability: float = 0.0
    due_overdue: int = 0
    due_today: int = 0
    due_week: int = 0
    due_month: int = 0
    due_later: int = 0


@dataclass(frozen=True)
class Report:
    clusters: list[Cluster]
    strengths: list[Cluster]
    weaknesses: list[Cluster]
    mode: str = MODE_LIBRARY
    scope: str = ""
    breakdown: str = ""
    # Tags the single grouping key dropped (flat N5, shorter tags, …).
    # Listed in the panel. Not folded into chart/lesson totals.
    tag_clusters: list[Cluster] = field(default_factory=list)


def allowlisted_queries() -> frozenset[str]:
    return frozenset(sample_queries())


def _valid_deck_name(deck_name: str) -> str:
    name = (deck_name or "").strip()
    if not name:
        raise ValueError("empty deck name refused")
    if name in {"*", "deck:*"} or name.startswith("*"):
        raise ValueError(f"refusing broad deck name: {name!r}")
    if '"' in name or "\n" in name or "\r" in name:
        raise ValueError("refusing deck name with quotes or newlines")
    return name


def deck_find_query(deck_name: str) -> str:
    """Browser-equivalent deck-scoped query. Anki `deck:"Name"` includes subdecks.

    Not a free-form search. Refuses empty / * / quotes.
    """
    return f'deck:"{_valid_deck_name(deck_name)}"'


def deck_children_query(deck_name: str) -> str:
    """Cards in subdecks of Name only (`deck:"Name::*"`)."""
    return f'deck:"{_valid_deck_name(deck_name)}::*"'


def deck_exact_query(deck_name: str) -> str:
    """Cards in Name but not its subdecks."""
    name = _valid_deck_name(deck_name)
    return f'deck:"{name}" -deck:"{name}::*"'


def list_child_deck_names(source: CardSource, parent: str) -> list[str]:
    """Descendant deck names (`Parent::…`). Empty if the source has no tree."""
    name = (parent or "").strip()
    if not name:
        return []
    fn = getattr(source, "child_deck_names", None)
    if not callable(fn):
        return []
    try:
        raw = fn(name)
    except Exception:
        return []
    prefix = name + "::"
    out: list[str] = []
    for item in raw or []:
        s = str(item).strip()
        if s.startswith(prefix):
            out.append(s)
    return sorted(set(out))


def current_deck_name(col: object) -> str:
    """mw.col.decks.current() / selected name. Raises if missing."""
    decks = getattr(col, "decks", None)
    if decks is None:
        raise ValueError("no current deck")
    for attr in ("get_current_name", "current_name"):
        fn = getattr(decks, attr, None)
        if callable(fn):
            try:
                name = fn()
            except Exception:
                name = None
            if isinstance(name, str) and name.strip():
                return name.strip()
    current = getattr(decks, "current", None)
    if callable(current):
        try:
            info = current()
        except Exception:
            info = None
        if isinstance(info, dict):
            name = info.get("name")
            if isinstance(name, str) and name.strip():
                return name.strip()
        if isinstance(info, str) and info.strip():
            return info.strip()
    selected = getattr(decks, "selected", None)
    name_fn = getattr(decks, "name", None)
    if callable(selected) and callable(name_fn):
        try:
            name = name_fn(selected())
        except Exception:
            name = None
        if isinstance(name, str) and name.strip():
            return name.strip()
    raise ValueError("no current deck")


def query_tag(query: str) -> str:
    q = (query or "").strip()
    if q.startswith("tag:"):
        return q[4:]
    if q.startswith("deck:"):
        return q[5:]
    return q


def ease_from_factor(factor: int) -> float:
    """Anki stores factor in permille (2500 → 250% ease)."""
    return factor / 10.0


def has_review_signal(clusters: Sequence[Cluster]) -> bool:
    return any(
        c.sampled > 0
        and (c.mean_lapses > 0 or c.mean_ease > 0 or c.mean_reps > 0)
        for c in clusters
        if c.error is None
    )


def _mean(xs: Sequence[float]) -> float:
    return sum(xs) / len(xs) if xs else 0.0


def _label(query: str, rows: Sequence[CardRow]) -> str:
    if not rows:
        return query_tag(query)
    keys = [grouping_key(r.tags, r.deck_name) for r in rows]
    return Counter(keys).most_common(1)[0][0]


def _overdue_count(rows: Sequence[CardRow], today: int | None) -> int:
    """Review/day-learn cards with due < collection day. No clock → 0.

    card.due units: queue 0 = new order (not a date); queue 1 = unix timestamp
    (not mixed with sched.today); queue 2/3 = days since collection creation.
    """
    if today is None:
        return 0
    n = 0
    for r in rows:
        if r.queue not in DAY_DUE_QUEUES or r.due is None:
            continue
        if r.due < today:
            n += 1
    return n


def _opt_mean(xs: Sequence[float]) -> float:
    return sum(xs) / len(xs) if xs else 0.0


def _card_mix(rows: Sequence[CardRow]) -> tuple[int, int, int, int, int]:
    n_new = n_learn = n_relearn = n_young = n_mature = 0
    for r in rows:
        if r.queue == 0:
            n_new += 1
        elif r.queue == 1:
            n_learn += 1
        elif r.queue == 3:
            n_relearn += 1
        elif r.queue == 2:
            if r.ivl < YOUNG_IVL:
                n_young += 1
            else:
                n_mature += 1
    return n_new, n_learn, n_relearn, n_young, n_mature


def _due_horizon(
    rows: Sequence[CardRow], today: int | None
) -> tuple[int, int, int, int, int]:
    overdue = today_n = week = month = later = 0
    if today is None:
        return overdue, today_n, week, month, later
    for r in rows:
        if r.queue not in DAY_DUE_QUEUES or r.due is None:
            continue
        delta = int(r.due) - int(today)
        if delta < 0:
            overdue += 1
        elif delta == 0:
            today_n += 1
        elif delta <= 7:
            week += 1
        elif delta <= 30:
            month += 1
        else:
            later += 1
    return overdue, today_n, week, month, later


def cluster_from_rows(
    query: str,
    count: int,
    rows: Sequence[CardRow],
    *,
    today: int | None = None,
    label: str | None = None,
) -> Cluster:
    sampled = len(rows)
    dueish = sum(1 for r in rows if r.queue in DUEISH_QUEUES)
    due_load = (dueish / sampled) if sampled else 0.0
    overdue_frac = (_overdue_count(rows, today) / sampled) if sampled else 0.0
    n_new, n_learn, n_relearn, n_young, n_mature = _card_mix(rows)
    due_overdue, due_today, due_week, due_month, due_later = _due_horizon(rows, today)
    diffs = [float(r.difficulty) for r in rows if r.difficulty is not None]
    stabs = [float(r.stability) for r in rows if r.stability is not None]
    rets = [float(r.retrievability) for r in rows if r.retrievability is not None]
    return Cluster(
        query=query,
        label=label if label is not None else _label(query, rows),
        count=count,
        sampled=sampled,
        dueish=dueish,
        mean_ease=_mean([ease_from_factor(r.factor) for r in rows]),
        mean_lapses=_mean([float(r.lapses) for r in rows]),
        mean_interval=_mean([float(r.ivl) for r in rows]),
        mean_reps=_mean([float(r.reps) for r in rows]),
        due_load=due_load,
        overdue_frac=overdue_frac,
        n_new=n_new,
        n_learn=n_learn,
        n_relearn=n_relearn,
        n_young=n_young,
        n_mature=n_mature,
        mean_difficulty=_opt_mean(diffs),
        mean_stability=_opt_mean(stabs),
        mean_retrievability=_opt_mean(rets),
        due_overdue=due_overdue,
        due_today=due_today,
        due_week=due_week,
        due_month=due_month,
        due_later=due_later,
    )


def weakness_score(cluster: Cluster) -> float:
    """Higher = weaker. Composite, not mean_lapses/ease alone.

    score = mean_lapses
          + ease_gap
          + ivl_pressure
          + due_load
          + 3 * overdue_frac
          + lapse_density

    ease_gap      = max(0, 250 - mean_ease) / 50   if mean_ease > 0 else 0
    ivl_pressure  = min(5, 10 / mean_interval)     if mean_interval > 0 else 0
    lapse_density = mean_lapses / mean_reps        if mean_reps > 0 else 0
    due_load      = dueish / sampled               (0 if sampled=0)
    overdue_frac  = overdue / sampled if collection day clock else 0
    """
    ease_gap = 0.0
    if cluster.mean_ease > 0:
        ease_gap = max(0.0, 250.0 - cluster.mean_ease) / 50.0
    ivl_p = 0.0
    if cluster.mean_interval > 0:
        ivl_p = min(5.0, 10.0 / cluster.mean_interval)
    dens = 0.0
    if cluster.mean_reps > 0:
        dens = cluster.mean_lapses / cluster.mean_reps
    return (
        cluster.mean_lapses
        + ease_gap
        + ivl_p
        + cluster.due_load
        + 3.0 * cluster.overdue_frac
        + dens
    )


def cluster_tier(cluster: Cluster) -> str:
    if cluster.error:
        return "error"
    reviewed = cluster.mean_ease > 0 or cluster.mean_lapses > 0 or cluster.mean_reps > 0
    if not reviewed and cluster.due_load == 0 and cluster.overdue_frac == 0:
        return "new"
    s = weakness_score(cluster)
    if s >= WATCH_MAX:
        return "weak"
    if s >= STRONG_MAX:
        return "watch"
    return "strong"


def _weak_key(cluster: Cluster) -> tuple[float, float, float]:
    return (weakness_score(cluster), cluster.mean_lapses, -cluster.mean_ease)


def rank_clusters(
    clusters: Sequence[Cluster],
) -> tuple[list[Cluster], list[Cluster]]:
    active = [c for c in clusters if c.count > 0 and c.error is None]
    reviewed = [c for c in active if has_review_signal([c])]
    strengths = sorted(
        [c for c in reviewed if cluster_tier(c) == "strong"],
        key=_weak_key,
    )
    weaknesses = sorted(
        [c for c in reviewed if cluster_tier(c) != "strong"],
        key=_weak_key,
        reverse=True,
    )
    return strengths, weaknesses


def _source_today(source: CardSource) -> int | None:
    getter = getattr(source, "collection_today", None)
    if not callable(getter):
        return None
    try:
        today = getter()
    except Exception:
        return None
    if isinstance(today, bool) or not isinstance(today, int):
        return None
    return int(today)


def build_report(
    source: CardSource,
    queries: Sequence[str] | None = None,
    *,
    cap: int = CARD_CAP,
) -> Report:
    allowed = allowlisted_queries()
    qs = list(queries if queries is not None else sample_queries())
    today = _source_today(source)
    clusters: list[Cluster] = []
    for raw in qs:
        q = (raw or "").strip()
        if not q:
            raise ValueError("empty query refused")
        if q not in allowed:
            raise ValueError(f"query not allowlisted: {q}")
        try:
            ids = list(source.find_cards(q))
        except Exception as exc:
            clusters.append(
                Cluster(
                    query=q,
                    label=query_tag(q),
                    count=0,
                    sampled=0,
                    dueish=0,
                    mean_ease=0.0,
                    mean_lapses=0.0,
                    mean_interval=0.0,
                    error=type(exc).__name__,
                )
            )
            continue
        count = len(ids)
        sample_ids = ids[:cap]
        rows = list(source.card_rows(sample_ids)) if sample_ids else []
        clusters.append(cluster_from_rows(q, count, rows, today=today))
    strengths, weaknesses = rank_clusters(clusters)
    return Report(
        clusters=clusters,
        strengths=strengths,
        weaknesses=weaknesses,
        mode=MODE_LIBRARY,
        scope="",
    )


def _error_cluster(query: str, label: str, exc: BaseException) -> Cluster:
    return Cluster(
        query=query,
        label=label,
        count=0,
        sampled=0,
        dueish=0,
        mean_ease=0.0,
        mean_lapses=0.0,
        mean_interval=0.0,
        error=type(exc).__name__,
    )


def _query_cluster(
    source: CardSource,
    query: str,
    label: str,
    *,
    today: int | None,
    cap: int,
) -> Cluster:
    cluster, _rows = _load_query(source, query, label, today=today, cap=cap)
    return cluster


def _load_query(
    source: CardSource,
    query: str,
    label: str,
    *,
    today: int | None,
    cap: int,
) -> tuple[Cluster, list[CardRow]]:
    try:
        ids = list(source.find_cards(query))
    except Exception as exc:
        return _error_cluster(query, label, exc), []
    count = len(ids)
    sample_ids = ids[:cap]
    rows = list(source.card_rows(sample_ids)) if sample_ids else []
    return cluster_from_rows(query, count, rows, today=today, label=label), rows


def _accumulate_listed_tags(
    groups: dict[str, list[CardRow]],
    rows: Sequence[CardRow],
    *,
    already: set[str],
) -> None:
    """Add every tag the single grouping key did not already use.

    Flat tags (N5) and shorter hierarchical tags both count. `grok-smoke`
    stays plumbing, not a panel row. There is no tag cache.
    """
    for row in rows:
        for tag in note_tag_list(row.tags):
            if tag == BOT_SMOKE_TAG or tag in already:
                continue
            groups.setdefault(tag, []).append(row)


def select_listed_tag_clusters(
    clusters: Sequence[Cluster], *, limit: int
) -> list[Cluster]:
    """Panel tag rows. Short flat tags (N5–N1) are kept even when the cap fills."""
    live = [
        c
        for c in clusters
        if c.error is None and c.count > 0 and (c.label or "").strip()
    ]
    short = [c for c in live if is_short_flat_tag(c.label)]
    short_labels = {c.label for c in short}
    rest = [c for c in live if c.label not in short_labels]
    rest.sort(key=lambda c: (-int(c.count), c.label))
    room = max(0, int(limit) - len(short))
    chosen = list(short) + rest[:room]
    chosen.sort(key=lambda c: c.label.lower())
    return chosen


def _listed_tag_clusters(
    groups: dict[str, list[CardRow]],
    *,
    query: str,
    today: int | None,
    per_cluster_cap: int,
    limit: int,
    totals: dict[str, int] | None = None,
) -> list[Cluster]:
    built: list[Cluster] = []
    for key in sorted(groups):
        grows = groups[key]
        total = len(grows) if not totals else int(totals.get(key, len(grows)))
        sample = grows[:per_cluster_cap]
        built.append(
            cluster_from_rows(query, total, sample, today=today, label=key)
        )
    return select_listed_tag_clusters(built, limit=limit)


def _supplement_flat_tag_groups(
    source: CardSource,
) -> dict[str, tuple[int, list[CardRow]]]:
    """Flat tags the hardest-first sample can miss. Empty if the source has none."""
    fn = getattr(source, "supplement_flat_tag_groups", None)
    if not callable(fn):
        return {}
    try:
        raw = fn()
    except Exception:
        return {}
    if not isinstance(raw, dict):
        return {}
    out: dict[str, tuple[int, list[CardRow]]] = {}
    for key, payload in raw.items():
        tag = str(key or "").strip()
        if not is_flat_tag(tag) or tag == BOT_SMOKE_TAG:
            continue
        if not isinstance(payload, tuple) or len(payload) != 2:
            continue
        total, rows = payload
        try:
            n = int(total)
        except (TypeError, ValueError):
            continue
        if n <= 0:
            continue
        sample = [r for r in (rows or []) if isinstance(r, CardRow)]
        if not sample:
            continue
        out[tag] = (n, sample)
    return out


def _cap_clusters(clusters: Sequence[Cluster], limit: int = CLUSTER_CAP) -> list[Cluster]:
    items = [c for c in clusters if c.count > 0 or c.error]
    if len(items) <= limit:
        return list(items)
    ranked = sorted(
        items,
        key=lambda c: (weakness_score(c), c.count, c.label),
        reverse=True,
    )
    return ranked[:limit]


def _clusters_from_grouped_rows(
    query: str,
    groups: dict[str, list[CardRow]],
    *,
    today: int | None,
    per_cluster_cap: int,
) -> list[Cluster]:
    clusters: list[Cluster] = []
    for key in sorted(groups):
        grows = groups[key]
        sample = grows[:per_cluster_cap]
        clusters.append(
            cluster_from_rows(query, len(grows), sample, today=today, label=key)
        )
    return clusters


def build_deck_report(
    source: CardSource,
    deck_name: str,
    *,
    cap: int = CARD_CAP,
    per_cluster_cap: int = PER_CLUSTER_CAP,
    cluster_cap: int = CLUSTER_CAP,
) -> Report:
    """Current deck including subdecks. Scheduling attrs only.

    No children: `deck:"Name"` (Anki includes nested) grouped by hierarchical
    tag path else deck name. Every other tag on those cards, including flat
    N5–N1, is listed beside that key.
    Children: parent exact + each child (or `deck:"Name::*"` when the tree is
    large), labeled by subdeck path. Tags on those cards are listed too
    (the subdeck tree is not a substitute for the tag list).
    """
    scope = deck_name.strip()
    today = _source_today(source)
    children = list_child_deck_names(source, scope)
    if children:
        clusters: list[Cluster] = []
        tag_rows: list[CardRow] = []
        parent_q = deck_exact_query(scope)
        parent_cluster, parent_rows = _load_query(
            source, parent_q, scope, today=today, cap=per_cluster_cap
        )
        clusters.append(parent_cluster)
        tag_rows.extend(parent_rows)
        if len(children) <= cluster_cap:
            for child in children:
                cq = deck_exact_query(child)
                child_cluster, child_rows = _load_query(
                    source, cq, child, today=today, cap=per_cluster_cap
                )
                clusters.append(child_cluster)
                tag_rows.extend(child_rows)
        else:
            child_q = deck_children_query(scope)
            try:
                ids = list(source.find_cards(child_q))
            except Exception as exc:
                clusters.append(_error_cluster(child_q, scope + "::*", exc))
            else:
                rows = list(source.card_rows(ids[: COLLECTION_CARD_CAP]))
                tag_rows.extend(rows)
                groups: dict[str, list[CardRow]] = {}
                for r in rows:
                    key = (r.deck_name or "").strip() or child_q
                    groups.setdefault(key, []).append(r)
                clusters.extend(
                    _clusters_from_grouped_rows(
                        child_q,
                        groups,
                        today=today,
                        per_cluster_cap=per_cluster_cap,
                    )
                )
        clusters = [c for c in clusters if c.count > 0 or c.error]
        clusters = _cap_clusters(clusters, cluster_cap)
        tag_groups: dict[str, list[CardRow]] = {}
        _accumulate_listed_tags(
            tag_groups, tag_rows, already={c.label for c in clusters}
        )
        tag_clusters = _listed_tag_clusters(
            tag_groups,
            query=parent_q,
            today=today,
            per_cluster_cap=per_cluster_cap,
            limit=cluster_cap,
        )
        strengths, weaknesses = rank_clusters(clusters)
        return Report(
            clusters=clusters,
            strengths=strengths,
            weaknesses=weaknesses,
            mode=MODE_DECK,
            scope=scope,
            breakdown=BREAKDOWN_SUBDECK,
            tag_clusters=tag_clusters,
        )

    q = deck_find_query(scope)
    try:
        ids = list(source.find_cards(q))
    except Exception as exc:
        err = _error_cluster(q, scope, exc)
        return Report(
            clusters=[err],
            strengths=[],
            weaknesses=[],
            mode=MODE_DECK,
            scope=scope,
        )
    count = len(ids)
    sample_ids = ids[:cap]
    rows = list(source.card_rows(sample_ids)) if sample_ids else []
    groups: dict[str, list[CardRow]] = {}
    for r in rows:
        key = deck_card_grouping_key(r.tags, r.deck_name)
        groups.setdefault(key, []).append(r)
    clusters: list[Cluster] = []
    if not groups:
        clusters.append(
            cluster_from_rows(q, count, [], today=today, label=scope)
        )
    else:
        clusters = _clusters_from_grouped_rows(
            q, groups, today=today, per_cluster_cap=cap
        )
    tag_groups: dict[str, list[CardRow]] = {}
    _accumulate_listed_tags(tag_groups, rows, already=set(groups))
    tag_clusters = _listed_tag_clusters(
        tag_groups,
        query=q,
        today=today,
        per_cluster_cap=cap,
        limit=cluster_cap,
    )
    strengths, weaknesses = rank_clusters(clusters)
    return Report(
        clusters=clusters,
        strengths=strengths,
        weaknesses=weaknesses,
        mode=MODE_DECK,
        scope=scope,
        tag_clusters=tag_clusters,
    )


def build_collection_report(
    source: CardSource,
    *,
    cap: int = COLLECTION_CARD_CAP,
    per_cluster_cap: int = PER_CLUSTER_CAP,
    cluster_cap: int = CLUSTER_CAP,
) -> Report:
    """Whole-collection scheduling sample. Not a Browser dump of fields.

    Group: SCHEMA `collection_card_grouping_key` (Med:: / allowlisted tags)
    else full deck/subdeck path. Caps: COLLECTION_CARD_CAP ids, PER_CLUSTER_CAP
    rows/cluster, CLUSTER_CAP clusters. Header copy: collection_cap_header().

    Tags that lose that single key (flat N5–N1, any shorter tag on the
    sample) are listed in `tag_clusters`. Flat tags missing from the
    hardest-first sample are filled from `supplement_flat_tag_groups`
    when the source provides it (tags + scheduling columns only).
    """
    today = _source_today(source)
    n = max(0, min(int(cap), COLLECTION_CARD_CAP))
    getter = getattr(source, "collection_card_ids", None)
    if not callable(getter):
        err = Cluster(
            query=COLLECTION_SCAN_QUERY,
            label="Collection",
            count=0,
            sampled=0,
            dueish=0,
            mean_ease=0.0,
            mean_lapses=0.0,
            mean_interval=0.0,
            error="NotImplementedError",
        )
        return Report(
            clusters=[err],
            strengths=[],
            weaknesses=[],
            mode=MODE_COLLECTION,
            scope="",
            breakdown=BREAKDOWN_SCHEMA,
        )
    try:
        ids = list(getter(n))[:n]
    except Exception as exc:
        err = _error_cluster(COLLECTION_SCAN_QUERY, "Collection", exc)
        return Report(
            clusters=[err],
            strengths=[],
            weaknesses=[],
            mode=MODE_COLLECTION,
            scope="",
            breakdown=BREAKDOWN_SCHEMA,
        )
    rows = list(source.card_rows(ids)) if ids else []
    groups: dict[str, list[CardRow]] = {}
    used_schema = False
    for r in rows:
        key = collection_card_grouping_key(r.tags, r.deck_name)
        if key.startswith("Med::") or key.startswith("UG::") or key.startswith(
            "linguistics::"
        ) or key.startswith("CNC::"):
            used_schema = True
        groups.setdefault(key, []).append(r)
    clusters = _clusters_from_grouped_rows(
        COLLECTION_SCAN_QUERY,
        groups,
        today=today,
        per_cluster_cap=per_cluster_cap,
    )
    clusters = _cap_clusters(clusters, cluster_cap)
    tag_groups: dict[str, list[CardRow]] = {}
    _accumulate_listed_tags(tag_groups, rows, already=set(groups))
    tag_totals: dict[str, int] = {key: len(grows) for key, grows in tag_groups.items()}
    extra = _supplement_flat_tag_groups(source)
    for tag, payload in extra.items():
        if not is_flat_tag(tag) or tag == BOT_SMOKE_TAG or tag in groups:
            continue
        total, sample_rows = payload
        sample = [r for r in sample_rows if isinstance(r, CardRow)]
        if not sample or int(total) <= 0:
            continue
        tag_groups[tag] = sample
        tag_totals[tag] = int(total)
    tag_clusters = _listed_tag_clusters(
        tag_groups,
        query=COLLECTION_SCAN_QUERY,
        today=today,
        per_cluster_cap=per_cluster_cap,
        limit=cluster_cap,
        totals=tag_totals,
    )
    strengths, weaknesses = rank_clusters(clusters)
    breakdown = BREAKDOWN_SCHEMA if used_schema else BREAKDOWN_DECK
    if not clusters and not tag_clusters:
        breakdown = BREAKDOWN_SCHEMA
    return Report(
        clusters=clusters,
        strengths=strengths,
        weaknesses=weaknesses,
        mode=MODE_COLLECTION,
        scope="",
        breakdown=breakdown,
        tag_clusters=tag_clusters,
    )


def collection_cap_header(cap: int | None = None) -> str:
    """Plain-English Collection header. N is the scan cap, not a live count."""
    n = COLLECTION_CARD_CAP if cap is None else int(cap)
    return (
        f"Sampled up to {n} cards (hardest first) for speed — "
        "not every card in the collection."
    )


def format_cluster_line(cluster: Cluster) -> str:
    """UI line: label + human stats. No query=, no sampled/count."""
    shown = display_cluster_label(cluster.label) or cluster.label
    if cluster.error:
        return f"{shown}  error={cluster.error}"
    bits = [
        shown,
        f"Average ease {cluster.mean_ease:.0f}",
        f"Lapses {cluster.mean_lapses:.2f}",
        f"Interval {cluster.mean_interval:.0f}d",
        f"Due soon {cluster.due_load:.0%}",
    ]
    if cluster.mean_reps > 0:
        bits.append(f"Reviews {cluster.mean_reps:.1f}")
    if cluster.overdue_frac > 0:
        bits.append(f"Overdue {cluster.overdue_frac:.0%}")
    if cluster.mean_difficulty > 0:
        bits.append(f"Difficulty {cluster.mean_difficulty:.2f}")
    if cluster.mean_stability > 0:
        bits.append(f"Stability {cluster.mean_stability:.1f}d")
    if cluster.mean_retrievability > 0:
        bits.append(f"Retrievability {cluster.mean_retrievability:.0%}")
    bits.append(cluster_tier(cluster))
    return "  ".join(bits)


def format_cluster_debug(cluster: Cluster) -> str:
    """Prove dump only (GROK_ANKI_SHOW_SAMPLES=1). Includes query and n=sampled/count."""
    if cluster.error:
        return f"{cluster.query}  error={cluster.error}"
    return (
        f"{cluster.label}  query={cluster.query}  "
        f"n={cluster.sampled}/{cluster.count}  dueish={cluster.dueish}  "
        f"ease={cluster.mean_ease:.1f}  lapses={cluster.mean_lapses:.2f}  "
        f"ivl={cluster.mean_interval:.1f}  reps={cluster.mean_reps:.1f}  "
        f"due_load={cluster.due_load:.2f}  overdue={cluster.overdue_frac:.2f}  "
        f"score={weakness_score(cluster):.2f}  tier={cluster_tier(cluster)}"
    )


def format_report(report: Report) -> str:
    lines = ["Grok Tutor report", ""]
    if report.mode == MODE_DECK:
        scope = leaf_deck_label(report.scope) or report.scope
        lines.append(f"This deck: {scope}".rstrip())
        if report.breakdown == BREAKDOWN_SUBDECK:
            lines.append("Subdecks included")
        lines.append("")
    else:
        lines.append("Collection")
        lines.append(collection_cap_header())
        lines.append("")
    mix = Counter(
        cluster_tier(c) for c in report.clusters if c.error is None and c.count > 0
    )
    mix_bits = [
        f"{name} {mix[name]}"
        for name in ("strong", "watch", "weak", "new")
        if mix.get(name)
    ]
    if mix_bits:
        lines.append("  ".join(mix_bits))
        lines.append("")
    signal = has_review_signal(report.clusters)

    lines.append("Strengths")
    if not signal:
        lines.append("  (no review signal yet)")
    elif not report.strengths:
        lines.append("  (none)")
    else:
        for c in report.strengths:
            lines.append(f"  {format_cluster_line(c)}")
    lines.append("")

    lines.append("Weaknesses")
    if not signal:
        lines.append("  (no review signal yet)")
    elif not report.weaknesses:
        lines.append("  (none)")
    else:
        for c in report.weaknesses:
            lines.append(f"  {format_cluster_line(c)}")

    if report.tag_clusters:
        lines.append("")
        lines.append("Tags")
        for c in report.tag_clusters:
            lines.append(f"  {format_cluster_line(c)}")

    errors = [c for c in report.clusters if c.error]
    if errors:
        lines.append("")
        lines.append("Errors")
        for c in errors:
            lines.append(f"  {format_cluster_line(c)}")

    if os.environ.get("GROK_ANKI_SHOW_SAMPLES") == "1":
        lines.append("")
        lines.append("Sample counts")
        if not report.clusters:
            lines.append("  (none)")
        else:
            for c in report.clusters:
                lines.append(f"  {format_cluster_debug(c)}")
    return "\n".join(lines) + "\n"


def format_card_meta(
    deck_name: str,
    tags: str | Sequence[str],
    *,
    ease: float,
    ivl: int | float,
    lapses: int | float,
    last_rating: int | None = None,
) -> str:
    if isinstance(tags, str):
        tag_s = " ".join(tags.split())
    else:
        tag_s = " ".join(str(t) for t in tags if t)
    lines = [
        f"deck: {deck_name}",
        f"tags: {tag_s or '—'}",
        f"ease: {ease:.0f}  ivl: {ivl:g}  lapses: {lapses:g}",
    ]
    if last_rating is not None:
        names = {1: "Again", 2: "Hard", 3: "Good", 4: "Easy"}
        lines.append(f"last: {names.get(last_rating, str(last_rating))}")
    return "\n".join(lines)


def _col_child_deck_names(col: object, parent: str) -> list[str]:
    """Descendant names under parent from col.decks. Never reads notes."""
    name = (parent or "").strip()
    if not name:
        return []
    prefix = name + "::"
    names = _col_all_deck_names(col)
    return sorted({n for n in names if n.startswith(prefix)})


def _col_all_deck_names(col: object) -> list[str]:
    decks = getattr(col, "decks", None)
    if decks is None:
        return []
    out: list[str] = []
    fn = getattr(decks, "all_names_and_ids", None)
    if callable(fn):
        try:
            items = fn()
        except Exception:
            items = None
        if items:
            for item in items:
                label = getattr(item, "name", None)
                if isinstance(label, str) and label.strip():
                    out.append(label.strip())
                    continue
                if isinstance(item, (tuple, list)) and len(item) >= 2:
                    a, b = item[0], item[1]
                    if isinstance(b, str) and b.strip():
                        out.append(b.strip())
                    elif isinstance(a, str) and a.strip():
                        out.append(a.strip())
            if out:
                return out
    for attr in ("all_names", "allNames"):
        fn = getattr(decks, attr, None)
        if not callable(fn):
            continue
        try:
            names = fn()
        except TypeError:
            try:
                names = fn(False)
            except Exception:
                continue
        except Exception:
            continue
        return [str(n).strip() for n in names if str(n).strip()]
    fn = getattr(decks, "all", None)
    if callable(fn):
        try:
            raw = fn()
        except Exception:
            raw = None
        if isinstance(raw, dict):
            for v in raw.values():
                if isinstance(v, dict):
                    label = v.get("name")
                    if isinstance(label, str) and label.strip():
                        out.append(label.strip())
                elif isinstance(v, str) and v.strip():
                    out.append(v.strip())
            return out
    return out


def _as_int(val: object, default: int = 0) -> int:
    try:
        return int(val)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return default


def _sched_tag_tuple(
    item: object,
) -> tuple[int, int, int, int, int, int, int | None, str] | None:
    """(id, queue, factor, lapses, ivl, reps, due, tags) from one SQL row."""
    if isinstance(item, dict):
        try:
            seq = [
                item["id"],
                item["queue"],
                item["factor"],
                item["lapses"],
                item["ivl"],
                item["reps"],
                item["due"],
                item["tags"],
            ]
        except KeyError:
            return None
    else:
        try:
            seq = list(item)  # type: ignore[arg-type]
        except TypeError:
            return None
    if len(seq) < 8:
        return None
    tags = str(seq[7] or "")
    if not tags.strip():
        return None
    due_raw = seq[6]
    due = None if due_raw is None else _as_int(due_raw)
    return (
        _as_int(seq[0]),
        _as_int(seq[1]),
        _as_int(seq[2]),
        _as_int(seq[3]),
        _as_int(seq[4]),
        _as_int(seq[5]),
        due,
        tags,
    )


class AnkiColSource:
    """mw.col adapter. Public card + tags-column only. No note fields."""

    def __init__(self, col: object) -> None:
        self.col = col

    def find_cards(self, query: str) -> list[int]:
        q = (query or "").strip()
        if not q or q in {"*", "deck:*"}:
            raise ValueError(f"refusing broad/empty find_cards query: {query!r}")
        return list(self.col.find_cards(q))  # type: ignore[attr-defined]

    def collection_card_ids(self, cap: int) -> list[int]:
        """Capped card id sample. Scheduling ORDER BY only. Never flds/sfld."""
        n = max(0, min(int(cap), COLLECTION_CARD_CAP))
        if n <= 0:
            return []
        db = getattr(self.col, "db", None)
        if db is None:
            return []
        sql_ranked = f"select id from cards order by lapses desc, ivl asc limit {n}"
        sql_plain = f"select id from cards limit {n}"
        try:
            raw = db.list(sql_ranked)
        except Exception:
            try:
                raw = db.list(sql_plain)
            except Exception:
                return []
        out: list[int] = []
        for item in raw or []:
            try:
                out.append(int(item))
            except (TypeError, ValueError):
                continue
            if len(out) >= n:
                break
        return out

    def supplement_flat_tag_groups(self) -> dict[str, tuple[int, list[CardRow]]]:
        """Flat tags on any note, not only the hardest-first card sample.

        One read of scheduling columns + `notes.tags`. No flds/sfld, no note
        fields, no collection writes. Short flat tags (N5–N1) are always
        returned. Other flat tags fill up to CLUSTER_CAP by card count.
        """
        db = getattr(self.col, "db", None)
        if db is None:
            return {}
        all_fn = getattr(db, "all", None)
        if not callable(all_fn):
            return {}
        sql = (
            "select c.id, c.queue, c.factor, c.lapses, c.ivl, c.reps, c.due, n.tags "
            "from cards c join notes n on c.nid = n.id "
            "where n.tags != ''"
        )
        try:
            raw = all_fn(sql)
        except Exception:
            return {}
        counts: dict[str, int] = {}
        buckets: dict[str, list[CardRow]] = {}
        for item in raw or []:
            row = _sched_tag_tuple(item)
            if row is None:
                continue
            _cid, queue, factor, lapses, ivl, reps, due, tags = row
            for tag in note_tag_list(tags):
                if not is_flat_tag(tag) or tag == BOT_SMOKE_TAG:
                    continue
                counts[tag] = counts.get(tag, 0) + 1
                bucket = buckets.setdefault(tag, [])
                if len(bucket) < PER_CLUSTER_CAP:
                    bucket.append(
                        CardRow(
                            queue=queue,
                            factor=factor,
                            lapses=lapses,
                            ivl=ivl,
                            reps=reps,
                            due=due,
                            deck_name="",
                            tags=tags,
                        )
                    )
        short = sorted(tag for tag in counts if is_short_flat_tag(tag))
        others = sorted(
            (tag for tag in counts if tag not in short),
            key=lambda tag: (-counts[tag], tag),
        )
        chosen = short + others[:CLUSTER_CAP]
        return {tag: (counts[tag], buckets.get(tag, [])) for tag in chosen if buckets.get(tag)}

    def child_deck_names(self, parent: str) -> list[str]:
        return _col_child_deck_names(self.col, parent)

    def collection_today(self) -> int | None:
        """col.sched.today if it is a collection-relative day int; else None."""
        sched = getattr(self.col, "sched", None)
        today = getattr(sched, "today", None)
        if callable(today):
            try:
                today = today()
            except Exception:
                return None
        if isinstance(today, bool) or not isinstance(today, int):
            return None
        return int(today)

    def card_rows(self, ids: Sequence[int]) -> list[CardRow]:
        col = self.col
        out: list[CardRow] = []
        for cid in ids:
            card = col.get_card(cid)  # type: ignore[attr-defined]
            # tags column only — never flds / sfld / note().fields
            tags = col.db.scalar("select tags from notes where id = ?", card.nid)  # type: ignore[attr-defined]
            deck_name = col.decks.name(card.did)  # type: ignore[attr-defined]
            reps_raw = getattr(card, "reps", 0)
            due_raw = getattr(card, "due", None)
            difficulty, stability, retrievability = _fsrs_from_card(col, card)
            out.append(
                CardRow(
                    queue=int(card.queue),
                    factor=int(card.factor),
                    lapses=int(card.lapses),
                    ivl=int(card.ivl),
                    deck_name=str(deck_name),
                    tags=str(tags or ""),
                    reps=int(reps_raw) if reps_raw is not None else 0,
                    due=int(due_raw) if due_raw is not None else None,
                    difficulty=difficulty,
                    stability=stability,
                    retrievability=retrievability,
                )
            )
        return out


def _fsrs_num(val: object) -> float | None:
    if callable(val):
        try:
            val = val()
        except Exception:
            return None
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return None
    return float(val)


def _fsrs_from_card(col: object, card: object) -> tuple[float | None, float | None, float | None]:
    """Read-only FSRS fields if present. Never writes. Missing → None."""
    d = s = r = None
    ms = getattr(card, "memory_state", None)
    if ms is not None:
        d = _fsrs_num(getattr(ms, "difficulty", None))
        s = _fsrs_num(getattr(ms, "stability", None))
    if d is None:
        d = _fsrs_num(getattr(card, "difficulty", None))
    if s is None:
        s = _fsrs_num(getattr(card, "stability", None))
    r = _fsrs_num(getattr(card, "retrievability", None))
    if r is None:
        sched = getattr(col, "sched", None)
        for name in ("card_retrievability", "retrievability"):
            fn = getattr(sched, name, None)
            if not callable(fn):
                continue
            try:
                raw = fn(card)
            except Exception:
                raw = None
            r = _fsrs_num(raw)
            if r is not None:
                break
    return d, s, r
