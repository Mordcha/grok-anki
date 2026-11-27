"""Button labels, hover tooltips, menubar spec. Qt-free so unit tests can smoke them."""

from __future__ import annotations

import math

HUMAN_VERSION = "0.14.11-beat13l"

# Narrow enough that the user can drag the dock to ≤ ~25% of the main window.
# Beat 8 was 200; owner rejected that as still too wide. Inner widgets must
# also reflow (see dock_chrome.apply_narrow_policy) or Qt will ignore this.
DOCK_MIN_WIDTH = 128

# Beat 13g: open width (resizeDocks) — NOT a minimum; the user can still drag
# down to DOCK_MIN_WIDTH. Measured offscreen (Anki 26.9.3 / PyQt6 6.11):
#   report HTML (report.css 13g) fits with no h-scroll from a 140px viewport;
#   primary button row (Export | This deck | Collection | Lesson) needs 302px
#   + 12px layout margins = 314px; title row 244 + 12 = 256px.
# Floor = 314 + 8px scrollbar + slack. Runtime also measures the live toolbar
# sizeHint and the page's scrollWidth and takes the max, capped at 50% of mw.
REPORT_HTML_FIT_WIDTH = 140
REPORT_TOOLBAR_FIT_WIDTH = 314
REPORT_OPEN_WIDTH_FLOOR = 340
REPORT_OPEN_MAX_FRACTION = 0.5


def report_open_width(
    mw_width: int,
    *,
    toolbar_need: int = 0,
    content_need: int = 0,
    floor: int = REPORT_OPEN_WIDTH_FLOOR,
    max_fraction: float = REPORT_OPEN_MAX_FRACTION,
    min_width: int = DOCK_MIN_WIDTH,
) -> int:
    """Dock width on open: widest need, capped at `max_fraction` of the main window."""
    need = max(int(floor or 0), int(toolbar_need or 0), int(content_need or 0))
    try:
        mw_w = int(mw_width or 0)
    except (TypeError, ValueError):
        mw_w = 0
    if mw_w > 0:
        need = min(need, int(mw_w * max_fraction))
    return max(int(min_width), need)


# Report text is fixed CSS px (body 13px, captions 11px, Chart.js 11px).
# That is comfortable on a large ~110 PPI desktop and physically small on a
# laptop. OS DPI is already in devicePixelRatio; this is the extra factor on
# top of it. 1.0 keeps a large desktop as it is. Cap 1.40 so a dense laptop
# does not become a different UI.
READING_BASELINE_PPI = 110.0
READING_DESKTOP_DIAG_IN = 24.0
READING_LAPTOP_DIAG_IN = 13.0
READING_SIZE_BUMP = 0.22
READING_SCALE_MIN = 1.0
READING_SCALE_MAX = 1.40
READING_PPI_MIN = 70.0
READING_PPI_MAX = 400.0


def reading_scale(
    *,
    width_px: float,
    height_px: float,
    width_mm: float,
    height_mm: float,
    device_pixel_ratio: float = 1.0,
) -> float:
    """Extra zoom for the report panel. Unknown or absurd geometry returns 1.0.

    `width_px` / `height_px` are physical pixels. `device_pixel_ratio` is the
    OS scale already applied by Qt and Chromium, so it is divided out before
    comparing to a 110 PPI desktop. A panel under 24 inches also gets a small
    size bump (about +22% at 13 inches). Never shrinks, never above 1.40.
    """
    try:
        w_px = float(width_px)
        h_px = float(height_px)
        w_mm = float(width_mm)
        h_mm = float(height_mm)
        dpr = float(device_pixel_ratio)
    except (TypeError, ValueError):
        return READING_SCALE_MIN
    if w_px <= 1 or h_px <= 1 or w_mm <= 1 or h_mm <= 1:
        return READING_SCALE_MIN
    if not math.isfinite(w_px + h_px + w_mm + h_mm):
        return READING_SCALE_MIN
    if not math.isfinite(dpr) or dpr <= 0:
        dpr = 1.0
    diag_in = math.hypot(w_mm, h_mm) / 25.4
    if diag_in <= 0:
        return READING_SCALE_MIN
    ppi = math.hypot(w_px, h_px) / diag_in
    if ppi < READING_PPI_MIN or ppi > READING_PPI_MAX:
        return READING_SCALE_MIN
    css_ppi = ppi / dpr
    if diag_in >= READING_DESKTOP_DIAG_IN:
        size_boost = 1.0
    else:
        span = READING_DESKTOP_DIAG_IN - READING_LAPTOP_DIAG_IN
        t = (READING_DESKTOP_DIAG_IN - diag_in) / span
        if t < 0.0:
            t = 0.0
        elif t > 1.0:
            t = 1.0
        size_boost = 1.0 + READING_SIZE_BUMP * t
    if css_ppi > READING_BASELINE_PPI:
        density = css_ppi / READING_BASELINE_PPI
    else:
        density = 1.0
    scale = density * size_boost
    if scale < READING_SCALE_MIN:
        scale = READING_SCALE_MIN
    if scale > READING_SCALE_MAX:
        scale = READING_SCALE_MAX
    return round(scale, 2)


