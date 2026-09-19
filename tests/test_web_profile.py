from __future__ import annotations

from addon.web_profile import PROFILE_DIRNAME, grok_web_storage_path


def test_grok_web_storage_path_uses_anki_base(tmp_path):
    got = grok_web_storage_path(tmp_path / "Anki2")
    assert got == tmp_path / "Anki2" / PROFILE_DIRNAME
    assert got.name == "grok_anki_web"


def test_grok_web_storage_path_env(monkeypatch, tmp_path):
    monkeypatch.setenv("ANKI_BASE", str(tmp_path / "from-env"))
    assert grok_web_storage_path() == tmp_path / "from-env" / "grok_anki_web"


def test_grok_web_storage_path_arg_wins_over_env(monkeypatch, tmp_path):
    monkeypatch.setenv("ANKI_BASE", str(tmp_path / "env"))
    assert grok_web_storage_path(tmp_path / "arg") == tmp_path / "arg" / "grok_anki_web"


def test_profile_dirname_unchanged_beat8():
    assert PROFILE_DIRNAME == "grok_anki_web"


def test_default_is_under_anki2_not_oe(monkeypatch, tmp_path):
    monkeypatch.delenv("ANKI_BASE", raising=False)
    monkeypatch.setattr("addon.web_profile.Path.home", lambda: tmp_path)
    got = grok_web_storage_path()
    assert got == tmp_path / ".local" / "share" / "Anki2" / "grok_anki_web"
    assert "oe" not in str(got).lower()
    assert "cookie" not in str(got).lower()
