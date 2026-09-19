"""In-process allowlisted cluster stats. Scheduling attrs only. No note fields.

Uses mw.col.find_cards + card queue/factor/lapses/ivl/reps/due + notes.tags (SQL
tags column only) + deck name. Never notesInfo, never flds/sfld, never card HTML.
"""

from __future__ import annotations

import os
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from .grouping import deck_card_grouping_key, grouping_key
from .queries import sample_queries

CARD_CAP = 200
MODE_LIBRARY = "library"
MODE_DECK = "deck"
# anki.consts: QUEUE_TYPE_LRN=1, REV=2, DAY_LEARN_RELEARN=3
DUEISH_QUEUES = frozenset({1, 2, 3})
# due is collection-relative day only for review / day-learn. Learn (1) is unix ts.
DAY_DUE_QUEUES = frozenset({2, 3})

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


@dataclass(frozen=True)
class Report:
    clusters: list[Cluster]
    strengths: list[Cluster]
    weaknesses: list[Cluster]
    mode: str = MODE_LIBRARY
    scope: str = ""


def allowlisted_queries() -> frozenset[str]:
    return frozenset(sample_queries())


def deck_find_query(deck_name: str) -> str:
    """Browser-equivalent deck-scoped query for the current deck only.

    Always `deck:"Name"`. Not a free-form search. Refuses empty / * / quotes.
    """
    name = (deck_name or "").strip()
    if not name:
        raise ValueError("empty deck name refused")
    if name in {"*", "deck:*"} or name.startswith("*"):
        raise ValueError(f"refusing broad deck name: {name!r}")
    if '"' in name or "\n" in name or "\r" in name:
        raise ValueError("refusing deck name with quotes or newlines")
    return f'deck:"{name}"'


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


def build_deck_report(
    source: CardSource,
    deck_name: str,
    *,
    cap: int = CARD_CAP,
) -> Report:
    """Clusters from one current deck. Query is only `deck:\"Name\"`.

    Group by hierarchical tag path if present, else the deck name.
    Scheduling attrs only. Library sample allowlist is not used here.
    """
    q = deck_find_query(deck_name)
    today = _source_today(source)
    try:
        ids = list(source.find_cards(q))
    except Exception as exc:
        err = Cluster(
            query=q,
            label=deck_name.strip(),
            count=0,
            sampled=0,
            dueish=0,
            mean_ease=0.0,
            mean_lapses=0.0,
            mean_interval=0.0,
            error=type(exc).__name__,
        )
        return Report(
            clusters=[err],
            strengths=[],
            weaknesses=[],
            mode=MODE_DECK,
            scope=deck_name.strip(),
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
            cluster_from_rows(q, count, [], today=today, label=deck_name.strip())
        )
    else:
        for key in sorted(groups):
            grows = groups[key]
            clusters.append(
                cluster_from_rows(q, len(grows), grows, today=today, label=key)
            )
    strengths, weaknesses = rank_clusters(clusters)
    return Report(
        clusters=clusters,
        strengths=strengths,
        weaknesses=weaknesses,
        mode=MODE_DECK,
        scope=deck_name.strip(),
    )


def format_cluster_line(cluster: Cluster) -> str:
    """UI line: label + human stats. No query=, no sampled/count."""
    if cluster.error:
        return f"{cluster.label}  error={cluster.error}"
    bits = [
        cluster.label,
        f"Average ease {cluster.mean_ease:.0f}",
        f"Lapses {cluster.mean_lapses:.2f}",
        f"Interval {cluster.mean_interval:.0f}d",
        f"Due soon {cluster.due_load:.0%}",
    ]
    if cluster.mean_reps > 0:
        bits.append(f"Reviews {cluster.mean_reps:.1f}")
    if cluster.overdue_frac > 0:
        bits.append(f"Overdue {cluster.overdue_frac:.0%}")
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


class AnkiColSource:
    """mw.col adapter. Public card + tags-column only. No note fields."""

    def __init__(self, col: object) -> None:
        self.col = col

    def find_cards(self, query: str) -> list[int]:
        q = (query or "").strip()
        if not q or q in {"*", "deck:*"}:
            raise ValueError(f"refusing broad/empty find_cards query: {query!r}")
        return list(self.col.find_cards(q))  # type: ignore[attr-defined]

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
                )
            )
        return out
