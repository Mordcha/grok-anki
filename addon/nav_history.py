"""Deck back/forward stack for Tutor jump / This deck / Grok chrome.

Qt-free. Cap ~50. Jump and This deck push (truncate forward). Not grok.com
webview history. `decks.select` is the Anki current-deck write — not notes.
"""

from __future__ import annotations

NAV_CAP = 50


class DeckNavHistory:
    def __init__(self, cap: int = NAV_CAP) -> None:
        self.cap = max(1, int(cap))
        self._items: list[str] = []
        self._index: int = -1

    def current(self) -> str | None:
        if 0 <= self._index < len(self._items):
            return self._items[self._index]
        return None

    def can_back(self) -> bool:
        return self._index > 0

    def can_forward(self) -> bool:
        return 0 <= self._index < len(self._items) - 1

    def push(self, name: str) -> None:
        text = (name or "").strip()
        if not text:
            return
        if self.current() == text:
            return
        if self._index >= 0:
            self._items = self._items[: self._index + 1]
        else:
            self._items = []
        self._items.append(text)
        if len(self._items) > self.cap:
            drop = len(self._items) - self.cap
            self._items = self._items[drop:]
        self._index = len(self._items) - 1

    def back(self) -> str | None:
        if not self.can_back():
            return None
        self._index -= 1
        return self.current()

    def forward(self) -> str | None:
        if not self.can_forward():
            return None
        self._index += 1
        return self.current()

    def clear(self) -> None:
        self._items = []
        self._index = -1


HISTORY = DeckNavHistory()
