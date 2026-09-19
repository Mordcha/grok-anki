"""Button labels and hover tooltips. Qt-free so unit tests can smoke them."""

from __future__ import annotations

BTN_REFRESH = "Refresh"
TIP_REFRESH = (
    "Rebuild the report from the collection (deck overview or while this dock is open). "
    "Always shows an updated time, even if nothing changed."
)

BTN_OPEN_GROK = "Open Grok"
TIP_OPEN_GROK = (
    "Load the sanitized prompt in the Grok pane (embed). Does not open a system browser."
)

BTN_EXPORT = "Export"
TIP_EXPORT = (
    "Save markdown and JSON to the export folder, then open that folder in the file manager."
)

BTN_LIBRARY = "Library sample"
TIP_LIBRARY = "Allowlisted Med:: and schema sample queries (default)."

BTN_THIS_DECK = "This deck"
TIP_THIS_DECK = (
    'Report only the currently selected deck (deck:"Name"). Scheduling stats only.'
)

BTN_PUT_BACK = "Put back"
TIP_PUT_BACK = "Re-attach this pane to the Anki window."

DOCK_TITLE = "Grok Tutor report"
GROK_DOCK_TITLE = "Grok"
STATUS_UPDATED_FMT = "Updated {time}"

TIP_GROK_PANE_ACTION = "Show or hide the Grok pane (grok.com)."
TIP_REPORT_ACTION = "Show or hide the local Grok Tutor report."
TIP_THIS_DECK_ACTION = "Open the report for the currently selected deck."

# Every visible report-dock control. Put back is hidden while docked.
REPORT_BUTTONS: tuple[tuple[str, str], ...] = (
    (BTN_REFRESH, TIP_REFRESH),
    (BTN_OPEN_GROK, TIP_OPEN_GROK),
    (BTN_EXPORT, TIP_EXPORT),
    (BTN_LIBRARY, TIP_LIBRARY),
    (BTN_THIS_DECK, TIP_THIS_DECK),
    (BTN_PUT_BACK, TIP_PUT_BACK),
)