BTN_REFRESH = "Refresh"
TIP_REFRESH = (
    "Rebuild the report from the collection (deck overview or while this dock is open). "
    "Shows a quiet refresh time in the report, even if nothing changed."
)

BTN_GROK = "Grok"
TIP_GROK = (
    "Open or focus the Grok pane (embed) with the sanitized prompt. "
    "Does not open a system browser. Aggregates only — no card text."
)

BTN_LESSON = "Lesson"
TIP_LESSON = (
    "Study lesson for weak/watch cards in the current report (This deck or Collection). "
    "Copies sanitized fronts and opens grok.com — paste with Ctrl+V. Not a full dump."
)
# Back-compat alias; visible label is Grok (not "Open Grok").
BTN_OPEN_GROK = BTN_GROK
TIP_OPEN_GROK = TIP_GROK

BTN_EXPORT = "Export"
TIP_EXPORT = (
    "Save a PDF of the report with graphs, plus markdown/JSON sidecars, then open that folder. "
    "Includes a Lesson PDF when a lesson is in memory. Asks where to save each time."
)

BTN_COLLECTION = "Collection"
TIP_COLLECTION = (
    "Whole collection, scheduling aggregates only. Med:: schema groups when those tags "
    "exist; otherwise deck/subdeck path. Capped sample (not a Browser field dump)."
)
# Back-compat alias for older imports; the button text is Collection.
BTN_LIBRARY = BTN_COLLECTION
TIP_LIBRARY = TIP_COLLECTION

BTN_THIS_DECK = "This deck"
TIP_THIS_DECK = (
    'Current deck including subdecks (deck:"Name" / deck:"Name::*"). '
    "Breakdown by subdeck when children exist. Scheduling stats only."
)

BTN_PUT_BACK = "Put back"
TIP_PUT_BACK = "Re-attach this pane to the Anki window."

BTN_NAV_BACK = "←"
BTN_NAV_FORWARD = "→"
TIP_NAV_BACK = "Previous deck"
TIP_NAV_FORWARD = "Next deck"

DOCK_TITLE = "Report"
GROK_DOCK_TITLE = "Grok"
# Quiet courtesy line — kept for tests/back-compat; Beat 13 shows time in HTML.
STATUS_LINE_FMT = "Grok Tutor report · {time}"
REFRESH_LINE_FMT = "Refreshed {time}"
STATUS_FLASH_STYLESHEET = None

TIP_GROK_PANE_ACTION = "Show or hide the Grok pane (grok.com)."
TIP_REPORT_ACTION = "Show or hide the local Grok Tutor report."
TIP_THIS_DECK_ACTION = "Open the report for the currently selected deck (includes subdecks)."
TIP_DOCK_LEFT = "Dock the Grok Tutor report and Grok pane on the left."
TIP_DOCK_RIGHT = "Dock the Grok Tutor report and Grok pane on the right."
TIP_DOCK_CLOSE = "Close panel"
TIP_DOCK_FLOAT = "Undock"

