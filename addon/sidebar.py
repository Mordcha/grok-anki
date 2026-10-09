# Optional reviewer strip: current-card scheduling + grouping metadata only.
# Never reads or shows note fields / card HTML.

from __future__ import annotations

from aqt import gui_hooks, mw
from aqt.qt import QDockWidget, QLabel, Qt

from .dock_chrome import install_close_tracker
from .local_agg import ease_from_factor, format_card_meta
from .panel_state import CARD_DOCK, may_auto_show_card

_dock: QDockWidget | None = None
_label: QLabel | None = None
_last_rating: int | None = None
_did_setup = False


def _ensure_dock() -> QLabel:
    global _dock, _label
    if _label is not None:
        return _label
    lab = QLabel("no card", mw)
    lab.setWordWrap(True)
    lab.setObjectName("grok_anki_card_meta_label")
    lab.setMargin(8)
    dock = QDockWidget("Grok card", mw)
    dock.setObjectName(CARD_DOCK)
    dock.setAllowedAreas(
        Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea
    )
    dock.setMinimumWidth(200)
    dock.setWidget(lab)
    mw.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)
    dock.hide()
    # Beat 13f: title-bar close = user close → stays closed during review.
    install_close_tracker(dock)
    _dock = dock
    _label = lab
    return lab


def _tags_only(card) -> str:
    col = mw.col
    return col.db.scalar("select tags from notes where id = ?", card.nid) or ""


def _show_card(card) -> None:
    if card is None or mw.col is None:
        return
    lab = _ensure_dock()
    deck = mw.col.decks.name(card.did)
    tags = _tags_only(card)
    text = format_card_meta(
        str(deck),
        tags,
        ease=ease_from_factor(int(card.factor)),
        ivl=int(card.ivl),
        lapses=int(card.lapses),
        last_rating=_last_rating,
    )
    lab.setText(text)
    # Beat 13f: reviewer hooks update content only; never reopen a dock the
    # user closed (this strip or the Grok Tutor Report panel).
    if _dock is not None and may_auto_show_card():
        _dock.show()


def _on_question(reviewer) -> None:
    _show_card(getattr(reviewer, "card", None))


def _on_answer(reviewer, card, ease: int) -> None:
    global _last_rating
    _last_rating = int(ease)
    _show_card(card)


def _on_end() -> None:
    global _last_rating
    _last_rating = None
    if _label is not None:
        _label.setText("no card")
    if _dock is not None:
        _dock.hide()


def setup() -> None:
    global _did_setup
    if _did_setup:
        return
    _did_setup = True
    if hasattr(gui_hooks, "reviewer_did_show_question"):
        gui_hooks.reviewer_did_show_question.append(_on_question)
    if hasattr(gui_hooks, "reviewer_did_answer_card"):
        gui_hooks.reviewer_did_answer_card.append(_on_answer)
    if hasattr(gui_hooks, "reviewer_will_end"):
        gui_hooks.reviewer_will_end.append(_on_end)
