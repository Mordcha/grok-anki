# Spike 1 shell: toggleable QWebEngineView loading https://grok.com.
# Isolated so a WebEngine failure cannot block the local report.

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
_did_setup = False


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


def load_url(url: str) -> bool:
    """Show the Grok pane and navigate. False if WebEngine is unavailable."""
    dock = _ensure_dock()
    if dock is None:
        return False
    view = dock.widget()
    if view is None or not hasattr(view, "setUrl"):
        return False
    try:
        view.setUrl(QUrl(url))
    except Exception:
        return False
    dock.setVisible(True)
    _sync_action(True)
    return True


def _toggle(checked: bool) -> None:
    dock = _ensure_dock()
    if dock is None:
        _sync_action(False)
        return
    dock.setVisible(checked)


def setup() -> None:
    global _action, _did_setup
    if _did_setup:
        return
    _did_setup = True
    action = QAction("Grok pane", mw)
    action.setCheckable(True)
    qconnect(action.triggered, _toggle)
    mw.form.menuTools.addAction(action)
    _action = action

    import os

    if os.environ.get("GROK_ANKI_SPIKE1_AUTO") == "1":
        from aqt import gui_hooks

        def _auto_open() -> None:
            dock = _ensure_dock()
            if dock is not None:
                dock.setVisible(True)
                _sync_action(True)

        gui_hooks.main_window_did_init.append(_auto_open)
