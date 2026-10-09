"""Open grok.com with a sanitized prompt.

Prefill URL (observed, not invented): https://grok.com/?q=URL_ENCODED_PROMPT
auto-submits. ?prompt= is a documented no-op — do not use it.

Path constants record which channel actually ran:
  PATH_EMBED         — existing QWebEngine Grok pane, setUrl(prefill)
  PATH_EXTERNAL_URL  — QDesktopServices / webbrowser with prefill URL
  PATH_CLIPBOARD     — no usable prefill; copy prompt, open bare grok.com
  PATH_CLIPBOARD_BARE — Lesson: copy prompt, load bare grok.com (no ?q=).
  PATH_LESSON_PANEL  — in-panel Lesson HTML (dump flag; not a grok.com URL)
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from urllib.parse import quote

PATH_EMBED = "PATH_EMBED"
PATH_EXTERNAL_URL = "PATH_EXTERNAL_URL"
PATH_CLIPBOARD = "PATH_CLIPBOARD"
PATH_CLIPBOARD_BARE = "PATH_CLIPBOARD_BARE"
PATH_LESSON_PANEL = "PATH_LESSON_PANEL"

GROK_ORIGIN = "https://grok.com"
# Observed 2026-08-05 on grok.com (q auto-submits; prompt= is noop).
GROK_PROMPT_PARAM = "q"
# Lesson Auto via tiny URL (no prompt param). 27 chars, under LESSON_URL_MAX.
GROK_LESSON_URL = "https://grok.com/?mode=auto"
# grok.com/?q= 414s on long Lesson fronts. Bare origin stays tiny.
LESSON_URL_MAX = 32
# Beat 13h: grok.com (Cloudflare) answers HTTP 431 for long ?q= URLs.
# Measured 2026-10-09: curl (no cookies) 200 at 7765 chars, 431 at 7788;
# QtWebEngine (Anki pane) 431 at 7299 chars — browser headers + cookies count
# toward the same limit. Prefill only when the whole URL is well under that.
GROK_URL_MAX = 2048

CLIPBOARD_HINT = "prompt copied — paste in Grok"
LESSON_CLIPBOARD_HINT = "paste Lesson (Ctrl+V)"


@dataclass(frozen=True)
class OpenResult:
    path: str
    url: str
    prompt: str


def url_is_safe_for_grok(url: str | None) -> bool:
    """True if `url` is short enough that grok.com will not 431 it."""
    return bool(url) and len(url) <= GROK_URL_MAX


def grok_prompt_url(prompt: str, *, param: str | None = GROK_PROMPT_PARAM) -> str | None:
    """Prefill URL, or None if no documented prompt param exists."""
    name = (param or "").strip()
    if not name:
        return None
    text = (prompt or "").strip()
    if not text:
        return None
    return f"{GROK_ORIGIN}/?{name}={quote(text, safe='')}"


def select_path(*, embed_ok: bool, prefill_url: bool) -> str:
    if prefill_url and embed_ok:
        return PATH_EMBED
    if prefill_url:
        return PATH_EXTERNAL_URL
    return PATH_CLIPBOARD


def _try(fn: Callable[[str], bool], url: str) -> bool:
    try:
        return bool(fn(url))
    except Exception:
        return False


def _default_embed(url: str) -> bool:
    from . import grok_pane

    return bool(grok_pane.load_url(url))


def _default_open(url: str) -> bool:
    try:
        from aqt.qt import QDesktopServices, QUrl

        return bool(QDesktopServices.openUrl(QUrl(url)))
    except Exception:
        pass
    import webbrowser

    return bool(webbrowser.open(url))


def _default_copy(text: str) -> None:
    try:
        from aqt.qt import QGuiApplication

        cb = QGuiApplication.clipboard()
        if cb is not None:
            cb.setText(text)
            return
    except Exception:
        pass


def _default_notify(msg: str) -> None:
    try:
        from aqt.utils import tooltip

        tooltip(msg, period=8000)
    except Exception:
        pass


def open_sanitized(
    prompt: str,
    *,
    prompt_param: str | None = GROK_PROMPT_PARAM,
    embed: Callable[[str], bool] | None = None,
    open_url: Callable[[str], bool] | None = None,
    copy_text: Callable[[str], None] | None = None,
    notify: Callable[[str], None] | None = None,
) -> OpenResult:
    text = (prompt or "").strip()
    if not text:
        raise ValueError("empty prompt refused")

    embed_fn = embed if embed is not None else _default_embed
    open_fn = open_url if open_url is not None else _default_open
    copy_fn = copy_text if copy_text is not None else _default_copy
    notify_fn = notify if notify is not None else _default_notify

    url = grok_prompt_url(text, param=prompt_param)
    if url is not None and url_is_safe_for_grok(url):
        if _try(embed_fn, url):
            return OpenResult(PATH_EMBED, url, text)
        if _try(open_fn, url):
            return OpenResult(PATH_EXTERNAL_URL, url, text)

    if url is not None and not url_is_safe_for_grok(url):
        # Beat 13h: prompt too long for ?q= (HTTP 431). Copy it and load bare
        # grok.com in the pane (external browser only if the pane is down).
        copy_fn(text)
        if not _try(embed_fn, GROK_ORIGIN):
            try:
                open_fn(GROK_ORIGIN)
            except Exception:
                pass
        notify_fn(CLIPBOARD_HINT)
        return OpenResult(PATH_CLIPBOARD, GROK_ORIGIN, text)

    copy_fn(text)
    try:
        open_fn(GROK_ORIGIN)
    except Exception:
        pass
    notify_fn(CLIPBOARD_HINT)
    return OpenResult(PATH_CLIPBOARD, GROK_ORIGIN, text)


def open_clipboard_bare(
    prompt: str,
    *,
    embed: Callable[[str], bool] | None = None,
    open_url: Callable[[str], bool] | None = None,
    copy_text: Callable[[str], None] | None = None,
    notify: Callable[[str], None] | None = None,
    hint: str = LESSON_CLIPBOARD_HINT,
) -> OpenResult:
    """Lesson path: never grok_prompt_url / never ?q=. Copy + load ?mode=auto."""
    text = (prompt or "").strip()
    if not text:
        raise ValueError("empty prompt refused")

    embed_fn = embed if embed is not None else _default_embed
    open_fn = open_url if open_url is not None else _default_open
    copy_fn = copy_text if copy_text is not None else _default_copy
    notify_fn = notify if notify is not None else _default_notify

    copy_fn(text)
    dest = GROK_LESSON_URL
    if not _try(embed_fn, dest):
        try:
            open_fn(dest)
        except Exception:
            pass
    notify_fn(hint or LESSON_CLIPBOARD_HINT)
    return OpenResult(PATH_CLIPBOARD_BARE, dest, text)
