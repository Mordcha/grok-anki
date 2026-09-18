# Beat 3 gate — Open in Grok.com

Date: 2026-09-18
Repo: Mordcha/grok-anki
Code: `addon/` (package `grok_anki_spike1`, human_version 0.3.0-beat3)
Meter: SuperGrok

Sanitized prompt from allowlisted `Report`/`Cluster` aggregates only. Prefill URL is documented `https://grok.com/?q=` (auto-submits). `?prompt=` is a documented no-op — not used, not invented. Report dock stays local. Grok pane stays a separate Tools toggle. No card HTML / note fields / images / audio / full export / OE cookies. No collection writes.

## Path that worked (this host)

**`PATH_EMBED`** — existing QWebEngine Grok pane, `view.setUrl(https://grok.com/?q=…)`.

Fallbacks exist and are unit-tested, not taken here:

| Constant | When |
|---|---|
| `PATH_EMBED` | WebEngine pane available **and** prefill URL exists — **this prove** |
| `PATH_EXTERNAL_URL` | embed fails; `QDesktopServices` / webbrowser with `?q=` |
| `PATH_CLIPBOARD` | no documented prefill param, or both channels fail — copy prompt, open bare grok.com, tooltip `prompt copied — paste in Grok` |

Prefill research (not an xAI API): grok.com `q` query param observed 2026-08-05 (auto-submit). Hash `#private` exists; not used. Do not invent `?prompt=`.

## Result (this host)

| Check | Result |
|---|---|
| Unit tests (fixtures, no Anki GUI) | **PASS** 59 |
| Open in Grok.com button | **PASS** — next to Refresh on Grok Tutor report dock |
| Sanitizer | labels + n/dueish/ease/lapses/ivl only; refuses HTML-ish |
| Bot `GrokTutor` n=2 (deck + tag queries) | **PASS** in prompt |
| Desktop Med:: queries on Bot | n=0 (expected) |
| Chosen path | **`PATH_EMBED`** |
| Live dump | `out/beat3-prompt.txt` |
| Screenshot | `out/beat3-gui-proof.png` |
| WebEngine | grok.com loaded (`cdn.grok.com` in Anki log) |

## Sample redacted prompt (aggregates only)

From Bot smoke AUTO (`out/beat3-prompt.txt`). No field text, no card HTML, no cookies:

```
Analyze these Anki cluster aggregates (labels and scheduling rates only). Identify strengths and weaknesses. Do not request card text.

Strengths:
(no review signal yet)

Weaknesses:
(no review signal yet)

Clusters:
- Med::Endeavor::Cardiovascular  n=0  dueish=0  ease=0.0  lapses=0.00  ivl=0.0
- Med::TOP200  n=0  dueish=0  ease=0.0  lapses=0.00  ivl=0.0
- UG::Asia  n=0  dueish=0  ease=0.0  lapses=0.00  ivl=0.0
- linguistics::japanese::common  n=0  dueish=0  ease=0.0  lapses=0.00  ivl=0.0
- CNC::g/m-code  n=0  dueish=0  ease=0.0  lapses=0.00  ivl=0.0
- GrokTutor  n=2  dueish=0  ease=0.0  lapses=0.00  ivl=0.0
- GrokTutor  n=2  dueish=0  ease=0.0  lapses=0.00  ivl=0.0
```

Two `GrokTutor n=2` lines are `deck:GrokTutor::_smoke` and `tag:grok-smoke` (same grouping label). Queries themselves are not in the prompt.

## Toggle

```sh
mkdir -p "$ANKI_BASE/addons21"
ln -snf /path/to/grok-anki/addon "$ANKI_BASE/addons21/grok_anki_spike1"
anki -b "$ANKI_BASE"
```

- **Tools → Grok Tutor report** — dock. Refresh + **Open in Grok.com**.
- **Tools → Grok pane** — still separate. Open-in-Grok reuses it when embed works.

AUTO (prove only):

```sh
GROK_ANKI_BEAT3_AUTO=1 GROK_ANKI_BEAT3_DUMP=/path/to/out/beat3-prompt.txt anki -b "$ANKI_BASE"
```

## What proves Ship

| Check | Expect |
|---|---|
| Unit tests | sanitizer: allowed fields only; HTML-ish refused. open_grok: embed / external / clipboard with mocks |
| Button | “Open in Grok.com” next to Refresh |
| Prompt | labels, n, dueish, ease, lapses, ivl, strengths/weaknesses names. No `query=`, no field text, no HTML |
| Prefill | `https://grok.com/?q=` or documented fall-through. No fake API |
| Path dump | `path=PATH_*` in `out/beat3-prompt.txt` |
| Grok pane | remains a separate dock; report still works if WebEngine fails |
| Collection | no writes |

## Bot smoke steps

Profile already has `GrokTutor::_smoke` (2 Basic cards, tag `grok-smoke`). Do not add notes from this project.

```sh
.venv/bin/python -m pytest tests -q
GROK_ANKI_BEAT3_AUTO=1 GROK_ANKI_BEAT3_DUMP=/workspace/grok-anki/out/beat3-prompt.txt anki -b "$ANKI_BASE"
```

Dump first line must be `path=PATH_EMBED` (this host) or a recorded fallback. Prompt body must include `GrokTutor` `n=2` and must not include card HTML / note fields.

## Leave-alone list

- Card HTML / note fields / images / audio / full export / OE cookies in the prompt
- Inventing grok.com APIs (`?prompt=`, POST chat, cookies)
- Merging report dock with Grok pane
- Collection writes, OpenEvidence, lessons, new cards
- `.ankiaddon` publish / AnkiWeb
- Full-collection `*` / `deck:*` / 150k scans
- Queries outside `DESKTOP_SAMPLE_QUERIES` + `BOT_SMOKE_QUERIES`
- Merging `medicine::` / `CORE::` into `Med::`
- Treating Bot `GrokTutor` as Desktop schema
- Changing Spike 1 hard-block behavior
- JS injection into grok.com (URL `setUrl` only)
