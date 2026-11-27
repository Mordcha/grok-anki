"""Beat 13g: Report dock opens wide enough for no horizontal scroll.

Pure-python: width math is Qt-free (chrome.report_open_width); the rest is
AST/source checks on report_panel.py and report.css.
"""
from __future__ import annotations

import ast
import json
import re
from pathlib import Path

from addon.chrome import (
    DOCK_MIN_WIDTH,
    HUMAN_VERSION,
    REPORT_HTML_FIT_WIDTH,
    REPORT_OPEN_MAX_FRACTION,
    REPORT_OPEN_WIDTH_FLOOR,
    REPORT_TOOLBAR_FIT_WIDTH,
    report_open_width,
)

ROOT = Path(__file__).resolve().parents[1]
ADDON = ROOT / "addon"
PANEL = ADDON / "report_panel.py"
CSS = ADDON / "web" / "report.css"


def _fns(path: Path) -> dict[str, ast.FunctionDef]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}


# ---------------------------------------------------------------- width math


def test_constants_sane():
    assert DOCK_MIN_WIDTH == 128  # drag-narrow minimum unchanged
    assert REPORT_OPEN_MAX_FRACTION == 0.5
    assert REPORT_OPEN_WIDTH_FLOOR >= REPORT_TOOLBAR_FIT_WIDTH + 8
    assert REPORT_OPEN_WIDTH_FLOOR >= REPORT_HTML_FIT_WIDTH
    assert REPORT_OPEN_WIDTH_FLOOR > DOCK_MIN_WIDTH


def test_open_width_floor_on_wide_window():
    assert report_open_width(1400) == REPORT_OPEN_WIDTH_FLOOR
    assert report_open_width(1400, toolbar_need=314, content_need=200) == REPORT_OPEN_WIDTH_FLOOR


def test_open_width_takes_largest_need():
    assert report_open_width(1600, toolbar_need=420) == 420
    assert report_open_width(1600, content_need=534) == 534
    assert report_open_width(1600, toolbar_need=400, content_need=450) == 450


def test_open_width_capped_at_half_window():
    assert report_open_width(600) == 300
    assert report_open_width(1000, content_need=900) == 500
    assert report_open_width(1000, content_need=900) <= 1000 * REPORT_OPEN_MAX_FRACTION


def test_open_width_never_below_min_and_handles_unknown_window():
    assert report_open_width(100) == DOCK_MIN_WIDTH
    assert report_open_width(0) == REPORT_OPEN_WIDTH_FLOOR
    assert report_open_width(None) == REPORT_OPEN_WIDTH_FLOOR  # type: ignore[arg-type]


# ---------------------------------------------------------------- report_panel source


def test_resize_uses_resizedocks_horizontal_not_min_width():
    fns = _fns(PANEL)
    body = ast.unparse(fns["_resize_dock_to"])
    assert "mw.resizeDocks([_dock], [int(width)], Qt.Orientation.Horizontal)" in body
    for name in ("_resize_dock_to", "_fit_open_width", "_schedule_open_width", "_on_report_load_finished"):
        src = ast.unparse(fns[name])
        for bad in ("setMinimumWidth", "setFixedWidth", "setMaximumWidth", "setVisible(", ".show()", "raise_"):
            assert bad not in src, (name, bad)


def test_fit_respects_user_closed_and_only_grows():
    src = ast.unparse(_fns(PANEL)["_fit_open_width"])
    assert "is_user_closed(REPORT_DOCK)" in src
    assert "_report_visible()" in src
    assert "report_open_width(" in src
    assert "if target > current:" in src


def test_open_width_scheduled_after_show_via_qtimer():
    fns = _fns(PANEL)
    assert "QTimer.singleShot(0, _fit_open_width)" in ast.unparse(fns["_schedule_open_width"])
    for name in ("_toggle", "_open_this_deck", "_set_mode_visible", "_startup_open"):
        src = ast.unparse(fns[name])
        assert "_schedule_open_width()" in src, name
        assert src.index("setVisible(") < src.index("_schedule_open_width()"), name
    # Reopen only on hidden → visible so an in-dock click never undoes a user drag.
    for name in ("_toggle", "_open_this_deck", "_set_mode_visible"):
        assert "was_visible = _report_visible()" in ast.unparse(fns[name]), name


def test_post_load_measures_scroll_width():
    src = PANEL.read_text(encoding="utf-8")
    assert "qconnect(view.loadFinished, _on_report_load_finished)" in src
    assert "d.scrollWidth-d.clientWidth" in src


def test_review_hooks_do_not_resize():
    for rel in ("sidebar.py", "grok_pane.py", "dock_chrome.py"):
        src = (ADDON / rel).read_text(encoding="utf-8")
        assert "_schedule_open_width" not in src
        assert "_fit_open_width" not in src


def test_narrow_policy_kept():
    dc = (ADDON / "dock_chrome.py").read_text(encoding="utf-8")
    assert "dock.setMinimumWidth(DOCK_MIN_WIDTH)" in dc
    assert "apply_narrow_policy(body, ignored=True)" in PANEL.read_text(encoding="utf-8")


# ---------------------------------------------------------------- CSS


def _screen_css() -> str:
    css = CSS.read_text(encoding="utf-8")
    return css.split("@media print")[0]


def test_css_grids_can_shrink():
    css = _screen_css()
    assert not re.search(r"grid-template-columns:\s*1fr", css)
    assert "grid-template-columns: minmax(0, 1fr);" in css
    assert "repeat(2, minmax(0, 1fr))" in css
    assert "repeat(3, minmax(0, 1fr))" in css


def test_css_no_forced_min_width_or_fixed_pie_cap():
    css = _screen_css()
    no_media = re.sub(r"@media[^{]*\{", "", css)
    for m in re.finditer(r"min-width:\s*(\d+)px", no_media):
        assert int(m.group(1)) == 0, m.group(0)
    pie = re.search(r"\.grok-pie-wrap \{[^}]*\}", css).group(0)
    assert "max-width: 100%" in pie
    assert "max-width: 180px" not in pie
    # Print/PDF sizing unchanged.
    assert "body.grok-report { padding: 12px 16px; width: 760px; max-width: 760px; }" in CSS.read_text(
        encoding="utf-8"
    )


def test_version_current():
    assert HUMAN_VERSION == "0.14.11-beat13l"
    manifest = json.loads((ADDON / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["human_version"] == "0.14.11-beat13l"
