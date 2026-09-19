# Beat 5: local report file export (md+json). Quiet dock unchanged.
# Spike 1 Grok pane stays separate. No card HTML / note fields off-box.
# No collection writes. No OE.

from __future__ import annotations

try:
    from aqt import mw as _mw
except ImportError:
    _mw = None

if _mw is not None:
    from . import grok_pane, report_panel, sidebar

    report_panel.setup()
    grok_pane.setup()
    sidebar.setup()