TOOLS_MENU = "Grok Tutor"
# Qt menubar access key — underline G (owner: menubar-no-underline.png).
TOOLS_MENU_MNEMONIC = "&Grok Tutor"
MENU_COLLECTION = "Collection"
MENU_EXPORT = "Export"
MENU_LESSON = "Lesson"
MENU_REPORT = "Report"
MENU_GROK_PANE = "Grok pane"
MENU_THIS_DECK = "This deck"
MENU_DOCK_LEFT = "Dock left"
MENU_DOCK_RIGHT = "Dock right"
MENU_SEPARATOR = "---"
# Beat 13f: checkable, persisted as prefs `open_on_startup` (default True).
MENU_OPEN_ON_STARTUP = "Open panel on startup"
TIP_OPEN_ON_STARTUP = "Open the Grok Tutor report panel when Anki opens your profile."

# Top-level Anki menubar (after Help, AnKing pattern). Not under Tools.
# Checkable toggles first, horizontal divider, then alpha non-toggles.
CHECKABLE_MENU_ACTIONS: tuple[str, ...] = (
    MENU_REPORT,
    MENU_GROK_PANE,
    MENU_DOCK_LEFT,
    MENU_DOCK_RIGHT,
    MENU_OPEN_ON_STARTUP,
)
NONTOGGLE_MENU_ACTIONS: tuple[str, ...] = (
    MENU_COLLECTION,
    MENU_EXPORT,
    MENU_LESSON,
    MENU_THIS_DECK,
)
TOOLS_MENU_ACTIONS: tuple[str, ...] = (
    *CHECKABLE_MENU_ACTIONS,
    MENU_SEPARATOR,
    *NONTOGGLE_MENU_ACTIONS,
)

FORBIDDEN_TOOLS_TOP_LEVEL: tuple[str, ...] = (
    "Grok pane",
    "Grok Tutor report",
    "Grok Tutor: this deck",
)

# This deck + Collection fill (owner lock). Export / Lesson stay unfilled primary.
MODE_BUTTON_QSS = """
QPushButton#grok_anki_this_deck,
QPushButton#grok_anki_collection {
  background-color: #2d5a52;
  color: #e8e8e8;
  border: 1px solid rgba(232, 232, 232, 0.22);
  border-radius: 4px;
  padding: 4px 6px;
}
QPushButton#grok_anki_this_deck:checked,
QPushButton#grok_anki_collection:checked {
  border: 1px solid rgba(232, 232, 232, 0.40);
}
QPushButton#grok_anki_this_deck:hover,
QPushButton#grok_anki_collection:hover {
  background-color: #346860;
}
"""

# Arrows are painted as icons, centered in the button. No font-size and no
# horizontal padding: a 16px glyph plus 6px padding in a 22px button sat
# off-center and clipped.
NAV_ICON_COLOR = "#c0c0c0"
NAV_ICON_DISABLED = "#5a5a5a"
NAV_BUTTON_QSS = """
QPushButton#grok_anki_nav_back,
QPushButton#grok_anki_nav_forward {
  color: #c0c0c0;
  border: 1px solid #6a6a6a;
  border-radius: 6px;
  background: #3a3a3a;
  padding: 0px;
  margin: 0px;
  min-width: 22px;
  text-align: center;
}
QPushButton#grok_anki_nav_back:disabled,
QPushButton#grok_anki_nav_forward:disabled {
  color: #5a5a5a;
  border-color: #4a4a4a;
  background: #2c2c2c;
}
"""

# Close sits on the dark panel with the teal accent (#2d5a52). Dull crimson,
# not a bright red. Float matches the nav / toolbar buttons.
TITLE_CLOSE_BG = "#7a3a42"
TITLE_CLOSE_BG_HOVER = "#8d4952"
TITLE_CLOSE_BORDER = "#5e2e34"
TITLE_CLOSE_ICON = "#f3e4e4"
TITLE_FLOAT_BG = "#3a3a3a"
TITLE_FLOAT_BG_HOVER = "#4a4a4a"
TITLE_FLOAT_BORDER = "#6a6a6a"
TITLE_FLOAT_ICON = "#e8e8e8"

