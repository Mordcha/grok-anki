"""Shared dock min-width, side, and title-bar Close/Float tooltips."""

from __future__ import annotations

from aqt import mw
from aqt.qt import (
    QAbstractButton,
    QColor,
    QDockWidget,
    QEvent,
    QIcon,
    QLineF,
    QObject,
    QPainter,
    QPen,
    QPixmap,
    QPushButton,
    QRectF,
    QSize,
    QStyle,
    QStyleOptionButton,
    Qt,
    QTabWidget,
    QTimer,
    QWidget,
    qconnect,
)

from .chrome import (
    DOCK_MIN_WIDTH,
    NAV_BUTTON_QSS,
    NAV_ICON_COLOR,
    NAV_ICON_DISABLED,
    TIP_NAV_BACK,
    TIP_NAV_FORWARD,
    TITLE_CLOSE_BG,
    TITLE_CLOSE_BORDER,
    TITLE_CLOSE_ICON,
    TITLE_FLOAT_BG,
    TITLE_FLOAT_BORDER,
    TITLE_FLOAT_ICON,
    cross_lines,
    dock_button_tooltip,
    nav_arrow_lines,
    title_button_extent,
    title_button_qss,
    window_glyph_lines,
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


def _glyph_icon(
    lines: tuple[tuple[float, float, float, float], ...],
    color: str,
    side: int,
    *,
    bg: str = "",
    border: str = "",
) -> QIcon:
    """Square icon. Strokes are already centered in the square."""
    side = max(1, int(side))
    pm = QPixmap(side, side)
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    try:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        if bg:
            painter.setPen(QPen(QColor(border or bg)))
            painter.setBrush(QColor(bg))
            painter.drawRoundedRect(QRectF(0.5, 0.5, side - 1.0, side - 1.0), 3, 3)
        pen = QPen(QColor(color))
        pen.setWidthF(max(1.25, side / 8.0))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for x1, y1, x2, y2 in lines:
            painter.drawLine(QLineF(x1, y1, x2, y2))
    finally:
        painter.end()
    icon = QIcon()
    icon.addPixmap(pm)
    return icon


class _NavButton(QPushButton):
    """Back/forward. The arrow is painted in the middle of the button, not as a text glyph.

    A 16px "←" with horizontal padding sat on the font baseline and clipped
    inside the height pinned to the Grok button.
    """

    def __init__(self, direction: str, parent: QWidget) -> None:
        super().__init__("", parent)
        self._direction = direction

    def _glyph_side(self) -> int:
        room = min(self.width(), self.height()) - 8
        if room < 10:
            room = min(self.width(), self.height()) - 4
        if room < 8:
            return max(0, min(self.width(), self.height()))
        return int(min(14, room))

    def paintEvent(self, event) -> None:  # noqa: ANN001
        del event
        opt = QStyleOptionButton()
        self.initStyleOption(opt)
        opt.text = ""
        opt.icon = QIcon()
        painter = QPainter(self)
        try:
            self.style().drawControl(
                QStyle.ControlElement.CE_PushButton, opt, painter, self
            )
            side = self._glyph_side()
            if side < 4:
                return
            color = NAV_ICON_DISABLED if not self.isEnabled() else NAV_ICON_COLOR
            icon = _glyph_icon(nav_arrow_lines(self._direction, side), color, side)
            x = int(round((self.width() - side) / 2.0))
            y = int(round((self.height() - side) / 2.0))
            icon.paint(painter, x, y, side, side)
        finally:
            painter.end()


def _title_kind(object_name: str) -> str:
    n = (object_name or "").lower()
    if "close" in n:
        return "close"
    if "float" in n:
        return "float"
    return ""


def _style_title_button(btn: QAbstractButton, kind: str) -> None:
    """Restyle Close / Undock in place. Size stays at the button's current side.

    A larger fixed size would stretch the dock title row. The colored face is
    the icon itself, so it stays visible if the style ignores the stylesheet.
    """
    locked = btn.property("_grok_title_side")
    try:
        side = int(locked) if locked else 0
    except (TypeError, ValueError):
        side = 0
    if side <= 0:
        try:
            hint = btn.sizeHint()
            raw = hint.height() if hint.height() > 0 else hint.width()
        except Exception:
            raw = 0
        side = title_button_extent(raw)
        if side > 0:
            btn.setFixedSize(side, side)
            btn.setProperty("_grok_title_side", side)
    qss = title_button_qss(kind)
    if qss:
        btn.setStyleSheet(qss)
    if side <= 0:
        return
    glyph = max(8, side - 4)
    if kind == "close":
        icon = _glyph_icon(
            cross_lines(glyph),
            TITLE_CLOSE_ICON,
            glyph,
            bg=TITLE_CLOSE_BG,
            border=TITLE_CLOSE_BORDER,
        )
    else:
        icon = _glyph_icon(
            window_glyph_lines(glyph),
            TITLE_FLOAT_ICON,
            glyph,
            bg=TITLE_FLOAT_BG,
            border=TITLE_FLOAT_BORDER,
        )
    btn.setIcon(icon)
    btn.setIconSize(QSize(glyph, glyph))


def annotate_titlebar_buttons(dock: QDockWidget) -> int:
    """Tooltips plus Close / Undock styling. Returns how many buttons were touched."""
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
        kind = _title_kind(name)
        if not tip or not kind:
            continue
        try:
            btn.setToolTip(tip)
            _style_title_button(btn, kind)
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
    try:
        dock.topLevelChanged.connect(
            lambda _floating=False, d=dock: annotate_titlebar_buttons(d)
        )
    except Exception:
        pass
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
    """Grey ← → painted in the center of the button. Disabled when history is empty."""
    back = _NavButton("left", parent)
    back.setObjectName("grok_anki_nav_back")
    back.setToolTip(TIP_NAV_BACK)
    back.setAccessibleName(TIP_NAV_BACK)
    back.setFlat(False)
    back.setEnabled(False)
    try:
        back.setMinimumSize(22, 0)
    except Exception:
        pass
    fwd = _NavButton("right", parent)
    fwd.setObjectName("grok_anki_nav_forward")
    fwd.setToolTip(TIP_NAV_FORWARD)
    fwd.setAccessibleName(TIP_NAV_FORWARD)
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
