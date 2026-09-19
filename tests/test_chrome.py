"""Tooltips / Collection rename / Tools submenu / quiet status. Qt-free."""

from __future__ import annotations

import json
from pathlib import Path

from addon.chrome import (
    BTN_COLLECTION,
    BTN_EXPORT,
    BTN_LIBRARY,
    BTN_OPEN_GROK,
    BTN_PUT_BACK,
    BTN_REFRESH,
    BTN_THIS_DECK,
    DOCK_MIN_WIDTH,
    FORBIDDEN_TOOLS_TOP_LEVEL,
    HUMAN_VERSION,
    MENU_DOCK_LEFT,
    MENU_DOCK_RIGHT,
    MENU_GROK_PANE,
    MENU_REPORT,
    MENU_THIS_DECK,
    REPORT_BUTTONS,
    STATUS_FLASH_STYLESHEET,
    TIP_COLLECTION,
    TIP_EXPORT,
    TIP_OPEN_GROK,
    TIP_PUT_BACK,
    TIP_REFRESH,
    TIP_THIS_DECK,
    TOOLS_MENU,
    TOOLS_MENU_ACTIONS,
    dock_button_tooltip,
    ordered_insert_index,
    status_line,
    tools_menu_spec,
)

ROOT = Path(__file__).resolve().parents[1]


def test_version_beat8():
    assert HUMAN_VERSION == "0.8.0-beat8"
    data = json.loads((ROOT / "addon/manifest.json").read_text(encoding="utf-8"))
    assert data["human_version"] == HUMAN_VERSION


def test_open_grok_renamed_not_browser():
    assert BTN_OPEN_GROK == "Open Grok"
    assert "Grok.com" not in BTN_OPEN_GROK
    assert "Open in Grok.com" not in BTN_OPEN_GROK
    assert "browser" in TIP_OPEN_GROK.lower()
    assert "embed" in TIP_OPEN_GROK.lower()


def test_library_sample_renamed_collection():
    assert BTN_COLLECTION == "Collection"
    assert BTN_LIBRARY == "Collection"
    assert "Library sample" not in BTN_COLLECTION
    assert "Library" not in BTN_COLLECTION
    assert "collection" in TIP_COLLECTION.lower()
    assert "Med::" in TIP_COLLECTION


def test_every_report_button_has_short_tooltip():
    labels = {text for text, _tip in REPORT_BUTTONS}
    assert labels == {
        BTN_REFRESH,
        BTN_OPEN_GROK,
        BTN_EXPORT,
        BTN_COLLECTION,
        BTN_THIS_DECK,
        BTN_PUT_BACK,
    }
    assert "Library sample" not in labels
    for text, tip in REPORT_BUTTONS:
        assert text.strip()
        assert tip.strip()
        assert len(tip) < 220
        assert "Open in Grok.com" not in text
        assert "Open in Grok.com" not in tip
        assert "Library sample" not in text


def test_tooltip_copy_says_what_it_does():
    assert "quiet" in TIP_REFRESH.lower() or "time" in TIP_REFRESH.lower()
    assert "file manager" in TIP_EXPORT.lower() or "folder" in TIP_EXPORT.lower()
    assert "allowlisted" in TIP_COLLECTION.lower() or "Med::" in TIP_COLLECTION
    assert "subdeck" in TIP_THIS_DECK.lower()
    assert "re-attach" in TIP_PUT_BACK.lower() or "attach" in TIP_PUT_BACK.lower()


def test_min_width_lets_user_drag_to_quarter():
    assert 180 <= DOCK_MIN_WIDTH <= 220
    assert DOCK_MIN_WIDTH < 320
    assert DOCK_MIN_WIDTH < 360


def test_tools_submenu_structure():
    spec = tools_menu_spec()
    assert spec["parent"] == "Tools"
    assert spec["submenu"] == "Grok Tutor"
    assert spec["items"] == [
        "Report",
        "Grok pane",
        "This deck",
        "Dock left",
        "Dock right",
    ]
    assert TOOLS_MENU == "Grok Tutor"
    assert TOOLS_MENU_ACTIONS == (
        MENU_REPORT,
        MENU_GROK_PANE,
        MENU_THIS_DECK,
        MENU_DOCK_LEFT,
        MENU_DOCK_RIGHT,
    )
    assert "Grok Tutor report" not in TOOLS_MENU_ACTIONS
    assert "Grok Tutor: this deck" not in TOOLS_MENU_ACTIONS
    assert FORBIDDEN_TOOLS_TOP_LEVEL == (
        "Grok pane",
        "Grok Tutor report",
        "Grok Tutor: this deck",
    )


def test_tools_submenu_insert_order():
    assert ordered_insert_index([], MENU_REPORT) == 0
    assert ordered_insert_index([MENU_DOCK_LEFT], MENU_REPORT) == 0
    assert ordered_insert_index([MENU_REPORT], MENU_GROK_PANE) == 1
    assert ordered_insert_index([MENU_REPORT, MENU_THIS_DECK], MENU_GROK_PANE) == 1
    assert ordered_insert_index(
        [MENU_REPORT, MENU_GROK_PANE, MENU_THIS_DECK], MENU_DOCK_LEFT
    ) == 3


def test_no_sibling_top_level_tools_addaction():
    for rel in ("addon/report_panel.py", "addon/grok_pane.py"):
        src = (ROOT / rel).read_text(encoding="utf-8")
        assert "menuTools.addAction" not in src
        for name in FORBIDDEN_TOOLS_TOP_LEVEL:
            if name == "Grok pane":
                continue
            assert f'QAction("{name}"' not in src
    menu_src = (ROOT / "addon/tutor_menu.py").read_text(encoding="utf-8")
    assert "addMenu" in menu_src
    assert "Grok Tutor" in menu_src
    assert "menuTools.addAction" not in menu_src


def test_no_yellow_flash():
    src = (ROOT / "addon/report_panel.py").read_text(encoding="utf-8")
    assert "fff59d" not in src
    assert "_flash_status" not in src
    assert "Updated {time}" not in src
    assert "background: #fff" not in src.lower()
    assert STATUS_FLASH_STYLESHEET is None
    line = status_line("19:50:01")
    assert line == "Grok Tutor report · 19:50:01"
    assert not line.startswith("Updated")
    assert "Updated" not in line


def test_titlebar_tooltips():
    assert dock_button_tooltip("qt_dockwidget_closebutton") == "Close this pane"
    assert "Float" in (dock_button_tooltip("qt_dockwidget_floatbutton") or "")
    assert dock_button_tooltip("grok_anki_refresh") is None
