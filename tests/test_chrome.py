"""Tooltips / Open Grok rename smoke. Qt-free."""

from __future__ import annotations

from addon.chrome import (
    BTN_EXPORT,
    BTN_LIBRARY,
    BTN_OPEN_GROK,
    BTN_PUT_BACK,
    BTN_REFRESH,
    BTN_THIS_DECK,
    REPORT_BUTTONS,
    TIP_EXPORT,
    TIP_LIBRARY,
    TIP_OPEN_GROK,
    TIP_PUT_BACK,
    TIP_REFRESH,
    TIP_THIS_DECK,
)


def test_open_grok_renamed_not_browser():
    assert BTN_OPEN_GROK == "Open Grok"
    assert "Grok.com" not in BTN_OPEN_GROK
    assert "Open in Grok.com" not in BTN_OPEN_GROK
    assert "browser" in TIP_OPEN_GROK.lower()
    assert "embed" in TIP_OPEN_GROK.lower()


def test_every_report_button_has_short_tooltip():
    labels = {text for text, _tip in REPORT_BUTTONS}
    assert labels == {
        BTN_REFRESH,
        BTN_OPEN_GROK,
        BTN_EXPORT,
        BTN_LIBRARY,
        BTN_THIS_DECK,
        BTN_PUT_BACK,
    }
    for text, tip in REPORT_BUTTONS:
        assert text.strip()
        assert tip.strip()
        assert len(tip) < 200
        assert "Open in Grok.com" not in text
        assert "Open in Grok.com" not in tip


def test_tooltip_copy_says_what_it_does():
    assert "updated" in TIP_REFRESH.lower()
    assert "file manager" in TIP_EXPORT.lower() or "folder" in TIP_EXPORT.lower()
    assert "allowlisted" in TIP_LIBRARY.lower() or "Med::" in TIP_LIBRARY
    assert "deck" in TIP_THIS_DECK.lower()
    assert "re-attach" in TIP_PUT_BACK.lower() or "attach" in TIP_PUT_BACK.lower()
