"""Tooltips / Collection / Tools submenu / quiet status / Beat 9 chrome. Qt-free."""

from __future__ import annotations

import json
from pathlib import Path

from addon.chrome import (
    BTN_COLLECTION,
    BTN_EXPORT,
    BTN_GROK,
    BTN_LESSON,
    BTN_LIBRARY,
    BTN_OPEN_GROK,
    BTN_PUT_BACK,
    BTN_REFRESH,
    BTN_THIS_DECK,
    CHECKABLE_MENU_ACTIONS,
    DOCK_MIN_WIDTH,
    DOCK_TITLE,
    FORBIDDEN_TOOLS_TOP_LEVEL,
    HUMAN_VERSION,
    MENU_COLLECTION,
    MENU_DOCK_LEFT,
    MENU_DOCK_RIGHT,
    MENU_EXPORT,
    MENU_GROK_PANE,
    MENU_LESSON,
    MENU_OPEN_ON_STARTUP,
    MENU_REPORT,
    MENU_SEPARATOR,
    MENU_THIS_DECK,
    MODE_BUTTON_QSS,
    NONTOGGLE_MENU_ACTIONS,
    PRIMARY_BUTTONS,
    REPORT_BUTTONS,
    SECONDARY_BUTTONS,
    STATUS_FLASH_STYLESHEET,
    TIP_COLLECTION,
    TIP_DOCK_CLOSE,
    TIP_DOCK_FLOAT,
    TIP_EXPORT,
    TIP_GROK,
    TIP_LESSON,
    TIP_OPEN_GROK,
    TIP_PUT_BACK,
    TIP_REFRESH,
    TIP_THIS_DECK,
    TOOLS_MENU,
    TOOLS_MENU_ACTIONS,
    dock_button_tooltip,
    ordered_insert_index,
    refresh_line,
    status_line,
    tools_menu_spec,
)

ROOT = Path(__file__).resolve().parents[1]


def test_version_beat13():
    assert HUMAN_VERSION == "0.14.11-beat13l"
    data = json.loads((ROOT / "addon/manifest.json").read_text(encoding="utf-8"))
    assert data["human_version"] == HUMAN_VERSION
    assert DOCK_TITLE == "Report"
    assert "#2d5a52" in MODE_BUTTON_QSS


def test_grok_button_not_open_grok():
    assert BTN_GROK == "Grok"
    assert BTN_OPEN_GROK == "Grok"
    assert BTN_GROK != "Open Grok"
    assert "Open Grok" not in BTN_GROK
    assert "Grok.com" not in BTN_GROK
    assert "Open in Grok.com" not in BTN_GROK
    assert "browser" in TIP_GROK.lower()
    assert "embed" in TIP_GROK.lower()
    assert "aggregates" in TIP_GROK.lower() or "no card text" in TIP_GROK.lower()
    assert TIP_OPEN_GROK == TIP_GROK


def test_library_sample_renamed_collection():
    assert BTN_COLLECTION == "Collection"
    assert BTN_LIBRARY == "Collection"
    assert "Library sample" not in BTN_COLLECTION
    assert "Library" not in BTN_COLLECTION
    assert "collection" in TIP_COLLECTION.lower()
    assert "Med::" in TIP_COLLECTION


def test_toolbar_primary_includes_lesson_grok_secondary():
    assert PRIMARY_BUTTONS == (
        BTN_EXPORT,
        BTN_THIS_DECK,
        BTN_COLLECTION,
        BTN_LESSON,
    )
    assert SECONDARY_BUTTONS == (BTN_GROK, BTN_REFRESH, BTN_PUT_BACK)
    assert BTN_GROK not in PRIMARY_BUTTONS
    labels = {text for text, _tip in REPORT_BUTTONS}
    assert labels == {
        BTN_REFRESH,
        BTN_GROK,
        BTN_EXPORT,
        BTN_COLLECTION,
        BTN_THIS_DECK,
        BTN_LESSON,
        BTN_PUT_BACK,
    }
    assert "Open Grok" not in labels
    assert BTN_LESSON == "Lesson"
    assert "Open in Grok.com" not in labels
    for text, tip in REPORT_BUTTONS:
        assert text.strip()
        assert tip.strip()
        assert len(tip) < 220
        assert "Open in Grok.com" not in text
        assert "Open in Grok.com" not in tip
        assert "Library sample" not in text


