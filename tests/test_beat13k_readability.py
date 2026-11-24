"""Beat 13k: report text scale, 3-across pie legend, centered nav arrows, title buttons."""

from __future__ import annotations

import math
from pathlib import Path

from addon.chrome import (
    HUMAN_VERSION,
    TITLE_CLOSE_BG,
    TITLE_FLOAT_BG,
    cross_lines,
    ink_center,
    nav_arrow_lines,
    reading_scale,
    title_button_extent,
    title_button_qss,
    window_glyph_lines,
)
from addon.graphs import SOURCE_BACKEND, GraphPayload
from addon.local_agg import MODE_COLLECTION, Cluster, Report
from addon.report_html import format_report_html

ROOT = Path(__file__).resolve().parents[1]


def _screen(diag_in: float, w_px: float, h_px: float, dpr: float) -> float:
    diag_mm = diag_in * 25.4
    hyp = math.hypot(16, 9)
    return reading_scale(
        width_px=w_px,
        height_px=h_px,
        width_mm=diag_mm * 16 / hyp,
        height_mm=diag_mm * 9 / hyp,
        device_pixel_ratio=dpr,
    )


def test_version_beat13k():
    assert HUMAN_VERSION == "0.14.10-beat13k"


def test_reading_scale_desktop_stays_put_laptop_grows():
    desktop = _screen(27, 2560, 1440, 1)
    four_k = _screen(32, 3840, 2160, 1.5)
    laptop_100 = _screen(14, 1920, 1080, 1)
    laptop_150 = _screen(14, 1920, 1080, 1.5)
    assert desktop == 1.0
    assert four_k == 1.0
    assert laptop_100 == 1.4
    assert laptop_150 == 1.2
    assert laptop_100 > laptop_150 > desktop
    assert _screen(16, 2560, 1600, 2) == 1.16
    assert reading_scale(width_px=0, height_px=0, width_mm=0, height_mm=0) == 1.0
    # Broken EDID (impossible PPI) must not blow the panel up.
    assert (
        reading_scale(
            width_px=8000,
            height_px=4000,
            width_mm=100,
            height_mm=60,
            device_pixel_ratio=1,
        )
        == 1.0
    )


def test_nav_and_title_glyphs_are_centered():
    for side in (14, 16, 22):
        mid = (side - 1) / 2.0
        for direction in ("left", "right"):
            cx, cy = ink_center(nav_arrow_lines(direction, side))
            assert abs(cx - mid) < 0.01
            assert abs(cy - mid) < 0.01
        for lines in (cross_lines(side), window_glyph_lines(side)):
            cx, cy = ink_center(lines)
            assert abs(cx - mid) < 0.01
            assert abs(cy - mid) < 0.01


def test_title_buttons_keep_the_row_and_use_dull_crimson():
    assert title_button_extent(20) == 20
    assert title_button_extent(0) == 0
    assert title_button_extent(-4) == 0
    close = title_button_qss("close")
    assert TITLE_CLOSE_BG in close
    assert "#7a3a42" in close
    assert "min-height" not in close
    assert "min-width" not in close
    float_qss = title_button_qss("float")
    assert TITLE_FLOAT_BG in float_qss
    assert "min-height" not in float_qss
    assert title_button_qss("other") == ""
    dock = (ROOT / "addon/dock_chrome.py").read_text(encoding="utf-8")
    assert "title_button_extent" in dock
    assert "setFixedSize(side, side)" in dock
    assert "(self.width() - side) / 2.0" in dock
    assert "(self.height() - side) / 2.0" in dock


def test_zoom_is_report_only():
    panel = (ROOT / "addon/report_panel.py").read_text(encoding="utf-8")
    assert "setZoomFactor" in panel
    assert "reading_scale" in panel
    assert "setZoomFactor" not in (ROOT / "addon/report_pdf.py").read_text(encoding="utf-8")
    grok = (ROOT / "addon/grok_pane.py").read_text(encoding="utf-8")
    assert "setZoomFactor" not in grok
    assert "reading_scale" not in grok
    web = (ROOT / "addon/web_profile.py").read_text(encoding="utf-8")
    assert 'PROFILE_DIRNAME = "grok_anki_web"' in web


def test_pie_legend_is_three_per_line_outside_the_canvas():
    report = Report(
        clusters=[
            Cluster(
                query="q",
                label="x",
                count=1,
                sampled=1,
                dueish=0,
                mean_ease=200.0,
                mean_lapses=0.0,
                mean_interval=1.0,
            )
        ],
        strengths=[],
        weaknesses=[],
        mode=MODE_COLLECTION,
    )
    pie = (
        ("New", 4, "#6baed6"),
        ("Learn", 1, "#fd8d3c"),
        ("Relearn", 1, "#fb6a4a"),
        ("Young", 10, "#74c476"),
        ("Mature", 1250, "#31a354"),
        ("Suspended", 2, "#FFDC41"),
        ("Buried", 1, "#808080"),
    )
    payload = GraphPayload(
        source=SOURCE_BACKEND,
        fsrs=False,
        pie=pie,
        stability=(),
        retrievability=(),
        difficulty=(),
    )
    html = format_report_html(report, graphs=payload, dark=True)
    wrap_at = html.find('class="grok-pie-wrap"')
    keys_at = html.find('class="grok-pie-keys"')
    assert 0 < wrap_at < keys_at
    assert "</div>" in html[wrap_at:keys_at]
    keys = html[keys_at : html.find("</ul>", keys_at)]
    assert 'data-per-line="3"' in keys
    assert keys.count('class="grok-pie-key"') == 7
    assert "(" not in keys
    assert "Mature (1,250)" in html
    css = (ROOT / "addon/web/report.css").read_text(encoding="utf-8")
    rule = css.split(".grok-pie-keys", 1)[1].split("}", 1)[0]
    assert "repeat(3, minmax(0, 1fr))" in rule
    assert ".grok-pie-keys { display: none; }" in css
