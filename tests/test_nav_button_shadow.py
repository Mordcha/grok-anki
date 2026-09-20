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


def test_nav_back_forward_are_module_functions() -> None:
    tree = ast.parse(REPORT.read_text(encoding="utf-8"))
    names = {
        n.name
        for n in tree.body
        if isinstance(n, ast.FunctionDef) and n.name in ("nav_back", "nav_forward")
    }
    assert names == {"nav_back", "nav_forward"}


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


def test_beat13_auto_flag_consumer_sets_env(tmp_path, monkeypatch) -> None:
    from addon import report_panel as rp

    flag = tmp_path / "Anki2" / "grok_anki_beat13_auto.flag"
    flag.parent.mkdir(parents=True)
    flag.write_text(
        "GROK_ANKI_BEAT13_AUTO=1\nGROK_ANKI_BEAT13_DUMP=/tmp/dump.txt\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.delenv("GROK_ANKI_BEAT13_AUTO", raising=False)
    monkeypatch.delenv("GROK_ANKI_BEAT13_DUMP", raising=False)
    assert rp._consume_beat13_auto_file() is True
    assert os.environ.get("GROK_ANKI_BEAT13_AUTO") == "1"
    assert os.environ.get("GROK_ANKI_BEAT13_DUMP") == "/tmp/dump.txt"
    assert not flag.exists()
