import pytest

from aggregator.queries import BOT_SMOKE_EXPECTED, BOT_SMOKE_QUERIES
from aggregator.reader import AnkiConnectReader, AnkiConnectUnavailable
from aggregator.smoke import run_bot_smoke


@pytest.mark.smoke
def test_bot_anki_connect_smoke():
    reader = AnkiConnectReader()
    try:
        assert reader.version() == 6
    except AnkiConnectUnavailable:
        pytest.skip("AnkiConnect not reachable at 127.0.0.1:8765")
    ok, rows = run_bot_smoke(reader)
    by_q = {r["query"]: r["count"] for r in rows}
    assert by_q[BOT_SMOKE_QUERIES[0]] == BOT_SMOKE_EXPECTED
    assert by_q[BOT_SMOKE_QUERIES[1]] == BOT_SMOKE_EXPECTED
    assert ok
