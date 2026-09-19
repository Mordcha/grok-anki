"""Local QTextBrowser HTML for the Grok Tutor report. No network. No CDN.

Scores stay under the hood. Tiers are the words strong / watch / weak / new.
Labels are escaped so note-field HTML cannot leak into the dock.

Charts are theme-aware: no white / near-white filled or empty bars.

Beat 11 renderer: **inline SVG** (stacked / vbar, no in-segment text) plus a
tiny PNG data-URI twin so QTextBrowser actually paints the bars. Qt rich text
ignores raw `<svg>` tags. CSS table bars are not charts.
"""

from __future__ import annotations

import base64
import html
import re
import struct
import zlib
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from .grouping import (
    compact_labels,
    display_cluster_label,
    is_schema_tag_label,
    leaf_deck_label,
)
from .local_agg import (
    BREAKDOWN_DECK,
    BREAKDOWN_SCHEMA,
    BREAKDOWN_SUBDECK,
    MODE_DECK,
    Cluster,
    Report,
    cluster_tier,
    collection_cap_header,
    has_review_signal,
)

# Named in the Beat 11 gate. Not CSS table bars.
CHART_RENDERER = "inline-svg"

# Qt rich-text subset: tables + bgcolor. No remote images / scripts.
_TIER_COLOR = {
    "strong": "#2e7d32",
    "watch": "#f9a825",
    "weak": "#c62828",
    "new": "#616161",
    "error": "#424242",
}
# Badge chips: background + ink. Strong=success green; Watch=amber; Weak=danger.
_TIER_BADGE_INK = {
    "strong": "#ffffff",
    "watch": "#212121",
    "weak": "#ffffff",
    "new": "#ffffff",
    "error": "#ffffff",
}
_MIX_COLOR = {
    "New": "#5c9ce6",
    "Learning": "#c9a227",
    "Relearning": "#ef6c00",
    "Young": "#2e7d32",
    "Mature": "#1565c0",
}
_DUE_COLOR = {
    "Overdue": "#c62828",
    "Today": "#ef6c00",
    "1–7d": "#c9a227",
    "8–30d": "#5c9ce6",
    "Later": "#616161",
}
_FORBIDDEN_MARKERS = (
    "flds",
    "sfld",
    "notesInfo",
    "card HTML",
    "javascript:",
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


def card_mix_counts(clusters: Sequence[Cluster]) -> list[tuple[str, int]]:
    """Anki Stats-style card counts from sampled rows. Order matches Stats."""
    n_new = n_learn = n_relearn = n_young = n_mature = 0
    for c in clusters:
        if c.error:
            continue
        n_new += int(c.n_new)
        n_learn += int(c.n_learn)
        n_relearn += int(c.n_relearn)
        n_young += int(c.n_young)
        n_mature += int(c.n_mature)
    out: list[tuple[str, int]] = []
    for name, n in (
        ("New", n_new),
        ("Learning", n_learn),
        ("Relearning", n_relearn),
        ("Young", n_young),
        ("Mature", n_mature),
    ):
        if n:
            out.append((name, n))
    return out


def due_horizon_counts(clusters: Sequence[Cluster]) -> list[tuple[str, int]]:
    """Future-due buckets (Anki Stats spirit). Counts, not fractions."""
    overdue = today = week = month = later = 0
    for c in clusters:
        if c.error:
            continue
        overdue += int(c.due_overdue)
        today += int(c.due_today)
        week += int(c.due_week)
        month += int(c.due_month)
        later += int(c.due_later)
    out: list[tuple[str, int]] = []
    for name, n in (
        ("Overdue", overdue),
        ("Today", today),
        ("1–7d", week),
        ("8–30d", month),
        ("Later", later),
    ):
        if n:
            out.append((name, n))
    return out


def grouping_noun(report: Report) -> str:
    """User-facing grouping word: tags / subdecks / decks. Never 'cluster'."""
    if report.breakdown == BREAKDOWN_SUBDECK:
        return "subdecks"
    if report.breakdown == BREAKDOWN_SCHEMA:
        return "tags"
    if report.breakdown == BREAKDOWN_DECK:
        return "decks"
    labels = [c.label for c in report.clusters if c.error is None and c.label]
    if labels and all(is_schema_tag_label(x) for x in labels):
        return "tags"
    if labels and any(is_schema_tag_label(x) for x in labels):
        return "tags"
    return "decks" if report.mode == MODE_DECK else "tags"


def due_soon_heading(report: Report) -> str:
    noun = grouping_noun(report)
    return f"Due soon by {noun}"


def _esc(text: str) -> str:
    return html.escape(text or "", quote=True)


def _esc_wrap(text: str) -> str:
    """Escape. Break long Med:: paths only at `::` via <wbr>."""
    return _path_inner(text)


def _path_inner(text: str) -> str:
    parts = (text or "").split("::")
    if len(parts) == 1:
        return _esc(parts[0])
    return _esc(parts[0]) + "".join("<wbr>::" + _esc(p) for p in parts[1:])


def _label_html(name: str, *, shown: str | None = None) -> str:
    """Leaf deck name; full path only as title= tooltip. Schema tags stay full unless compacted."""
    full = name or ""
    visible = shown if shown is not None else (display_cluster_label(full) or full)
    inner = _path_inner(visible)
    if visible != full and full:
        return f'<span title="{_esc(full)}">{inner}</span>'
    return inner


def _deck_name_html(name: str) -> str:
    """Deck header: always leaf. Full path as muted title only."""
    full = name or ""
    shown = leaf_deck_label(full) or full
    inner = _path_inner(shown)
    if shown != full and full:
        return f'<span title="{_esc(full)}">{inner}</span>'
    return inner


def _rgb(color: str) -> tuple[int, int, int]:
    parsed = parse_hex_rgb(color)
    if parsed is None:
        return (92, 156, 230)
    if is_near_white(color):
        parsed = parse_hex_rgb(DARK_BARS.fill) or (92, 156, 230)
    return parsed


def _png_rgb(width: int, height: int, rgb: bytes) -> bytes:
    """Minimal RGB PNG (filter-none). No network, no Qt."""
    if width < 1 or height < 1:
        raise ValueError("png size")
    if len(rgb) != width * height * 3:
        raise ValueError("rgb length")
    raw = bytearray()
    row_bytes = width * 3
    for y in range(height):
        raw.append(0)
        raw.extend(rgb[y * row_bytes : (y + 1) * row_bytes])

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )


