"""Local QTextBrowser HTML for the Grok Tutor report. No network. No CDN.

Scores stay under the hood. Tiers are the words strong / watch / weak / new.
Labels are escaped so note-field HTML cannot leak into the dock.
"""

from __future__ import annotations

import html
from collections import Counter
from collections.abc import Sequence

from .local_agg import (
    BREAKDOWN_SUBDECK,
    MODE_DECK,
    Cluster,
    Report,
    cluster_tier,
    has_review_signal,
)

# Qt rich-text subset: tables + bgcolor. No remote images / scripts.
_TIER_COLOR = {
    "strong": "#2e7d32",
    "watch": "#f9a825",
    "weak": "#c62828",
    "new": "#616161",
    "error": "#424242",
}
_BAR = "#1565c0"
_FORBIDDEN_MARKERS = (
    "flds",
    "sfld",
    "notesInfo",
    "card HTML",
    "<img",
    "src=",
    "javascript:",
    "data:image",
    "query=",
)


def tier_mix_counts(clusters: Sequence[Cluster]) -> list[tuple[str, int]]:
    """Reviewed/new clusters only. Order: strong, watch, weak, new."""
    counted = Counter()
    for c in clusters:
        if c.error or c.count <= 0:
            continue
        counted[cluster_tier(c)] += 1
    out: list[tuple[str, int]] = []
    for name in ("strong", "watch", "weak", "new"):
        n = int(counted.get(name, 0))
        if n:
            out.append((name, n))
    return out


def due_load_bars(clusters: Sequence[Cluster]) -> list[tuple[str, float]]:
    return [
        (c.label, float(c.due_load))
        for c in clusters
        if c.error is None and c.count > 0
    ]


def _esc(text: str) -> str:
    return html.escape(text or "", quote=True)


def _stacked_bar(items: Sequence[tuple[str, int, str]]) -> str:
    total = sum(n for _, n, _ in items)
    if total <= 0:
        return "<p>(none)</p>"
    cells: list[str] = []
    leftover = 100
    for i, (lab, n, color) in enumerate(items):
        if i == len(items) - 1:
            w = leftover
        else:
            w = max(1, int(round(100 * n / total)))
            leftover -= w
        cap = _esc(f"{lab} {n}")
        cells.append(
            f'<td bgcolor="{color}" width="{w}%">'
            f'<font color="#ffffff">{cap}</font></td>'
        )
    return (
        '<table width="100%" cellspacing="0" cellpadding="4"><tr>'
        + "".join(cells)
        + "</tr></table>"
    )


def _h_bar(label: str, frac: float, caption: str) -> str:
    pct = max(0, min(100, int(round(100 * frac))))
    rest = 100 - pct
    inner = ""
    if pct > 0:
        inner += (
            f'<td bgcolor="{_BAR}" width="{pct}%">'
            f'<font color="#ffffff">{_esc(caption)}</font></td>'
        )
    if rest > 0:
        inner += f'<td bgcolor="#eeeeee" width="{rest}%"></td>'
    if not inner:
        inner = '<td bgcolor="#eeeeee" width="100%"></td>'
    return (
        "<tr>"
        f'<td width="36%">{_esc(label)}</td>'
        '<td width="64%"><table width="100%" cellspacing="0" cellpadding="3">'
        f"<tr>{inner}</tr></table></td>"
        "</tr>"
    )


def _cluster_block(cluster: Cluster) -> str:
    if cluster.error:
        return f"<p>{_esc(cluster.label)}  error={_esc(cluster.error)}</p>"
    tier = cluster_tier(cluster)
    rows = [
        ("Average ease", f"{cluster.mean_ease:.0f}"),
        ("Lapses", f"{cluster.mean_lapses:.2f}"),
        ("Interval", f"{cluster.mean_interval:.0f}d"),
        ("Due soon", f"{cluster.due_load:.0%}"),
    ]
    if cluster.overdue_frac > 0:
        rows.append(("Overdue", f"{cluster.overdue_frac:.0%}"))
    body = "".join(
        f"<tr><td>{_esc(k)}</td><td align=\"right\">{_esc(v)}</td></tr>" for k, v in rows
    )
    return (
        f"<p><b>{_esc(cluster.label)}</b> &nbsp; {_esc(tier)}</p>"
        f'<table cellspacing="0" cellpadding="3">{body}</table>'
    )


