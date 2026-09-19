"""Put back control for a floating QDockWidget. Hidden while docked."""

from __future__ import annotations

from aqt.qt import QDockWidget, QPushButton, QWidget, qconnect

from .chrome import BTN_PUT_BACK, TIP_PUT_BACK


def make_put_back_button(
    dock: QDockWidget, parent: QWidget, object_name: str
) -> QPushButton:
    btn = QPushButton(BTN_PUT_BACK, parent)
    btn.setObjectName(object_name)
    btn.setToolTip(TIP_PUT_BACK)
    btn.setVisible(bool(dock.isFloating()))

    def _put_back(_checked: bool = False) -> None:
        dock.setFloating(False)

    def _on_top(floating: bool) -> None:
        btn.setVisible(bool(floating))

    qconnect(btn.clicked, _put_back)
    qconnect(dock.topLevelChanged, _on_top)
    return btn
