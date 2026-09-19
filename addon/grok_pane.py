# Spike 1 shell: toggleable QWebEngineView loading https://grok.com.
# Isolated so a WebEngine failure cannot block the local report.
# Persistent QWebEngineProfile under Anki data / grok_anki_web (do not regress).

from __future__ import annotations

from pathlib import Path

from aqt import mw
from aqt.qt import (
    QAction,
    QDockWidget,
    QHBoxLayout,
    QUrl,
    QVBoxLayout,
    QWidget,
    qconnect,
)
from aqt.utils import tooltip

from .chrome import (
    BTN_PUT_BACK,
    GROK_DOCK_TITLE,
    MENU_GROK_PANE,
    TIP_GROK_PANE_ACTION,
    TIP_PUT_BACK,
)
from .dock_chrome import apply_narrow_policy, current_side, qt_area, register_dock
from .put_back import make_put_back_button
from .tutor_menu import add_tutor_action
from .web_profile import grok_web_storage_path

GROK_URL = "https://grok.com"
BLOCK = (
    "Spike 1 hard-block: QWebEngineView unavailable. "
    "Cannot frame grok.com. See out/spike1-qwebengine.md."
)

try:
    from aqt.qt import QWebEngineView
except ImportError:
    QWebEngineView = None

if QWebEngineView is not None:
    class _NarrowWeb(QWebEngineView):
        def minimumSizeHint(self):
            from aqt.qt import QSize

            return QSize(0, 0)

        def sizeHint(self):
            from aqt.qt import QSize

            try:
                h = super().sizeHint().height()
            except Exception:
                h = 200
            return QSize(0, h)
else:  # pragma: no cover
    _NarrowWeb = None

try:
    from aqt.qt import QWebEnginePage, QWebEngineProfile
except ImportError:
    QWebEnginePage = None
    QWebEngineProfile = None

_dock: QDockWidget | None = None
_view = None
_profile = None
_page = None
_action: QAction | None = None
_did_setup = False


def _hud(msg: str) -> None:
    tooltip(msg, period=8000)


def _sync_action(visible: bool) -> None:
    if _action is not None:
        _action.setChecked(visible)


def _anki_base() -> Path | None:
    pm = getattr(mw, "pm", None)
    base = getattr(pm, "base", None)
    if not base:
        return None
    return Path(base)


def _force_persistent_cookies(profile) -> None:
    try:
        policy = QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies
        profile.setPersistentCookiesPolicy(policy)
        return
    except Exception:
        pass
    try:
        profile.setPersistentCookiesPolicy(
            QWebEngineProfile.ForcePersistentCookies  # type: ignore[attr-defined]
        )
    except Exception:
        pass


def _make_view():
    """QWebEngineView with a named persistent profile. Cookies stay in-tree."""
    global _profile, _page
    view = _NarrowWeb(mw) if _NarrowWeb is not None else QWebEngineView(mw)
    apply_narrow_policy(view, ignored=True)
    try:
        storage = grok_web_storage_path(_anki_base())
        storage.mkdir(parents=True, exist_ok=True)
        if QWebEngineProfile is None or QWebEnginePage is None:
            view.setUrl(QUrl(GROK_URL))
            return view
        profile = QWebEngineProfile("grok_anki", mw)
        profile.setPersistentStoragePath(str(storage))
        try:
            profile.setCachePath(str(storage / "cache"))
        except Exception:
            pass
        _force_persistent_cookies(profile)
        page = QWebEnginePage(profile, view)
        view.setPage(page)
        _profile = profile
        _page = page
    except Exception:
        pass
    view.setUrl(QUrl(GROK_URL))
    return view