def _png_data_uri(png: bytes) -> str:
    b64 = base64.b64encode(png).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _segment_widths(items: Sequence[tuple[str, int, str]], total_w: int) -> list[tuple[int, str]]:
    total = sum(n for _, n, _ in items)
    if total <= 0 or total_w <= 0:
        return []
    leftover = total_w
    out: list[tuple[int, str]] = []
    for i, (_lab, n, color) in enumerate(items):
        fill = DARK_BARS.fill if is_near_white(color) else color
        if i == len(items) - 1:
            w = max(1, leftover)
        else:
            w = max(1, int(round(total_w * n / total)))
            leftover -= w
        out.append((w, fill))
    # Fix rounding that overshoots.
    extra = sum(w for w, _ in out) - total_w
    if extra > 0 and out:
        w0, c0 = out[-1]
        out[-1] = (max(1, w0 - extra), c0)
    elif extra < 0 and out:
        w0, c0 = out[-1]
        out[-1] = (w0 - extra, c0)
    return out


def stacked_bar_svg(items: Sequence[tuple[str, int, str]], *, width: int = 200, height: int = 16) -> str:
    """Color-only stacked bar. No text in segments (letter-stack fix)."""
    segs = _segment_widths(items, width)
    if not segs:
        return ""
    x = 0
    rects: list[str] = []
    for w, color in segs:
        rects.append(
            f'<rect x="{x}" y="0" width="{w}" height="{height}" fill="{color}"/>'
        )
        x += w
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" class="grok-chart-svg" '
        f'data-renderer="{CHART_RENDERER}" viewBox="0 0 {width} {height}" '
        f'width="100%" height="{height}" role="img">'
        + "".join(rects)
        + "</svg>"
    )


def stacked_bar_png_uri(items: Sequence[tuple[str, int, str]], *, width: int = 240, height: int = 16) -> str:
    segs = _segment_widths(items, width)
    if not segs:
        return ""
    row = bytearray()
    for w, color in segs:
        r, g, b = _rgb(color)
        row.extend(bytes((r, g, b)) * w)
    if len(row) < width * 3:
        pad = width * 3 - len(row)
        er, eg, eb = _rgb(DARK_BARS.empty)
        while pad >= 3:
            row.extend((er, eg, eb))
            pad -= 3
    rgb = bytes(row[: width * 3]) * height
    return _png_data_uri(_png_rgb(width, height, rgb))


