"""Beat 13b: MENU_SEPARATOR must be imported into tutor_menu (owner Startup Failed)."""
from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TUTOR = ROOT / "addon" / "tutor_menu.py"
CHROME = ROOT / "addon" / "chrome.py"


def test_menu_separator_defined_in_chrome() -> None:
    src = CHROME.read_text(encoding="utf-8")
    assert 'MENU_SEPARATOR = "---"' in src


def test_tutor_menu_imports_menu_separator() -> None:
    tree = ast.parse(TUTOR.read_text(encoding="utf-8"))
    imported: set[str] = set()
    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and node.module == "chrome":
            for alias in node.names:
                imported.add(alias.name)
    assert "MENU_SEPARATOR" in imported


def test_add_tutor_action_compares_separator_without_nameerror() -> None:
    """Compile-time: tutor_menu body references MENU_SEPARATOR as a Load name."""
    tree = ast.parse(TUTOR.read_text(encoding="utf-8"))
    loads = {
        n.id
        for n in ast.walk(tree)
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id == "MENU_SEPARATOR"
    }
    assert loads == {"MENU_SEPARATOR"}