def test_tooltip_copy_says_what_it_does():
    assert "quiet" in TIP_REFRESH.lower() or "time" in TIP_REFRESH.lower()
    assert "report" in TIP_REFRESH.lower() or "refresh" in TIP_REFRESH.lower()
    assert "file manager" in TIP_EXPORT.lower() or "folder" in TIP_EXPORT.lower()
    assert "allowlisted" in TIP_COLLECTION.lower() or "Med::" in TIP_COLLECTION
    assert "subdeck" in TIP_THIS_DECK.lower()
    assert "re-attach" in TIP_PUT_BACK.lower() or "attach" in TIP_PUT_BACK.lower()
    assert "pane" in TIP_GROK.lower() or "embed" in TIP_GROK.lower()
    assert "weak" in TIP_LESSON.lower() or "front" in TIP_LESSON.lower()
    assert "sanitized" in TIP_LESSON.lower() or "fronts" in TIP_LESSON.lower()


def test_min_width_lets_user_drag_to_quarter():
    assert 120 <= DOCK_MIN_WIDTH <= 140
    assert DOCK_MIN_WIDTH < 200
    assert DOCK_MIN_WIDTH < 320
    assert DOCK_MIN_WIDTH < 360


def test_tools_submenu_structure():
    spec = tools_menu_spec()
    assert spec["parent"] == "menubar"
    assert spec["submenu"] == "Grok Tutor"
    assert spec["items"] == [
        "Report",
        "Grok pane",
        "Dock left",
        "Dock right",
        "Open panel on startup",
        "---",
        "Collection",
        "Export",
        "Lesson",
        "This deck",
    ]
    from addon.chrome import TOOLS_MENU_MNEMONIC

    assert TOOLS_MENU == "Grok Tutor"
    assert TOOLS_MENU_MNEMONIC == "&Grok Tutor"
    assert TOOLS_MENU_MNEMONIC.startswith("&G")
    assert CHECKABLE_MENU_ACTIONS == (
        MENU_REPORT,
        MENU_GROK_PANE,
        MENU_DOCK_LEFT,
        MENU_DOCK_RIGHT,
        MENU_OPEN_ON_STARTUP,
    )
    assert NONTOGGLE_MENU_ACTIONS == (
        MENU_COLLECTION,
        MENU_EXPORT,
        MENU_LESSON,
        MENU_THIS_DECK,
    )
    assert TOOLS_MENU_ACTIONS == (
        MENU_REPORT,
        MENU_GROK_PANE,
        MENU_DOCK_LEFT,
        MENU_DOCK_RIGHT,
        MENU_OPEN_ON_STARTUP,
        MENU_SEPARATOR,
        MENU_COLLECTION,
        MENU_EXPORT,
        MENU_LESSON,
        MENU_THIS_DECK,
    )
    assert list(NONTOGGLE_MENU_ACTIONS) == sorted(NONTOGGLE_MENU_ACTIONS)
    assert "Grok Tutor report" not in TOOLS_MENU_ACTIONS
    assert "Grok Tutor: this deck" not in TOOLS_MENU_ACTIONS
    assert FORBIDDEN_TOOLS_TOP_LEVEL == (
        "Grok pane",
        "Grok Tutor report",
        "Grok Tutor: this deck",
    )


