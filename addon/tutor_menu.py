"""One Tools → Grok Tutor submenu. Report / Grok pane / This deck / Dock side."""

from __future__ import annotations

from aqt import mw
from aqt.qt import QAction, QMenu, qconnect

from .chrome import (
    MENU_DOCK_LEFT,
    MENU_DOCK_RIGHT,
    TIP_DOCK_LEFT,
    TIP_DOCK_RIGHT,
    TOOLS_MENU,
    ordered_insert_index,
)
from .dock_chrome import current_side, load_side_from_disk, set_global_dock_side
from .prefs import SIDE_LEFT, SIDE_RIGHT

_menu: QMenu | None = None
_actions: dict[str, QAction] = {}
_did_setup = False


def grok_tutor_menu() -> QMenu:
    global _menu
    if _menu is not None:
        return _menu
    menu = mw.form.menuTools.addMenu(TOOLS_MENU)
    menu.setObjectName("grok_anki_tutor_menu")
    menu.setTitle(TOOLS_MENU)
    _menu = menu
    return menu


def add_tutor_action(action: QAction, name: str) -> None:
    """Insert into the Grok Tutor submenu, keeping TOOLS_MENU_ACTIONS order."""
    menu = grok_tutor_menu()
    action.setObjectName(f"grok_anki_menu_{name}")
    existing_names: list[str] = []
    existing_actions = list(menu.actions())
    for act in existing_actions:
        on = act.objectName() or ""
        if on.startswith("grok_anki_menu_"):
            existing_names.append(on[len("grok_anki_menu_") :])
        else:
            existing_names.append(act.text())
    idx = ordered_insert_index(existing_names, name)
    if idx < len(existing_actions):
        menu.insertAction(existing_actions[idx], action)
    else:
        menu.addAction(action)
    _actions[name] = action


def sync_side_actions(side: str | None = None) -> None:
    s = side or current_side()
    left = _actions.get(MENU_DOCK_LEFT)
    right = _actions.get(MENU_DOCK_RIGHT)
    if left is not None:
        left.setChecked(s == SIDE_LEFT)
    if right is not None:
        right.setChecked(s == SIDE_RIGHT)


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
