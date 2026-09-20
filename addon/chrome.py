"""Button labels, hover tooltips, menubar spec. Qt-free so unit tests can smoke them."""

from __future__ import annotations

HUMAN_VERSION = "0.13.0-beat12"

# Narrow enough that the user can drag the dock to ≤ ~25% of the main window.
# Beat 8 was 200; owner rejected that as still too wide. Inner widgets must
# also reflow (see dock_chrome.apply_narrow_policy) or Qt will ignore this.
DOCK_MIN_WIDTH = 128

BTN_REFRESH = "Refresh"
TIP_REFRESH = (
    "Rebuild the report from the collection (deck overview or while this dock is open). "
    "Always shows a quiet time on the dock title, even if nothing changed."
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
    "Includes a Lesson PDF when a lesson is in memory."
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

DOCK_TITLE = "Grok Tutor report"
GROK_DOCK_TITLE = "Grok"
# Quiet courtesy line — dock title only; never a second in-panel QLabel.
STATUS_LINE_FMT = "Grok Tutor report · {time}"
STATUS_FLASH_STYLESHEET = None

TIP_GROK_PANE_ACTION = "Show or hide the Grok pane (grok.com)."
TIP_REPORT_ACTION = "Show or hide the local Grok Tutor report."
TIP_THIS_DECK_ACTION = "Open the report for the currently selected deck (includes subdecks)."
TIP_DOCK_LEFT = "Dock the Grok Tutor report and Grok pane on the left."
TIP_DOCK_RIGHT = "Dock the Grok Tutor report and Grok pane on the right."
TIP_DOCK_CLOSE = "Close this pane"
TIP_DOCK_FLOAT = "Float / undock this pane"

TOOLS_MENU = "Grok Tutor"
# Qt menubar access key — underline G (owner: menubar-no-underline.png).
TOOLS_MENU_MNEMONIC = "&Grok Tutor"
MENU_REPORT = "Report"
MENU_GROK_PANE = "Grok pane"
MENU_THIS_DECK = "This deck"
MENU_DOCK_LEFT = "Dock left"
MENU_DOCK_RIGHT = "Dock right"

# Top-level Anki menubar (after Help, AnKing pattern). Not under Tools.
# These must not appear as sibling top-level Tools entries.
TOOLS_MENU_ACTIONS: tuple[str, ...] = (
    MENU_REPORT,
    MENU_GROK_PANE,
    MENU_THIS_DECK,
    MENU_DOCK_LEFT,
    MENU_DOCK_RIGHT,
)

FORBIDDEN_TOOLS_TOP_LEVEL: tuple[str, ...] = (
    "Grok pane",
    "Grok Tutor report",
    "Grok Tutor: this deck",
)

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
    order = {n: i for i, n in enumerate(TOOLS_MENU_ACTIONS)}
    target = order.get(new_name, len(TOOLS_MENU_ACTIONS))
    for i, name in enumerate(existing_names):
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
    """Single timestamp helper. Used as the dock window title only."""
    return STATUS_LINE_FMT.format(time=time_str)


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
