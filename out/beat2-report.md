# Beat 2 gate — local report in the add-on

Date: 2026-09-18
Repo: Mordcha/grok-anki
Code: `addon/` (package `grok_anki_spike1`, human_version 0.2.0-beat2)
Meter: SuperGrok

Native Qt report. Not grok.com. No card HTML / note fields. No collection writes. No OE, lessons, `.ankiaddon`. Allowlisted queries only (cap 200 cards for scheduling stats).

## Result (this host)

| Check | Result |
|---|---|
| Unit tests (fixtures, no Anki GUI) | **PASS** 42 |
| Tools → Grok Tutor report | **PASS** — dock titled Grok Tutor report, Refresh, sections Strengths / Weaknesses / Sample counts |
| Tools → Grok pane | **PASS** — separate unchecked toggle (WebEngine not required for report) |
| Bot `deck:GrokTutor::_smoke` | **PASS** n=2/2 |
| Bot `tag:grok-smoke` | **PASS** n=2/2 |
| Desktop allowlisted queries on Bot | count=0 (expected) |
| Review signal on new smoke cards | `(no review signal yet)` — expected |
| Live dump | `out/beat2-dump.txt` |
| Screenshot | `out/beat2-gui-proof.png` (menu: `out/beat2-tools-menu.png`) |

## Toggle

Symlink (throwaway `ANKI_BASE`; never a live collection except Bot smoke profile):

```sh
mkdir -p "$ANKI_BASE/addons21"
ln -snf /path/to/grok-anki/addon "$ANKI_BASE/addons21/grok_anki_spike1"
anki -b "$ANKI_BASE"
```

- **Tools → Grok Tutor report** — show/hide dock titled `Grok Tutor report`. Refresh inside the dock.
- **Tools → Grok pane** — Spike 1 grok.com embed. Separate. Report must still work if WebEngine fails.

AUTO (prove only):

```sh
GROK_ANKI_BEAT2_AUTO=1 GROK_ANKI_BEAT2_DUMP=/path/to/out/beat2-dump.txt anki -b "$ANKI_BASE"
```

Screenshot if a display is up: `out/beat2-gui-proof.png`.

## What proves Ship

| Check | Expect |
|---|---|
| Unit tests (`tests/`, fake card rows, no Anki GUI) | PASS, including existing `aggregator/` tests |
| Tools → Grok Tutor report | Dock opens; sections Strengths / Weaknesses / Sample counts |
| Bot smoke queries | `deck:GrokTutor::_smoke` count=2, `tag:grok-smoke` count=2 (sampled≤2) |
| Desktop allowlisted queries on Bot | count=0 (no Med:: cards here; not a fail) |
| Scheduling read | queue / factor / lapses / ivl + `notes.tags` column + deck name only |
| Note fields | never `notesInfo`, never `flds`/`sfld`, never `card.note().fields` / `question()` / `answer()` |
| Grok pane | still a separate Tools toggle; WebEngine fail must not block report |
| Reviewer strip | deck, tag names, ease, interval, lapses — no field text |

Bot collection is throwaway plumbing, **not** schema SoT.

## Bot smoke steps

Profile already has `GrokTutor::_smoke` (2 Basic cards, tag `grok-smoke`). Do not add notes from this project.

```sh
python3 -m venv .venv
.venv/bin/pip install pytest
.venv/bin/python -m pytest tests -q
```

Expect: all passed (live AnkiConnect smoke skips if AC down).

Then:

```sh
mkdir -p "$ANKI_BASE/addons21"
ln -snf /workspace/grok-anki/addon "$ANKI_BASE/addons21/grok_anki_spike1"
GROK_ANKI_BEAT2_AUTO=1 GROK_ANKI_BEAT2_DUMP=/workspace/grok-anki/out/beat2-dump.txt anki -b "$ANKI_BASE"
```

Tools → **Grok Tutor report** (AUTO opens it). Sample counts must include:

- `query=deck:GrokTutor::_smoke` `n=2/2`
- `query=tag:grok-smoke` `n=2/2`

New/unscored smoke cards → Strengths/Weaknesses show `(no review signal yet)`. That is still Ship for Bot plumbing.

## Leave-alone list

- Card HTML / note fields off-box (do not log fields)
- OpenEvidence, lessons, new cards, collection writes
- `.ankiaddon` publish / AnkiWeb
- Full-collection `*` / `deck:*` / 150k scans
- Queries outside `DESKTOP_SAMPLE_QUERIES` + `BOT_SMOKE_QUERIES`
- Merging `medicine::` / `CORE::` into `Med::`
- Deep deck paths as primary weakness unit
- Sanitizer / grok.com prompt from aggregates (later beat)
- Treating Bot `GrokTutor` as Desktop schema
- Changing Spike 1 hard-block behavior
