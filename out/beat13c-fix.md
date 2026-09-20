# Beat 13c gate — FIX PASS

Date: 2026-09-20
Repo: Mordcha/grok-anki
Code: `0.14.2-beat13c`
Meter: Bot (SuperGrok Build twice no-op’d writes; Bot implemented)
SoT: https://app.notion.com/p/3e19edbe455280f39a27d1db96241075

## Six fixes
1. Pie: muted `#c0c0c0`; dock Chart.js labels no counts; PDF `.grok-pie-legend` counts (`display:none` screen / print table)
2. D/S `D9.4  S0.1d`
3. Export: no Explorer/xdg-open unless `GROK_ANKI_*_REVEAL=1`
4. Nav bordered min 28px radius 6
5. `_on_visibility` → `_sync_action` only (no refresh)
6. Primary buttons max 120px + stretches (no stretch weight 1)

## Bot
`.venv/bin/python -m pytest tests/ -q` → **215 passed**, 1 skipped.

## Desktop
ONE prove after push (owner Anki closed).