def _ensure_dock() -> QDockWidget | None:
    global _dock, _view
    if _dock is not None:
        return _dock
    if QWebEngineView is None:
        _hud(BLOCK)
        return None
    try:
        view = _make_view()
        body = QWidget(mw)
        apply_narrow_policy(body, ignored=True)
        layout = QVBoxLayout(body)
        layout.setContentsMargins(0, 0, 0, 0)
        try:
            from aqt.qt import QLayout

            layout.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
        except Exception:
            pass
        dock = QDockWidget(GROK_DOCK_TITLE, mw)
        dock.setObjectName("grok_anki_spike1")
        bar_w = QWidget(body)
        bar = QHBoxLayout(bar_w)
        bar.setContentsMargins(4, 4, 4, 0)
        bar.addStretch(1)
        put_back = make_put_back_button(dock, bar_w, "grok_anki_grok_put_back")
        bar.addWidget(put_back)
        bar_w.setVisible(bool(dock.isFloating()))
        qconnect(dock.topLevelChanged, bar_w.setVisible)
        layout.addWidget(bar_w)
        layout.addWidget(view)
        dock.setWidget(body)
        mw.addDockWidget(qt_area(current_side()), dock)
        register_dock(dock)
        qconnect(dock.visibilityChanged, _sync_action)
        _view = view
        _dock = dock
        return dock
    except Exception as e:
        _hud(f"{BLOCK} ({type(e).__name__}: {e})")
        return None


def load_url(url: str) -> bool:
    """Show the Grok pane and navigate. False if WebEngine is unavailable."""
    dock = _ensure_dock()
    if dock is None or _view is None:
        return False
    if not hasattr(_view, "setUrl"):
        return False
    try:
        _view.setUrl(QUrl(url))
    except Exception:
        return False
    dock.setVisible(True)
    try:
        dock.raise_()
    except Exception:
        pass
    _sync_action(True)
    return True


def focus_pane() -> bool:
    """Show and focus the embed pane. False if WebEngine is unavailable."""
    dock = _ensure_dock()
    if dock is None:
        return False
    dock.setVisible(True)
    try:
        dock.raise_()
        dock.activateWindow()
    except Exception:
        pass
    if _view is not None:
        try:
            _view.setFocus()
        except Exception:
            pass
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
    action = QAction(MENU_GROK_PANE, mw)
    action.setCheckable(True)
    action.setToolTip(TIP_GROK_PANE_ACTION)
    qconnect(action.triggered, _toggle)
    add_tutor_action(action, MENU_GROK_PANE)
    _action = action

    import os

    if (
        os.environ.get("GROK_ANKI_SPIKE1_AUTO") == "1"
        or os.environ.get("GROK_ANKI_BEAT7_AUTO") == "1"
        or os.environ.get("GROK_ANKI_BEAT8_AUTO") == "1"
        or os.environ.get("GROK_ANKI_BEAT9_AUTO") == "1"
        or os.environ.get("GROK_ANKI_BEAT9B_AUTO") == "1"
        or os.environ.get("GROK_ANKI_BEAT10_AUTO") == "1"
        or os.environ.get("GROK_ANKI_BEAT11_AUTO") == "1"
    ):
        from aqt import gui_hooks

        def _auto_open() -> None:
            dock = _ensure_dock()
            if dock is not None:
                dock.setVisible(True)
                _sync_action(True)
            dump = (
                os.environ.get("GROK_ANKI_BEAT11_WEB_DUMP")
                or os.environ.get("GROK_ANKI_BEAT10_WEB_DUMP")
                or os.environ.get("GROK_ANKI_BEAT9B_WEB_DUMP")
                or os.environ.get("GROK_ANKI_BEAT9_WEB_DUMP")
                or os.environ.get("GROK_ANKI_BEAT8_WEB_DUMP")
                or os.environ.get("GROK_ANKI_BEAT7_WEB_DUMP")
            )
            if dump:
                try:
                    Path(dump).write_text(
                        f"web_profile={grok_web_storage_path(_anki_base())}\n"
                        f"put_back={BTN_PUT_BACK}\n"
                        f"put_back_tip={TIP_PUT_BACK}\n",
                        encoding="utf-8",
                    )
                except OSError:
                    pass

        gui_hooks.main_window_did_init.append(_auto_open)