def test_tools_submenu_insert_order():
    assert ordered_insert_index([], MENU_REPORT) == 0
    assert ordered_insert_index([MENU_COLLECTION], MENU_REPORT) == 0
    assert ordered_insert_index([MENU_REPORT], MENU_GROK_PANE) == 1
    assert ordered_insert_index(
        [MENU_REPORT, MENU_GROK_PANE, MENU_DOCK_LEFT], MENU_DOCK_RIGHT
    ) == 3
    assert ordered_insert_index(
        [MENU_REPORT, MENU_GROK_PANE, MENU_DOCK_LEFT, MENU_DOCK_RIGHT],
        MENU_COLLECTION,
    ) == 4
    assert ordered_insert_index(
        [
            MENU_REPORT,
            MENU_GROK_PANE,
            MENU_DOCK_LEFT,
            MENU_DOCK_RIGHT,
            MENU_COLLECTION,
        ],
        MENU_EXPORT,
    ) == 5
    assert ordered_insert_index(
        [
            MENU_REPORT,
            MENU_GROK_PANE,
            MENU_DOCK_LEFT,
            MENU_DOCK_RIGHT,
            MENU_COLLECTION,
            MENU_EXPORT,
            MENU_LESSON,
        ],
        MENU_THIS_DECK,
    ) == 7


def test_no_sibling_top_level_tools_addaction():
    for rel in ("addon/report_panel.py", "addon/grok_pane.py"):
        src = (ROOT / rel).read_text(encoding="utf-8")
        assert "menuTools.addAction" not in src
        for name in FORBIDDEN_TOOLS_TOP_LEVEL:
            if name == "Grok pane":
                continue
            assert f'QAction("{name}"' not in src
    menu_src = (ROOT / "addon/tutor_menu.py").read_text(encoding="utf-8")
    assert "addMenu" in menu_src or "insertMenu" in menu_src
    assert "Grok Tutor" in menu_src
    assert "menuTools.addAction" not in menu_src
    assert "menuTools.addMenu" not in menu_src
    assert "menubar" in menu_src
    assert "grok_anki_tutor_menu" in menu_src
    assert "menuHelp" in menu_src


def test_single_timestamp_helper_dock_title_only():
    line = status_line("19:50:01")
    assert line == "Grok Tutor report · 19:50:01"
    assert refresh_line("19:50:01") == "Refreshed 19:50:01"
    assert not line.startswith("Updated")
    assert "Updated" not in line
    src = (ROOT / "addon/report_panel.py").read_text(encoding="utf-8")
    assert "grok_anki_status" not in src
    assert "_status" not in src
    assert "setWindowTitle" in src
    assert "DOCK_TITLE" in src
    assert "fff59d" not in src
    assert "_flash_status" not in src
    assert "Updated {time}" not in src
    assert "background: #fff" not in src.lower()
    assert STATUS_FLASH_STYLESHEET is None
    assert "open_lesson" in src
    html_src = (ROOT / "addon/report_html.py").read_text(encoding="utf-8")
    assert "grok-refresh" in html_src
    chrome_src = (ROOT / "addon/chrome.py").read_text(encoding="utf-8")
    assert 'BTN_GROK = "Grok"' in chrome_src
    assert 'BTN_GROK = "Open Grok"' not in chrome_src
    assert 'BTN_LESSON = "Lesson"' in chrome_src
    assert 'DOCK_TITLE = "Report"' in chrome_src


def test_no_yellow_flash():
    src = (ROOT / "addon/report_panel.py").read_text(encoding="utf-8")
    assert "fff59d" not in src
    assert "_flash_status" not in src
    line = status_line("19:50:01")
    assert line == "Grok Tutor report · 19:50:01"


def test_titlebar_tooltips():
    assert dock_button_tooltip("qt_dockwidget_closebutton") == TIP_DOCK_CLOSE == "Close panel"
    assert dock_button_tooltip("qt_dockwidget_floatbutton") == TIP_DOCK_FLOAT == "Undock"
    assert dock_button_tooltip("grok_anki_refresh") is None


