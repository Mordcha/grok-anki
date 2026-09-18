# Changelog

## 2026-09-18

- Beat 2: `addon/` local report dock (Tools → Grok Tutor report). In-process `mw.col.find_cards` on allowlisted queries only, cap 200 for scheduling stats. Strengths/weaknesses from lapses/ease. Vendored `grouping.py` / `queries.py`. Reviewer strip: deck/tags/ease/ivl/lapses only.
- Spike 1 Grok pane remains a separate Tools toggle. Report does not use QWebEngineView.
- Gate: `out/beat2-report.md`. `human_version` 0.2.0-beat2.

- Spike 3 close: Laptop AnkiConnect allowlisted `tag:Med::Endeavor::Cardiovascular` count=1232 (Browser-equivalent). Gate updated.

- Spike 3: `aggregator/` read-only local counts. `grouping_key` per `docs/COLLECTION_SCHEMA.md` @8e640cb. AnkiConnectReader: `version` / `findCards` count / named `getDeckStats` only. No `cardsInfo` / `notesInfo`.
- Unit tests (fixtures). Live Bot smoke **PASS** (`GrokTutor::_smoke` / `grok-smoke` = 2). Desktop Browser sample **deferred**.
- Gate: `out/spike3-aggregator.md`.

## 2026-09-17

- Spike 1: `addon/` (`grok_anki_spike1`) — Tools menu toggles a `QDockWidget` with `QWebEngineView` loading https://grok.com.
- Import/construct failure → Anki tooltip hard-block. No other embed.
- Gate: `out/spike1-qwebengine.md` + `out/spike1-gui-proof.png`. Linux Anki 26.09.2 load + live throwaway dock **PASS**. Not aggregator / collection IO.

## 2026-09-15

- Private repo created.
- PARA Project + Chief brief + Tutor Runs + Run log entry filed.
- No add-on code.
