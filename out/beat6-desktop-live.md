# Beat 6 gate — Desktop live install + Windows Open-in-Grok

Date: 2026-09-18
Host: **DESKTOP-L6JF65U** (owner Windows Desktop Anki) — not Dallin-Laptop
Profile: `PA School`
Code: private add-on copy `%APPDATA%\Anki2\addons21\grok_anki_spike1\` (from `addon/` @cbf3df1 / current main)
Meter: SuperGrok (prove-only; **no code patch**)

## Install

1. Copied `addon/` → `%APPDATA%\Anki2\addons21\grok_anki_spike1\` (+ `meta.json` enabled).
2. Restarted Anki with AUTO prove env (see below).
3. Tools → Grok Tutor report / Grok pane available after load.

## AnkiConnect allowlisted counts (live Desktop)

| Query | findCards count |
|---|---:|
| `tag:Med::Endeavor::Cardiovascular` | 1232 |
| `tag:Med::TOP200` | 1210 |
| `tag:UG::Asia` | 201 |
| `tag:linguistics::japanese::common` | 14526 |
| `tag:CNC::g/m-code` | 88 |

Bot `GrokTutor::_smoke` / `grok-smoke` = 0 on Desktop (expected).

## Report dock (real clusters)

Quiet Strengths / Weaknesses (no Sample counts). Composite tiers from scheduling sample (cap 200).

From `out/beat6-dock-dump.txt` / screenshot `out/beat6-dock-proof.png`:

```
Strengths
  (none)

Weaknesses
  linguistics::japanese::common  … weak
  Med::Endeavor::Cardiovascular::CoronaryArteryDisease  … weak
  Med::TOP200  … weak
  UG::Sovereign_State  … watch
```

**Tiers visible:** `weak` + `watch`. No `strong` in this allowlisted sample (honest). CNC sample was `new` (no review signal). No collection writes.

## Export

AUTO wrote under Desktop `Documents\GrokTutor\beat6-prove\export\`:

- `grok-tutor-report-20260918-202234.md` → repo sample `out/beat6-export-sample.md`
- `.json` → `out/beat6-export-sample.json`

Quiet md; JSON labels + rates/score/tier only (no query/fields/HTML).

## Open in Grok.com (Windows)

Dump `out/beat6-open-grok.txt`:

| Field | Value |
|---|---|
| **Path recorded** | **`PATH_EMBED`** |
| Prefill | `https://grok.com/?q=…` into existing QWebEngine Grok pane |
| Code patch | **none** — embed worked |

Fallbacks (`PATH_EXTERNAL_URL` / `PATH_CLIPBOARD`) not taken. No CEF / second embed. Report dock remains independent of WebEngine for Refresh/Export.

## AUTO recipe (prove)

```bat
set GROK_ANKI_BEAT5_AUTO=1
set GROK_ANKI_BEAT3_AUTO=1
set GROK_ANKI_BEAT5_PROOF=%USERPROFILE%\Documents\GrokTutor\beat6-prove\beat6-dock-proof.png
set GROK_ANKI_BEAT5_DUMP=%USERPROFILE%\Documents\GrokTutor\beat6-prove\beat6-dock-dump.txt
set GROK_ANKI_BEAT5_PROOF_DELAY_MS=5000
set GROK_ANKI_BEAT3_DUMP=%USERPROFILE%\Documents\GrokTutor\beat6-prove\beat6-open-grok.txt
set GROK_ANKI_BEAT5_EXPORT_DIR=%USERPROFILE%\Documents\GrokTutor\beat6-prove\export
"%LOCALAPPDATA%\Programs\Anki\anki.exe"
```

## What proves Ship

| Check | Result |
|---|---|
| Install into Desktop `addons21` | **PASS** |
| Real Med:: / UG / linguistics / CNC counts | **PASS** (AnkiConnect) |
| Dock tiers (weak/watch) on real data | **PASS** (`out/beat6-dock-proof.png`) |
| Export md+json | **PASS** |
| Open-in-Grok path | **`PATH_EMBED`** |
| Collection writes / OE / `.ankiaddon` / fields off-box | none |
| Code change | none (prove-only) |

## Note

Mean ease on some Desktop clusters reads low vs classic SM-2 250% (FSRS / factor mix). Ranking still produced weak/watch tiers; not a Beat 6 block.