def test_report_panel_toolbar_order_and_grok_label():
    src = (ROOT / "addon/report_panel.py").read_text(encoding="utf-8")
    assert "BTN_GROK" in src
    assert "BTN_EXPORT" in src
    assert "BTN_THIS_DECK" in src
    assert "BTN_COLLECTION" in src
    assert '"Open Grok"' not in src
    assert "BTN_LESSON" in src
    assert "grok_anki_lesson" in src
    # Primary row is Export / This deck / Collection / Lesson.
    export_at = src.find("grok_anki_export")
    deck_at = src.find("grok_anki_this_deck")
    coll_at = src.find("grok_anki_collection")
    lesson_at = src.find("grok_anki_lesson")
    grok_at = src.find("grok_anki_open_grok")
    refresh_at = src.find("grok_anki_refresh")
    assert min(export_at, deck_at, coll_at, lesson_at) > 0
    assert grok_at > 0 and refresh_at > 0
    # Grok stays on sanitizer.build_prompt; Lesson uses build_lesson_prompt.
    grok_fn = src[src.find("def open_in_grok"): src.find("def open_lesson")]
    lesson_fn = src[src.find("def open_lesson"): src.find("def _on_visibility")]
    assert "build_prompt(report)" in grok_fn
    assert "build_lesson_prompt" not in grok_fn
    assert "fronts_from_col" not in grok_fn
    assert "open_sanitized" in grok_fn
    assert "build_lesson_prompt" in lesson_fn
    assert "fronts_from_col" in lesson_fn
    assert "build_prompt(report)" not in lesson_fn
    assert "open_clipboard_bare" in lesson_fn
    assert "open_sanitized" not in lesson_fn
    assert "grok_prompt_url" not in lesson_fn
    assert "open_sanitized(lesson" not in src
    assert "GROK_ANKI_BEAT13_AUTO" in src
    assert "GROK_ANKI_BEAT13_DUMP" in src
    assert "GROK_ANKI_BEAT13_PROOF" in src
    assert "GROK_ANKI_BEAT12_AUTO" in src
    assert "GROK_ANKI_BEAT12_DUMP" in src
    assert "GROK_ANKI_BEAT12_PROOF" in src
    assert "getSaveFileName" in src
    assert "last_export_dir" in src
    assert "nav_history" in src
    assert "grok-anki:jump" in (ROOT / "addon/report_html.py").read_text(encoding="utf-8")
    panel_src = (ROOT / "addon/report_panel.py").read_text(encoding="utf-8")
    assert "onOverview" in panel_src
    assert 'moveToState("overview")' in panel_src
    assert 'moveToState("deckBrowser")' in panel_src
    assert "jump_to_tag" in panel_src
    assert "search_for" in panel_src
    assert "tag_browser_search" in panel_src
    html_src = (ROOT / "addon/report_html.py").read_text(encoding="utf-8")
    assert "grok-anki:tag?tag=" in html_src
    assert "grok-tag-jump" in html_src
    assert "grok-pie-keys" in html_src
    assert "toLocaleString" in html_src
    css = (ROOT / "addon/web/report.css").read_text(encoding="utf-8")
    assert ".grok-tag-jump" in css
    assert "#c9a227" in css
    assert "#5c9ce6" in css
    menu_src = (ROOT / "addon/tutor_menu.py").read_text(encoding="utf-8")
    assert "_ensure_toggle_separator" in menu_src
    assert "NONTOGGLE_MENU_ACTIONS" in menu_src
    assert "tabifyDockWidget" in (ROOT / "addon/dock_chrome.py").read_text(encoding="utf-8")
    assert "?mode=auto" in (ROOT / "addon/open_grok.py").read_text(encoding="utf-8")
    assert "GROK_ANKI_BEAT11_AUTO" in src
    assert "GROK_ANKI_BEAT11_DUMP" in src
    assert "GROK_ANKI_BEAT11_PROOF" in src
    assert "GROK_ANKI_BEAT10_AUTO" in src
    assert "GROK_ANKI_BEAT10_DUMP" in src
    assert "GROK_ANKI_BEAT10_CHROME_DUMP" in src
    assert ".chrome.txt" in src
    assert "menu_dump_lines" in src
    assert "CHART_RENDERER" in src
    assert "collect_graph_payload" in src
    assert "grok_anki_report" in src
    assert "printToPdf" in (ROOT / "addon/report_pdf.py").read_text(encoding="utf-8")
    assert "WordWrap" in src
    assert "WrapAnywhere" not in src
    write_fn = src[src.find("def _write_dump") : src.find("def refresh")]
    env_at = write_fn.find("_env_first(")
    assert env_at > 0
    env_block = write_fn[env_at : write_fn.find(")", env_at)]
    assert "BEAT10_DUMP" not in env_block
    assert "BEAT9B_DUMP" not in env_block
    grab_fn = src[src.find("def _grab_proof") : src.find("def export_current")]
    assert "_write_chrome_sidecar" in grab_fn


