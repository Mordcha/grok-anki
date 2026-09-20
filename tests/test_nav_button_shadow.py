"""Beat 13 crash: UnboundLocalError when locals shadow nav_back()/nav_forward()."""
from __future__ import annotations

import ast
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "addon" / "report_panel.py"


def test_ensure_dock_does_not_shadow_nav_callbacks() -> None:
    src = REPORT.read_text(encoding="utf-8")
    assert "btn_back, btn_fwd = make_nav_buttons(body, nav_back, nav_forward)" in src
    assert "title_row.addWidget(btn_back)" in src
    assert "title_row.addWidget(btn_fwd)" in src
    assert "nav_back, nav_fwd = make_nav_buttons(body, nav_back, nav_forward)" not in src
    assert "def _consume_beat13_auto_file()" in src


def test_nav_back_forward_are_module_functions() -> None:
    tree = ast.parse(REPORT.read_text(encoding="utf-8"))
    names = {
        n.name
        for n in tree.body
        if isinstance(n, ast.FunctionDef) and n.name in ("nav_back", "nav_forward", "_consume_beat13_auto_file")
    }
    assert "nav_back" in names and "nav_forward" in names
    assert "_consume_beat13_auto_file" in names


def test_shadow_assignment_would_raise_unbound_local() -> None:
    def nav_back() -> str:
        return "ok"

    def make_nav_buttons(_parent, on_back, _on_fwd):
        return on_back, on_back

    def broken():
        nav_back, _nav_fwd = make_nav_buttons(None, nav_back, nav_back)  # noqa: F841
        return nav_back

    try:
        broken()
        raised = False
    except UnboundLocalError:
        raised = True
    assert raised

    def fixed():
        btn_back, _btn_fwd = make_nav_buttons(None, nav_back, nav_back)
        return btn_back()

    assert fixed() == "ok"


def test_beat13_auto_flag_file_roundtrip(tmp_path, monkeypatch) -> None:
    """Same KEY=VAL parse the Windows prove bat writes (no aqt import)."""
    flag = tmp_path / "grok_anki_beat13_auto.flag"
    flag.write_text(
        "GROK_ANKI_BEAT13_AUTO=1\nGROK_ANKI_BEAT13_DUMP=/tmp/dump.txt\n",
        encoding="utf-8",
    )
    monkeypatch.delenv("GROK_ANKI_BEAT13_AUTO", raising=False)
    monkeypatch.delenv("GROK_ANKI_BEAT13_DUMP", raising=False)
    raw = flag.read_text(encoding="utf-8")
    flag.unlink()
    for line in raw.splitlines():
        line = line.strip()
        if not line or "=" not in line:
            continue
        k, _, v = line.partition("=")
        os.environ[k.strip()] = v.strip()
    assert os.environ["GROK_ANKI_BEAT13_AUTO"] == "1"
    assert os.environ["GROK_ANKI_BEAT13_DUMP"] == "/tmp/dump.txt"
    assert not flag.exists()


def test_on_visibility_does_not_refresh():
    from pathlib import Path as _P
    import ast

    src = (_P(__file__).resolve().parents[1] / "addon" / "report_panel.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_on_visibility")
    names = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name)}
    assert "refresh" not in names
    assert "_sync_action" in names


def test_primary_buttons_not_stretch_weight_one():
    from pathlib import Path as _P

    src = (_P(__file__).resolve().parents[1] / "addon" / "report_panel.py").read_text(encoding="utf-8")
    assert "primary.addWidget(export_btn, 1)" not in src
    assert "setMaximumWidth(120)" in src
    assert "primary.addStretch(1)" in src
