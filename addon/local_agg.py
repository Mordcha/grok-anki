"""In-process allowlisted cluster stats. Scheduling attrs only. No note fields.

Uses mw.col.find_cards + card queue/factor/lapses/ivl + notes.tags (SQL tags
column only) + deck name. Never notesInfo, never flds/sfld, never card HTML.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from .grouping import grouping_key
from .queries import sample_queries

CARD_CAP = 200
# anki.consts: QUEUE_TYPE_LRN=1, REV=2, DAY_LEARN_RELEARN=3
DUEISH_QUEUES = frozenset({1, 2, 3})


@dataclass(frozen=True)
class CardRow:
    queue: int
    factor: int
    lapses: int
    ivl: int
    deck_name: str = ""
    tags: str | Sequence[str] = ""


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
    error: str | None = None


@dataclass(frozen=True)
class Report:
    clusters: list[Cluster]
    strengths: list[Cluster]
    weaknesses: list[Cluster]


def allowlisted_queries() -> frozenset[str]:
    return frozenset(sample_queries())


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
        c.sampled > 0 and (c.mean_lapses > 0 or c.mean_ease > 0)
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


def cluster_from_rows(query: str, count: int, rows: Sequence[CardRow]) -> Cluster:
    sampled = len(rows)
    dueish = sum(1 for r in rows if r.queue in DUEISH_QUEUES)
    return Cluster(
        query=query,
        label=_label(query, rows),
        count=count,
        sampled=sampled,
        dueish=dueish,
        mean_ease=_mean([ease_from_factor(r.factor) for r in rows]),
        mean_lapses=_mean([float(r.lapses) for r in rows]),
        mean_interval=_mean([float(r.ivl) for r in rows]),
    )


def weakness_score(cluster: Cluster) -> float:
    """Higher lapses / lower ease → weaker."""
    return cluster.mean_lapses / max(cluster.mean_ease, 1.0)


def _weak_key(cluster: Cluster) -> tuple[float, float, float]:
    return (weakness_score(cluster), cluster.mean_lapses, -cluster.mean_ease)


def rank_clusters(
    clusters: Sequence[Cluster],
) -> tuple[list[Cluster], list[Cluster]]:
    active = [c for c in clusters if c.count > 0 and c.error is None]
    weaknesses = sorted(active, key=_weak_key, reverse=True)
    strengths = sorted(active, key=_weak_key)
    return strengths, weaknesses


def build_report(
    source: CardSource,
    queries: Sequence[str] | None = None,
    *,
    cap: int = CARD_CAP,
) -> Report:
    allowed = allowlisted_queries()
    qs = list(queries if queries is not None else sample_queries())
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
        clusters.append(cluster_from_rows(q, count, rows))
    strengths, weaknesses = rank_clusters(clusters)
    return Report(clusters=clusters, strengths=strengths, weaknesses=weaknesses)


def format_cluster_line(cluster: Cluster) -> str:
    if cluster.error:
        return f"{cluster.query}  error={cluster.error}"
    return (
        f"{cluster.label}  query={cluster.query}  "
        f"n={cluster.sampled}/{cluster.count}  dueish={cluster.dueish}  "
        f"ease={cluster.mean_ease:.1f}  lapses={cluster.mean_lapses:.2f}  "
        f"ivl={cluster.mean_interval:.1f}"
    )


def format_report(report: Report) -> str:
    lines = ["Grok Tutor report", ""]
    signal = has_review_signal(report.clusters)

    lines.append("Strengths")
    if not signal:
        lines.append("  (no review signal yet)")
    else:
        for c in report.strengths:
            lines.append(f"  {format_cluster_line(c)}")
    lines.append("")

    lines.append("Weaknesses")
    if not signal:
        lines.append("  (no review signal yet)")
    else:
        for c in report.weaknesses:
            lines.append(f"  {format_cluster_line(c)}")
    lines.append("")

    lines.append("Sample counts")
    if not report.clusters:
        lines.append("  (none)")
    else:
        for c in report.clusters:
            lines.append(f"  {format_cluster_line(c)}")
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

    def card_rows(self, ids: Sequence[int]) -> list[CardRow]:
        col = self.col
        out: list[CardRow] = []
        for cid in ids:
            card = col.get_card(cid)  # type: ignore[attr-defined]
            # tags column only — never flds / sfld / note().fields
            tags = col.db.scalar("select tags from notes where id = ?", card.nid)  # type: ignore[attr-defined]
            deck_name = col.decks.name(card.did)  # type: ignore[attr-defined]
            out.append(
                CardRow(
                    queue=int(card.queue),
                    factor=int(card.factor),
                    lapses=int(card.lapses),
                    ivl=int(card.ivl),
                    deck_name=str(deck_name),
                    tags=str(tags or ""),
                )
            )
        return out
