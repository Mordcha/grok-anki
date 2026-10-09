"""Persist Grok Tutor chrome prefs under the Anki data dir.

File: `{mw.pm.base}/grok_anki_prefs.json` (or $ANKI_BASE). Not inside
`grok_anki_web` (WebEngine profile — Beat 7 owner PASS, do not regress).
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

PREFS_FILENAME = "grok_anki_prefs.json"
SIDE_LEFT = "left"
SIDE_RIGHT = "right"
DEFAULT_SIDE = SIDE_RIGHT
VALID_SIDES = frozenset({SIDE_LEFT, SIDE_RIGHT})

OPEN_ON_STARTUP_KEY = "open_on_startup"
DEFAULT_OPEN_ON_STARTUP = True

_DEFAULTS: dict[str, Any] = {
    "dock_side": DEFAULT_SIDE,
    "last_export_dir": "",
    OPEN_ON_STARTUP_KEY: DEFAULT_OPEN_ON_STARTUP,
}


def prefs_path(anki_base: str | Path | None) -> Path | None:
    if not anki_base:
        env = (os.environ.get("ANKI_BASE") or "").strip()
        if env:
            return Path(env) / PREFS_FILENAME
        return None
    return Path(anki_base) / PREFS_FILENAME


def normalize_side(side: str | None) -> str:
    s = (side or "").strip().lower()
    if s in VALID_SIDES:
        return s
    return DEFAULT_SIDE


def _normalize_export_dir(value: object) -> str:
    if not isinstance(value, str):
        return ""
    return value.strip()


def normalize_open_on_startup(value: object) -> bool:
    """Bool pref; anything that is not a real bool falls back to the default (True)."""
    if isinstance(value, bool):
        return value
    return DEFAULT_OPEN_ON_STARTUP


def load_prefs(anki_base: str | Path | None) -> dict[str, Any]:
    path = prefs_path(anki_base)
    out = dict(_DEFAULTS)
    if path is None or not path.is_file():
        return out
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        return out
    if not isinstance(data, dict):
        return out
    out["dock_side"] = normalize_side(data.get("dock_side"))
    out["last_export_dir"] = _normalize_export_dir(data.get("last_export_dir"))
    out[OPEN_ON_STARTUP_KEY] = normalize_open_on_startup(
        data.get(OPEN_ON_STARTUP_KEY, DEFAULT_OPEN_ON_STARTUP)
    )
    return out


def save_prefs(anki_base: str | Path | None, prefs: dict[str, Any]) -> Path | None:
    """Merge `prefs` into the on-disk JSON. Never drop dock_side, last_export_dir,
    or open_on_startup."""
    path = prefs_path(anki_base)
    if path is None:
        return None
    current = load_prefs(anki_base)
    incoming = prefs or {}
    if "dock_side" in incoming:
        current["dock_side"] = normalize_side(incoming.get("dock_side"))
    if "last_export_dir" in incoming:
        current["last_export_dir"] = _normalize_export_dir(incoming.get("last_export_dir"))
    if OPEN_ON_STARTUP_KEY in incoming:
        current[OPEN_ON_STARTUP_KEY] = normalize_open_on_startup(incoming.get(OPEN_ON_STARTUP_KEY))
    body = {
        "dock_side": normalize_side(current.get("dock_side")),
        "last_export_dir": _normalize_export_dir(current.get("last_export_dir")),
        OPEN_ON_STARTUP_KEY: normalize_open_on_startup(current.get(OPEN_ON_STARTUP_KEY)),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(body, indent=2, sort_keys=True) + "\n"
    path.write_text(text, encoding="utf-8")
    return path


def anki_base_from_mw(mw: object | None) -> Path | None:
    if mw is None:
        env = (os.environ.get("ANKI_BASE") or "").strip()
        return Path(env) if env else None
    pm = getattr(mw, "pm", None)
    base = getattr(pm, "base", None)
    if not base:
        env = (os.environ.get("ANKI_BASE") or "").strip()
        return Path(env) if env else None
    return Path(base)


def open_on_startup(anki_base: str | Path | None) -> bool:
    return bool(load_prefs(anki_base).get(OPEN_ON_STARTUP_KEY, DEFAULT_OPEN_ON_STARTUP))
