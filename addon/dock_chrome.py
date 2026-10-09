"""Shared dock min-width, side, and title-bar Close/Float tooltips."""

from __future__ import annotations

from aqt import mw
from aqt.qt import (
    QAbstractButton,
    QDockWidget,
    QEvent,
    QObject,
    QPushButton,
    Qt,
    QTabWidget,
    QTimer,
    QWidget,
    qconnect,
)

from .chrome import (
    BTN_NAV_BACK,
    BTN_NAV_FORWARD,
    DOCK_MIN_WIDTH,
    NAV_BUTTON_QSS,
    TIP_NAV_BACK,
    TIP_NAV_FORWARD,
    dock_button_tooltip,
)
from .nav_history import HISTORY
from .panel_state import (
    GROK_DOCK,
    REPORT_DOCK,
    is_user_closed,
    mark_user_closed,
)
from .prefs import (
    DEFAULT_SIDE,
    SIDE_LEFT,
    anki_base_from_mw,
    load_prefs,
    normalize_side,
    save_prefs,
)

_docks: list[QDockWidget] = []
_filters: list[QObject] = []
_side: str = DEFAULT_SIDE
_nav_pairs: list[tuple[QPushButton, QPushButton]] = []


def current_side() -> str:
    return _side


def all_docks() -> list[QDockWidget]:
    return list(_docks)


def apply_narrow_policy(widget, *, ignored: bool = False) -> None:
    """Let a child shrink so the dock can actually reach DOCK_MIN_WIDTH.

    Qt uses minimumSizeHint (often huge for QTextBrowser / QWebEngineView /
    button rows). Preferred/Ignored + min width 0 stops that from flooring
    the dock at several hundred pixels.
    """
    try:
        widget.setMinimumWidth(0)
    except Exception:
        pass
    try:
        from aqt.qt import QSizePolicy

        pol = widget.sizePolicy()
        h = QSizePolicy.Policy.Ignored if ignored else QSizePolicy.Policy.Preferred
        widget.setSizePolicy(h, pol.verticalPolicy())
    except Exception:
        pass


def qt_area(side: str) -> Qt.DockWidgetArea:
    if normalize_side(side) == SIDE_LEFT:
        return Qt.DockWidgetArea.LeftDockWidgetArea
    return Qt.DockWidgetArea.RightDockWidgetArea


def annotate_titlebar_buttons(dock: QDockWidget) -> int:
    """setToolTip on Qt dock title-bar buttons. Returns how many were labeled."""
    n = 0
    try:
        buttons = dock.findChildren(QAbstractButton)
    except Exception:
        return 0
    for btn in buttons:
        name = ""
        try:
            name = btn.objectName() or ""
        except Exception:
            continue
        tip = dock_button_tooltip(name)
        if not tip:
            continue
        try:
            btn.setToolTip(tip)
            n += 1
        except Exception:
            pass
    return n


class _TitleTipFilter(QObject):
    def __init__(self, dock: QDockWidget) -> None:
        super().__init__(dock)
        self._dock = dock

    def eventFilter(self, obj, event) -> bool:  # noqa: ANN001
        try:
            et = event.type()
        except Exception:
            return False
        interesting = {QEvent.Type.Show, QEvent.Type.ChildAdded}
        for name in ("Polish", "PolishRequest"):
            val = getattr(QEvent.Type, name, None)
            if val is not None:
                interesting.add(val)
        if et in interesting:
            annotate_titlebar_buttons(self._dock)
        return False


class _UserCloseTracker(QObject):
    """Beat 13f: a Close event on a dock = the user hit its title-bar close button.

    Programmatic setVisible(False)/hide() does not send Close, so this only
    records real user closes. Never swallows the event.
    """

    def __init__(self, dock: QDockWidget) -> None:
        super().__init__(dock)
        self._dock = dock

    def eventFilter(self, obj, event) -> bool:  # noqa: ANN001
        try:
            if obj is self._dock and event.type() == QEvent.Type.Close:
                mark_user_closed(self._dock.objectName())
        except Exception:
            pass
        return False


def install_close_tracker(dock: QDockWidget) -> None:
    filt = _UserCloseTracker(dock)
    dock.installEventFilter(filt)
    _filters.append(filt)


def configure_dock(dock: QDockWidget) -> None:
    """Closable + floatable + movable; narrow min width; title-bar tooltips."""
    try:
        dock.setMinimumWidth(DOCK_MIN_WIDTH)
    except Exception:
        pass
    try:
        inner = dock.widget()
        if inner is not None:
            apply_narrow_policy(inner, ignored=True)
    except Exception:
        pass
    try:
        dock.setAllowedAreas(
            Qt.DockWidgetArea.LeftDockWidgetArea
            | Qt.DockWidgetArea.RightDockWidgetArea
        )
    except Exception:
        pass
    try:
        feats = (
            QDockWidget.DockWidgetFeature.DockWidgetClosable
            | QDockWidget.DockWidgetFeature.DockWidgetFloatable
            | QDockWidget.DockWidgetFeature.DockWidgetMovable
        )
        dock.setFeatures(feats)
    except Exception:
        pass
    annotate_titlebar_buttons(dock)
    filt = _TitleTipFilter(dock)
    dock.installEventFilter(filt)
    _filters.append(filt)
    install_close_tracker(dock)
    try:
        QTimer.singleShot(0, lambda d=dock: annotate_titlebar_buttons(d))
    except Exception:
        pass