def test_web_profile_path_not_touched():
    src = (ROOT / "addon/web_profile.py").read_text(encoding="utf-8")
    assert 'PROFILE_DIRNAME = "grok_anki_web"' in src
    assert 'REPORT_PROFILE_DIRNAME = "grok_anki_report"' in src
    grok = (ROOT / "addon/grok_pane.py").read_text(encoding="utf-8")
    assert "grok_web_storage_path" in grok
    assert "report_web_storage_path" not in grok


def test_menubar_mnemonic_in_tutor_menu():
    src = (ROOT / "addon/tutor_menu.py").read_text(encoding="utf-8")
    assert "TOOLS_MENU_MNEMONIC" in src
    assert "menu_access_key=G" in src
    assert 'QMenu(TOOLS_MENU_MNEMONIC' in src


def test_lesson_path_clipboard_bare_unchanged():
    src = (ROOT / "addon/open_grok.py").read_text(encoding="utf-8")
    assert 'PATH_CLIPBOARD_BARE = "PATH_CLIPBOARD_BARE"' in src
    panel = (ROOT / "addon/report_panel.py").read_text(encoding="utf-8")
    assert "open_clipboard_bare" in panel


def test_nav_button_qss_has_border_and_radius():
    from addon.chrome import NAV_BUTTON_QSS, HUMAN_VERSION

    assert HUMAN_VERSION == "0.14.11-beat13l"
    assert "border-radius: 6px" in NAV_BUTTON_QSS
    assert "border: 1px solid" in NAV_BUTTON_QSS
    assert "padding: 0px;" in NAV_BUTTON_QSS
    assert "padding: 0px 6px" not in NAV_BUTTON_QSS
    assert "font-size: 16px" not in NAV_BUTTON_QSS
    assert "text-align: center" in NAV_BUTTON_QSS
    assert "min-height: 28px" not in NAV_BUTTON_QSS
    assert "min-width: 28px" not in NAV_BUTTON_QSS


def test_grok_pane_bare_webengine_no_nav_toolbar():
    """Beat 13d: Grok dock body is WebEngine only — no nav / Put back row."""
    grok = (ROOT / "addon/grok_pane.py").read_text(encoding="utf-8")
    assert "make_nav_buttons" not in grok
    assert "make_put_back_button" not in grok
    assert "grok_anki_grok_put_back" not in grok
    assert "bar_w" not in grok
    assert "layout.addWidget(view)" in grok


def test_tree_grid_breakpoints_fit_columns():
    css = (ROOT / "addon/web/report.css").read_text(encoding="utf-8")
    assert "min-width: 420px" not in css.split(".grok-tree-grid", 1)[1].split(".grok-node", 1)[0]
    assert "min-width: 560px" in css
    assert "min-width: 840px" in css


def test_export_auto_close_gated_not_on_beat_auto():
    src = (ROOT / "addon/report_panel.py").read_text(encoding="utf-8")
    assert "GROK_ANKI_AUTO_CLOSE" in src
    # Must not schedule mw.close merely from auto_beat* flags.
    close_idx = src.find("QTimer.singleShot(max(0, delay) + extra + 2200, mw.close)")
    assert close_idx > 0
    gate = src[max(0, close_idx - 200) : close_idx]
    assert 'GROK_ANKI_AUTO_CLOSE' in gate
    assert "auto_beat13" not in gate
    exp = src[src.find("def export_current") : src.find("def open_in_grok")]
    assert "mw.close" not in exp