def vbar_svg(
    items: Sequence[tuple[str, int, str]],
    *,
    width: int = 200,
    height: int = 72,
) -> str:
    """Vertical bars, no in-bar labels. Legend carries name + count."""
    if not items:
        return ""
    max_n = max(n for _, n, _ in items) or 1
    n = len(items)
    gap = 4
    bar_w = max(4, (width - gap * (n + 1)) // n)
    rects: list[str] = []
    x = gap
    for _lab, val, color in items:
        fill = DARK_BARS.fill if is_near_white(color) else color
        bh = max(2, int(round((height - 4) * val / max_n)))
        y = height - bh
        rects.append(
            f'<rect x="{x}" y="{y}" width="{bar_w}" height="{bh}" fill="{fill}"/>'
        )
        x += bar_w + gap
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" class="grok-chart-svg" '
        f'data-renderer="{CHART_RENDERER}" viewBox="0 0 {width} {height}" '
        f'width="100%" height="{height}" role="img">'
        + "".join(rects)
        + "</svg>"
    )


def vbar_png_uri(
    items: Sequence[tuple[str, int, str]],
    *,
    width: int = 240,
    height: int = 72,
    empty: str = "#3a3a3a",
) -> str:
    if not items:
        return ""
    max_n = max(n for _, n, _ in items) or 1
    n = len(items)
    gap = 4
    bar_w = max(4, (width - gap * (n + 1)) // n)
    er, eg, eb = _rgb(empty if not is_near_white(empty) else DARK_BARS.empty)
    pixels = bytearray([er, eg, eb]) * (width * height)
    x = gap
    for _lab, val, color in items:
        bh = max(2, int(round((height - 4) * val / max_n)))
        r, g, b = _rgb(color)
        y0 = height - bh
        for y in range(y0, height):
            for dx in range(bar_w):
                px = (y * width + x + dx) * 3
                if 0 <= px + 2 < len(pixels):
                    pixels[px] = r
                    pixels[px + 1] = g
                    pixels[px + 2] = b
        x += bar_w + gap
    return _png_data_uri(_png_rgb(width, height, bytes(pixels)))


def _chart_img(uri: str, alt: str, *, height: int) -> str:
    if not uri:
        return ""
    return (
        f'<img class="grok-chart" data-renderer="{CHART_RENDERER}" '
        f'width="100%" height="{height}" src="{uri}" alt="{_esc(alt)}" />'
    )


def _legend_html(
    items: Sequence[tuple[str, int, str]],
    *,
    tier_badges: bool = False,
) -> str:
    """Color swatch + name + count. No in-segment labels."""
    if not items:
        return ""
    cells: list[str] = []
    for lab, n, color in items:
        fill = DARK_BARS.fill if is_near_white(color) else color
        swatch = (
            f'<td bgcolor="{fill}" width="12" style="white-space:nowrap;">'
            f"&nbsp;&nbsp;</td>"
        )
        if tier_badges and lab in _TIER_COLOR:
            name = _tier_badge(lab)
        else:
            name = _esc(lab)
        cells.append(
            "<tr>"
            f"{swatch}"
            f'<td style="white-space:nowrap; padding-left:4px;">{name}'
            f" {int(n)}</td>"
            "</tr>"
        )
    return (
        '<table class="grok-legend" cellspacing="2" cellpadding="2" width="100%">'
        + "".join(cells)
        + "</table>"
    )


def _mix_chart(
    items: Sequence[tuple[str, int, str]],
    *,
    alt: str,
    tier_badges: bool = False,
) -> str:
    if not items:
        return "<p>(none)</p>"
    svg = stacked_bar_svg(items)
    uri = stacked_bar_png_uri(items)
    img = _chart_img(uri, alt, height=16)
    legend = _legend_html(items, tier_badges=tier_badges)
    return (
        f'<div class="grok-chart-block" data-renderer="{CHART_RENDERER}">'
        f"{svg}{img}{legend}</div>"
    )


def _vbar_chart(
    items: Sequence[tuple[str, int, str]],
    *,
    alt: str,
    empty: str,
) -> str:
    if not items:
        return "<p>(none)</p>"
    svg = vbar_svg(items)
    uri = vbar_png_uri(items, empty=empty)
    img = _chart_img(uri, alt, height=72)
    legend = _legend_html(items)
    return (
        f'<div class="grok-chart-block" data-renderer="{CHART_RENDERER}">'
        f"{svg}{img}{legend}</div>"
    )


def _stacked_bar(items: Sequence[tuple[str, int, str]], theme: BarTheme | None = None) -> str:
    """Color-only CSS fallback (no in-segment text). Charts use _mix_chart."""
    del theme
    total = sum(n for _, n, _ in items)
    if total <= 0:
        return "<p>(none)</p>"
    cells: list[str] = []
    leftover = 100
    for i, (_lab, n, color) in enumerate(items):
        fill = DARK_BARS.fill if is_near_white(color) else color
        if i == len(items) - 1:
            w = leftover
        else:
            w = max(1, int(round(100 * n / total)))
            leftover -= w
        cells.append(f'<td bgcolor="{fill}" width="{w}%">&nbsp;</td>')
    return (
        '<table width="100%" cellspacing="0" cellpadding="4"><tr>'
        + "".join(cells)
        + "</tr></table>"
    )


def _h_bar(
    label: str,
    frac: float,
    caption: str,
    theme: BarTheme | None = None,
    *,
    shown: str | None = None,
) -> str:
    """Label + color bar (no in-bar text) + caption. Caption is beside, not in the fill."""
    theme = theme or _theme
    pct = max(0, min(100, int(round(100 * frac))))
    rest = 100 - pct
    fill = DARK_BARS.fill if is_near_white(theme.fill) else theme.fill
    empty = DARK_BARS.empty if is_near_white(theme.empty) else theme.empty
    inner = ""
    if pct > 0:
        inner += f'<td bgcolor="{fill}" width="{pct}%">&nbsp;</td>'
    if rest > 0:
        inner += f'<td bgcolor="{empty}" width="{rest}%"></td>'
    if not inner:
        inner = f'<td bgcolor="{empty}" width="100%"></td>'
    return (
        "<tr>"
        f'<td width="36%">{_label_html(label, shown=shown)}</td>'
        '<td width="48%"><table width="100%" cellspacing="0" cellpadding="3">'
        f"<tr>{inner}</tr></table></td>"
        f'<td width="16%" align="right" style="white-space:nowrap;">{_esc(caption)}</td>'
        "</tr>"
    )


def _tier_badge(tier: str) -> str:
    """Alert-style chip. nowrap so it never letter-stacks in a narrow dock."""
    bg = _TIER_COLOR.get(tier, "#616161")
    if is_near_white(bg):
        bg = DARK_BARS.fill
    ink = _TIER_BADGE_INK.get(tier, "#ffffff")
    return (
        f'<table class="grok-badge grok-badge-{_esc(tier)}" cellspacing="0" '
        f'cellpadding="3" style="white-space:nowrap;">'
        f'<tr><td bgcolor="{bg}" style="white-space:nowrap;">'
        f'<font color="{ink}"><b>{_esc(tier)}</b></font>'
        f"</td></tr></table>"
    )


def _compact_shown(clusters: Sequence[Cluster]) -> dict[str, str]:
    fulls = [c.label for c in clusters]
    bases = [display_cluster_label(x) or x for x in fulls]
    compacted = compact_labels(bases)
    return {full: shown for full, shown in zip(fulls, compacted)}


def _cluster_block(
    cluster: Cluster,
    *,
    show_title: bool = True,
    shown: str | None = None,
) -> str:
    if cluster.error:
        return f"<p>{_label_html(cluster.label, shown=shown)}  error={_esc(cluster.error)}</p>"
    tier = cluster_tier(cluster)
    rows = [
        ("Cards", str(cluster.count)),
        ("Average ease", f"{cluster.mean_ease:.0f}"),
        ("Lapses", f"{cluster.mean_lapses:.2f}"),
        ("Interval", f"{cluster.mean_interval:.0f}d"),
        ("Due soon", f"{cluster.due_load:.0%}"),
    ]
    if cluster.overdue_frac > 0:
        rows.append(("Overdue", f"{cluster.overdue_frac:.0%}"))
    if cluster.mean_difficulty > 0:
        rows.append(("Difficulty", f"{cluster.mean_difficulty:.2f}"))
    if cluster.mean_stability > 0:
        rows.append(("Stability", f"{cluster.mean_stability:.1f}d"))
    if cluster.mean_retrievability > 0:
        rows.append(("Retrievability", f"{cluster.mean_retrievability:.0%}"))
    body = "".join(
        f"<tr><td>{_esc(k)}</td><td align=\"right\">{_esc(v)}</td></tr>" for k, v in rows
    )
    badge = _tier_badge(tier)
    if show_title:
        title = f"<b>{_label_html(cluster.label, shown=shown)}</b>"
        header = (
            '<table width="100%" cellspacing="0" cellpadding="0">'
            f"<tr><td>{title}</td></tr>"
            f"<tr><td>{badge}</td></tr>"
            "</table>"
        )
    else:
        header = badge
    return f"{header}" f'<table width="100%" cellspacing="0" cellpadding="3">{body}</table>'


def _section(title: str, clusters: Sequence[Cluster], *, signal: bool) -> str:
    parts = [f"<h2>{_esc(title)}</h2>"]
    if not signal:
        parts.append("<p>(no review signal yet)</p>")
    elif not clusters:
        parts.append("<p>(none)</p>")
    else:
        shown_map = _compact_shown(clusters)
        for c in clusters:
            parts.append(_cluster_block(c, shown=shown_map.get(c.label)))
    return "\n".join(parts)


def _scope_line(report: Report) -> str:
    if report.mode == MODE_DECK:
        name = report.scope or "current deck"
        extra = ""
        if report.breakdown == BREAKDOWN_SUBDECK:
            extra = (
                ' <i style="white-space:nowrap;">(includes&nbsp;subdecks)</i>'
            )
        return (
            '<p><b style="white-space:nowrap;">This deck:</b> '
            f"{_deck_name_html(name)}{extra}</p>"
        )
    copy = collection_cap_header()
    return f"<p><b>Collection</b></p>\n<p>{_esc(copy)}</p>"


def _subdeck_details(clusters: Sequence[Cluster], *, scope: str = "") -> str:
    """Per-child subdecks. Omit rows that only restate the parent leaf title."""
    if not clusters:
        return ""
    scope_leaf = leaf_deck_label(scope) if scope else ""
    shown_map = _compact_shown(clusters)

    def _leaf(c: Cluster) -> str:
        return leaf_deck_label(c.label) or c.label

    children = [c for c in clusters if not (scope_leaf and _leaf(c) == scope_leaf)]
    if not children:
        return ""
    parts = ["<h2>Subdecks</h2>"]
    for c in children:
        if c.error:
            inner = f"<p>error={_esc(c.error)}</p>"
        else:
            inner = _cluster_block(c, show_title=False, shown=shown_map.get(c.label))
        heading = _label_html(c.label, shown=shown_map.get(c.label))
        parts.append(
            "<details open>"
            f"<summary><h3>{heading}</h3></summary>"
            f"{inner}"
            "</details>"
        )
    return "\n".join(parts)


def format_lesson_html(lesson) -> str:
    """Lesson section for the Tutor panel. Fronts only after Lesson press."""
    pool = int(getattr(lesson, "pool", 0) or 0)
    sent = int(getattr(lesson, "sent", 0) or 0)
    cap = int(getattr(lesson, "cap", 0) or 0)
    labeled = tuple(getattr(lesson, "labeled_fronts", ()) or ())
    parts = [
        "<h2>Lesson</h2>",
        f"<p>Weak/watch fronts: {sent} of {pool} (cap {cap}). "
        "Copied — paste Lesson (Ctrl+V).</p>",
    ]
    if labeled:
        parts.append("<h3>Sanitized fronts</h3>")
        parts.append("<ul>")
        labs = [str(lab) for lab, _text in labeled]
        compacted = compact_labels([display_cluster_label(x) or x for x in labs])
        for (lab, text), shown in zip(labeled, compacted):
            parts.append(
                f"<li><b>{_label_html(str(lab), shown=shown)}</b> {_esc(str(text))}</li>"
            )
        parts.append("</ul>")
    else:
        parts.append("<p>(none)</p>")
    return "\n".join(parts)


def format_report_html(
    report: Report, *, dark: bool | None = None, lesson=None
) -> str:
    """Rich local HTML. Never includes query strings, note fields, or card HTML.

    `lesson` is the in-panel Lesson artifact (privacy B: only after Lesson press).
    """
    theme = apply_bar_theme(dark=dark)
    signal = has_review_signal(report.clusters)
    mix = tier_mix_counts(report.clusters)
    mix_items = [(name, n, _TIER_COLOR.get(name, "#616161")) for name, n in mix]
    cards = card_mix_counts(report.clusters)
    card_items = [
        (name, n, _MIX_COLOR.get(name, DARK_BARS.fill)) for name, n in cards
    ]
    horizon = due_horizon_counts(report.clusters)
    due = due_load_bars(report.clusters)
    due_shown = compact_labels(
        [display_cluster_label(lab) or lab for lab, _frac in due]
    )

    parts = [
        '<html><body style="font-family: sans-serif; font-size: 13px;">',
        "<h1>Grok Tutor report</h1>",
        _scope_line(report),
    ]
    if mix_items:
        badges = " ".join(_tier_badge(name) + f" {n}" for name, n in mix)
        parts.append(f"<p>{badges}</p>")
    if report.breakdown == BREAKDOWN_SUBDECK:
        parts.append(_subdeck_details(report.clusters, scope=report.scope or ""))
    parts.extend(
        [
            "<h3>Tier mix</h3>",
            _mix_chart(mix_items, alt="Tier mix", tier_badges=True)
            if mix_items
            else "<p>(none)</p>",
            "<h3>Card mix</h3>",
            _mix_chart(card_items, alt="Card mix") if card_items else "<p>(none)</p>",
            "<h3>Future due</h3>",
        ]
    )
    if horizon:
        h_items = [
            (label, n, _DUE_COLOR.get(label, theme.fill)) for label, n in horizon
        ]
        parts.append(_vbar_chart(h_items, alt="Future due", empty=theme.empty))
    else:
        parts.append("<p>(none)</p>")
    parts.append(f"<h3>{_esc(due_soon_heading(report))}</h3>")
    if due:
        rows = "".join(
            _h_bar(label, frac, f"{frac:.0%}", theme, shown=shown)
            for (label, frac), shown in zip(due, due_shown)
        )
        parts.append(
            f'<table width="100%" cellspacing="2" cellpadding="2">{rows}</table>'
        )
    else:
        parts.append("<p>(none)</p>")

    parts.append(_section("Strengths", report.strengths, signal=signal))
    watch = [c for c in report.weaknesses if cluster_tier(c) == "watch"]
    weak = [c for c in report.weaknesses if cluster_tier(c) == "weak"]
    other_w = [
        c for c in report.weaknesses if cluster_tier(c) not in {"watch", "weak"}
    ]
    if watch or weak or other_w:
        parts.append("<h2>Weaknesses</h2>")
        if not signal:
            parts.append("<p>(no review signal yet)</p>")
        else:
            if watch:
                parts.append("<h3>Watch</h3>")
                shown_map = _compact_shown(watch)
                for c in watch:
                    parts.append(_cluster_block(c, shown=shown_map.get(c.label)))
            if weak:
                parts.append("<h3>Weak</h3>")
                shown_map = _compact_shown(weak)
                for c in weak:
                    parts.append(_cluster_block(c, shown=shown_map.get(c.label)))
            if other_w:
                shown_map = _compact_shown(other_w)
                for c in other_w:
                    parts.append(_cluster_block(c, shown=shown_map.get(c.label)))
    else:
        parts.append(_section("Weaknesses", report.weaknesses, signal=signal))

    if lesson is not None:
        parts.append(format_lesson_html(lesson))

    errors = [c for c in report.clusters if c.error]
    if errors:
        parts.append("<h2>Errors</h2>")
        shown_map = _compact_shown(errors)
        for c in errors:
            parts.append(_cluster_block(c, shown=shown_map.get(c.label)))

    parts.append("</body></html>")
    html_out = "\n".join(parts) + "\n"
    low = html_out.lower()
    # Structural tags are ours; refuse accidental field/media markers in the blob.
    for marker in ("flds", "sfld", "notesinfo", "javascript:"):
        if marker in low:
            raise ValueError(f"refusing HTML-ish report marker: {marker}")
    if html_looks_like_field_leak(html_out):
        raise ValueError("refusing HTML-ish report marker: field leak")
    return html_out


def html_looks_like_field_leak(text: str) -> bool:
    raw = text or ""
    low = raw.lower()
    if any(m.lower() in low for m in _FORBIDDEN_MARKERS):
        return True
    for m in re.finditer(r"<img\b[^>]*>", raw, flags=re.I):
        tag = m.group(0).lower()
        if 'class="grok-chart"' not in tag and "class='grok-chart'" not in tag:
            return True
        if "data:image/png;base64," not in tag and "data:image/svg+xml" not in tag:
            return True
    if "<img" in low and "grok-chart" not in low:
        return True
    return False
