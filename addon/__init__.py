# Beat 11: top-level Grok Tutor menubar + inline-SVG report charts. Persistent grok_anki_web unchanged.
# No collection writes. No OE. Grok button stays aggregates-only.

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
