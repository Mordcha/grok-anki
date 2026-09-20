"""Persistent QWebEngine storage path. Qt-free helper; grok_pane wires the profile.

Cookies stay in WebEngine's on-disk profile. No OE scrape. No Python cookie read.
"""

from __future__ import annotations

import os
from pathlib import Path

PROFILE_DIRNAME = "grok_anki_web"
# Tutor report webview — must not clobber grok.com cookies.
REPORT_PROFILE_DIRNAME = "grok_anki_report"


def _anki2_base(anki_base: str | Path | None = None) -> Path:
    if anki_base:
        return Path(anki_base)
    env = (os.environ.get("ANKI_BASE") or "").strip()
    if env:
        return Path(env)
    return Path.home() / ".local" / "share" / "Anki2"


def grok_web_storage_path(anki_base: str | Path | None = None) -> Path:
    """Anki data dir / grok_anki_web (mw.pm.base), else $ANKI_BASE, else default Anki2.

    Desktop prove: this directory must exist after the Grok pane loads, and
    grok.com login must survive an Anki restart (cookies inside this tree only).
    """
    return _anki2_base(anki_base) / PROFILE_DIRNAME


def report_web_storage_path(anki_base: str | Path | None = None) -> Path:
    """Separate persistent profile for the Tutor report webview (not grok_anki_web)."""
    return _anki2_base(anki_base) / REPORT_PROFILE_DIRNAME
