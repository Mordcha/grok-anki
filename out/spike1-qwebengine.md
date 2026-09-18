# Spike 1 gate — QWebEngineView × grok.com

Date: 2026-09-17
Repo: Mordcha/grok-anki
Code: `addon/` (package `grok_anki_spike1`)
Meter: SuperGrok

Not the analysis engine. No aggregator, sanitizer, report, AnkiConnect, or collection IO.

## Result (this host)

**PASS — not a hard-block.** Anki 26.09.2 ships QWebEngineView. `https://grok.com` loaded as a top-level page.

| Check | Result |
|---|---|
| `from aqt.qt import QWebEngineView` | PASS (Anki 26.09.2, Qt 6.11.0 / PyQt 6.11.0) |
| Construct `QWebEngineView` | PASS |
| `load(https://grok.com)` `loadFinished` | PASS `True` |
| Final URL | `https://grok.com/` |
| Title | `Grok` |
| HTML | 621726 bytes, `cdn.grok.com` present |
| System Python `PyQt6` | FAIL (irrelevant — Anki bundles its own) |
| Live Anki GUI (throwaway `ANKI_BASE`, AUTO harness) | **PASS** — right dock titled Grok shows grok.com (“What should we explore?”). Proof: `out/spike1-gui-proof.png`. Tools menu toggle also wired. |
| Windows desktop | **not run here** |

Hard-block is **import or construct** of `QWebEngineView`. That did not fire on this Linux Anki 26.09.2 install.

X-Frame-Options / iframe rules do not apply: this is a real Qt WebEngine view, not an iframe inside the reviewer.

## Prove steps

Use Anki’s bundled interpreter, not system Python.

```sh
ANKI_PY=/path/to/Anki/python/bin/python3   # Linux tarball: share/anki/python/bin/python3
APP=/path/to/Anki/app_packages
export PYTHONPATH="$APP"
export QTWEBENGINEPROCESS_PATH="$APP/PyQt6/Qt6/libexec/QtWebEngineProcess"
export LD_LIBRARY_PATH="$APP/PyQt6/Qt6/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export QTWEBENGINE_DISABLE_SANDBOX=1       # containers / no user namespaces
export QT_QPA_PLATFORM=offscreen           # headless prove only
```

1. Import

```sh
"$ANKI_PY" -c "from aqt.qt import QWebEngineView; print(QWebEngineView)"
```

Expect: class prints. Fail: `ImportError` → hard-block.

2. Load grok.com (offscreen is enough to prove the engine; it is not the Anki HUD)

Expect: `loadFinished True`, URL `https://grok.com/`, title `Grok`.

This session (Linux, `QT_QPA_PLATFORM=offscreen`, sandbox off): that expect line matched.

3. Install the add-on into a **throwaway** `ANKI_BASE` (never a live collection):

```sh
mkdir -p "$ANKI_BASE/addons21"
ln -s /path/to/grok-anki/addon "$ANKI_BASE/addons21/grok_anki_spike1"
anki -b "$ANKI_BASE"
```

Tools → **Grok pane (Spike 1)**. Dock right. Page is grok.com (login wall is still a pass).

4. Hard-block path: Tools menu still appears. Click → Anki tooltip (8s):

`Spike 1 hard-block: QWebEngineView unavailable. Cannot frame grok.com. See out/spike1-qwebengine.md.`

No Chromium fallback. No `webbrowser.open`. No other embed.

## Expected pass / fail

| Case | Expect |
|---|---|
| Official Anki 26 Qt6, Tools toggle | **Pass** — dock, grok.com (or grok.com login) |
| Import `QWebEngineView` fails | **Hard-block** — HUD + this doc. Stop. |
| Construct/start `QtWebEngineProcess` fails | **Hard-block** — same HUD, exception name in tooltip |
| grok.com 4xx/5xx / login wall | **Pass for this spike** — engine framed the URL |
| grok.com never paints (blank, SSL kill) | **Fail product-wise, not an import hard-block** — record URL + `loadFinished` |
| Qt5-only / WebEngine stripped | **Hard-block** (Anki itself often will not start) |
| System `pip install PyQt6` without Anki | Out of scope. Add-on runs inside Anki. |

Stock Anki 26 reviewer **is** a `QWebEngineView`. ImportError after Anki has painted the deck list is unlikely. Construction / sandbox / GPU is the realistic Linux miss.

## Windows / Linux

**Linux (proved here)**

- Anki 26.09.2 tarball: `app_packages/PyQt6` includes `QtWebEngineWidgets` + `QtWebEngineProcess`.
- Default add-ons dir: `~/.local/share/Anki2/addons21/` unless `ANKI_BASE` or `anki -b`.
- Container/no-dbus: `QTWEBENGINE_DISABLE_SANDBOX=1`. This prove also saw Vulkan/WebGL blocklist + missing system bus; page still loaded.
- Wayland/X11: run Anki as usual; do not force `offscreen` for the real pane.

**Windows (not executed here)**

- Official Anki 26 Qt6 ships WebEngine. Expect **pass** on import + construct.
- Add-ons dir: `%APPDATA%\Anki2\addons21\grok_anki_spike1\` (`ANKI_BASE` if set).
- Symlink: `mklink /D` (Developer Mode or admin) or copy `addon\` to that folder.
- GPU/WebEngine crashes: Anki’s own reviewer would also be broken; that is a host issue, not a second embed.

## Leave-alone list

Do not build in this spike (and this tree still must not):

- Local aggregator / mw.col reads for stats
- Sanitizer / prompt builder
- Report view
- AnkiConnect (read or write)
- Collection writes, imports, tag/deck edits
- Card HTML, images, audio, note fields off-box
- OpenEvidence
- `.ankiaddon` publish / AnkiWeb
- Live collection / Keel packets / prefixes
- Analysis engine (Amboss-like tutor is later)
- External-browser fallback, CEF, or any non-QtWebEngine embed
