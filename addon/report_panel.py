# Local Qt report dock. Open in Grok.com is a separate path (embed / URL / clipboard).

from __future__ import annotations

import os
from pathlib import Path

from aqt import mw
from aqt.qt import (
    QAction,
    QDockWidget,
    QHBoxLayout,
    QPushButton,
    Qt,
    QTextEdit,
    QVBoxLayout,
    QWidget,
    qconnect,
)
from aqt.utils import tooltip

from .export_report import default_export_dir, export_report
from .local_agg import AnkiColSource, build_report, format_report
from .open_grok import OpenResult, open_sanitized
from .queries import sample_queries
from .sanitizer import build_prompt

_dock: QDockWidget | None = None
_text: QTextEdit | None = None
_action: QAction | None = None
_did_setup = False


def _sync_action(visible: bool) -> None:
    if _action is not None:
        _action.setChecked(visible)


def _current_report():
    col = getattr(mw, "col", None)
    if col is None:
        return None
    return build_report(AnkiColSource(col), sample_queries())


def _anki_base() -> Path | None:
    pm = getattr(mw, "pm", None)
    base = getattr(pm, "base", None)
    if not base:
        return None
    return Path(base)


def _dump_beat3(result: OpenResult) -> None:
    dump = os.environ.get("GROK_ANKI_BEAT3_DUMP")
    if not dump:
        return
    body = f"path={result.path}\nurl={result.url}\n---\n{result.prompt}"
    if not body.endswith("\n"):
        body += "\n"
    try:
        Path(dump).write_text(body, encoding="utf-8")
    except OSError:
        pass


def refresh() -> None:
    if _text is None:
        return
    col = getattr(mw, "col", None)
    if col is None:
        _text.setPlainText("Grok Tutor report\n\nNo collection open.\n")
        return
    try:
        report = _current_report()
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


def export_current() -> None:
    """Write quiet report md+json to default dir. No QFileDialog (AUTO or click)."""
    col = getattr(mw, "col", None)
    if col is None:
        tooltip("No collection open.", period=4000)
        return
    try:
        report = _current_report()
        dest = default_export_dir(anki_base=_anki_base())
        result = export_report(report, dest)
    except Exception as e:
        tooltip(f"Export failed: {type(e).__name__}", period=5000)
        return
    if _text is not None:
        try:
            _text.setPlainText(format_report(report))
        except Exception:
            pass
    tooltip(f"Saved report: {result.markdown_path}", period=6000)


def open_in_grok() -> None:
    col = getattr(mw, "col", None)
    if col is None:
        tooltip("No collection open.", period=4000)
        return
    try:
        report = _current_report()
        prompt = build_prompt(report)
        result = open_sanitized(prompt)
    except Exception as e:
        tooltip(f"Open in Grok.com failed: {type(e).__name__}", period=5000)
        dump = os.environ.get("GROK_ANKI_BEAT3_DUMP")
        if dump:
            try:
                Path(dump).write_text(
                    f"path=ERROR\nerror={type(e).__name__}: {e}\n", encoding="utf-8"
                )
            except OSError:
                pass
        return
    if _text is not None:
        try:
            _text.setPlainText(format_report(report))
        except Exception:
            pass
    _dump_beat3(result)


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
    row = QHBoxLayout()
    btn = QPushButton("Refresh", body)
    qconnect(btn.clicked, lambda _=False: refresh())
    open_btn = QPushButton("Open in Grok.com", body)
    open_btn.setObjectName("grok_anki_open_grok")
    qconnect(open_btn.clicked, lambda _=False: open_in_grok())
    export_btn = QPushButton("Export", body)
    export_btn.setObjectName("grok_anki_export")
    qconnect(export_btn.clicked, lambda _=False: export_current())
    row.addWidget(btn)
    row.addWidget(open_btn)
    row.addWidget(export_btn)
    row.addStretch(1)
    text = QTextEdit(body)
    text.setReadOnly(True)
    text.setObjectName("grok_anki_report_text")
    layout.addLayout(row)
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

    auto_report = os.environ.get("GROK_ANKI_BEAT2_AUTO") == "1"
    auto_grok = os.environ.get("GROK_ANKI_BEAT3_AUTO") == "1"
    auto_beat4 = os.environ.get("GROK_ANKI_BEAT4_AUTO") == "1"
    auto_beat5 = os.environ.get("GROK_ANKI_BEAT5_AUTO") == "1"
    if auto_report or auto_grok or auto_beat4 or auto_beat5:
        from aqt import gui_hooks

        def _auto_open() -> None:
            dock = _ensure_dock()
            dock.setVisible(True)
            _sync_action(True)
            refresh()
            if auto_grok:
                open_in_grok()
            if auto_beat5:
                export_current()

        gui_hooks.main_window_did_init.append(_auto_open)
