# Beat 13: Chart.js cards + tree/jump + Report|Grok tabs. Persistent grok_anki_web unchanged.
# Report webview uses grok_anki_report. No collection writes. No OE.

from __future__ import annotations

try:
    from aqt import mw as _mw
except ImportError:
    _mw = None

if _mw is not None:
    try:
        _mw.addonManager.setWebExports(__name__, r"web/.*(js|css)")
    except Exception:
        pass
    from . import tutor_menu, report_panel, grok_pane, sidebar

    tutor_menu.setup()
    report_panel.setup()
    grok_pane.setup()
    sidebar.setup()
