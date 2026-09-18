import json
from urllib.error import URLError

import pytest

from aggregator.reader import (
    AnkiConnectError,
    AnkiConnectReader,
    AnkiConnectUnavailable,
)


class _Resp:
    def __init__(self, payload: dict) -> None:
        self._raw = json.dumps(payload).encode()

    def read(self) -> bytes:
        return self._raw

    def __enter__(self) -> "_Resp":
        return self

    def __exit__(self, *args: object) -> None:
        return None


def test_version_and_find_cards_count(monkeypatch: pytest.MonkeyPatch):
    calls: list[dict] = []

    def fake_urlopen(req, timeout=5.0):
        body = json.loads(req.data.decode())
        calls.append(body)
        if body["action"] == "version":
            return _Resp({"result": 6, "error": None})
        if body["action"] == "findCards":
            return _Resp({"result": [11, 22], "error": None})
        raise AssertionError(body)

    monkeypatch.setattr("aggregator.reader.urllib.request.urlopen", fake_urlopen)
    r = AnkiConnectReader()
    assert r.version() == 6
    assert r.find_cards_count("tag:grok-smoke") == 2
    assert calls[1]["params"]["query"] == "tag:grok-smoke"


def test_get_deck_stats_requires_names():
    r = AnkiConnectReader()
    with pytest.raises(ValueError, match="explicit"):
        r.get_deck_stats(["", "  "])


def test_refuses_cards_info_and_writes():
    r = AnkiConnectReader()
    for action in ("cardsInfo", "notesInfo", "findNotes", "deckNames", "addNote"):
        with pytest.raises(AnkiConnectError, match="refused"):
            r._invoke(action)


def test_refuses_empty_find_cards():
    r = AnkiConnectReader()
    with pytest.raises(ValueError, match="refusing"):
        r.find_cards_count(" * ")


def test_unavailable(monkeypatch: pytest.MonkeyPatch):
    def boom(req, timeout=5.0):
        raise URLError("down")

    monkeypatch.setattr("aggregator.reader.urllib.request.urlopen", boom)
    with pytest.raises(AnkiConnectUnavailable):
        AnkiConnectReader().version()


def test_anki_error_payload(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        "aggregator.reader.urllib.request.urlopen",
        lambda req, timeout=5.0: _Resp({"result": None, "error": "nope"}),
    )
    with pytest.raises(AnkiConnectError, match="nope"):
        AnkiConnectReader().version()


def test_get_deck_stats_named_only(monkeypatch: pytest.MonkeyPatch):
    def fake_urlopen(req, timeout=5.0):
        body = json.loads(req.data.decode())
        assert body["action"] == "getDeckStats"
        assert body["params"]["decks"] == ["GrokTutor::_smoke"]
        return _Resp(
            {
                "result": {"1": {"name": "_smoke", "total_in_deck": 2}},
                "error": None,
            }
        )

    monkeypatch.setattr("aggregator.reader.urllib.request.urlopen", fake_urlopen)
    stats = AnkiConnectReader().get_deck_stats(["GrokTutor::_smoke"])
    assert stats["1"]["total_in_deck"] == 2