def _section(title: str, clusters: Sequence[Cluster], *, signal: bool) -> str:
    parts = [f"<h2>{_esc(title)}</h2>"]
    if not signal:
        parts.append("<p>(no review signal yet)</p>")
    elif not clusters:
        parts.append("<p>(none)</p>")
    else:
        for c in clusters:
            parts.append(_cluster_block(c))
    return "\n".join(parts)


def _scope_line(report: Report) -> str:
    if report.mode == MODE_DECK:
        name = report.scope or "current deck"
        extra = ""
        if report.breakdown == BREAKDOWN_SUBDECK:
            extra = " <i>(includes subdecks)</i>"
        return f"<p><b>This deck:</b> {_esc(name)}{extra}</p>"
    return "<p><b>Collection</b></p>"


def _subdeck_details(clusters: Sequence[Cluster]) -> str:
    """Disclosure sections per subdeck. QTextBrowser may ignore <details>; <h3> stays."""
    if not clusters:
        return ""
    parts = ["<h2>Subdecks</h2>"]
    for c in clusters:
        if c.error:
            inner = f"<p>error={_esc(c.error)}</p>"
        else:
            inner = _cluster_block(c)
        parts.append(
            "<details open>"
            f"<summary><h3>{_esc(c.label)}</h3></summary>"
            f"{inner}"
            "</details>"
        )
    return "\n".join(parts)


def format_report_html(report: Report) -> str:
    """Rich local HTML. Never includes query strings, note fields, or card HTML."""
    signal = has_review_signal(report.clusters)
    mix = tier_mix_counts(report.clusters)
    mix_items = [(name, n, _TIER_COLOR.get(name, "#616161")) for name, n in mix]
    due = due_load_bars(report.clusters)

    parts = [
        '<html><body style="font-family: sans-serif; font-size: 13px;">',
        "<h1>Grok Tutor report</h1>",
        _scope_line(report),
    ]
    if report.breakdown == BREAKDOWN_SUBDECK:
        parts.append(_subdeck_details(report.clusters))
    parts.extend(
        [
            "<h3>Tier mix</h3>",
            _stacked_bar(mix_items) if mix_items else "<p>(none)</p>",
            "<h3>Due soon by cluster</h3>",
        ]
    )
    if due:
        rows = "".join(
            _h_bar(label, frac, f"{frac:.0%}") for label, frac in due
        )
        parts.append(
            f'<table width="100%" cellspacing="2" cellpadding="2">{rows}</table>'
        )
    else:
        parts.append("<p>(none)</p>")

    parts.append(_section("Strengths", report.strengths, signal=signal))
    parts.append(_section("Weaknesses", report.weaknesses, signal=signal))

    errors = [c for c in report.clusters if c.error]
    if errors:
        parts.append("<h2>Errors</h2>")
        for c in errors:
            parts.append(_cluster_block(c))

    parts.append("</body></html>")
    html_out = "\n".join(parts) + "\n"
    low = html_out.lower()
    # Structural tags are ours; refuse accidental field/media markers in the blob.
    for marker in ("flds", "sfld", "notesinfo", "javascript:", "data:image"):
        if marker in low:
            raise ValueError(f"refusing HTML-ish report marker: {marker}")
    return html_out


def html_looks_like_field_leak(text: str) -> bool:
    low = (text or "").lower()
    if "<img" in low or "src=" in low:
        return True
    return any(m.lower() in low for m in _FORBIDDEN_MARKERS if m not in {"<img", "src="})