# The native QDockWidget strip (the "Report" label and the ~18px Undock/Close
# buttons) is removed. Qt still needs a title-bar widget tall enough to grab,
# or a floating dock cannot be dragged or dropped back. That widget is the
# toolbar row, not a second title line. 0 means no extra native strip.
NATIVE_TITLE_STRIP_PX = 0
REPORT_TITLEBAR_NAME = "grok_anki_report_titlebar"
# Report toolbar, left to right. The stretch sits between these two groups.
REPORT_ROW_LEFT: tuple[str, ...] = (
    "grok_anki_nav_back",
    "grok_anki_nav_forward",
    "grok_anki_open_grok",
    "grok_anki_refresh",
)
REPORT_ROW_RIGHT: tuple[str, ...] = (
    "grok_anki_put_back",
    "grok_anki_report_undock",
    "grok_anki_report_close",
)

TEXT_SCROLL_QSS = """
QScrollBar:vertical {
  width: 8px;
  background: #2c2c2c;
  margin: 0px;
}
QScrollBar::handle:vertical {
  background: #5a5a5a;
  min-height: 24px;
  border-radius: 4px;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
  height: 0px;
}
QScrollBar:horizontal {
  height: 8px;
  background: #2c2c2c;
  margin: 0px;
}
QScrollBar::handle:horizontal {
  background: #5a5a5a;
  min-width: 24px;
  border-radius: 4px;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
  width: 0px;
}
"""

# Prominent toolbar row (report dock). Lesson is mode-B sanitized fronts.
PRIMARY_BUTTONS: tuple[str, ...] = (
    BTN_EXPORT,
    BTN_THIS_DECK,
    BTN_COLLECTION,
    BTN_LESSON,
)
# Title / secondary row. Grok stays quieter research (aggregates-only embed).
# Refresh is small; Put back is floating-only.
SECONDARY_BUTTONS: tuple[str, ...] = (BTN_GROK, BTN_REFRESH, BTN_PUT_BACK)


def tools_menu_spec() -> dict[str, object]:
    return {
        "parent": "menubar",
        "submenu": TOOLS_MENU,
        "items": list(TOOLS_MENU_ACTIONS),
        "top_level_removed": list(FORBIDDEN_TOOLS_TOP_LEVEL),
    }


def ordered_insert_index(existing_names: list[str], new_name: str) -> int:
    """Where to insert `new_name` so TOOLS_MENU_ACTIONS order is kept."""
    order = {
        n: i for i, n in enumerate(TOOLS_MENU_ACTIONS) if n != MENU_SEPARATOR
    }
    target = order.get(new_name, len(TOOLS_MENU_ACTIONS))
    for i, name in enumerate(existing_names):
        if name == MENU_SEPARATOR:
            continue
        if order.get(name, 99) > target:
            return i
    return len(existing_names)


def chrome_button_size(nav_width: int, nav_height: int) -> tuple[int, int]:
    """Undock / Close match the back and forward buttons, width and height."""
    try:
        width = int(nav_width)
        height = int(nav_height)
    except (TypeError, ValueError):
        return (0, 0)
    if width <= 0 or height <= 0:
        return (0, 0)
    return (width, height)


def undock_next_floating(is_floating: bool) -> bool:
    """Float a docked Report. Pressing Undock again docks it (same as Put back)."""
    return not bool(is_floating)


def report_chrome_qss(kind: str) -> str:
    """Face for the Report toolbar Undock / Close buttons. Size comes from the nav buttons."""
    if kind == "close":
        bg, hover, border = TITLE_CLOSE_BG, TITLE_CLOSE_BG_HOVER, TITLE_CLOSE_BORDER
        name = "grok_anki_report_close"
    elif kind == "undock":
        bg, hover, border = TITLE_FLOAT_BG, TITLE_FLOAT_BG_HOVER, TITLE_FLOAT_BORDER
        name = "grok_anki_report_undock"
    else:
        return ""
    return (
        f"QPushButton#{name} {{"
        f"background-color: {bg};"
        f"border: 1px solid {border};"
        "border-radius: 6px;"
        "padding: 0px;"
        "margin: 0px;"
        "}"
        f"QPushButton#{name}:hover {{"
        f"background-color: {hover};"
        "}"
    )


def title_button_extent(size_hint_px: int) -> int:
    """Side length for Close / Undock. Equal to the current hint, so the title row does not grow."""
    try:
        side = int(size_hint_px)
    except (TypeError, ValueError):
        return 0
    if side <= 0:
        return 0
    return side


