"""Read-only AnkiConnect client.

Allowed actions: version, findCards (count only), getDeckStats (named decks).
Refuses cardsInfo / notesInfo / findNotes / deckNames and every write.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

DEFAULT_URL = "http://127.0.0.1:8765"
PROTOCOL = 6
_ALLOWED = frozenset({"version", "findCards", "getDeckStats"})


class AnkiConnectError(RuntimeError):
    pass


class AnkiConnectUnavailable(AnkiConnectError):
    pass


class AnkiConnectReader:
    def __init__(self, url: str = DEFAULT_URL, timeout: float = 5.0) -> None:
        self.url = url.rstrip("/")
        self.timeout = timeout

    def version(self) -> int:
        result = self._invoke("version")
        return int(result)

    def find_cards_count(self, query: str) -> int:
        q = (query or "").strip()
        if not q or q in {"*", "deck:*"}:
            raise ValueError(f"refusing broad/empty findCards query: {query!r}")
        ids = self._invoke("findCards", query=q)
        if not isinstance(ids, list):
            raise AnkiConnectError(f"findCards expected list, got {type(ids).__name__}")
        return len(ids)

    def get_deck_stats(self, deck_names: list[str]) -> dict[str, Any]:
        names = [n.strip() for n in deck_names if n and str(n).strip()]
        if not names:
            raise ValueError("getDeckStats requires explicit deck names")
        result = self._invoke("getDeckStats", decks=names)
        if not isinstance(result, dict):
            raise AnkiConnectError("getDeckStats expected object")
        return result

    def _invoke(self, action: str, **params: Any) -> Any:
        if action not in _ALLOWED:
            raise AnkiConnectError(f"refused AnkiConnect action: {action}")
        body: dict[str, Any] = {"action": action, "version": PROTOCOL}
        if params:
            body["params"] = params
        payload = json.dumps(body).encode()
        req = urllib.request.Request(
            self.url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = json.loads(resp.read().decode())
        except urllib.error.URLError as exc:
            raise AnkiConnectUnavailable(f"AnkiConnect unreachable at {self.url}") from exc
        except TimeoutError as exc:
            raise AnkiConnectUnavailable(f"AnkiConnect timeout at {self.url}") from exc
        if not isinstance(raw, dict):
            raise AnkiConnectError("malformed AnkiConnect response")
        if raw.get("error"):
            raise AnkiConnectError(str(raw["error"]))
        return raw.get("result")
