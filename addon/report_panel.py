# Local Qt report dock. No grok.com. Works if QWebEngineView is missing.

from __future__ import annotations

import os
from pathlib import Path

from aqt import mw
from aqt.qt import (
    QAction,
    QDockWidget,
    QPushButton,
    Qt,
    QTextEdit,
    QVBoxLayout,
    QWidget,
    qconnect,
)
from aqt.utils import tooltip

from .local_agg import AnkiColSource, build_report, format_report
from .queries import sample_queries

_dock: QDockWidget | None = None
_text: QTextEdit | None = None
_action: QAction | None = None
_did_setup = False


def _sync_action(visible: bool) -> None:
    if _action is not None:
        _action.setChecked(visible)


def refresh() -> None:
    if _text is None:
        return
    col = getattr(mw, "col", None)
    if col is None:
        _text.setPlainText("Grok Tutor report\n\nNo collection open.\n")
        return
    try:
        report = build_report(AnkiColSource(col), sample_queries())
        _text.setPlainText(format_report(report))
    except Exception as e:
        _text.setPlainText(f"Grok Tutor report\n\nerror={type(e).__name__}: {e}\n")
        tooltip(f"Grok Tutor report failed: {type(e).__name__}", period=5000)
    dump = os.environ.get("GROK_ANKI_BEAT2_DUMP")
    if dump:
        try:
            Path(dump).write_text(_text.toPlainText(), encoding="utf-8")
        except OSError:
            pass


def _on_visibility(visible: bool) -> None:
    _sync_action(visible)
    if visible:
        refresh()


def _ensure_dock() -> QDockWidget:
    global _dock, _text
    if _dock is not None:
        return _dock
    body = QWidget(mw)
    layout = QVBoxLayout(body)
    btn = QPushButton("Refresh", body)
    qconnect(btn.clicked, lambda _=False: refresh())
    text = QTextEdit(body)
    text.setReadOnly(True)
    text.setObjectName("grok_anki_report_text")
    layout.addWidget(btn)
    layout.addWidget(text)
    dock = QDockWidget("Grok Tutor report", mw)
    dock.setObjectName("grok_anki_report")
    dock.setAllowedAreas(
        Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea
    )
    dock.setMinimumWidth(320)
    dock.setWidget(body)
    mw.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)
    qconnect(dock.visibilityChanged, _on_visibility)
    _text = text
    _dock = dock
    return dock


def _toggle(checked: bool) -> None:
    dock = _ensure_dock()
    dock.setVisible(checked)
    if checked:
        refresh()


def setup() -> None:
    global _action, _did_setup
    if _did_setup:
        return
    _did_setup = True
    action = QAction("Grok Tutor report", mw)
    action.setCheckable(True)
    qconnect(action.triggered, _toggle)
    mw.form.menuTools.addAction(action)
    _action = action

    if os.environ.get("GROK_ANKI_BEAT2_AUTO") == "1":
        from aqt import gui_hooks

        def _auto_open() -> None:
            dock = _ensure_dock()
            dock.setVisible(True)
            _sync_action(True)
            refresh()

        gui_hooks.main_window_did_init.append(_auto_open)
