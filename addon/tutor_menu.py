"""Top-level Grok Tutor menubar menu (after Help).

Checkable toggles first (Report, Grok pane, Dock left/right), divider, then
alpha non-toggles (Collection, Export, Lesson, This deck).
"""

from __future__ import annotations

from aqt import mw
from aqt.qt import QAction, QMenu, qconnect

from .chrome import (
    MENU_DOCK_LEFT,
    MENU_DOCK_RIGHT,
    MENU_OPEN_ON_STARTUP,
    MENU_SEPARATOR,
    MENU_THIS_DECK,
    NONTOGGLE_MENU_ACTIONS,
    TIP_DOCK_LEFT,
    TIP_DOCK_RIGHT,
    TIP_OPEN_ON_STARTUP,
    TOOLS_MENU,
    TOOLS_MENU_MNEMONIC,
    ordered_insert_index,
)
from .dock_chrome import current_side, load_side_from_disk, set_global_dock_side
from .prefs import (
    OPEN_ON_STARTUP_KEY,
    SIDE_LEFT,
    SIDE_RIGHT,
    anki_base_from_mw,
    open_on_startup,
    save_prefs,
)

_menu: QMenu | None = None
_actions: dict[str, QAction] = {}
_did_setup = False
_toggle_separator = False


def _insert_after_help(menubar, menu: QMenu) -> None:
    """Place Grok Tutor after Help, like AnKing. Falls back to addMenu (end)."""
    help_menu = getattr(mw.form, "menuHelp", None)
    if help_menu is None:
        menubar.addMenu(menu)
        return
    help_action = help_menu.menuAction()
    actions = list(menubar.actions())
    try:
        idx = actions.index(help_action)
    except ValueError:
        menubar.addMenu(menu)
        return
    if idx + 1 < len(actions):
        menubar.insertMenu(actions[idx + 1], menu)
    else:
        menubar.addMenu(menu)


def grok_tutor_menu() -> QMenu:
    global _menu
    if _menu is not None:
        return _menu
    menubar = mw.form.menubar
    menu = QMenu(TOOLS_MENU_MNEMONIC, menubar)
    menu.setObjectName("grok_anki_tutor_menu")
    menu.setTitle(TOOLS_MENU_MNEMONIC)
    try:
        menu.menuAction().setText(TOOLS_MENU_MNEMONIC)
    except Exception:
        pass
    _insert_after_help(menubar, menu)
    _menu = menu
    return menu


def menu_dump_lines() -> list[str]:
    """AUTO prove: menubar parent, not Tools."""
    mnemonic = TOOLS_MENU_MNEMONIC
    try:
        if _menu is not None:
            mnemonic = _menu.menuAction().text() or _menu.title() or TOOLS_MENU_MNEMONIC
    except Exception:
        mnemonic = TOOLS_MENU_MNEMONIC
    lines = [
        "menu_objectName=grok_anki_tutor_menu",
        f"menu_title={TOOLS_MENU}",
        f"menu_title_mnemonic={mnemonic}",
        f"menu_mnemonic={int('&' in (mnemonic or ''))}",
        "menu_access_key=G",
    ]
    if _menu is None:
        lines.append("menu_parent=missing")
        lines.append("menu_under_tools=1")
        lines.append("menu_under_menubar=0")
        return lines
    parent = _menu.parent()
    pname = ""
    pclass = ""
    if parent is not None:
        pname = parent.objectName() or ""
        pclass = type(parent).__name__
    lines.append(f"menu_parent={pname or pclass}")
    lines.append(f"menu_parent_class={pclass}")
    under_tools = 0
    under_bar = 0
    try:
        tools = getattr(mw.form, "menuTools", None)
        if tools is not None and parent is tools:
            under_tools = 1
        if tools is not None:
            for act in tools.actions():
                if act.menu() is _menu:
                    under_tools = 1
                    break
    except Exception:
        pass
    try:
        bar = getattr(mw.form, "menubar", None)
        if bar is not None and parent is bar:
            under_bar = 1
        if bar is not None:
            for act in bar.actions():
                if act.menu() is _menu:
                    under_bar = 1
                    break
    except Exception:
        pass
    lines.append(f"menu_under_tools={under_tools}")
    lines.append(f"menu_under_menubar={under_bar}")
    return lines


