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
| Unit tests (fixtures, no Anki GUI) | **PASS** 82 (1 skipped) |
| Dock **Export** button | **PASS** — next to Refresh / Open in Grok.com |
| AUTO no dialog | **PASS** — `GROK_ANKI_BEAT5_AUTO=1` + `GROK_ANKI_BEAT5_EXPORT_DIR` |
| Markdown | quiet Strengths / Weaknesses; **no** Sample counts / `query=` |
| JSON | labels + counts/rates + score + tier; **no** `query` / fields / HTML |
| Bot `GrokTutor::_smoke` (2 new cards) | **PASS** md `(no review signal yet)`; JSON two `GrokTutor` clusters `count=2` `tier=new` |
| Live files | `out/beat5-export/grok-tutor-report-20260918-195300.md` + `.json` |
| Screenshot (empty-signal, pre-seed) | `out/beat5-gui-proof.png` |
| Dock tiers proof | `out/beat5-dock-proof.png` + `out/beat5-dock-dump.txt` — **PASS** strong / watch / weak |

Exported markdown (AUTO):

```
# Grok Tutor report

## Strengths
(no review signal yet)

## Weaknesses
(no review signal yet)
```

## Dock tiers proof

Throwaway Bot Anki (`ANKI_BASE=/home/box/.local/share/Anki2`) seeded for **prove only**. Not schema SoT. Product still does not write the collection.

Six reviewed cards in `GrokTutor::_prove` (allowlisted tags). Existing `GrokTutor::_smoke` / `grok-smoke` (2 new cards) left untouched.

| Label | factor | lapses | ivl | reps | queue | due vs `sched.today` | Tier |
|---|---|---|---|---|---|---|---|
| `Med::TOP200` | 2600 | 0 | 21 | 8 | 2 | future | **strong** |
| `UG::Asia` | 2300 | 1 | 10 | 5 | 2 | future | **watch** |
| `Med::Endeavor::Cardiovascular` | 1800 | 4 | 3 | 5 | 2 | overdue | **weak** |

AUTO opens the dock, Refresh, grabs the dock widget (else mw):

```sh
GROK_ANKI_BEAT5_PROOF=/workspace/grok-anki/out/beat5-dock-proof.png \
GROK_ANKI_BEAT5_DUMP=/workspace/grok-anki/out/beat5-dock-dump.txt \
anki -b "$ANKI_BASE"
```

| Artifact | Result |
|---|---|
| `out/beat5-dock-proof.png` | Grok Tutor report dock; Refresh / Open in Grok.com / Export; **no** Sample counts |
| `out/beat5-dock-dump.txt` | same quiet text as the dock |
| Tiers visible | **yes** — Strengths `strong`; Weaknesses `weak` then `watch` |
| Empty-signal stub | **absent** (not `(no review signal yet)`) |

Dump sample (AUTO, 2026-09-18):

```
Grok Tutor report

Strengths
  Med::TOP200  ease 260  lapses 0.00  ivl 21d  due 100%  reps 8.0  strong

Weaknesses
  Med::Endeavor::Cardiovascular  ease 180  lapses 4.00  ivl 3d  due 100%  reps 5.0  overdue 100%  weak
  UG::Asia  ease 230  lapses 1.00  ivl 10d  due 100%  reps 5.0  watch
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
| Dock | Export button; Strengths / Weaknesses with **strong / watch / weak** when reviewed (empty-signal stub only if unreviewed) |
| Dock tiers proof | `out/beat5-dock-proof.png` + `out/beat5-dock-dump.txt` |
| Files | `.md` + `.json` under default or AUTO dir |
| Reads | same allowlisted scheduling attrs as Beat 4 |
| Note fields | never `notesInfo`, never `flds`/`sfld`, never `card.note().fields` |
| Collection | no writes |
| Grok path | Beat 3 sanitizer / embed-url-clipboard unchanged |

Bot collection is throwaway plumbing, **not** schema SoT.

## Bot smoke steps

Profile already has `GrokTutor::_smoke` (2 Basic cards, tag `grok-smoke`). This Finish also used a **prove-only** seed (`GrokTutor::_prove`: `Med::TOP200`, `Med::Endeavor::Cardiovascular`, `UG::Asia`) so the dock can show tiers. Do not treat that seed as schema SoT. Product paths still do not write the collection.

```sh
.venv/bin/python -m pytest tests -q
GROK_ANKI_BEAT5_AUTO=1 GROK_ANKI_BEAT5_EXPORT_DIR=/workspace/grok-anki/out/beat5-export anki -b "$ANKI_BASE"
GROK_ANKI_BEAT5_PROOF=/workspace/grok-anki/out/beat5-dock-proof.png \
GROK_ANKI_BEAT5_DUMP=/workspace/grok-anki/out/beat5-dock-dump.txt \
anki -b "$ANKI_BASE"
```

Expect timestamped md+json in the export dir. Dock tiers: `out/beat5-dock-proof.png` + `out/beat5-dock-dump.txt`. Empty-signal screenshot remains `out/beat5-gui-proof.png`.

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
