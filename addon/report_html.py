"""Local QTextBrowser HTML for the Grok Tutor report. No network. No CDN.

Scores stay under the hood. Tiers are the words strong / watch / weak / new.
Labels are escaped so note-field HTML cannot leak into the dock.

Charts are theme-aware: no white / near-white filled or empty bars.
"""

from __future__ import annotations

import html
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from .local_agg import (
    BREAKDOWN_SUBDECK,
    MODE_DECK,
    Cluster,
    Report,
    cluster_tier,
    collection_cap_header,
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
# Luma at/above this (0–255) is treated as near-white (unreadable on Anki dark).
_NEAR_WHITE_LUMA = 224.0
_DARK_LUMA = 140.0


@dataclass(frozen=True)
class BarTheme:
    fill: str
    empty: str
    text: str
    stack_text: str


# Dark-safe default. Fill is accent blue (not white); empty is a visible track.
DARK_BARS = BarTheme(
    fill="#5c9ce6",
    empty="#3a3a3a",
    text="#e0e0e0",
    stack_text="#e0e0e0",
)
LIGHT_BARS = BarTheme(
    fill="#1565c0",
    empty="#555555",
    text="#ffffff",
    stack_text="#ffffff",
)

_theme: BarTheme = DARK_BARS


def luma_rgb(r: int, g: int, b: int) -> float:
    return 0.299 * r + 0.587 * g + 0.114 * b


def parse_hex_rgb(color: str) -> tuple[int, int, int] | None:
    h = (color or "").strip().lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    if len(h) != 6:
        return None
    try:
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    except ValueError:
        return None


def hex_luma(color: str) -> float | None:
    rgb = parse_hex_rgb(color)
    if rgb is None:
        return None
    return luma_rgb(*rgb)


def is_near_white(color: str) -> bool:
    """True for white / #eee / other near-white fills that fail on dark Anki."""
    raw = (color or "").strip().lower()
    if raw in {"white", "#fff", "#ffffff", "#eee", "#eeeeee", "#f5f5f5", "#fafafa"}:
        return True
    rgb = parse_hex_rgb(raw)
    if rgb is None:
        return False
    r, g, b = rgb
    return luma_rgb(r, g, b) >= _NEAR_WHITE_LUMA or min(r, g, b) >= 220


def _guard_theme(theme: BarTheme) -> BarTheme:
    fill = DARK_BARS.fill if is_near_white(theme.fill) else theme.fill
    empty = DARK_BARS.empty if is_near_white(theme.empty) else theme.empty
    return BarTheme(
        fill=fill,
        empty=empty,
        text=theme.text,
        stack_text=theme.stack_text,
    )


def detect_window_luma() -> float | None:
    """Palette window luma, or a night-mode stand-in. None if Qt is unavailable."""
    try:
        from aqt.theme import theme_manager

        if bool(getattr(theme_manager, "night_mode", False)):
            return 40.0
    except Exception:
        pass
    try:
        from aqt.qt import QApplication, QPalette

        app = QApplication.instance()
        if app is None:
            return None
        pal = app.palette()
        c = pal.color(QPalette.ColorRole.Window)
        return luma_rgb(c.red(), c.green(), c.blue())
    except Exception:
        return None


def palette_is_dark(*, luma: float | None = None) -> bool:
    """Detect mid/light vs dark. Missing luma → dark-safe True."""
    if luma is None:
        luma = detect_window_luma()
    if luma is None:
        return True
    return luma < _DARK_LUMA


def _palette_accent() -> str | None:
    try:
        from aqt.qt import QApplication, QPalette

        app = QApplication.instance()
        if app is None:
            return None
        c = app.palette().color(QPalette.ColorRole.Highlight)
        hx = f"#{c.red():02x}{c.green():02x}{c.blue():02x}"
        if is_near_white(hx):
            return None
        return hx
    except Exception:
        return None


def current_bar_theme(*, dark: bool | None = None, luma: float | None = None) -> BarTheme:
    if dark is None:
        dark = palette_is_dark(luma=luma)
    base = DARK_BARS if dark else LIGHT_BARS
    accent = _palette_accent()
    if accent and not is_near_white(accent):
        base = BarTheme(
            fill=accent,
            empty=base.empty,
            text=base.text,
            stack_text=base.stack_text,
        )
    return _guard_theme(base)


def apply_bar_theme(*, dark: bool | None = None, luma: float | None = None) -> BarTheme:
    global _theme
    _theme = current_bar_theme(dark=dark, luma=luma)
    return _theme


def bar_theme() -> BarTheme:
    return _theme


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


def _esc_wrap(text: str) -> str:
    """Escape. QTextBrowser WrapAnywhere reflows long Med:: paths in a narrow dock."""
    return _esc(text)


def _stacked_bar(items: Sequence[tuple[str, int, str]], theme: BarTheme | None = None) -> str:
    theme = theme or _theme
    total = sum(n for _, n, _ in items)
    if total <= 0:
        return "<p>(none)</p>"
    cells: list[str] = []
    leftover = 100
    ink = theme.stack_text
    for i, (lab, n, color) in enumerate(items):
        fill = DARK_BARS.fill if is_near_white(color) else color
        if i == len(items) - 1:
            w = leftover
        else:
            w = max(1, int(round(100 * n / total)))
            leftover -= w
        cap = _esc(f"{lab} {n}")
        cells.append(
            f'<td bgcolor="{fill}" width="{w}%">'
            f'<font color="{ink}">{cap}</font></td>'
        )
    return (
        '<table width="100%" cellspacing="0" cellpadding="4"><tr>'
        + "".join(cells)
        + "</tr></table>"
    )


def _h_bar(label: str, frac: float, caption: str, theme: BarTheme | None = None) -> str:
    theme = theme or _theme
    pct = max(0, min(100, int(round(100 * frac))))
    rest = 100 - pct
    fill = DARK_BARS.fill if is_near_white(theme.fill) else theme.fill
    empty = DARK_BARS.empty if is_near_white(theme.empty) else theme.empty
    inner = ""
    if pct > 0:
        inner += (
            f'<td bgcolor="{fill}" width="{pct}%">'
            f'<font color="{theme.text}">{_esc(caption)}</font></td>'
        )
    if rest > 0:
        inner += f'<td bgcolor="{empty}" width="{rest}%"></td>'
    if not inner:
        inner = f'<td bgcolor="{empty}" width="100%"></td>'
    return (
        "<tr>"
        f'<td width="30%">{_esc_wrap(label)}</td>'
        '<td width="70%"><table width="100%" cellspacing="0" cellpadding="3">'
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
        f"<p><b>{_esc_wrap(cluster.label)}</b> &nbsp; {_esc(tier)}</p>"
        f'<table width="100%" cellspacing="0" cellpadding="3">{body}</table>'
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
        return f"<p><b>This deck:</b> {_esc_wrap(name)}{extra}</p>"
    copy = collection_cap_header()
    return f"<p><b>Collection</b></p>\n<p>{_esc(copy)}</p>"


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
            f"<summary><h3>{_esc_wrap(c.label)}</h3></summary>"
            f"{inner}"
            "</details>"
        )
    return "\n".join(parts)


def format_report_html(report: Report, *, dark: bool | None = None) -> str:
    """Rich local HTML. Never includes query strings, note fields, or card HTML."""
    theme = apply_bar_theme(dark=dark)
    signal = has_review_signal(report.clusters)
    mix = tier_mix_counts(report.clusters)
    mix_items = [(name, n, _TIER_COLOR.get(name, "#616161")) for name, n in mix]
    due = due_load_bars(report.clusters)

    parts = [
        '<html><body style="font-family: sans-serif; font-size: 13px; word-wrap: break-word;">',
        "<h1>Grok Tutor report</h1>",
        _scope_line(report),
    ]
    if report.breakdown == BREAKDOWN_SUBDECK:
        parts.append(_subdeck_details(report.clusters))
    parts.extend(
        [
            "<h3>Tier mix</h3>",
            _stacked_bar(mix_items, theme) if mix_items else "<p>(none)</p>",
            "<h3>Due soon by cluster</h3>",
        ]
    )
    if due:
        rows = "".join(
            _h_bar(label, frac, f"{frac:.0%}", theme) for label, frac in due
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
