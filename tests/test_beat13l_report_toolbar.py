"""Beat 13l: Report title strip removed; Undock and Close sit with Back/Forward."""

from __future__ import annotations

import json
from pathlib import Path

from addon.chrome import (
    HUMAN_VERSION,
    NATIVE_TITLE_STRIP_PX,
    REPORT_ROW_LEFT,
    REPORT_ROW_RIGHT,
    REPORT_TITLEBAR_NAME,
    TITLE_CLOSE_BG,
    TITLE_FLOAT_BG,
    chrome_button_size,
    report_chrome_qss,
    undock_next_floating,
)

ROOT = Path(__file__).resolve().parents[1]


def test_version_beat13l():
    assert HUMAN_VERSION == "0.14.11-beat13l"
    manifest = json.loads((ROOT / "addon/manifest.json").read_text(encoding="utf-8"))
    assert manifest["human_version"] == "0.14.11-beat13l"
    assert NATIVE_TITLE_STRIP_PX == 0


def test_chrome_buttons_match_back_forward_size():
    assert chrome_button_size(36, 32) == (36, 32)
    assert chrome_button_size(22, 28) == (22, 28)
    assert chrome_button_size(0, 28) == (0, 0)
    assert chrome_button_size(22, 0) == (0, 0)
    assert chrome_button_size("nope", 28) == (0, 0)


def test_undock_toggles_between_float_and_dock():
    assert undock_next_floating(False) is True
    assert undock_next_floating(True) is False


def test_report_chrome_qss_keeps_crimson_and_panel_face():
    close = report_chrome_qss("close")
    undock = report_chrome_qss("undock")
    assert TITLE_CLOSE_BG in close and "#7a3a42" in close
    assert TITLE_FLOAT_BG in undock and "#3a3a3a" in undock
    assert "border-radius: 6px" in close
    assert "border-radius: 6px" in undock
    assert "grok_anki_report_close" in close
    assert "grok_anki_report_undock" in undock
    assert report_chrome_qss("other") == ""
    assert "min-height" not in close
    assert "min-width" not in undock


def test_report_toolbar_row_order_and_no_title_strip():
    src = (ROOT / "addon/report_panel.py").read_text(encoding="utf-8")
    assert "apply_report_title_bar" in src
    assert "make_report_chrome_buttons" in src
    assert "match_chrome_buttons" in src
    assert "layout.addLayout(title_row)" not in src
    # Left cluster, then the stretch, then Put back / Undock / Close.
    back = src.find("title_row.addWidget(btn_back)")
    fwd = src.find("title_row.addWidget(btn_fwd)")
    grok = src.find("title_row.addWidget(grok_btn)")
    refresh = src.find("title_row.addWidget(refresh_btn)")
    stretch = src.find("title_row.addStretch(1)")
    put = src.find("title_row.addWidget(put_back)")
    undock = src.find("title_row.addWidget(undock_btn)")
    close = src.find("title_row.addWidget(close_btn)")
    assert 0 < back < fwd < grok < refresh < stretch < put < undock < close
    assert 'setWindowTitle(DOCK_TITLE)' in src or "QDockWidget(DOCK_TITLE" in src
    rematch = src[src.find("def _rematch_nav") : src.find("def _ensure_screen_hook")]
    assert "match_chrome_buttons" in rematch
    assert REPORT_ROW_LEFT == (
        "grok_anki_nav_back",
        "grok_anki_nav_forward",
        "grok_anki_open_grok",
        "grok_anki_refresh",
    )
    assert REPORT_ROW_RIGHT == (
        "grok_anki_put_back",
        "grok_anki_report_undock",
        "grok_anki_report_close",
    )


def test_grok_dock_keeps_its_title_bar():
    grok = (ROOT / "addon/grok_pane.py").read_text(encoding="utf-8")
    assert "apply_report_title_bar" not in grok
    assert "setTitleBarWidget" not in grok
    assert "grok_anki_report_undock" not in grok
    assert "grok_anki_report_close" not in grok
    assert 'QDockWidget(GROK_DOCK_TITLE' in grok
    dock = (ROOT / "addon/dock_chrome.py").read_text(encoding="utf-8")
    # Shared annotator still styles the native Grok buttons, and only hides
    # them on a dock that installed the Report toolbar title bar.
    assert "qt_dockwidget_" in dock
    assert "REPORT_TITLEBAR_NAME" in dock
    assert "title_button_extent" in dock
    assert "setFixedSize(side, side)" in dock


def test_qt_report_title_strip_removed_and_buttons_wired():
    pytest = __import__("pytest")
    try:
        from PyQt6.QtWidgets import QApplication
    except ImportError:
        pytest.skip("PyQt6 is not installed")
    app = QApplication.instance() or QApplication([])
    added = _install_aqt_shim()
    try:
        _qt_report_title_strip(app)
    finally:
        _remove_aqt_shim(added)


