"""Deck back/forward stack. Qt-free. Not grok.com webview history."""

from __future__ import annotations

from addon.nav_history import NAV_CAP, DeckNavHistory, HISTORY


def test_nav_history_push_back_forward():
    h = DeckNavHistory()
    assert h.current() is None
    assert not h.can_back()
    assert not h.can_forward()
    h.push("PA")
    h.push("PA::Radiology")
    assert h.current() == "PA::Radiology"
    assert h.can_back()
    assert not h.can_forward()
    assert h.back() == "PA"
    assert h.can_forward()
    assert not h.can_back()
    assert h.forward() == "PA::Radiology"
    assert not h.can_forward()


def test_nav_history_push_truncates_forward():
    h = DeckNavHistory()
    h.push("a")
    h.push("b")
    h.push("c")
    assert h.back() == "b"
    assert h.back() == "a"
    h.push("x")
    assert h.current() == "x"
    assert not h.can_forward()
    assert h.back() == "a"
    assert h.forward() == "x"


def test_nav_history_ignores_blank_and_duplicate():
    h = DeckNavHistory()
    h.push("  ")
    h.push("")
    assert h.current() is None
    h.push("PA")
    h.push("PA")
    h.push(" PA ")
    assert h.current() == "PA"
    assert not h.can_back()


def test_nav_history_cap_drops_oldest():
    h = DeckNavHistory(cap=3)
    for name in ("a", "b", "c", "d"):
        h.push(name)
    assert h.current() == "d"
    assert h.back() == "c"
    assert h.back() == "b"
    assert not h.can_back()
    assert NAV_CAP == 50
    assert HISTORY.cap == NAV_CAP