def title_button_qss(kind: str) -> str:
    """Background for the existing dock title buttons. No min-height (that would grow the row)."""
    if kind == "close":
        bg, hover, border = TITLE_CLOSE_BG, TITLE_CLOSE_BG_HOVER, TITLE_CLOSE_BORDER
    elif kind == "float":
        bg, hover, border = TITLE_FLOAT_BG, TITLE_FLOAT_BG_HOVER, TITLE_FLOAT_BORDER
    else:
        return ""
    return (
        "QAbstractButton {"
        f"background-color: {bg};"
        f"border: 1px solid {border};"
        "border-radius: 4px;"
        "padding: 0px;"
        "margin: 0px;"
        "}"
        "QAbstractButton:hover {"
        f"background-color: {hover};"
        "}"
    )


def _box_center(side: int) -> float:
    return (float(side) - 1.0) / 2.0


def nav_arrow_lines(
    direction: str, side: int
) -> tuple[tuple[float, float, float, float], ...]:
    """Arrow strokes whose ink box is centered in a side×side square."""
    if direction == "left":
        sign = -1.0
    elif direction == "right":
        sign = 1.0
    else:
        raise ValueError(direction)
    mid = _box_center(side)
    half_w = (side - 1) * 0.30
    half_h = (side - 1) * 0.22
    tip_x = mid + sign * half_w
    tail_x = mid - sign * half_w
    head_x = tip_x - sign * half_h
    return (
        (tail_x, mid, tip_x, mid),
        (head_x, mid - half_h, tip_x, mid),
        (head_x, mid + half_h, tip_x, mid),
    )


def cross_lines(side: int) -> tuple[tuple[float, float, float, float], ...]:
    """X centered in a side×side square (Close)."""
    inset = (side - 1) * 0.28
    a = inset
    b = (side - 1) - inset
    return ((a, a, b, b), (a, b, b, a))


def window_glyph_lines(side: int) -> tuple[tuple[float, float, float, float], ...]:
    """Small window outline, centered (Undock / Float)."""
    inset = (side - 1) * 0.22
    left = inset
    top = inset
    right = (side - 1) - inset
    bottom = (side - 1) - inset
    stripe = top + (bottom - top) * 0.28
    return (
        (left, top, right, top),
        (right, top, right, bottom),
        (right, bottom, left, bottom),
        (left, bottom, left, top),
        (left, stripe, right, stripe),
    )


def ink_center(
    lines: tuple[tuple[float, float, float, float], ...] | list[tuple[float, float, float, float]],
) -> tuple[float, float]:
    """Center of the axis-aligned box around the strokes."""
    xs: list[float] = []
    ys: list[float] = []
    for x1, y1, x2, y2 in lines:
        xs.extend((float(x1), float(x2)))
        ys.extend((float(y1), float(y2)))
    if not xs:
        return (0.0, 0.0)
    return ((min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0)


def dock_button_tooltip(object_name: str) -> str | None:
    """Map Qt dock title-bar button objectName → short tooltip.

    Qt6 Anki (Linux/Windows) uses `qt_dockwidget_closebutton` and
    `qt_dockwidget_floatbutton` while the dock is tabbed/docked. Floating
    native title bars are OS-drawn; those may not take Qt tooltips.
    """
    n = (object_name or "").lower()
    if "close" in n:
        return TIP_DOCK_CLOSE
    if "float" in n:
        return TIP_DOCK_FLOAT
    return None


def status_line(time_str: str) -> str:
    """Legacy dock-title helper. Beat 13 keeps time inside the report HTML."""
    return STATUS_LINE_FMT.format(time=time_str)


def refresh_line(time_str: str) -> str:
    """In-report refresh stamp (not the tab title)."""
    return REFRESH_LINE_FMT.format(time=time_str)


# Every visible report-dock control. Put back is hidden while docked.
REPORT_BUTTONS: tuple[tuple[str, str], ...] = (
    (BTN_EXPORT, TIP_EXPORT),
    (BTN_THIS_DECK, TIP_THIS_DECK),
    (BTN_COLLECTION, TIP_COLLECTION),
    (BTN_LESSON, TIP_LESSON),
    (BTN_GROK, TIP_GROK),
    (BTN_REFRESH, TIP_REFRESH),
    (BTN_PUT_BACK, TIP_PUT_BACK),
)
