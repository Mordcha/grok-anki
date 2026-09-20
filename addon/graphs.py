"""Anki Stats-style graph payload for Tutor charts.

Prefers `col._backend.graphs(search=..., days=...)` (proto card_counts,
stability, retrievability, difficulty, fsrs). Falls back to CardRow / cluster
aggregates from the local report. Qt-free. No collection writes. No CDN.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path

from .local_agg import MODE_DECK, Cluster, Report

# Match report_html._TIER_COLOR / _DUE_COLOR (kept here to avoid import cycles).
_TIER_COLOR = {
    "strong": "#2e7d32",
    "watch": "#f9a825",
    "weak": "#c62828",
    "new": "#616161",
}
_DUE_COLOR = {
    "Overdue": "#c62828",
    "Today": "#ef6c00",
    "1–7d": "#c9a227",
    "8–30d": "#5c9ce6",
    "Later": "#616161",
}

CHARTJS_VERSION = "4.4.8"
SOURCE_BACKEND = "backend.graphs"
SOURCE_FALLBACK = "fallback"
GRAPHS_DAYS = 365

# Anki Stats pie (d3 schemeBlues/Oranges/Reds/Greens[5] + suspended/buried).
PIE_SPECS: tuple[tuple[str, str, str], ...] = (
    ("New", "newCards", "#6baed6"),
    ("Learn", "learn", "#fd8d3c"),
    ("Relearn", "relearn", "#fb6a4a"),
    ("Young", "young", "#74c476"),
    ("Mature", "mature", "#31a354"),
    ("Suspended", "suspended", "#FFDC41"),
    ("Buried", "buried", "#808080"),
)
CLUSTER_PIE_ATTR: tuple[tuple[str, str, str], ...] = (
    ("New", "n_new", "#6baed6"),
    ("Learn", "n_learn", "#fd8d3c"),
    ("Relearn", "n_relearn", "#fb6a4a"),
    ("Young", "n_young", "#74c476"),
    ("Mature", "n_mature", "#31a354"),
)

# d3 interpolateRdYlGn stops (Anki difficulty/retrievability).
_RDYGN = (
    (165, 0, 38),
    (215, 48, 39),
    (244, 109, 67),
    (253, 174, 97),
    (254, 224, 139),
    (217, 239, 139),
    (166, 217, 106),
    (102, 189, 99),
    (26, 152, 80),
    (0, 104, 55),
)

STABILITY_EDGES = (0, 1, 3, 7, 14, 21, 30, 45, 60, 90, 120, 180, 270, 365, 730)


def chartjs_dir() -> Path:
    return Path(__file__).resolve().parent / "web"


def chartjs_path() -> Path:
    return chartjs_dir() / "chart.umd.min.js"


def chartjs_source() -> str:
    return chartjs_path().read_text(encoding="utf-8")


def report_css_source() -> str:
    path = chartjs_dir() / "report.css"
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def rdygn_hex(t: float, *, reverse: bool = False) -> str:
    """t in 0..1. reverse=True → green at 0 (difficulty)."""
    x = max(0.0, min(1.0, float(t)))
    if reverse:
        x = 1.0 - x
    pos = x * (len(_RDYGN) - 1)
    i = int(pos)
    f = pos - i
    if i >= len(_RDYGN) - 1:
        r, g, b = _RDYGN[-1]
    else:
        a = _RDYGN[i]
        c = _RDYGN[i + 1]
        r = int(a[0] + (c[0] - a[0]) * f)
        g = int(a[1] + (c[1] - a[1]) * f)
        b = int(a[2] + (c[2] - a[2]) * f)
    return f"#{r:02x}{g:02x}{b:02x}"


def percent_to_bin(x: float, bin_size: int = 5) -> int:
    """Anki `percent_to_bin`: 0, 5, .. 95. 100 folds into the last bin."""
    size = max(1, int(bin_size))
    v = float(x)
    if v >= 100.0:
        return 100 - size
    if v <= 0.0:
        return 0
    return int(v / size) * size


def _as_percent(val: float) -> float:
    v = float(val)
    if 0.0 <= v <= 1.0:
        return v * 100.0
    return v


def rebin_percent_map(
    mapping: Mapping[int, int] | Mapping[str, int], *, bin_size: int = 5
) -> list[tuple[int, int]]:
    buckets = {i: 0 for i in range(0, 100, bin_size)}
    for k, v in mapping.items():
        key = percent_to_bin(int(k), bin_size)
        buckets[key] = buckets.get(key, 0) + int(v)
    return [(k, buckets[k]) for k in sorted(buckets)]


def _stability_label(lo: int, hi: int | None) -> str:
    if hi is None:
        if lo >= 365:
            return f"{lo // 365}y+"
        return f"{lo}d+"
    if hi - 1 <= lo:
        return f"{lo}d"
    if lo >= 365 and hi >= 365:
        return f"{lo // 365}–{(hi - 1) // 365}y"
    return f"{lo}–{hi - 1}d"


def rebin_future_due_map(
    mapping: Mapping[int, int] | Mapping[str, int],
    *,
    have_backlog: bool = False,
    backlog: int = 0,
) -> list[tuple[str, int, str]]:
    """Day-offset map → 5 dock-width buckets. Not 365 daily bars."""
    overdue = today = week = month = later = 0
    if backlog:
        overdue += int(backlog)
    for k, v in mapping.items():
        d = int(k)
        n = int(v)
        if d < 0:
            overdue += n
        elif d == 0:
            today += n
        elif d <= 7:
            week += n
        elif d <= 30:
            month += n
        else:
            later += n
    if have_backlog and overdue == 0 and backlog:
        overdue += int(backlog)
    out: list[tuple[str, int, str]] = []
    for name, n in (
        ("Overdue", overdue),
        ("Today", today),
        ("1–7d", week),
        ("8–30d", month),
        ("Later", later),
    ):
        if n:
            out.append((name, n, _DUE_COLOR.get(name, "#616161")))
    return out


def rebin_days(mapping: Mapping[int, int] | Mapping[str, int]) -> list[tuple[str, int]]:
    if not mapping:
        return []
    edges = list(STABILITY_EDGES)
    counts = [0] * len(edges)
    for k, v in mapping.items():
        d = int(k)
        n = int(v)
        placed = False
        for i, lo in enumerate(edges):
            nxt = edges[i + 1] if i + 1 < len(edges) else None
            if nxt is None:
                if d >= lo:
                    counts[i] += n
                    placed = True
                break
            if lo <= d < nxt:
                counts[i] += n
                placed = True
                break
        if not placed:
            counts[-1] += n
    first = next((i for i, n in enumerate(counts) if n), None)
    if first is None:
        return []
    last = max(i for i, n in enumerate(counts) if n)
    out: list[tuple[str, int]] = []
    for i in range(first, last + 1):
        lo = edges[i]
        nxt = edges[i + 1] if i + 1 < len(edges) else None
        out.append((_stability_label(lo, nxt), counts[i]))
    return out


def median_from_map(mapping: Mapping[int, int] | Mapping[str, int]) -> float | None:
    pairs = sorted((int(k), int(v)) for k, v in mapping.items() if int(v) > 0)
    total = sum(v for _k, v in pairs)
    if total <= 0:
        return None
    mid = (total + 1) // 2
    acc = 0
    for k, v in pairs:
        acc += v
        if acc >= mid:
            return float(k)
    return float(pairs[-1][0])


def _map_int(msg) -> dict[int, int]:
    if msg is None:
        return {}
    if isinstance(msg, Mapping):
        return {int(k): int(v) for k, v in msg.items()}
    items = getattr(msg, "items", None)
    if callable(items):
        try:
            return {int(k): int(v) for k, v in items()}
        except Exception:
            pass
    try:
        return {int(k): int(v) for k, v in dict(msg).items()}
    except Exception:
        return {}


def _pie_from_counts(counts_msg, *, include_inactive: bool) -> list[tuple[str, int, str]]:
    out: list[tuple[str, int, str]] = []
    for label, attr, color in PIE_SPECS:
        n = int(getattr(counts_msg, attr, 0) or 0)
        if label in {"Suspended", "Buried"} and not include_inactive:
            continue
        if n:
            out.append((label, n, color))
    return out


def pie_from_clusters(clusters: Sequence[Cluster]) -> list[tuple[str, int, str]]:
    out: list[tuple[str, int, str]] = []
    for label, attr, color in CLUSTER_PIE_ATTR:
        n = 0
        for c in clusters:
            if c.error:
                continue
            n += int(getattr(c, attr, 0) or 0)
        if n:
            out.append((label, n, color))
    return out


def _hist_from_cluster_percent(
    clusters: Sequence[Cluster], attr: str, *, bin_size: int = 5
) -> list[tuple[int, int]]:
    buckets = {i: 0 for i in range(0, 100, bin_size)}
    any_ = False
    for c in clusters:
        if c.error or c.count <= 0:
            continue
        raw = float(getattr(c, attr, 0) or 0)
        if raw <= 0:
            continue
        b = percent_to_bin(_as_percent(raw), bin_size)
        buckets[b] += int(c.count)
        any_ = True
    if not any_:
        return []
    return [(k, buckets[k]) for k in sorted(buckets)]


def _stab_from_clusters(clusters: Sequence[Cluster]) -> list[tuple[str, int]]:
    mapping: dict[int, int] = {}
    for c in clusters:
        if c.error or c.count <= 0:
            continue
        raw = float(c.mean_stability or 0)
        if raw <= 0:
            continue
        d = max(0, int(round(raw)))
        mapping[d] = mapping.get(d, 0) + int(c.count)
    return rebin_days(mapping)


def graphs_search(report: Report) -> str:
    if report.mode == MODE_DECK and (report.scope or "").strip():
        return f'deck:"{report.scope.strip()}"'
    return ""


_FUTURE_DUE_ZERO: tuple[tuple[str, int, str], ...] = (
    ("Overdue", 0, _DUE_COLOR["Overdue"]),
    ("Today", 0, _DUE_COLOR["Today"]),
    ("1–7d", 0, _DUE_COLOR["1–7d"]),
    ("8–30d", 0, _DUE_COLOR["8–30d"]),
    ("Later", 0, _DUE_COLOR["Later"]),
)


def _future_due_chart(
    rows: tuple[tuple[str, int, str], ...],
) -> dict[str, object]:
    """Always 5 buckets (zeros when empty) so Chart.js can paint axes."""
    data = rows or _FUTURE_DUE_ZERO
    return {
        "labels": [lab for lab, _n, _c in data],
        "data": [int(n) for _lab, n, _c in data],
        "colors": [c for _lab, _n, c in data],
    }


@dataclass(frozen=True)
class GraphPayload:
    source: str
    fsrs: bool
    pie: tuple[tuple[str, int, str], ...]
    stability: tuple[tuple[str, int], ...]
    retrievability: tuple[tuple[int, int], ...]
    difficulty: tuple[tuple[int, int], ...]
    retrievability_avg: float | None = None
    difficulty_avg: float | None = None
    stability_median: float | None = None
    knowledge_cards: float | None = None
    knowledge_notes: float | None = None
    search: str = ""
    tier_mix: tuple[tuple[str, int, str], ...] = ()
    future_due: tuple[tuple[str, int, str], ...] = ()
    due_soon: tuple[tuple[str, float], ...] = ()

    def to_chart_dict(self) -> dict[str, object]:
        pie_labels = [lab for lab, _n, _c in self.pie]
        pie_data = [int(n) for _lab, n, _c in self.pie]
        pie_colors = [c for _lab, _n, c in self.pie]
        ret_labels = [f"{k}%" for k, _n in self.retrievability]
        ret_data = [int(n) for _k, n in self.retrievability]
        ret_colors = [
            rdygn_hex((k + 2.5) / 100.0, reverse=False) for k, _n in self.retrievability
        ]
        diff_labels = [f"{k}%" for k, _n in self.difficulty]
        diff_data = [int(n) for _k, n in self.difficulty]
        diff_colors = [
            rdygn_hex((k + 2.5) / 100.0, reverse=True) for k, _n in self.difficulty
        ]
        stab_labels = [lab for lab, _n in self.stability]
        stab_data = [int(n) for _lab, n in self.stability]
        return {
            "source": self.source,
            "fsrs": self.fsrs,
            "chartjs_version": CHARTJS_VERSION,
            "pie": {
                "labels": pie_labels,
                "data": pie_data,
                "colors": pie_colors,
            },
            "stability": {"labels": stab_labels, "data": stab_data},
            "retrievability": {
                "labels": ret_labels,
                "data": ret_data,
                "colors": ret_colors,
                "average": self.retrievability_avg,
                "knowledge_cards": self.knowledge_cards,
                "knowledge_notes": self.knowledge_notes,
            },
            "difficulty": {
                "labels": diff_labels,
                "data": diff_data,
                "colors": diff_colors,
                "average": self.difficulty_avg,
            },
            "tier_mix": {
                "labels": [lab for lab, _n, _c in self.tier_mix],
                "data": [int(n) for _lab, n, _c in self.tier_mix],
                "colors": [c for _lab, _n, c in self.tier_mix],
            },
            "future_due": _future_due_chart(self.future_due),
            "due_soon": {
                "labels": [lab for lab, _v in self.due_soon],
                "data": [round(float(v) * 100.0, 1) for _lab, v in self.due_soon],
            },
        }


def empty_payload(*, source: str = SOURCE_FALLBACK, search: str = "") -> GraphPayload:
    return GraphPayload(
        source=source,
        fsrs=False,
        pie=(),
        stability=(),
        retrievability=(),
        difficulty=(),
        search=search,
    )


def fallback_from_report(report: Report, *, search: str | None = None) -> GraphPayload:
    q = graphs_search(report) if search is None else search
    pie = tuple(pie_from_clusters(report.clusters))
    stab = tuple(_stab_from_clusters(report.clusters))
    ret = tuple(_hist_from_cluster_percent(report.clusters, "mean_retrievability"))
    diff = tuple(_hist_from_cluster_percent(report.clusters, "mean_difficulty"))
    fsrs = bool(stab or ret or diff)
    ret_avg = None
    diff_avg = None
    n_ret = n_diff = 0
    w_ret = w_diff = 0.0
    st_map: dict[int, int] = {}
    for c in report.clusters:
        if c.error or c.count <= 0:
            continue
        if c.mean_retrievability > 0:
            w_ret += _as_percent(c.mean_retrievability) * c.count
            n_ret += c.count
        if c.mean_difficulty > 0:
            w_diff += _as_percent(c.mean_difficulty) * c.count
            n_diff += c.count
        if c.mean_stability > 0:
            d = max(0, int(round(c.mean_stability)))
            st_map[d] = st_map.get(d, 0) + int(c.count)
    if n_ret:
        ret_avg = w_ret / n_ret
    if n_diff:
        diff_avg = w_diff / n_diff
    extras = _extras_from_report(report)
    return GraphPayload(
        source=SOURCE_FALLBACK,
        fsrs=fsrs,
        pie=pie,
        stability=stab,
        retrievability=ret,
        difficulty=diff,
        retrievability_avg=ret_avg,
        difficulty_avg=diff_avg,
        stability_median=median_from_map(st_map),
        search=q,
        tier_mix=extras[0],
        future_due=extras[1],
        due_soon=extras[2],
    )


def _extras_from_report(
    report: Report,
) -> tuple[
    tuple[tuple[str, int, str], ...],
    tuple[tuple[str, int, str], ...],
    tuple[tuple[str, float], ...],
]:
    """Tier mix / Future due / Due soon from sampled clusters. Lazy import."""
    from .grouping import compact_labels, display_cluster_label
    from .report_html import due_horizon_counts, due_soon_top, tier_mix_counts

    mix = tuple(
        (name, n, _TIER_COLOR.get(name, "#616161"))
        for name, n in tier_mix_counts(report.clusters)
    )
    horizon = tuple(
        (lab, n, _DUE_COLOR.get(lab, "#616161"))
        for lab, n in due_horizon_counts(report.clusters)
    )
    top = due_soon_top(report.clusters, limit=10)
    bases = [display_cluster_label(c.label) or c.label for c in top]
    shown = compact_labels(bases)
    soon = tuple((shown[i], float(c.due_load)) for i, c in enumerate(top))
    return mix, horizon, soon


def payload_from_proto(resp, *, search: str = "") -> GraphPayload:
    fsrs = bool(getattr(resp, "fsrs", False))
    pie: list[tuple[str, int, str]] = []
    cc = getattr(resp, "card_counts", None)
    if cc is not None:
        excl = getattr(cc, "excluding_inactive", None)
        if excl is not None:
            pie = _pie_from_counts(excl, include_inactive=True)
        if not pie:
            incl = getattr(cc, "including_inactive", None)
            if incl is not None:
                pie = _pie_from_counts(incl, include_inactive=False)
    diff_msg = getattr(resp, "difficulty", None)
    diff_map = _map_int(getattr(diff_msg, "eases", None) if diff_msg is not None else None)
    ret_msg = getattr(resp, "retrievability", None)
    ret_map = _map_int(
        getattr(ret_msg, "retrievability", None) if ret_msg is not None else None
    )
    stab_msg = getattr(resp, "stability", None)
    stab_map = _map_int(
        getattr(stab_msg, "intervals", None) if stab_msg is not None else None
    )
    diff_bins = tuple(rebin_percent_map(diff_map)) if diff_map else ()
    ret_bins = tuple(rebin_percent_map(ret_map)) if ret_map else ()
    stab_bins = tuple(rebin_days(stab_map)) if stab_map else ()
    if diff_bins or ret_bins or stab_bins:
        fsrs = True
    ret_avg = None
    diff_avg = None
    knowledge_cards = None
    knowledge_notes = None
    if ret_msg is not None:
        avg = getattr(ret_msg, "average", None)
        if isinstance(avg, (int, float)) and float(avg) > 0:
            ret_avg = float(avg)
        sc = getattr(ret_msg, "sum_by_card", None)
        sn = getattr(ret_msg, "sum_by_note", None)
        if isinstance(sc, (int, float)) and float(sc) > 0:
            knowledge_cards = float(sc)
        if isinstance(sn, (int, float)) and float(sn) > 0:
            knowledge_notes = float(sn)
    if diff_msg is not None:
        avg = getattr(diff_msg, "average", None)
        if isinstance(avg, (int, float)) and float(avg) > 0:
            diff_avg = float(avg)
    future_msg = getattr(resp, "future_due", None) or getattr(resp, "futureDue", None)
    future_bins: tuple[tuple[str, int, str], ...] = ()
    if future_msg is not None:
        fmap = _map_int(
            getattr(future_msg, "future_due", None)
            or getattr(future_msg, "futureDue", None)
            or future_msg
        )
        have_backlog = bool(
            getattr(future_msg, "have_backlog", False)
            or getattr(future_msg, "haveBacklog", False)
        )
        backlog = int(
            getattr(future_msg, "backlog", 0) or getattr(future_msg, "backlog_count", 0) or 0
        )
        if fmap:
            future_bins = tuple(
                rebin_future_due_map(fmap, have_backlog=have_backlog, backlog=backlog)
            )
    return GraphPayload(
        source=SOURCE_BACKEND,
        fsrs=fsrs,
        pie=tuple(pie),
        stability=stab_bins,
        retrievability=ret_bins,
        difficulty=diff_bins,
        retrievability_avg=ret_avg,
        difficulty_avg=diff_avg,
        stability_median=median_from_map(stab_map) if stab_map else None,
        knowledge_cards=knowledge_cards,
        knowledge_notes=knowledge_notes,
        search=search,
        future_due=future_bins,
    )


def try_backend_graphs(col, search: str, days: int = GRAPHS_DAYS) -> GraphPayload | None:
    if col is None:
        return None
    backend = getattr(col, "_backend", None)
    if backend is None:
        return None
    fn = getattr(backend, "graphs", None)
    if not callable(fn):
        return None
    resp = None
    try:
        resp = fn(search=search, days=int(days))
    except TypeError:
        try:
            resp = fn(search, int(days))
        except Exception:
            return None
    except Exception:
        return None
    if resp is None:
        return None
    try:
        return payload_from_proto(resp, search=search)
    except Exception:
        return None


def _merge_extras(got: GraphPayload, fallback: GraphPayload) -> GraphPayload:
    return replace(
        got,
        tier_mix=got.tier_mix or fallback.tier_mix,
        future_due=got.future_due or fallback.future_due,
        due_soon=got.due_soon or fallback.due_soon,
    )


def collect_graph_payload(col, report: Report) -> GraphPayload:
    search = graphs_search(report)
    got = try_backend_graphs(col, search)
    fallback = fallback_from_report(report, search=search)
    if got is not None and (got.pie or got.fsrs):
        return _merge_extras(got, fallback)
    if got is not None and not fallback.pie and got.pie:
        return _merge_extras(got, fallback)
    return fallback
