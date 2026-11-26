"""Local report HTML for the Grok Tutor dock. No network. No CDN.

Scores stay under the hood. Tiers are the words strong / watch / weak / new.
Labels are escaped so note-field HTML cannot leak into the dock.

Beat 13 renderer: **Chart.js** (vendored MIT) pie + FSRS histograms +
tier mix / future due / due soon. CSS/SVG table bars are leftover only.
"""

from __future__ import annotations

import base64
import html
import json
import re
import struct
import zlib
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from urllib.parse import quote

from .grouping import (
    compact_labels,
    display_cluster_label,
    is_schema_tag_label,
    leaf_deck_label,
)
from .graphs import (
    CHARTJS_VERSION,
    GraphPayload,
    chartjs_source,
    fallback_from_report,
    report_css_source,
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

DUE_SOON_LIMIT = 10
_TIER_TREE_ORDER = {"weak": 0, "watch": 1, "strong": 2, "new": 3, "error": 4}

# Named in the Beat 12 gate. CSS/SVG bars are not Ship for the four graphs.
CHART_RENDERER = "chartjs"
LEFTOVER_BAR_RENDERER = "inline-svg"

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


def due_soon_top(clusters: Sequence[Cluster], limit: int = DUE_SOON_LIMIT) -> list[Cluster]:
    """Soonest/most urgent due-load rows, capped (default 10)."""
    rows = [
        c
        for c in clusters
        if c.error is None and c.count > 0 and float(c.due_load) > 0
    ]
    rows.sort(
        key=lambda c: (
            -float(c.overdue_frac),
            -int(c.due_today),
            -float(c.due_load),
            -int(c.due_week),
        )
    )
    cap = max(0, int(limit))
    return rows[:cap]


def combined_cluster(clusters: Sequence[Cluster], *, label: str = "") -> Cluster:
    """Rollup of sampled children+parent. Sums counts/horizon; weighted means."""
    rows = [c for c in clusters if c.error is None]
    shown = label or (rows[0].label if rows else "combined")
    if not rows:
        return Cluster(
            query="",
            label=shown,
            count=0,
            sampled=0,
            dueish=0,
            mean_ease=0.0,
            mean_lapses=0.0,
            mean_interval=0.0,
        )
    n = sum(int(c.count) for c in rows)
    sampled = sum(int(c.sampled) for c in rows)
    dueish = sum(int(c.dueish) for c in rows)
    weight = n if n else 1

    def wmean(attr: str) -> float:
        return sum(float(getattr(c, attr) or 0) * int(c.count) for c in rows) / weight

    due_overdue = sum(int(c.due_overdue) for c in rows)
    due_today = sum(int(c.due_today) for c in rows)
    due_week = sum(int(c.due_week) for c in rows)
    due_month = sum(int(c.due_month) for c in rows)
    due_later = sum(int(c.due_later) for c in rows)
    due_load = (dueish / sampled) if sampled else 0.0
    overdue_frac = (due_overdue / sampled) if sampled else 0.0
    return Cluster(
        query="",
        label=shown,
        count=n,
        sampled=sampled,
        dueish=dueish,
        mean_ease=wmean("mean_ease"),
        mean_lapses=wmean("mean_lapses"),
        mean_interval=wmean("mean_interval"),
        mean_reps=wmean("mean_reps"),
        due_load=due_load,
        overdue_frac=overdue_frac,
        n_new=sum(int(c.n_new) for c in rows),
        n_learn=sum(int(c.n_learn) for c in rows),
        n_relearn=sum(int(c.n_relearn) for c in rows),
        n_young=sum(int(c.n_young) for c in rows),
        n_mature=sum(int(c.n_mature) for c in rows),
        mean_difficulty=wmean("mean_difficulty"),
        mean_stability=wmean("mean_stability"),
        mean_retrievability=wmean("mean_retrievability"),
        due_overdue=due_overdue,
        due_today=due_today,
        due_week=due_week,
        due_month=due_month,
        due_later=due_later,
    )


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
    # Flat tags (N5–N1) are listed even when the weakness key is a deck path.
    if report.tag_clusters:
        return "tags"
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


def _fmt_count(n: int) -> str:
    """Thousands commas: 1250 → 1,250. Locale-independent."""
    return f"{int(n):,}"


def format_pie_legend_label(name: str, n: int) -> str:
    """Pie legend text: Mature (1,250)."""
    return f"{name} ({_fmt_count(n)})"


def tag_browser_search(tag: str) -> str:
    """Anki Browser search for one exact tag: tag:\"ExactTag\"."""
    t = (tag or "").strip()
    escaped = t.replace("\\", "\\\\").replace('"', '\\"')
    return f'tag:"{escaped}"'


def tree_heading(report: Report) -> str:
    """H2 over the expandable tree: Subdecks / Tags / Decks."""
    noun = grouping_noun(report)
    if noun == "subdecks":
        return "Subdecks"
    if noun == "tags":
        return "Tags"
    return "Decks"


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
        f'data-renderer="{LEFTOVER_BAR_RENDERER}" viewBox="0 0 {width} {height}" '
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
        f'data-renderer="{LEFTOVER_BAR_RENDERER}" viewBox="0 0 {width} {height}" '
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
        f'<img class="grok-chart" data-renderer="{LEFTOVER_BAR_RENDERER}" '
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
            f'<td style="white-space:nowrap; padding-left:4px; color:#e8e8e8;">{name}'
            f" {int(n)}</td>"
            "</tr>"
        )
    return (
        '<table class="grok-legend" cellspacing="2" cellpadding="2" width="100%">'
        + "".join(cells)
        + "</table>"
    )