def _ensure_toggle_separator(menu: QMenu) -> None:
    """Horizontal divider after checkable toggles, before alpha non-toggles."""
    global _toggle_separator
    acts = list(menu.actions())
    nontoggle = set(NONTOGGLE_MENU_ACTIONS)
    first_nontoggle = None
    for act in acts:
        if act.isSeparator():
            continue
        on = act.objectName() or ""
        name = on[len("grok_anki_menu_") :] if on.startswith("grok_anki_menu_") else act.text()
        if name in nontoggle or name == MENU_THIS_DECK:
            first_nontoggle = act
            break
    if first_nontoggle is None:
        return
    idx = acts.index(first_nontoggle)
    if idx > 0 and acts[idx - 1].isSeparator():
        _toggle_separator = True
        return
    menu.insertSeparator(first_nontoggle)
    _toggle_separator = True


def add_tutor_action(action: QAction, name: str) -> None:
    """Insert into the Grok Tutor submenu, keeping TOOLS_MENU_ACTIONS order."""
    menu = grok_tutor_menu()
    action.setObjectName(f"grok_anki_menu_{name}")
    existing_names: list[str] = []
    existing_actions = list(menu.actions())
    for act in existing_actions:
        if act.isSeparator():
            continue
        on = act.objectName() or ""
        if on.startswith("grok_anki_menu_"):
            existing_names.append(on[len("grok_anki_menu_") :])
        else:
            existing_names.append(act.text())
    idx = ordered_insert_index(existing_names, name)
    # Map idx in non-separator names back onto the live action list.
    named_i = 0
    insert_before = None
    for act in existing_actions:
        if act.isSeparator():
            continue
        if named_i == idx:
            insert_before = act
            break
        named_i += 1
    if insert_before is not None:
        menu.insertAction(insert_before, action)
    else:
        menu.addAction(action)
    _actions[name] = action
    if name != MENU_SEPARATOR:
        _ensure_toggle_separator(menu)


def sync_side_actions(side: str | None = None) -> None:
    s = side or current_side()
    left = _actions.get(MENU_DOCK_LEFT)
    right = _actions.get(MENU_DOCK_RIGHT)
    if left is not None:
        left.setChecked(s == SIDE_LEFT)
    if right is not None:
        right.setChecked(s == SIDE_RIGHT)


def _set_open_on_startup(checked: bool) -> None:
    """Persist prefs `open_on_startup` (grok_anki_prefs.json). Not grok_anki_web."""
    base = anki_base_from_mw(mw)
    if base is not None:
        save_prefs(base, {OPEN_ON_STARTUP_KEY: bool(checked)})
    sync_open_on_startup_action()


def sync_open_on_startup_action() -> None:
    act = _actions.get(MENU_OPEN_ON_STARTUP)
    if act is None:
        return
    try:
        act.setChecked(open_on_startup(anki_base_from_mw(mw)))
    except Exception:
        pass


def setup() -> None:
    global _did_setup
    if _did_setup:
        return
    _did_setup = True
    load_side_from_disk()
    grok_tutor_menu()

    left = QAction(MENU_DOCK_LEFT, mw)
    left.setCheckable(True)
    left.setToolTip(TIP_DOCK_LEFT)
    qconnect(left.triggered, lambda _=False: set_global_dock_side(SIDE_LEFT))
    add_tutor_action(left, MENU_DOCK_LEFT)

    right = QAction(MENU_DOCK_RIGHT, mw)
    right.setCheckable(True)
    right.setToolTip(TIP_DOCK_RIGHT)
    qconnect(right.triggered, lambda _=False: set_global_dock_side(SIDE_RIGHT))
    add_tutor_action(right, MENU_DOCK_RIGHT)
    sync_side_actions()

    startup = QAction(MENU_OPEN_ON_STARTUP, mw)
    startup.setCheckable(True)
    startup.setToolTip(TIP_OPEN_ON_STARTUP)
    qconnect(startup.triggered, lambda checked=False: _set_open_on_startup(bool(checked)))
    add_tutor_action(startup, MENU_OPEN_ON_STARTUP)
    sync_open_on_startup_action()
