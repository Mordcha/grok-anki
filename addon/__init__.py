# Beat 8: Desktop UX polish. Collection + this-deck subdecks. Persistent grok_anki_web.
# No card HTML / note fields off-box. No collection writes. No OE.

from __future__ import annotations

try:
    from aqt import mw as _mw
except ImportError:
    _mw = None

if _mw is not None:
    from . import tutor_menu, report_panel, grok_pane, sidebar

    tutor_menu.setup()
    report_panel.setup()
    grok_pane.setup()
    sidebar.setup()
