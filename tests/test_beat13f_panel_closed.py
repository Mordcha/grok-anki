"""Beat 13f: user-closed panel stays closed during review; Open panel on startup.

Pure-python: prefs + panel_state are Qt-free; everything else is AST/source.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

from addon import panel_state
from addon.chrome import (
    CHECKABLE_MENU_ACTIONS,
    HUMAN_VERSION,
    MENU_OPEN_ON_STARTUP,
    TOOLS_MENU_ACTIONS,
)
from addon.prefs import (
    DEFAULT_OPEN_ON_STARTUP,
    OPEN_ON_STARTUP_KEY,
    PREFS_FILENAME,
    load_prefs,
    open_on_startup,
    save_prefs,
)

ROOT = Path(__file__).resolve().parents[1]
ADDON = ROOT / "addon"

# Hooks that fire automatically during review / state changes / refreshes.
AUTO_HOOK_PREFIXES = (
    "reviewer_",
    "state_did_change",
    "state_will_change",
    "state_shortcuts_will_change",
    "card_will_show",
    "overview_did_refresh",
    "deck_browser_did_render",
    "operation_did_execute",
    "focus_did_change",
    "collection_did_load",
)
GUARD_NAMES = {"may_auto_show", "may_auto_show_card", "is_user_closed"}


# ---------------------------------------------------------------- prefs


def test_open_on_startup_default_true(tmp_path):
    assert DEFAULT_OPEN_ON_STARTUP is True
    assert OPEN_ON_STARTUP_KEY == "open_on_startup"
    assert load_prefs(tmp_path)[OPEN_ON_STARTUP_KEY] is True
    assert open_on_startup(tmp_path) is True
    assert open_on_startup(None) in (True, False)  # env-dependent, never raises


def test_open_on_startup_roundtrip_and_merge(tmp_path):
    save_prefs(tmp_path, {"dock_side": "left", "last_export_dir": "/x"})
    path = save_prefs(tmp_path, {OPEN_ON_STARTUP_KEY: False})
    assert path is not None and path.name == PREFS_FILENAME
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data[OPEN_ON_STARTUP_KEY] is False
    assert data["dock_side"] == "left"
    assert data["last_export_dir"] == "/x"
    assert open_on_startup(tmp_path) is False
    # Other saves must not clobber it.
    save_prefs(tmp_path, {"dock_side": "right"})
    assert open_on_startup(tmp_path) is False
    save_prefs(tmp_path, {OPEN_ON_STARTUP_KEY: True})
    assert open_on_startup(tmp_path) is True


def test_open_on_startup_bad_values_default_true(tmp_path):
    (tmp_path / PREFS_FILENAME).write_text(
        json.dumps({"dock_side": "left", OPEN_ON_STARTUP_KEY: "nope"}), encoding="utf-8"
    )
    assert open_on_startup(tmp_path) is True
    (tmp_path / PREFS_FILENAME).write_text("{broken", encoding="utf-8")
    assert open_on_startup(tmp_path) is True


# ---------------------------------------------------------------- panel_state


def test_panel_state_user_closed_flag():
    panel_state.reset()
    r = panel_state.REPORT_DOCK
    assert r == "grok_anki_report"
    assert panel_state.may_auto_show(r)
    assert panel_state.may_auto_show_card()
    panel_state.mark_user_closed(r)
    assert panel_state.is_user_closed(r)
    assert not panel_state.may_auto_show(r)
    # Report closed → reviewer card strip must not pop up either.
    assert not panel_state.may_auto_show_card()
    panel_state.mark_user_opened(r)
    assert panel_state.may_auto_show(r)
    panel_state.mark_user_closed(panel_state.CARD_DOCK)
    assert not panel_state.may_auto_show_card()
    panel_state.mark_user_opened(r, panel_state.CARD_DOCK)
    assert panel_state.may_auto_show_card()
    panel_state.reset()


# ---------------------------------------------------------------- menu


def test_menu_has_open_on_startup_toggle():
    assert MENU_OPEN_ON_STARTUP == "Open panel on startup"
    assert MENU_OPEN_ON_STARTUP in CHECKABLE_MENU_ACTIONS
    assert TOOLS_MENU_ACTIONS.index(MENU_OPEN_ON_STARTUP) < TOOLS_MENU_ACTIONS.index("---")
    src = (ADDON / "tutor_menu.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    setup = next(
        n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "setup"
    )
    body = ast.unparse(setup)
    assert "QAction(MENU_OPEN_ON_STARTUP" in body
    assert "setCheckable(True)" in body
    assert "add_tutor_action(startup, MENU_OPEN_ON_STARTUP)" in body
    assert "sync_open_on_startup_action()" in body
    assert "_set_open_on_startup" in body
    assert "save_prefs(base, {OPEN_ON_STARTUP_KEY: bool(checked)})" in src
    assert "act.setChecked(open_on_startup(" in src
    # Beat 13b lock still holds.
    assert "MENU_SEPARATOR" in src


def test_version_bumped():
    assert HUMAN_VERSION == "0.14.10-beat13k"
    manifest = json.loads((ADDON / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["human_version"] == "0.14.10-beat13k"


# ---------------------------------------------------------------- source checks


def _hooked_functions() -> list[tuple[Path, str, str]]:
    """(file, hook_name, fn_name) for every gui_hooks.<auto hook>.append(fn)."""
    out = []
    for path in sorted(ADDON.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
                continue
            if node.func.attr != "append" or not node.args:
                continue
            target = node.func.value
            hook = target.attr if isinstance(target, ast.Attribute) else ""
            if not hook.startswith(AUTO_HOOK_PREFIXES):
                continue
            arg = node.args[0]
            if isinstance(arg, ast.Name):
                out.append((path, hook, arg.id))
    return out


def _functions(path: Path) -> dict[str, ast.FunctionDef]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}


def _reachable(fns: dict[str, ast.FunctionDef], start: str) -> set[str]:
    seen: set[str] = set()
    todo = [start]
    while todo:
        name = todo.pop()
        if name in seen or name not in fns:
            continue
        seen.add(name)
        for n in ast.walk(fns[name]):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
                todo.append(n.func.id)
    return seen


def _is_show_call(call: ast.Call) -> bool:
    f = call.func
    if isinstance(f, ast.Attribute):
        if f.attr in ("show", "raise_", "activateWindow"):
            return True
        if f.attr == "setVisible":
            arg = call.args[0] if call.args else None
            return not (isinstance(arg, ast.Constant) and arg.value is False)
    if isinstance(f, ast.Name) and f.id in (
        "raise_report_dock",
        "raise_grok_dock",
        "focus_pane",
        "load_url",
        "_open_this_deck",
        "_set_mode_visible",
        "_toggle",
        "_user_open",
    ):
        return True
    return False


def _guarded(fn: ast.FunctionDef, call: ast.Call) -> bool:
    """True if `call` sits under an `if` whose test uses a user-closed guard."""
    parents: dict[ast.AST, ast.AST] = {}
    for p in ast.walk(fn):
        for c in ast.iter_child_nodes(p):
            parents[c] = p
    node: ast.AST = call
    while node in parents:
        node = parents[node]
        if isinstance(node, ast.If):
            names = {n.id for n in ast.walk(node.test) if isinstance(n, ast.Name)}
            if names & GUARD_NAMES:
                return True
    return False


def test_review_hooks_exist_and_are_found():
    hooked = _hooked_functions()
    names = {(p.name, h) for p, h, _ in hooked}
    assert ("sidebar.py", "reviewer_did_show_question") in names
    assert ("sidebar.py", "reviewer_did_answer_card") in names


def test_review_hooks_never_reopen_user_closed_docks():
    bad = []
    for path, hook, fn_name in _hooked_functions():
        fns = _functions(path)
        for name in _reachable(fns, fn_name):
            fn = fns[name]
            for call in (n for n in ast.walk(fn) if isinstance(n, ast.Call)):
                if _is_show_call(call) and not _guarded(fn, call):
                    bad.append(f"{path.name}:{hook}->{name}:{call.lineno}")
    assert bad == []


def test_report_panel_not_registered_on_review_or_state_hooks():
    src = (ADDON / "report_panel.py").read_text(encoding="utf-8")
    for hook in ("reviewer_did_show_question", "reviewer_did_answer_card", "state_did_change"):
        assert hook not in src
    gp = (ADDON / "grok_pane.py").read_text(encoding="utf-8")
    for hook in ("reviewer_", "state_did_change"):
        assert hook not in gp


def test_sidebar_show_is_guarded():
    src = (ADDON / "sidebar.py").read_text(encoding="utf-8")
    assert "if _dock is not None and may_auto_show_card():" in src
    assert "install_close_tracker(dock)" in src


def test_raise_helpers_respect_user_closed():
    fns = _functions(ADDON / "dock_chrome.py")
    for name, const in (("raise_report_dock", "REPORT_DOCK"), ("raise_grok_dock", "GROK_DOCK")):
        body = ast.unparse(fns[name])
        first = fns[name].body[1] if isinstance(fns[name].body[0], ast.Expr) else fns[name].body[0]
        assert isinstance(first, ast.If)
        assert f"is_user_closed({const})" in ast.unparse(first.test)
        assert "setVisible(True)" in body
    side = ast.unparse(fns["apply_side_to_dock"])
    assert "is_user_closed(dock.objectName())" in side
    # Close button → user-closed flag, installed for every registered dock.
    assert "QEvent.Type.Close" in ast.unparse(fns["eventFilter"]) or "QEvent.Type.Close" in (
        ADDON / "dock_chrome.py"
    ).read_text(encoding="utf-8")
    assert "install_close_tracker(dock)" in ast.unparse(fns["configure_dock"])


def test_explicit_opens_clear_flag_and_menu_uncheck_sets_it():
    fns = _functions(ADDON / "report_panel.py")
    for name in ("_open_this_deck", "_set_mode_visible", "_set_mode"):
        assert "_user_open()" in ast.unparse(fns[name]), name
    toggle = ast.unparse(fns["_toggle"])
    assert "_user_open()" in toggle
    assert "mark_user_closed(REPORT_DOCK)" in toggle
    gfns = _functions(ADDON / "grok_pane.py")
    for name in ("load_url", "focus_pane"):
        assert "mark_user_opened(GROK_DOCK)" in ast.unparse(gfns[name]), name
    assert "mark_user_closed(GROK_DOCK)" in ast.unparse(gfns["_toggle"])


def test_startup_open_obeys_pref_and_user_close():
    fns = _functions(ADDON / "report_panel.py")
    body = ast.unparse(fns["_startup_open"])
    assert "open_on_startup(anki_base_from_mw(mw))" in body
    assert "is_user_closed(REPORT_DOCK)" in body
    # Pref check comes before any setVisible(True).
    assert body.index("open_on_startup(") < body.index("setVisible(True)")
    setup_src = ast.unparse(fns["_setup_startup_open"])
    assert "profile_did_open" in setup_src
    assert "_startup_open" in setup_src


def test_auto_prove_openers_respect_user_close():
    src = (ADDON / "report_panel.py").read_text(encoding="utf-8")
    assert "if not is_user_closed(REPORT_DOCK):\n                dock.setVisible(True)" in src
    gp = (ADDON / "grok_pane.py").read_text(encoding="utf-8")
    assert "if dock is not None and not is_user_closed(GROK_DOCK):" in gp


@pytest.mark.parametrize("rel", ["addon/report_panel.py", "addon/grok_pane.py", "addon/sidebar.py"])
def test_no_collection_writes_added(rel):
    src = (ROOT / rel).read_text(encoding="utf-8")
    for bad in ("update_note(", "flush()", "col.save(", "set_config(", "remove_notes("):
        assert bad not in src