def _pie_screen_legend(items: Sequence[tuple[str, int, str]]) -> str:
    """On-screen pie legend: label only, three per line via .grok-pie-keys.

    Drawn outside the canvas. The PDF table (_pie_count_legend) keeps counts.
    """
    if not items:
        return ""
    cells: list[str] = []
    for lab, _n, color in items:
        fill = DARK_BARS.fill if is_near_white(color) else color
        cells.append(
            '<li class="grok-pie-key">'
            f'<span class="grok-pie-swatch" style="background:{_esc(fill)}"></span>'
            f'<span class="grok-pie-key-name">{_esc(lab)}</span>'
            "</li>"
        )
    return (
        '<ul class="grok-pie-keys" data-per-line="3">' + "".join(cells) + "</ul>"
    )


def _pie_count_legend(items: Sequence[tuple[str, int, str]]) -> str:
    """HTML pie legend with counts — PDF printToPdf must show Mature (1,250)."""
    if not items:
        return ""
    cells: list[str] = []
    for lab, n, color in items:
        fill = DARK_BARS.fill if is_near_white(color) else color
        cells.append(
            "<tr>"
            f'<td bgcolor="{fill}" width="12" style="white-space:nowrap;">'
            f"&nbsp;&nbsp;</td>"
            f'<td style="white-space:nowrap; padding-left:4px; color:#e8e8e8;">'
            f"{_esc(format_pie_legend_label(lab, int(n)))}</td>"
            "</tr>"
        )
    return (
        '<table class="grok-legend grok-pie-legend" cellspacing="2" '
        'cellpadding="2" width="100%">'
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
        f'<div class="grok-chart-block" data-renderer="{LEFTOVER_BAR_RENDERER}">'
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
        f'<div class="grok-chart-block" data-renderer="{LEFTOVER_BAR_RENDERER}">'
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


def _scope_line(report: Report, *, refreshed: str | None = None) -> str:
    parts: list[str] = []
    if report.mode == MODE_DECK:
        name = report.scope or "current deck"
        parts.append(
            f'<h2 class="grok-deck-title" title="{_esc(name)}">'
            f"{_deck_name_html(name)}</h2>"
        )
        if report.breakdown == BREAKDOWN_SUBDECK:
            parts.append('<p class="grok-deck-sub"><i>(includes subdecks)</i></p>')
    else:
        parts.append('<h2 class="grok-deck-title">Collection</h2>')
        parts.append(f'<p class="grok-deck-sub">{_esc(collection_cap_header())}</p>')
    if refreshed:
        from .chrome import refresh_line

        parts.append(f'<p class="grok-refresh">{_esc(refresh_line(refreshed))}</p>')
    return "\n".join(parts)


def _jump_anchor(deck_name: str) -> str:
    href = f"grok-anki:jump?deck={quote(deck_name or '', safe='')}"
    return (
        f'<a class="grok-jump" href="{_esc(href)}" title="This deck" '
        'onclick="event.stopPropagation()">↗️</a>'
    )


def _tag_anchor(tag: str) -> str:
    href = f"grok-anki:tag?tag={quote(tag or '', safe='')}"
    return (
        f'<a class="grok-tag-jump" href="{_esc(href)}" title="Browse tag" '
        'onclick="event.stopPropagation()">↗️</a>'
    )


def _ds_collapsed_text(cluster: Cluster) -> str:
    """Collapsed-row D/S: `D9.4  S0.1d` (no space after letter; two spaces between)."""
    bits: list[str] = []
    if cluster.mean_difficulty > 0:
        bits.append(f"D{cluster.mean_difficulty:.1f}")
    if cluster.mean_stability > 0:
        bits.append(f"S{cluster.mean_stability:.1f}d")
    return "  ".join(bits)


def _summary_row(
    cluster: Cluster,
    *,
    shown: str | None = None,
    jump: bool = False,
    tag_jump: bool = False,
) -> str:
    name = _label_html(cluster.label, shown=shown)
    bits = [f'<span class="grok-summary-name">{name}</span>']
    if cluster.error:
        bits.append(_tier_badge("error"))
    else:
        bits.append(_tier_badge(cluster_tier(cluster)))
        ds = _ds_collapsed_text(cluster)
        if ds:
            bits.append(f'<span class="grok-ds">{_esc(ds)}</span>')
    if tag_jump and cluster.label:
        bits.append(_tag_anchor(cluster.label))
    elif jump and cluster.label:
        bits.append(_jump_anchor(cluster.label))
    return f'<summary class="grok-summary">{"".join(bits)}</summary>'


def _node_html(
    cluster: Cluster,
    *,
    shown: str | None = None,
    jump: bool = False,
    tag_jump: bool = False,
    open_: bool = False,
    extra_inner: str = "",
    css_class: str = "grok-node",
) -> str:
    open_attr = " open" if open_ else ""
    if cluster.error:
        inner = f"<p>error={_esc(cluster.error)}</p>"
    else:
        inner = _cluster_block(cluster, show_title=False, shown=shown)
    return (
        f'<details class="{_esc(css_class)}"{open_attr}>'
        f"{_summary_row(cluster, shown=shown, jump=jump, tag_jump=tag_jump)}"
        f'<div class="grok-node-body">{inner}{extra_inner}</div>'
        "</details>"
    )


def _tree_header(report: Report) -> str:
    return (
        f"<h2>{_esc(tree_heading(report))}</h2>"
        '<p class="grok-ds-key"><i>D = difficulty, S = stability</i></p>'
    )


def _sorted_tree_clusters(clusters: Sequence[Cluster]) -> list[Cluster]:
    return sorted(
        [c for c in clusters if c.error is None],
        key=lambda c: (
            _TIER_TREE_ORDER.get(cluster_tier(c), 9),
            (display_cluster_label(c.label) or c.label).lower(),
        ),
    )


def _tag_subhead(title: str) -> str:
    """Smaller than the primary Tags / Subdecks / Decks h2."""
    return f'<h3 class="grok-tag-sub">{_esc(title)}</h3>'


def _tag_nodes(report: Report) -> str:
    """Extra tag rows (flat N5–N1 and any tag the single key dropped)."""
    tags = [c for c in report.tag_clusters if c.error is None and c.label]
    if not tags:
        return ""
    shown = _compact_shown(tags)
    bits = [
        _node_html(
            c,
            shown=shown.get(c.label),
            jump=False,
            tag_jump=True,
            open_=False,
        )
        for c in tags
    ]
    return (
        _tag_subhead("Single tags")
        + '<div class="grok-tree-grid">' + "".join(bits) + "</div>"
    )


def _tree_html(report: Report) -> str:
    """One expandable <details> tree under Subdecks / Tags / Decks."""
    clusters = list(report.clusters)
    signal = has_review_signal([*clusters, *report.tag_clusters])
    note = "" if signal else "<p>(no review signal yet)</p>"
    header = _tree_header(report)
    if report.breakdown == BREAKDOWN_SUBDECK:
        scope_leaf = leaf_deck_label(report.scope) if report.scope else ""
        shown_map = _compact_shown(clusters)
        children = [
            c
            for c in clusters
            if not (scope_leaf and _cluster_leaf(c) == scope_leaf)
        ]
        root = combined_cluster(clusters, label=report.scope or "This deck")
        child_bits: list[str] = []
        for c in children:
            child_bits.append(
                _node_html(
                    c,
                    shown=shown_map.get(c.label),
                    jump=True,
                    tag_jump=is_schema_tag_label(c.label),
                    open_=False,
                )
            )
        extra = ""
        if child_bits:
            extra = '<div class="grok-children">' + "".join(child_bits) + "</div>"
        extra += _tag_nodes(report)
        return (
            '<section class="grok-tree">'
            + header
            + note
            + _node_html(
                root,
                shown=leaf_deck_label(root.label) or root.label,
                jump=False,
                open_=True,
                extra_inner=extra,
                css_class="grok-node grok-node-root",
            )
            + "</section>"
        )
    ordered = _sorted_tree_clusters(clusters)
    tag_html = _tag_nodes(report)
    if not ordered and not tag_html:
        msg = "(no review signal yet)" if not signal else "(none)"
        return f'<section class="grok-tree">{header}<p>{msg}</p></section>'
    shown_map = _compact_shown(ordered)
    nodes = []
    for c in ordered:
        is_tag = report.breakdown == BREAKDOWN_SCHEMA or is_schema_tag_label(c.label)
        nodes.append(
            _node_html(
                c,
                shown=shown_map.get(c.label),
                jump=not is_tag,
                tag_jump=is_tag,
                open_=False,
            )
        )
    grid = ""
    if nodes:
        # "Tag groups" only when the extra-tag section is also present.
        # A report with no single tags keeps the one primary header.
        head = _tag_subhead("Tag groups") if tag_html else ""
        grid = head + '<div class="grok-tree-grid">' + "".join(nodes) + "</div>"
    return (
        '<section class="grok-tree">'
        + header
        + note
        + grid
        + tag_html
        + "</section>"
    )


def _subdeck_details(clusters: Sequence[Cluster], *, scope: str = "") -> str:
    """Back-compat wrapper. Beat 13 tree is `_tree_html`."""
    report = Report(
        clusters=list(clusters),
        strengths=[],
        weaknesses=[],
        mode=MODE_DECK,
        scope=scope,
        breakdown=BREAKDOWN_SUBDECK,
    )
    return _tree_html(report)


def _cluster_leaf(cluster: Cluster) -> str:
    return leaf_deck_label(cluster.label) or cluster.label


def subdeck_shown_leaves(report: Report) -> set[str]:
    """Leaves listed under Subdecks (parent leftover omitted)."""
    if report.breakdown != BREAKDOWN_SUBDECK:
        return set()
    scope_leaf = leaf_deck_label(report.scope) if report.scope else ""
    out: set[str] = set()
    for c in report.clusters:
        if c.error:
            continue
        leaf = _cluster_leaf(c)
        if scope_leaf and leaf == scope_leaf:
            continue
        out.add(leaf)
    return out


def deduped_weaknesses(report: Report) -> list[Cluster]:
    """Drop Weaknesses rows whose leaf was already listed under Subdecks."""
    shown = subdeck_shown_leaves(report)
    if not shown:
        return list(report.weaknesses)
    return [c for c in report.weaknesses if _cluster_leaf(c) not in shown]


_CHART_BOOT = """
(function () {
  if (typeof Chart === "undefined") { return; }
  var el = document.getElementById("grok-chart-data");
  if (!el) { return; }
  var data;
  try { data = JSON.parse(el.textContent || "{}"); } catch (e) { return; }
  var grokFg = "#e8e8e8";
  try {
    var bc = window.getComputedStyle(document.body).color;
    if (bc) { grokFg = bc; }
  } catch (e) {}
  Chart.defaults.color = grokFg;
  Chart.defaults.font.family = "sans-serif";
  Chart.defaults.font.size = 11;
  Chart.defaults.borderColor = "rgba(255,255,255,0.12)";
  Chart.defaults.animation = false;
  function grokFmtCount(n) {
    try { return Number(n).toLocaleString("en-US"); } catch (e) { return String(n); }
  }
  function grokLabelWithCount(lab, n) {
    return String(lab || "") + " (" + grokFmtCount(n) + ")";
  }
  var pie = data.pie || {};
  var pieCanvas = document.getElementById("grok-chart-pie");
  if (pieCanvas && pie.data && pie.data.length) {
    new Chart(pieCanvas, {
      type: "pie",
      data: {
        labels: pie.labels,
        datasets: [{ data: pie.data, backgroundColor: pie.colors, borderWidth: 0 }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        resizeDelay: 50,
        plugins: {
          /* Labels are the HTML .grok-pie-keys grid (3 per line). An in-canvas
             legend is stuck in the 180px pie box and scrunches the entries. */
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: function (ctx) {
                return grokLabelWithCount(ctx.label, ctx.parsed);
              }
            }
          }
        }
      }
    });
  }
  var tier = data.tier_mix || {};
  var tierCanvas = document.getElementById("grok-chart-tier");
  if (tierCanvas && tier.data && tier.data.length) {
    new Chart(tierCanvas, {
      type: "doughnut",
      data: {
        labels: tier.labels,
        datasets: [{ data: tier.data, backgroundColor: tier.colors, borderWidth: 0 }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        resizeDelay: 50,
        plugins: {
          legend: {
            position: "bottom",
            labels: { color: "#e8e8e8", font: { size: 11 }, boxWidth: 10, padding: 6 }
          }
        }
      }
    });
  }
  function hist(id, spec, fallbackColor, tickLimit) {
    var c = document.getElementById(id);
    if (!c || !spec || !spec.data || !spec.data.length) { return; }
    var bg = spec.colors && spec.colors.length ? spec.colors : (fallbackColor || "#6baed6");
    var maxTicks = tickLimit || 6;
    new Chart(c, {
      type: "bar",
      data: {
        labels: spec.labels,
        datasets: [{
          data: spec.data,
          backgroundColor: bg,
          borderWidth: 0,
          barPercentage: 0.92,
          categoryPercentage: 0.96
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        resizeDelay: 50,
        plugins: { legend: { display: false } },
        scales: {
          x: {
            ticks: { color: "#c0c0c0", font: { size: 11 }, maxRotation: 0, autoSkip: true, maxTicksLimit: maxTicks },
            grid: { color: "rgba(255,255,255,0.08)" },
            border: { color: "#888888" }
          },
          y: {
            beginAtZero: true,
            ticks: { color: "#c0c0c0", font: { size: 11 }, precision: 0 },
            grid: { color: "rgba(255,255,255,0.08)" },
            border: { color: "#888888" }
          }
        }
      }
    });
  }
  hist("grok-chart-stability", data.stability, "#6baed6", 6);
  hist("grok-chart-retrievability", data.retrievability, "#74c476", 6);
  hist("grok-chart-difficulty", data.difficulty, "#fb6a4a", 6);
  hist("grok-chart-future", data.future_due, "#5c9ce6", 5);
  var soon = data.due_soon || {};
  var soonCanvas = document.getElementById("grok-chart-due-soon");
  if (soonCanvas && soon.data && soon.data.length) {
    new Chart(soonCanvas, {
      type: "bar",
      data: {
        labels: soon.labels,
        datasets: [{ data: soon.data, backgroundColor: "#5c9ce6", borderWidth: 0 }]
      },
      options: {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        resizeDelay: 50,
        plugins: { legend: { display: false } },
        scales: {
          x: {
            beginAtZero: true,
            ticks: { color: "#c0c0c0", font: { size: 11 }, precision: 0, maxTicksLimit: 6 },
            grid: { color: "rgba(255,255,255,0.08)" },
            border: { color: "#888888" }
          },
          y: {
            ticks: { color: "#c0c0c0", font: { size: 11 } },
            grid: { color: "rgba(255,255,255,0.08)" },
            border: { color: "#888888" }
          }
        }
      }
    });
  }
  window.GROK_CHARTS_READY = true;
  window.GROK_CHART_RENDERER = "chartjs";
  window.GROK_GRAPHS_SOURCE = data.source || "";
  window.grokDumpCharts = function () {
    var ids = [
      "grok-chart-pie", "grok-chart-stability", "grok-chart-retrievability",
      "grok-chart-difficulty", "grok-chart-tier", "grok-chart-future",
      "grok-chart-due-soon"
    ];
    var out = {};
    ids.forEach(function (id) {
      var c = document.getElementById(id);
      out[id] = (c && c.toDataURL) ? c.toDataURL("image/png") : "";
    });
    return JSON.stringify(out);
  };
})();
"""


def _pct_caption(prefix: str, value: float | None) -> str:
    if value is None:
        return ""
    return f"{_esc(prefix)} {value:.0f}%"


def _graphs_html(payload: GraphPayload, *, due_soon_heading_text: str = "Due soon") -> str:
    """Ship graphs: pie + FSRS + tier mix / future due / due soon. Chart.js cards."""
    blob = json.dumps(payload.to_chart_dict(), ensure_ascii=False, separators=(",", ":"))
    blob = blob.replace("<", "\\u003c")
    parts: list[str] = [
        f'<h2>Card counts</h2>',
        f'<div class="grok-chart-block grok-chart-card grok-chart-pie-block" '
        f'data-renderer="{CHART_RENDERER}">',
        '<div class="grok-pie-wrap">',
        f'<canvas id="grok-chart-pie" class="grok-chart" data-chart="pie" '
        f'data-renderer="{CHART_RENDERER}" width="180" height="180"></canvas>',
        "</div>",
        _pie_screen_legend(payload.pie) if payload.pie else "",
        _pie_count_legend(payload.pie) if payload.pie else "",
        "</div>",
    ]
    if not payload.pie:
        parts.append("<p>(none)</p>")

    def _hist(
        title: str,
        canvas_id: str,
        kind: str,
        subtitle: str,
        caption: str,
        has: bool,
        *,
        height: int = 180,
        wrap_style: str = "",
    ) -> None:
        if not has:
            return
        parts.append(f"<h2>{_esc(title)}</h2>")
        if subtitle:
            parts.append(f'<p class="grok-chart-caption">{_esc(subtitle)}</p>')
        style = f' style="{wrap_style}"' if wrap_style else ""
        parts.append(
            f'<div class="grok-chart-block grok-chart-card grok-chart-card-hist '
            f'grok-chart-hist-block" data-renderer="{CHART_RENDERER}">'
            f'<div class="grok-hist-wrap"{style}>'
            f'<canvas id="{canvas_id}" class="grok-chart" data-chart="{kind}" '
            f'data-renderer="{CHART_RENDERER}" width="320" height="{height}"></canvas>'
            f"</div></div>"
        )
        if caption:
            parts.append(f'<p class="grok-chart-caption">{caption}</p>')

    _hist(
        "Card stability",
        "grok-chart-stability",
        "stability",
        "The delay at which retrievability falls to 90%.",
        (
            f"Median stability: {payload.stability_median:.0f}d"
            if payload.stability_median is not None
            else ""
        ),
        bool(payload.stability),
    )
    ret_cap_bits = []
    if payload.retrievability_avg is not None:
        ret_cap_bits.append(_pct_caption("Average retrievability:", payload.retrievability_avg))
    if payload.knowledge_cards is not None:
        notes = (
            f" / {payload.knowledge_notes:.0f} notes"
            if payload.knowledge_notes is not None
            else ""
        )
        ret_cap_bits.append(
            f"Estimated total knowledge: {payload.knowledge_cards:.0f} cards{notes}"
        )
    _hist(
        "Card retrievability",
        "grok-chart-retrievability",
        "retrievability",
        "The probability of recalling a card today.",
        "<br>".join(ret_cap_bits),
        bool(payload.retrievability),
    )
    _hist(
        "Card difficulty",
        "grok-chart-difficulty",
        "difficulty",
        "The higher the difficulty, the slower stability will increase.",
        _pct_caption("Median difficulty:", payload.difficulty_avg),
        bool(payload.difficulty),
    )

    parts.append("<h2>Tier mix</h2>")
    if payload.tier_mix:
        parts.append(
            f'<div class="grok-chart-block grok-chart-card grok-chart-pie-block" '
            f'data-renderer="{CHART_RENDERER}">'
            '<div class="grok-pie-wrap">'
            f'<canvas id="grok-chart-tier" class="grok-chart" data-chart="tier" '
            f'data-renderer="{CHART_RENDERER}" width="180" height="180"></canvas>'
            "</div></div>"
        )
    else:
        parts.append("<p>(none)</p>")

    parts.append("<h2>Future due</h2>")
    # Chart.js: always emit the canvas, including empty/zero buckets.
    parts.append(
        f'<div class="grok-chart-block grok-chart-card grok-chart-card-hist '
        f'grok-chart-hist-block" data-renderer="{CHART_RENDERER}">'
        '<div class="grok-hist-wrap">'
        f'<canvas id="grok-chart-future" class="grok-chart" data-chart="future" '
        f'data-renderer="{CHART_RENDERER}" width="320" height="180"></canvas>'
        "</div></div>"
    )
    if not payload.future_due:
        parts.append("<p>(none)</p>")

    parts.append(f"<h2>{_esc(due_soon_heading_text)}</h2>")
    if payload.due_soon:
        n = len(payload.due_soon)
        h = max(120, 22 * n)
        parts.append(
            f'<div class="grok-chart-block grok-chart-card grok-chart-card-hist" '
            f'data-renderer="{CHART_RENDERER}">'
            f'<div class="grok-hist-wrap" style="height:{h}px;">'
            f'<canvas id="grok-chart-due-soon" class="grok-chart" data-chart="due-soon" '
            f'data-renderer="{CHART_RENDERER}" width="320" height="{h}"></canvas>'
            "</div></div>"
        )
    else:
        parts.append("<p>(none)</p>")

    try:
        js = chartjs_source()
    except OSError:
        js = "/* Chart.js missing from addon/web */"
    parts.append(f'<script type="application/json" id="grok-chart-data">{blob}</script>')
    parts.append(f'<script id="grok-chartjs">\n{js}\n</script>')
    parts.append(f'<script id="grok-chart-boot">{_CHART_BOOT}</script>')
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


def html_without_vendored_js(text: str) -> str:
    """Drop inlined Chart.js so dumps/tests stay small and leak-checks stay local."""
    return re.sub(
        r'<script id="grok-chartjs">[\s\S]*?</script>',
        '<script id="grok-chartjs">/* vendored Chart.js */</script>',
        text or "",
        count=1,
    )


def format_report_html(
    report: Report,
    *,
    dark: bool | None = None,
    lesson=None,
    graphs: GraphPayload | None = None,
    refreshed: str | None = None,
) -> str:
    """Rich local HTML. Never includes query strings, note fields, or card HTML.

    `lesson` is the in-panel Lesson artifact (privacy B: only after Lesson press).
    Ship graphs are Chart.js canvases (pie + FSRS + leftover three).
    """
    apply_bar_theme(dark=dark)
    mix = tier_mix_counts(report.clusters)
    payload = graphs if graphs is not None else fallback_from_report(report)
    if CHART_RENDERER == "chartjs" and (
        not payload.tier_mix or not payload.future_due or not payload.due_soon
    ):
        extra = fallback_from_report(report)
        from dataclasses import replace as _replace

        payload = _replace(
            payload,
            tier_mix=payload.tier_mix or extra.tier_mix,
            future_due=payload.future_due or extra.future_due,
            due_soon=payload.due_soon or extra.due_soon,
        )
    css = report_css_source()

    parts = [
        "<!DOCTYPE html>",
        '<html><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f'<meta name="grok-chart-renderer" content="{CHART_RENDERER}">',
        f'<meta name="grok-chartjs-version" content="{CHARTJS_VERSION}">',
        f'<meta name="grok-graphs-source" content="{_esc(payload.source)}">',
        f"<style>{css}</style>",
        "</head>",
        f'<body class="grok-report" data-renderer="{CHART_RENDERER}" '
        f'style="font-family: sans-serif; font-size: 13px;">',
        _scope_line(report, refreshed=refreshed),
    ]
    if mix:
        cells: list[str] = []
        multi = len(mix) > 1
        for name, n in mix:
            span = "" if multi else " grok-mix-cell-span"
            cells.append(
                f'<div class="grok-mix-cell{span}">'
                f"{_tier_badge(name)} {int(n)}</div>"
            )
        parts.append(
            '<div class="grok-mix">'
            f'<div class="grok-mix-grid">{"".join(cells)}</div>'
            '<p class="grok-mix-hint"><i>Weak / new counts are how many tag or '
            "deck groups land in that tier in this view.</i></p>"
            "</div>"
        )
    parts.append(_graphs_html(payload, due_soon_heading_text=due_soon_heading(report)))
    parts.append(_tree_html(report))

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
    scanned = html_without_vendored_js(html_out)
    low = scanned.lower()
    for marker in ("flds", "sfld", "notesinfo", "javascript:"):
        if marker in low:
            raise ValueError(f"refusing HTML-ish report marker: {marker}")
    if html_looks_like_field_leak(scanned):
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
