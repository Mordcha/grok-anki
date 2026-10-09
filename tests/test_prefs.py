"""Dock-side prefs persist under Anki base. Not grok_anki_web."""

from __future__ import annotations

import json

from addon.prefs import (
    DEFAULT_SIDE,
    PREFS_FILENAME,
    SIDE_LEFT,
    SIDE_RIGHT,
    load_prefs,
    normalize_side,
    prefs_path,
    save_prefs,
)
from addon.web_profile import PROFILE_DIRNAME, grok_web_storage_path


def test_default_side_is_right():
    assert DEFAULT_SIDE == SIDE_RIGHT == "right"
    assert normalize_side(None) == "right"
    assert normalize_side("LEFT") == "left"
    assert normalize_side("nope") == "right"


def test_prefs_roundtrip_left(tmp_path):
    path = save_prefs(tmp_path, {"dock_side": "left"})
    assert path is not None
    assert path.name == PREFS_FILENAME == "grok_anki_prefs.json"
    assert path.parent == tmp_path
    assert PROFILE_DIRNAME not in path.parts
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["dock_side"] == SIDE_LEFT
    loaded = load_prefs(tmp_path)
    assert loaded["dock_side"] == SIDE_LEFT


def test_prefs_missing_file_defaults_right(tmp_path):
    assert load_prefs(tmp_path)["dock_side"] == SIDE_RIGHT


def test_prefs_corrupt_json_defaults_right(tmp_path):
    (tmp_path / PREFS_FILENAME).write_text("{not json", encoding="utf-8")
    assert load_prefs(tmp_path)["dock_side"] == SIDE_RIGHT


def test_prefs_not_inside_web_profile(tmp_path):
    web = grok_web_storage_path(tmp_path)
    pref = prefs_path(tmp_path)
    assert pref is not None
    assert pref != web
    assert pref.parent == web.parent
    assert pref.name == "grok_anki_prefs.json"
    assert web.name == "grok_anki_web"
    save_prefs(tmp_path, {"dock_side": "left"})
    assert not web.exists()
    assert pref.is_file()


def test_last_export_dir_roundtrip_and_merge(tmp_path):
    assert load_prefs(tmp_path)["last_export_dir"] == ""
    export_dir = str(tmp_path / "exports")
    save_prefs(tmp_path, {"dock_side": "left"})
    save_prefs(tmp_path, {"last_export_dir": export_dir})
    loaded = load_prefs(tmp_path)
    assert loaded["dock_side"] == SIDE_LEFT
    assert loaded["last_export_dir"] == export_dir
    save_prefs(tmp_path, {"dock_side": "right"})
    loaded = load_prefs(tmp_path)
    assert loaded["dock_side"] == SIDE_RIGHT
    assert loaded["last_export_dir"] == export_dir
    data = json.loads((tmp_path / PREFS_FILENAME).read_text(encoding="utf-8"))
    assert set(data) == {"dock_side", "last_export_dir", "open_on_startup"}
    assert data["open_on_startup"] is True