def _qt_report_title_strip(app) -> None:
    from addon.dock_chrome import (
        apply_report_title_bar,
        configure_dock,
        make_report_chrome_buttons,
        match_chrome_buttons,
    )
    from PyQt6.QtCore import QEvent, QObject, QPoint, QPointF, Qt
    from PyQt6.QtGui import QMouseEvent
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import (
        QAbstractButton,
        QDockWidget,
        QLabel,
        QMainWindow,
        QPushButton,
        QVBoxLayout,
        QWidget,
    )

    mw = QMainWindow()
    mw.resize(900, 600)
    report = QDockWidget("Report", mw)
    report.setObjectName("grok_anki_report")
    body = QWidget()
    lay = QVBoxLayout(body)
    lay.addWidget(QLabel("report body"))
    report.setWidget(body)
    grok = QDockWidget("Grok", mw)
    grok.setObjectName("grok_anki_spike1")
    gbody = QWidget()
    gl = QVBoxLayout(gbody)
    gl.addWidget(QLabel("grok body"))
    grok.setWidget(gbody)

    bar = apply_report_title_bar(report)
    assert bar.objectName() == REPORT_TITLEBAR_NAME
    assert report.titleBarWidget() is bar
    undock, close = make_report_chrome_buttons(bar, report)
    nav = QPushButton(bar)
    nav.setObjectName("grok_anki_nav_back")
    nav.setFixedSize(34, 30)
    row = bar.row()
    row.addWidget(nav)
    row.addStretch(1)
    row.addWidget(undock)
    row.addWidget(close)
    matched = match_chrome_buttons(undock, close, nav)
    assert matched == (34, 30)
    assert undock.size() == nav.size()
    assert close.size() == nav.size()
    assert undock.toolTip() == "Undock"
    assert close.toolTip() == "Close panel"
    assert "#7a3a42" in close.styleSheet()
    assert "#3a3a3a" in undock.styleSheet()

    mw.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, report)
    mw.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, grok)
    configure_dock(grok)
    mw.tabifyDockWidget(report, grok)
    mw.show()
    grok.raise_()
    app.processEvents()

    grok_native = [
        b
        for b in grok.findChildren(QAbstractButton)
        if (b.objectName() or "").startswith("qt_dockwidget_")
    ]
    assert grok.titleBarWidget() is None
    assert grok_native
    assert any(b.isVisible() for b in grok_native)
    assert any("close" in (b.objectName() or "") for b in grok_native)
    assert any("float" in (b.objectName() or "") for b in grok_native)

    report.raise_()
    app.processEvents()
    assert match_chrome_buttons(undock, close, nav) == (nav.width(), nav.height())
    assert (undock.width(), undock.height()) == (nav.width(), nav.height())
    assert (close.width(), close.height()) == (nav.width(), nav.height())
    assert report.windowTitle() == "Report"
    assert report.titleBarWidget() is bar
    assert bar.height() > 0
    # The native "Report" strip is gone. The bar is the button row plus margins.
    assert bar.height() <= nav.height() + 12
    assert bar.findChildren(QLabel) == []
    native = [
        b
        for b in report.findChildren(QAbstractButton)
        if (b.objectName() or "").startswith("qt_dockwidget_")
    ]
    assert all(not b.isVisible() for b in native)

    assert report.isFloating() is False
    QTest.mouseClick(undock, Qt.MouseButton.LeftButton)
    app.processEvents()
    assert report.isFloating() is True
    QTest.mouseClick(undock, Qt.MouseButton.LeftButton)
    app.processEvents()
    assert report.isFloating() is False
    assert mw.dockWidgetArea(report) == Qt.DockWidgetArea.RightDockWidgetArea

    # Empty stretch of the title bar is what Qt drags. Ignore so that still works.
    stretch = QPoint(max(nav.width() + 8, bar.width() // 2), max(1, bar.height() // 2))
    local = QPointF(stretch)
    press = QMouseEvent(
        QEvent.Type.MouseButtonPress,
        local,
        QPointF(bar.mapToGlobal(stretch)),
        Qt.MouseButton.LeftButton,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    bar.mousePressEvent(press)
    assert press.isAccepted() is False

    QTest.mousePress(bar, Qt.MouseButton.LeftButton, pos=stretch)
    QTest.mouseMove(bar, stretch + QPoint(0, 70))
    app.processEvents()
    assert report.isFloating() is True
    QTest.mouseRelease(bar, Qt.MouseButton.LeftButton, pos=stretch + QPoint(0, 70))
    app.processEvents()

    closed = {"n": 0}

    class _Filter(QObject):
        def eventFilter(self, obj, event):  # noqa: ANN001
            if obj is report and event.type() == QEvent.Type.Close:
                closed["n"] += 1
            return False

    filt = _Filter(report)
    report.installEventFilter(filt)
    QTest.mouseClick(close, Qt.MouseButton.LeftButton)
    app.processEvents()
    assert closed["n"] == 1
    assert report.isVisible() is False
    grok.raise_()
    app.processEvents()
    assert grok.titleBarWidget() is None
    assert any(
        b.isVisible()
        for b in grok.findChildren(QAbstractButton)
        if (b.objectName() or "").startswith("qt_dockwidget_")
    )
    mw.close()
    app.processEvents()


def _install_aqt_shim() -> set[str]:
    """dock_chrome imports aqt.qt. Tests run outside Anki, so map that to PyQt6.

    The stand-in is removed afterwards. Leaving it in place makes later tests
    take Qt's PDF writer, which aborts this process.
    """
    import sys
    import types

    if "aqt.qt" in sys.modules and hasattr(sys.modules.get("aqt"), "qt"):
        return set()
    from PyQt6 import QtCore, QtGui, QtWidgets

    qt = types.ModuleType("aqt.qt")
    for mod in (QtWidgets, QtCore, QtGui):
        for name in dir(mod):
            if name.startswith("_"):
                continue
            setattr(qt, name, getattr(mod, name))

    def qconnect(signal, func):
        signal.connect(func)

    qt.qconnect = qconnect
    aqt = types.ModuleType("aqt")
    aqt.qt = qt
    aqt.mw = None
    sys.modules["aqt"] = aqt
    sys.modules["aqt.qt"] = qt
    return {"aqt", "aqt.qt"}


def _remove_aqt_shim(added: set[str]) -> None:
    import sys

    for key in added:
        sys.modules.pop(key, None)
