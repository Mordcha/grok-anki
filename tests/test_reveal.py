from __future__ import annotations

from pathlib import Path

from addon.export_report import reveal_in_file_manager


def test_reveal_windows_explorer_select(tmp_path):
    dest = tmp_path / "grok-tutor-report.md"
    dest.write_text("x", encoding="utf-8")
    seen: list[list[str]] = []
    cmd = reveal_in_file_manager(
        dest,
        platform="win32",
        runner=lambda argv, **_k: seen.append(list(argv)),
    )
    assert cmd[0] == "explorer"
    assert cmd[1].startswith("/select,")
    assert str(dest) in cmd[1]
    assert seen == [cmd]


def test_reveal_windows_startfile_fallback(tmp_path):
    dest = tmp_path / "out.md"
    dest.write_text("x", encoding="utf-8")
    started: list[str] = []

    def boom(argv, **_k):
        raise OSError("no explorer")

    cmd = reveal_in_file_manager(
        dest,
        platform="win32",
        runner=boom,
        startfile=lambda p: started.append(p),
    )
    assert cmd[0] == "explorer"
    assert started == [str(dest.parent)]


def test_reveal_linux_xdg_open_dir(tmp_path):
    dest = tmp_path / "nested" / "out.md"
    dest.parent.mkdir()
    dest.write_text("x", encoding="utf-8")
    seen: list[list[str]] = []
    cmd = reveal_in_file_manager(
        dest,
        platform="linux",
        runner=lambda argv, **_k: seen.append(list(argv)),
    )
    assert cmd == ["xdg-open", str(dest.parent)]
    assert seen == [cmd]
    assert cmd[1] != str(dest)


def test_reveal_command_is_file_manager_only(tmp_path):
    dest = tmp_path / "a.md"
    dest.write_text("x", encoding="utf-8")
    linux = reveal_in_file_manager(
        dest, platform="linux", runner=lambda argv, **_k: None
    )
    win = reveal_in_file_manager(
        dest, platform="win32", runner=lambda argv, **_k: None
    )
    assert linux[0] == "xdg-open"
    assert win[0] == "explorer"
    assert win[1].startswith("/select,")