def register_dock(dock: QDockWidget) -> None:
    if dock not in _docks:
        _docks.append(dock)
    configure_dock(dock)
    apply_side_to_dock(dock, _side)
    tabify_tutor_docks()


def apply_side_to_dock(dock: QDockWidget, side: str) -> None:
    area = qt_area(side)
    vis = True
    floating = False
    try:
        vis = bool(dock.isVisible())
        floating = bool(dock.isFloating())
    except Exception:
        pass
    try:
        if is_user_closed(dock.objectName()):
            vis = False  # Beat 13f: moving sides never reopens a user-closed dock.
    except Exception:
        pass
    try:
        mw.addDockWidget(area, dock)
    except Exception:
        return
    try:
        if not floating:
            dock.setFloating(False)
        dock.setVisible(vis)
    except Exception:
        pass
    tabify_tutor_docks()


def tabify_tutor_docks() -> None:
    """Report | Grok tabs at TOP of the same dock area. Profiles stay split."""
    report = grok = None
    for dock in list(_docks):
        try:
            name = dock.objectName() or ""
        except Exception:
            continue
        if name == "grok_anki_report":
            report = dock
        elif name == "grok_anki_spike1":
            grok = dock
    if report is None or grok is None:
        return
    try:
        mw.tabifyDockWidget(report, grok)
    except Exception:
        pass
    try:
        mw.setTabPosition(qt_area(_side), QTabWidget.TabPosition.North)
    except Exception:
        try:
            mw.setTabPosition(qt_area(_side), QTabWidget.North)  # type: ignore[attr-defined]
        except Exception:
            pass


def raise_report_dock() -> None:
    """Show + raise Report. No-op while user-closed (callers that are explicit
    user opens clear the flag with mark_user_opened first)."""
    if is_user_closed(REPORT_DOCK):
        return
    for dock in list(_docks):
        try:
            if dock.objectName() == REPORT_DOCK:
                dock.setVisible(True)
                dock.raise_()
                return
        except Exception:
            pass


def raise_grok_dock() -> None:
    """Show + raise the Grok pane. No-op while user-closed (see raise_report_dock)."""
    if is_user_closed(GROK_DOCK):
        return
    for dock in list(_docks):
        try:
            if dock.objectName() == GROK_DOCK:
                dock.setVisible(True)
                dock.raise_()
                return
        except Exception:
            pass


def enlarge_grok_stack() -> None:
    """Widen the tab stack (~40% of the main window). Do not float."""
    grok = None
    for dock in list(_docks):
        try:
            if dock.objectName() == "grok_anki_spike1":
                grok = dock
                break
        except Exception:
            pass
    if grok is None:
        return
    try:
        current = int(grok.width() or 0)
        target = max(current, int(mw.width() * 0.40))
        mw.resizeDocks([grok], [target], Qt.Orientation.Horizontal)
    except Exception:
        pass


def sync_nav_buttons() -> None:
    back_on = HISTORY.can_back()
    fwd_on = HISTORY.can_forward()
    for back, fwd in list(_nav_pairs):
        try:
            back.setEnabled(back_on)
        except Exception:
            pass
        try:
            fwd.setEnabled(fwd_on)
        except Exception:
            pass


def make_nav_buttons(parent: QWidget, on_back, on_forward) -> tuple[QPushButton, QPushButton]:
    """Subtle grey ← →. Disabled when that side of history is empty."""
    back = QPushButton(BTN_NAV_BACK, parent)
    back.setObjectName("grok_anki_nav_back")
    back.setToolTip(TIP_NAV_BACK)
    back.setFlat(False)
    back.setEnabled(False)
    try:
        back.setMinimumSize(22, 0)
    except Exception:
        pass
    fwd = QPushButton(BTN_NAV_FORWARD, parent)
    fwd.setObjectName("grok_anki_nav_forward")
    fwd.setToolTip(TIP_NAV_FORWARD)
    fwd.setFlat(False)
    fwd.setEnabled(False)
    try:
        fwd.setMinimumSize(22, 0)
    except Exception:
        pass
    try:
        back.setStyleSheet(NAV_BUTTON_QSS)
        fwd.setStyleSheet(NAV_BUTTON_QSS)
    except Exception:
        pass
    qconnect(back.clicked, lambda _=False: on_back())
    qconnect(fwd.clicked, lambda _=False: on_forward())
    _nav_pairs.append((back, fwd))
    sync_nav_buttons()
    return back, fwd


def load_side_from_disk() -> str:
    global _side
    base = anki_base_from_mw(mw)
    _side = load_prefs(base).get("dock_side", DEFAULT_SIDE)
    _side = normalize_side(_side)
    return _side


def set_global_dock_side(side: str) -> str:
    """Persist Left/Right and move registered docks. Default right."""
    global _side
    _side = normalize_side(side)
    base = anki_base_from_mw(mw)
    if base is not None:
        # Merge — do not clobber last_export_dir.
        save_prefs(base, {"dock_side": _side})
    for dock in list(_docks):
        apply_side_to_dock(dock, _side)
    try:
        from . import tutor_menu

        tutor_menu.sync_side_actions(_side)
    except Exception:
        pass
    return _side
