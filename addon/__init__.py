# Spike 1 only: toggleable QWebEngineView loading https://grok.com.
# No aggregator, sanitizer, report, AnkiConnect, or collection IO.

from __future__ import annotations

from aqt import mw
from aqt.qt import QAction, QDockWidget, Qt, QUrl, qconnect
from aqt.utils import tooltip

GROK_URL = "https://grok.com"
BLOCK = (
    "Spike 1 hard-block: QWebEngineView unavailable. "
    "Cannot frame grok.com. See out/spike1-qwebengine.md."
)

try:
    from aqt.qt import QWebEngineView
except ImportError:
    QWebEngineView = None

_dock: QDockWidget | None = None
_action: QAction | None = None


def _hud(msg: str) -> None:
    tooltip(msg, period=8000)


def _sync_action(visible: bool) -> None:
    if _action is not None:
        _action.setChecked(visible)


def _ensure_dock() -> QDockWidget | None:
    global _dock
    if _dock is not None:
        return _dock
    if QWebEngineView is None:
        _hud(BLOCK)
        return None
    try:
        view = QWebEngineView(mw)
        view.setUrl(QUrl(GROK_URL))
        dock = QDockWidget("Grok", mw)
        dock.setObjectName("grok_anki_spike1")
        dock.setAllowedAreas(
            Qt.DockWidgetArea.LeftDockWidgetArea
            | Qt.DockWidgetArea.RightDockWidgetArea
        )
        dock.setMinimumWidth(360)
        dock.setWidget(view)
        mw.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)
        qconnect(dock.visibilityChanged, _sync_action)
        _dock = dock
        return dock
    except Exception as e:
        _hud(f"{BLOCK} ({type(e).__name__}: {e})")
        return None


def _toggle(checked: bool) -> None:
    dock = _ensure_dock()
    if dock is None:
        _sync_action(False)
        return
    dock.setVisible(checked)


def _setup() -> None:
    global _action
    action = QAction("Grok pane (Spike 1)", mw)
    action.setCheckable(True)
    qconnect(action.triggered, _toggle)
    mw.form.menuTools.addAction(action)
    _action = action


_setup()

# Prove harness only: auto-open dock when GROK_ANKI_SPIKE1_AUTO=1.
# Not for normal use. Documents live QWebEngineView paint without menu click.
import os
if os.environ.get("GROK_ANKI_SPIKE1_AUTO") == "1":
    from aqt import gui_hooks

    def _auto_open() -> None:
        dock = _ensure_dock()
        if dock is not None:
            dock.setVisible(True)
            _sync_action(True)

    gui_hooks.main_window_did_init.append(_auto_open)
