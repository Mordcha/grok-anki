"""Button labels, hover tooltips, menubar spec. Qt-free so unit tests can smoke them."""

from __future__ import annotations

HUMAN_VERSION = "0.14.6-beat13g"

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

NAV_BUTTON_QSS = """
QPushButton#grok_anki_nav_back,
QPushButton#grok_anki_nav_forward {
  color: #c0c0c0;
  border: 1px solid #6a6a6a;
  border-radius: 6px;
  background: #3a3a3a;
  padding: 0px 6px;
  min-width: 22px;
  font-size: 16px;
  font-weight: bold;
}
QPushButton#grok_anki_nav_back:disabled,
QPushButton#grok_anki_nav_forward:disabled {
  color: #5a5a5a;
  border-color: #4a4a4a;
  background: #2c2c2c;
}
"""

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
