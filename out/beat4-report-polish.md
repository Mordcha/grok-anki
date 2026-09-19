# Beat 4 gate — report polish

Date: 2026-09-18
Repo: Mordcha/grok-anki
Code: `addon/` (package `grok_anki_spike1`, human_version 0.4.0-beat4)
Meter: SuperGrok

Quiet native report. Binary Strengths / Weaknesses kept as framing; score is a composite of ease, lapses, interval, due load, overdue fraction, reps. No card HTML / note fields. No collection writes. No OE, lessons, `.ankiaddon`, export. Allowlisted queries only (cap 200 internally).

## Composite score

`rank_clusters` uses `weakness_score` (higher = weaker).

```
score = mean_lapses
      + ease_gap
      + ivl_pressure
      + due_load
      + 3 * overdue_frac
      + lapse_density

ease_gap      = max(0, 250 - mean_ease) / 50   if mean_ease > 0 else 0
ivl_pressure  = min(5, 10 / mean_interval)     if mean_interval > 0 else 0
lapse_density = mean_lapses / mean_reps        if mean_reps > 0 else 0
due_load      = dueish / sampled               (0 if sampled=0)
overdue_frac  = overdue / sampled              (0 if no collection day clock)
```

Tiers from that score:

| Tier | When |
|---|---|
| `new` | no ease / lapses / reps and due_load=0 |
| `strong` | score < 2.0 |
| `watch` | 2.0 ≤ score < 5.0 |
| `weak` | score ≥ 5.0 |

Strengths = reviewed + `strong` (score ascending). Weaknesses = reviewed + `watch`/`weak` (score descending). Unreviewed clusters stay out of both lists.

## due / overdue (scheduling ints only)

`card.due` is never treated as field text or a wall-clock we invent:

| queue | `card.due` | overdue? |
|---|---|---|
| 0 new | new-card order | never |
| 1 learn | unix timestamp | not compared to `sched.today` (wrong unit) |
| 2 review / 3 day-learn | days since collection creation | yes iff `due < col.sched.today` |

If `col.sched.today` is missing, `overdue_frac=0` and due pressure is `due_load` (dueish/sampled). **This Bot prove has no overdue clock in the dump** (new smoke cards, queue 0). FakeSource tests cover both branches.

`reps=int(card.reps)` when present; else 0.

## Result (this host)

| Check | Result |
|---|---|
| Unit tests (fixtures, no Anki GUI) | **PASS** 69 |
| Tools → Grok Tutor report | **PASS** — Strengths / Weaknesses; **no** Sample counts |
| Dock lines | label + ease/lapses/ivl/due/[reps]/[overdue] + tier. No `query=`, no `n=sampled/count` |
| Bot `GrokTutor::_smoke` (2 new cards) | **PASS** `(no review signal yet)` — expected |
| Sampling | still CARD_CAP=200 internally; hidden unless `GROK_ANKI_SHOW_SAMPLES=1` |
| Sanitizer | same aggregates + reps/due_load/overdue/score/tier; refuses HTML-ish; no queries/fields |
| Live dump | `out/beat4-dump.txt` |
| Screenshot | `out/beat4-gui-proof.png` |

Dump (AUTO, samples hidden):

```
Grok Tutor report

Strengths
  (no review signal yet)

Weaknesses
  (no review signal yet)
```

## Toggle

```sh
mkdir -p "$ANKI_BASE/addons21"
ln -snf /path/to/grok-anki/addon "$ANKI_BASE/addons21/grok_anki_spike1"
anki -b "$ANKI_BASE"
```

- **Tools → Grok Tutor report** — dock. Refresh + Open in Grok.com (Beat 3, unchanged path selection).
- **Tools → Grok pane** — still separate.

AUTO (prove only):

```sh
GROK_ANKI_BEAT4_AUTO=1 GROK_ANKI_BEAT2_DUMP=/path/to/out/beat4-dump.txt anki -b "$ANKI_BASE"
```

Plumbing dump (optional): `GROK_ANKI_SHOW_SAMPLES=1`.

## What proves Ship

| Check | Expect |
|---|---|
| Unit tests | formula moves with lapses, ease gap, short ivl, due_load, overdue; format_report hides samples; sanitizer has new rate fields, no `query=` / HTML |
| Dock | Strengths / Weaknesses (or empty-signal stub). No Sample counts unless env |
| Lines | human stats; no `query=`, no `n=sampled/count`, no “cards evaluated” |
| Bot smoke | dock opens; new cards → `(no review signal yet)` |
| Reads | queue / factor / lapses / ivl / reps / due + `notes.tags` + deck name |
| Note fields | never `notesInfo`, never `flds`/`sfld`, never `card.note().fields` |
| Collection | no writes |

Bot collection is throwaway plumbing, **not** schema SoT.

## Bot smoke steps

Profile already has `GrokTutor::_smoke` (2 Basic cards, tag `grok-smoke`). Do not add notes from this project.

```sh
.venv/bin/python -m pytest tests -q
GROK_ANKI_BEAT4_AUTO=1 GROK_ANKI_BEAT2_DUMP=/workspace/grok-anki/out/beat4-dump.txt anki -b "$ANKI_BASE"
```

Dump must be Strengths / Weaknesses only (no Sample counts). Screenshot optional: `out/beat4-gui-proof.png`.

## Leave-alone list

- Card HTML / note fields off-box
- OpenEvidence, lessons, new cards, collection writes
- `.ankiaddon` publish / AnkiWeb / export
- Full-collection `*` / `deck:*` / 150k scans
- Queries outside `DESKTOP_SAMPLE_QUERIES` + `BOT_SMOKE_QUERIES`
- Merging `medicine::` / `CORE::` into `Med::`
- Deep deck paths as primary weakness unit
- Open in Grok.com path selection (Beat 3)
- Spike 1 Grok pane behavior
- `aggregator/` package
- Treating Bot `GrokTutor` as Desktop schema
