# Beat 5 gate — report file export

Date: 2026-09-18
Repo: Mordcha/grok-anki
Code: `addon/` (package `grok_anki_spike1`, human_version 0.5.0-beat5)
Meter: SuperGrok

Private local file from the Grok Tutor report dock. Same Beat 4 quiet report (composite score, Strengths/Weaknesses lines, no Sample counts). Allowlisted aggregates only. No card HTML / note fields. No collection writes. No OE, lessons, `.ankiaddon`. Sanitizer / Open in Grok.com path selection unchanged.

## Default path (no QFileDialog)

Interactive **Export**: write immediately, tooltip with path. No file dialog.

| Priority | Dir |
|---|---|
| AUTO | `GROK_ANKI_BEAT5_EXPORT_DIR` (mkdir) |
| Anki data dir | `$ANKI_BASE/grok-anki-exports/` (`mw.pm.base` / `anki -b`) |
| Fallback | `~/Documents/GrokTutor/` |

Filename: `grok-tutor-report-YYYYMMDD-HHMMSS.md` + `.json`.

## Files

`addon/export_report.py`: `export_markdown(report, path)`, `export_json(report, path)`, `export_report(report, dest_dir)`.

- Markdown: `# Grok Tutor report` + `## Strengths` / `## Weaknesses` + `format_cluster_line` (always quiet; ignores `GROK_ANKI_SHOW_SAMPLES`).
- JSON: `label`, `count`, `dueish`, rates (`mean_ease` / `mean_lapses` / `mean_interval` / `mean_reps` / `due_load` / `overdue_frac`), `score`, `tier`. No `query`. Never fields/HTML.

## Result (this host)

| Check | Result |
|---|---|
| Unit tests (fixtures, no Anki GUI) | **PASS** 83 |
| Dock **Export** button | **PASS** — next to Refresh / Open in Grok.com |
| AUTO no dialog | **PASS** — `GROK_ANKI_BEAT5_AUTO=1` + `GROK_ANKI_BEAT5_EXPORT_DIR` |
| Markdown | quiet Strengths / Weaknesses; **no** Sample counts / `query=` |
| JSON | labels + counts/rates + score + tier; **no** `query` / fields / HTML |
| Bot `GrokTutor::_smoke` (2 new cards) | **PASS** md `(no review signal yet)`; JSON two `GrokTutor` clusters `count=2` `tier=new` |
| Live files | `out/beat5-export/grok-tutor-report-20260918-195300.md` + `.json` |
| Screenshot | `out/beat5-gui-proof.png` |

Exported markdown (AUTO):

```
# Grok Tutor report

## Strengths
(no review signal yet)

## Weaknesses
(no review signal yet)
```

## Toggle

```sh
mkdir -p "$ANKI_BASE/addons21"
ln -snf /path/to/grok-anki/addon "$ANKI_BASE/addons21/grok_anki_spike1"
anki -b "$ANKI_BASE"
```

- **Tools → Grok Tutor report** — dock. Refresh + Open in Grok.com + **Export**.
- **Export** writes md+json to `$ANKI_BASE/grok-anki-exports/` and tooltips the `.md` path.
- **Tools → Grok pane** — still separate.

AUTO (prove only, no dialog):

```sh
GROK_ANKI_BEAT5_AUTO=1 GROK_ANKI_BEAT5_EXPORT_DIR=/path/to/out/beat5-export anki -b "$ANKI_BASE"
```

## What proves Ship

| Check | Expect |
|---|---|
| Unit tests | md quiet; JSON aggregates only; env dir wins; timestamped names; mkdir |
| Dock | Export button; Strengths / Weaknesses (or empty-signal stub) |
| Files | `.md` + `.json` under default or AUTO dir |
| Reads | same allowlisted scheduling attrs as Beat 4 |
| Note fields | never `notesInfo`, never `flds`/`sfld`, never `card.note().fields` |
| Collection | no writes |
| Grok path | Beat 3 sanitizer / embed-url-clipboard unchanged |

Bot collection is throwaway plumbing, **not** schema SoT.

## Bot smoke steps

Profile already has `GrokTutor::_smoke` (2 Basic cards, tag `grok-smoke`). Do not add notes from this project.

```sh
.venv/bin/python -m pytest tests -q
GROK_ANKI_BEAT5_AUTO=1 GROK_ANKI_BEAT5_EXPORT_DIR=/workspace/grok-anki/out/beat5-export anki -b "$ANKI_BASE"
```

Expect timestamped md+json in that dir. Screenshot optional: `out/beat5-gui-proof.png`.

## Leave-alone list

- Card HTML / note fields off-box
- OpenEvidence, lessons, new cards, collection writes
- `.ankiaddon` publish / AnkiWeb
- Full-collection `*` / `deck:*` / 150k scans
- Queries outside `DESKTOP_SAMPLE_QUERIES` + `BOT_SMOKE_QUERIES`
- Merging `medicine::` / `CORE::` into `Med::`
- Deep deck paths as primary weakness unit
- Open in Grok.com path selection (Beat 3)
- Spike 1 Grok pane behavior
- `aggregator/` package
- Treating Bot `GrokTutor` as Desktop schema
- QFileDialog (not used; document if that changes)
