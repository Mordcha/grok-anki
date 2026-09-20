from __future__ import annotations

from urllib.parse import unquote

import pytest

from addon.open_grok import (
    CLIPBOARD_HINT,
    GROK_LESSON_URL,
    GROK_ORIGIN,
    LESSON_CLIPBOARD_HINT,
    LESSON_URL_MAX,
    PATH_CLIPBOARD,
    PATH_CLIPBOARD_BARE,
    PATH_EMBED,
    PATH_EXTERNAL_URL,
    PATH_LESSON_PANEL,
    grok_prompt_url,
    open_clipboard_bare,
    open_sanitized,
    select_path,
)


def _assert_lesson_bare_url(url: str) -> None:
    """Lesson URL is origin or ?mode=auto. Never ?q= with fronts."""
    assert url in (GROK_ORIGIN, GROK_LESSON_URL)
    assert "?q=" not in url
    assert url.startswith(GROK_ORIGIN)
    assert len(url) <= LESSON_URL_MAX
    if "?" in url:
        assert "mode=auto" in url


def test_prefill_url_uses_documented_q_param():
    url = grok_prompt_url("hello world\nline2")
    assert url is not None
    assert url.startswith("https://grok.com/?q=")
    assert "prompt=" not in url
    decoded = unquote(url.split("=", 1)[1])
    assert decoded == "hello world\nline2"


def test_no_param_means_no_prefill_url():
    assert grok_prompt_url("hello", param="") is None
    assert grok_prompt_url("hello", param=None) is None
    assert grok_prompt_url("  ", param="q") is None


def test_select_path_prefers_embed_then_external_then_clipboard():
    assert select_path(embed_ok=True, prefill_url=True) == PATH_EMBED
    assert select_path(embed_ok=False, prefill_url=True) == PATH_EXTERNAL_URL
    assert select_path(embed_ok=True, prefill_url=False) == PATH_CLIPBOARD
    assert select_path(embed_ok=False, prefill_url=False) == PATH_CLIPBOARD


def test_open_embed_wins_when_seturl_works():
    seen = []
    result = open_sanitized(
        "aggregates only",
        embed=lambda u: seen.append(("embed", u)) or True,
        open_url=lambda u: seen.append(("ext", u)) or True,
        copy_text=lambda t: seen.append(("copy", t)),
        notify=lambda m: seen.append(("note", m)),
    )
    assert result.path == PATH_EMBED
    assert result.url.startswith("https://grok.com/?q=")
    assert seen == [("embed", result.url)]


def test_open_falls_through_to_external_url():
    seen = []
    result = open_sanitized(
        "aggregates only",
        embed=lambda u: False,
        open_url=lambda u: seen.append(u) or True,
        copy_text=lambda t: seen.append(("copy", t)),
        notify=lambda m: seen.append(("note", m)),
    )
    assert result.path == PATH_EXTERNAL_URL
    assert seen == [result.url]
    assert "q=" in result.url


def test_embed_exception_falls_through_to_external():
    result = open_sanitized(
        "aggregates only",
        embed=lambda u: (_ for _ in ()).throw(RuntimeError("webengine down")),
        open_url=lambda u: True,
        copy_text=lambda t: None,
        notify=lambda m: None,
    )
    assert result.path == PATH_EXTERNAL_URL


def test_no_prefill_param_copies_clipboard_and_opens_bare_grok():
    copied = []
    opened = []
    notes = []
    result = open_sanitized(
        "aggregates only",
        prompt_param="",
        embed=lambda u: opened.append(("embed", u)) or True,
        open_url=lambda u: opened.append(u) or True,
        copy_text=lambda t: copied.append(t),
        notify=lambda m: notes.append(m),
    )
    assert result.path == PATH_CLIPBOARD
    assert result.url == GROK_ORIGIN
    assert copied == ["aggregates only"]
    assert opened == [GROK_ORIGIN]
    assert notes == [CLIPBOARD_HINT]


def test_lesson_clipboard_bare_never_builds_q_url():
    copied = []
    opened = []
    notes = []
    huge = ("front text " * 80 + "\n") * 200
    would = grok_prompt_url(huge)
    assert would is not None
    assert would.startswith("https://grok.com/?q=")
    assert len(would) > 2000
    result = open_clipboard_bare(
        huge,
        embed=lambda u: opened.append(("embed", u)) or True,
        open_url=lambda u: opened.append(("ext", u)) or True,
        copy_text=lambda t: copied.append(t),
        notify=lambda m: notes.append(m),
    )
    assert result.path == PATH_CLIPBOARD_BARE
    _assert_lesson_bare_url(result.url)
    assert copied == [huge.strip()]
    assert opened == [("embed", result.url)]
    assert notes == [LESSON_CLIPBOARD_HINT]
    assert PATH_LESSON_PANEL.startswith("PATH_")


def test_lesson_clipboard_bare_falls_back_to_open_url():
    opened = []
    result = open_clipboard_bare(
        "lesson prompt",
        embed=lambda u: False,
        open_url=lambda u: opened.append(u) or True,
        copy_text=lambda t: None,
        notify=lambda m: None,
    )
    assert result.path == PATH_CLIPBOARD_BARE
    _assert_lesson_bare_url(result.url)
    assert opened == [result.url]


def test_empty_prompt_refused():
    with pytest.raises(ValueError, match="empty"):
        open_sanitized("  ", embed=lambda u: True, open_url=lambda u: True)
    with pytest.raises(ValueError, match="empty"):
        open_clipboard_bare("  ", embed=lambda u: True, open_url=lambda u: True)


def test_both_channels_fail_uses_clipboard():
    copied = []
    notes = []
    result = open_sanitized(
        "aggregates only",
        embed=lambda u: False,
        open_url=lambda u: False,
        copy_text=lambda t: copied.append(t),
        notify=lambda m: notes.append(m),
    )
    assert result.path == PATH_CLIPBOARD
    assert copied == ["aggregates only"]
    assert notes == [CLIPBOARD_HINT]
