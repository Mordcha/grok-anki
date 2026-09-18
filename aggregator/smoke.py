"""Live Bot AnkiConnect plumbing. Skip if AC down. Desktop sample is deferred."""

from __future__ import annotations

import argparse
import sys

from aggregator.aggregate import aggregate_counts
from aggregator.queries import (
    BOT_SMOKE_DECK,
    BOT_SMOKE_EXPECTED,
    BOT_SMOKE_QUERIES,
    DESKTOP_SAMPLE_QUERIES,
)
from aggregator.reader import AnkiConnectReader, AnkiConnectUnavailable

SKIP = 0
PASS = 0
FAIL = 1


def _connect(url: str) -> AnkiConnectReader | None:
    reader = AnkiConnectReader(url)
    try:
        reader.version()
    except AnkiConnectUnavailable:
        return None
    return reader


def run_bot_smoke(reader: AnkiConnectReader) -> tuple[bool, list[dict[str, str | int]]]:
    rows = aggregate_counts(reader, BOT_SMOKE_QUERIES)
    ok = all(int(r["count"]) == BOT_SMOKE_EXPECTED for r in rows)
    stats = reader.get_deck_stats([BOT_SMOKE_DECK])
    totals = [int(v.get("total_in_deck", -1)) for v in stats.values()]
    ok = ok and BOT_SMOKE_EXPECTED in totals
    return ok, rows


def run_desktop_sample(reader: AnkiConnectReader) -> list[dict[str, str | int]]:
    return aggregate_counts(reader, DESKTOP_SAMPLE_QUERIES)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Spike 3 AnkiConnect smoke (Bot plumbing).")
    p.add_argument("--url", default="http://127.0.0.1:8765")
    p.add_argument(
        "--desktop",
        action="store_true",
        help="print Desktop sample queries; do not assert. Run on DESKTOP only.",
    )
    args = p.parse_args(argv)
    reader = _connect(args.url)
    if reader is None:
        print(f"SKIP: AnkiConnect down at {args.url}")
        return SKIP

    ver = reader.version()
    print(f"AnkiConnect version={ver} url={args.url}")

    ok, bot_rows = run_bot_smoke(reader)
    for row in bot_rows:
        print(f"bot {row['query']} count={row['count']}")
    if ok:
        print("Bot plumbing PASS")
    else:
        print("Bot plumbing FAIL (expected count==2 on throwaway GrokTutor::_smoke)")
        return FAIL

    if args.desktop:
        print("Desktop sample: run on DESKTOP host; this host has Bot smoke cards.")
        print("If this is Bot VM, treat Desktop counts as not-SoT (expect 0).")
        for row in run_desktop_sample(reader):
            print(f"desktop {row['query']} count={row['count']}")
        print("Desktop Browser sample DEFERRED until DESKTOP AnkiConnect is live.")
    else:
        print("Desktop Browser sample DEFERRED (DESKTOP disconnected).")
    return PASS


if __name__ == "__main__":
    sys.exit(main())
