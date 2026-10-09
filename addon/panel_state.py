"""Beat 13f: session-only "user closed this dock" flags. Qt-free.

Set when the user closes a Grok Tutor dock (title-bar close button / menu
uncheck). Cleared only by an explicit user open (menu item, This deck /
Collection, Grok / Lesson buttons). Automatic paths (reviewer hooks, state
changes, refreshes) must ask `may_auto_show` and never call
setVisible(True) / show() / raise_() when it is False.
"""

from __future__ import annotations

REPORT_DOCK = "grok_anki_report"
GROK_DOCK = "grok_anki_spike1"
CARD_DOCK = "grok_anki_card_meta"

_user_closed: set[str] = set()


def mark_user_closed(name: str | None) -> None:
    if name:
        _user_closed.add(str(name))


def mark_user_opened(*names: str | None) -> None:
    for name in names:
        if name:
            _user_closed.discard(str(name))


def is_user_closed(name: str | None) -> bool:
    return bool(name) and str(name) in _user_closed


def may_auto_show(name: str | None) -> bool:
    """Automatic (non-user) paths may show `name` only if the user hasn't closed it."""
    return not is_user_closed(name)


def may_auto_show_card() -> bool:
    """Reviewer 'Grok card' strip: stays hidden if the user closed it or the Report."""
    return may_auto_show(CARD_DOCK) and may_auto_show(REPORT_DOCK)


def reset() -> None:
    _user_closed.clear()
