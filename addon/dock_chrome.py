"""Shared dock min-width, side, and title-bar Close/Float tooltips."""

from __future__ import annotations

from aqt import mw
from aqt.qt import QAbstractButton, QDockWidget, QEvent, QObject, Qt, QTimer

from .chrome import DOCK_MIN_WIDTH, dock_button_tooltip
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


def current_side() -> str:
    return _side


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


def configure_dock(dock: QDockWidget) -> None:
    """Closable + floatable + movable; narrow min width; title-bar tooltips."""
    try:
        dock.setMinimumWidth(DOCK_MIN_WIDTH)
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
    try:
        QTimer.singleShot(0, lambda d=dock: annotate_titlebar_buttons(d))
    except Exception:
        pass


def register_dock(dock: QDockWidget) -> None:
    if dock not in _docks:
        _docks.append(dock)
    configure_dock(dock)
    apply_side_to_dock(dock, _side)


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
        mw.addDockWidget(area, dock)
    except Exception:
        return
    try:
        if not floating:
            dock.setFloating(False)
        dock.setVisible(vis)
    except Exception:
        pass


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
        save_prefs(base, {"dock_side": _side})
    for dock in list(_docks):
        apply_side_to_dock(dock, _side)
    try:
        from . import tutor_menu

        tutor_menu.sync_side_actions(_side)
    except Exception:
        pass
    return _side
