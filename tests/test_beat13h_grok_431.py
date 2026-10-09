"""Beat 13h: grok.com HTTP 431 — never send an over-long ?q= URL.

Root cause: report 'Grok' button → open_sanitized → https://grok.com/?q=<whole
prompt>. A 40-cluster collection prompt is ~9 KB encoded; grok.com/Cloudflare
answers 431 (QtWebEngine: 431 at 7299 chars). Pure-python + source checks.
"""
from __future__ import annotations

import ast
from pathlib import Path

from addon.local_agg import CardRow, build_collection_report
from addon.open_grok import (
    CLIPBOARD_HINT,
    GROK_LESSON_URL,
    GROK_ORIGIN,
    GROK_URL_MAX,
    PATH_CLIPBOARD,
    PATH_CLIPBOARD_BARE,
    PATH_EMBED,
    grok_prompt_url,
    open_clipboard_bare,
    open_sanitized,
    url_is_safe_for_grok,
)
from addon.sanitizer import build_prompt
from addon.web_profile import PROFILE_DIRNAME

ROOT = Path(__file__).resolve().parents[1]
PANE = ROOT / "addon" / "grok_pane.py"


class _Src:
    def __init__(self, rows):
        self._r = {i + 1: r for i, r in enumerate(rows)}

    def collection_card_ids(self, cap):
        return list(self._r)[:cap]

    def card_rows(self, ids):
        return [self._r[i] for i in ids]


def _big_prompt() -> str:
    rows = [
        CardRow(
            queue=(0, 1, 2, 2)[k % 4],
            factor=(1300, 1800, 2500)[k % 3],
            lapses=k % 5,
            ivl=1 + 7 * k,
            deck_name=f"Med::Deck {i}",
            tags=f"#AK_Step1_v12::#B&B::{i:02d}_Biochemistry_Topic_Name::Subtopic_{i}",
        )
        for i in range(60)
        for k in range(20)
    ]
    return build_prompt(build_collection_report(_Src(rows)))


def test_cap_is_well_under_measured_431():
    assert GROK_URL_MAX <= 2048
    assert GROK_URL_MAX < 7299  # QtWebEngine 431 threshold observed
    assert url_is_safe_for_grok(GROK_ORIGIN)
    assert url_is_safe_for_grok(GROK_LESSON_URL)
    assert not url_is_safe_for_grok("https://grok.com/?q=" + "x" * GROK_URL_MAX)
    assert not url_is_safe_for_grok("")
    assert not url_is_safe_for_grok(None)


def test_realistic_collection_prompt_would_have_431d():
    url = grok_prompt_url(_big_prompt())
    assert url is not None and len(url) > 7299


def test_long_prompt_loads_bare_grok_in_pane_and_copies():
    prompt = _big_prompt()
    seen, copied, notes = [], [], []
    result = open_sanitized(
        prompt,
        embed=lambda u: seen.append(("embed", u)) or True,
        open_url=lambda u: seen.append(("ext", u)) or True,
        copy_text=copied.append,
        notify=notes.append,
    )
    assert result.path == PATH_CLIPBOARD
    assert result.url == GROK_ORIGIN
    assert seen == [("embed", GROK_ORIGIN)]
    assert copied == [prompt.strip()]
    assert notes == [CLIPBOARD_HINT]


def test_long_prompt_pane_down_opens_bare_external():
    seen = []
    result = open_sanitized(
        _big_prompt(),
        embed=lambda u: False,
        open_url=lambda u: seen.append(u) or True,
        copy_text=lambda t: None,
        notify=lambda m: None,
    )
    assert result.path == PATH_CLIPBOARD
    assert seen == [GROK_ORIGIN]


def test_no_channel_ever_receives_oversized_url():
    for prompt in (_big_prompt(), "short aggregates", "y" * 3000):
        urls = []
        open_sanitized(
            prompt,
            embed=lambda u: urls.append(u) or False,
            open_url=lambda u: urls.append(u) or False,
            copy_text=lambda t: None,
            notify=lambda m: None,
        )
        assert urls and all(len(u) <= GROK_URL_MAX for u in urls), [len(u) for u in urls]


def test_short_prompt_still_prefills():
    seen = []
    result = open_sanitized(
        "Analyze these aggregates. Weak: A.",
        embed=lambda u: seen.append(u) or True,
        open_url=lambda u: True,
        copy_text=lambda t: None,
        notify=lambda m: None,
    )
    assert result.path == PATH_EMBED
    assert seen[0].startswith(GROK_ORIGIN + "/?q=")


def test_lesson_still_clipboard_bare():
    seen = []
    result = open_clipboard_bare(
        _big_prompt(),
        embed=lambda u: seen.append(u) or True,
        open_url=lambda u: True,
        copy_text=lambda t: None,
        notify=lambda m: None,
    )
    assert result.path == PATH_CLIPBOARD_BARE
    assert seen == [GROK_LESSON_URL]


def _fns():
    tree = ast.parse(PANE.read_text(encoding="utf-8"))
    return {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}


def test_pane_load_url_guards_before_seturl():
    body = ast.unparse(_fns()["load_url"])
    assert "if not url_is_safe_for_grok(url):" in body
    assert body.index("url_is_safe_for_grok(url)") < body.index("setUrl(QUrl(url))")


def test_tab_show_recovers_oversized_url():
    src = PANE.read_text(encoding="utf-8")
    assert "qconnect(dock.visibilityChanged, _recover_if_oversized)" in src
    body = ast.unparse(_fns()["_recover_if_oversized"])
    assert "url_is_safe_for_grok(current)" in body
    assert "setUrl(QUrl(GROK_URL))" in body
    for bad in ("setVisible", ".show()", "raise_"):
        assert bad not in body  # 13f: recovery never opens the dock


def test_pane_locks_profile_cookies_no_custom_headers():
    src = PANE.read_text(encoding="utf-8")
    assert PROFILE_DIRNAME == "grok_anki_web"
    assert 'QWebEngineProfile("grok_anki", mw)' in src
    assert "grok_web_storage_path(_anki_base())" in src
    assert "ForcePersistentCookies" in src
    assert 'GROK_URL = "https://grok.com"' in src
    for bad in ("setHttpHeader", "setHttpUserAgent", "setHttpAcceptLanguage", "setUrlRequestInterceptor"):
        assert bad not in src
