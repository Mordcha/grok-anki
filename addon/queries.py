"""Vendored copy of aggregator/queries.py. Anki loads this package, not repo root.

Keep in sync with aggregator/queries.py. Fixed allowlisted Browser-equivalent queries only.
"""

from __future__ import annotations

from .grouping import BOT_SMOKE_TAG

# Desktop Anki Browser samples. Re-run when Desktop AnkiConnect is live.
# Gate later: findCards count vs Browser tag: search, same query string.
DESKTOP_SAMPLE_QUERIES: tuple[str, ...] = (
    "tag:Med::Endeavor::Cardiovascular",
    "tag:Med::TOP200",
    "tag:UG::Asia",
    "tag:linguistics::japanese::common",
    "tag:CNC::g/m-code",
)

# Bot VM throwaway (GrokTutor::_smoke, 2 Basic cards). Not schema SoT.
BOT_SMOKE_QUERIES: tuple[str, ...] = (
    "deck:GrokTutor::_smoke",
    f"tag:{BOT_SMOKE_TAG}",
)

BOT_SMOKE_DECK = "GrokTutor::_smoke"
BOT_SMOKE_EXPECTED = 2


def sample_queries(*, include_bot_smoke: bool = True) -> list[str]:
    out = list(DESKTOP_SAMPLE_QUERIES)
    if include_bot_smoke:
        out.extend(BOT_SMOKE_QUERIES)
    return out
