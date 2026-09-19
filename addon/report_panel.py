# Local Qt report dock. Open Grok is embed-first (pane / URL / clipboard).

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from aqt import mw
from aqt.qt import (
    QAction,
    QApplication,
    QDockWidget,
    QHBoxLayout,
    QLabel,
    QPushButton,
    Qt,
    QTimer,
    QVBoxLayout,
    QWidget,
    qconnect,
)
from aqt.utils import tooltip

from .chrome import (
    BTN_COLLECTION,
    BTN_EXPORT,
    BTN_OPEN_GROK,
    BTN_REFRESH,
    BTN_THIS_DECK,
    DOCK_MIN_WIDTH,
    DOCK_TITLE,
    HUMAN_VERSION,
    MENU_REPORT,
    MENU_THIS_DECK,
    TIP_COLLECTION,
    TIP_EXPORT,
    TIP_OPEN_GROK,
    TIP_REFRESH,
    TIP_REPORT_ACTION,
    TIP_THIS_DECK,
    TIP_THIS_DECK_ACTION,
    TOOLS_MENU,
    status_line,
)
from .dock_chrome import current_side, qt_area, register_dock, set_global_dock_side
from .export_report import default_export_dir, export_report, reveal_in_file_manager
from .local_agg import (
    MODE_COLLECTION,
    MODE_DECK,
    AnkiColSource,
    build_collection_report,
    build_deck_report,
    current_deck_name,
    format_report,
)
from .tutor_menu import add_tutor_action
from .open_grok import OpenResult, open_sanitized
from .put_back import make_put_back_button
from .report_html import format_report_html
from .sanitizer import build_prompt
from .web_profile import grok_web_storage_path

try:
    from aqt.qt import QTextBrowser
except ImportError:  # pragma: no cover - Anki Qt6 always has this
    QTextBrowser = None

try:
    from aqt.qt import QButtonGroup
except ImportError:
    QButtonGroup = None

from aqt.qt import QTextEdit

_dock: QDockWidget | None = None
_text: QTextEdit | None = None
_status: QLabel | None = None
_action: QAction | None = None
_lib_btn: QPushButton | None = None
_deck_btn: QPushButton | None = None
_put_back: QPushButton | None = None
_mode: str = MODE_COLLECTION
_did_setup = False


def _sync_action(visible: bool) -> None:
    if _action is not None:
        _action.setChecked(visible)


def _sync_mode_buttons() -> None:
    if _lib_btn is not None:
        _lib_btn.setChecked(_mode == MODE_COLLECTION)
    if _deck_btn is not None:
        _deck_btn.setChecked(_mode == MODE_DECK)


def _anki_base() -> Path | None:
    pm = getattr(mw, "pm", None)
    base = getattr(pm, "base", None)
    if not base:
        return None
    return Path(base)


def _auto_env() -> bool:
    keys = (
        "GROK_ANKI_BEAT8_AUTO",
        "GROK_ANKI_BEAT7_AUTO",
        "GROK_ANKI_BEAT5_AUTO",
        "GROK_ANKI_BEAT4_AUTO",
        "GROK_ANKI_BEAT3_AUTO",
        "GROK_ANKI_BEAT2_AUTO",
    )
    return any(os.environ.get(k) == "1" for k in keys)


def _current_report():
    col = getattr(mw, "col", None)
    if col is None:
        return None
    src = AnkiColSource(col)
    if _mode == MODE_DECK:
        name = current_deck_name(col)
        return build_deck_report(src, name)
    return build_collection_report(src)


def _dump_beat3(result: OpenResult) -> None:
    dump = os.environ.get("GROK_ANKI_BEAT3_DUMP")
    if not dump:
        return
    body = f"path={result.path}\nurl={result.url}\n---\n{result.prompt}"
    if not body.endswith("\n"):
        body += "\n"
    try:
        Path(dump).write_text(body, encoding="utf-8")
    except OSError:
        pass


def _mark_updated() -> str:
    """Quiet title/status courtesy line. No yellow flash, no 'Updated' banner."""
    ts = datetime.now().strftime("%H:%M:%S")
    line = status_line(ts)
    if _status is not None:
        _status.setText(line)
        _status.setStyleSheet("")
    if _dock is not None:
        _dock.setWindowTitle(line)
    return line


def _set_report_text(plain: str, rich: str | None = None) -> None:
    if _text is None:
        return
    if rich and hasattr(_text, "setHtml"):
        _text.setHtml(rich)
    else:
        _text.setPlainText(plain)


def _chrome_dump() -> str:
    lines = [
        f"version={HUMAN_VERSION}",
        f"mode={_mode}",
        f"dock_side={current_side()}",
        f"min_width={_dock.minimumWidth() if _dock is not None else DOCK_MIN_WIDTH}",
        f"dock_min_const={DOCK_MIN_WIDTH}",
        f"tools_menu={TOOLS_MENU}",
        "status_flash=0",
        f"web_profile={grok_web_storage_path(_anki_base())}",
    ]
    if _status is not None:
        lines.append(f"status={_status.text()}")
        lines.append(f"status_stylesheet={_status.styleSheet()}")
    if _dock is not None:
        lines.append(f"dock_title={_dock.windowTitle()}")
        lines.append(f"floating={bool(_dock.isFloating())}")
    body = _dock.widget() if _dock is not None else None
    if body is not None:
        for btn in body.findChildren(QPushButton):
            lines.append(
                f"btn\t{btn.objectName()}\t{btn.text()}\t{btn.toolTip()}\t"
                f"visible={int(btn.isVisible())}"
            )
    lines.append("--- html ---")
    if _text is not None:
        html = _text.toHtml() if hasattr(_text, "toHtml") else _text.toPlainText()
        lines.append(html)
    return "\n".join(lines) + "\n"


def _write_dump() -> None:
    dump = (
        os.environ.get("GROK_ANKI_BEAT8_DUMP")
        or os.environ.get("GROK_ANKI_BEAT7_DUMP")
        or os.environ.get("GROK_ANKI_BEAT2_DUMP")
        or os.environ.get("GROK_ANKI_BEAT5_DUMP")
    )
    if not dump:
        return
    try:
        if os.environ.get("GROK_ANKI_BEAT8_DUMP") or os.environ.get("GROK_ANKI_BEAT7_DUMP"):
            Path(dump).write_text(_chrome_dump(), encoding="utf-8")
        elif _text is not None:
            Path(dump).write_text(_text.toPlainText(), encoding="utf-8")
    except OSError:
        pass


def refresh() -> None:
    """Always rebuild + show an updated cue. Never a silent no-op."""
    global _text
    if _text is None:
        _ensure_dock()
    if _text is None:
        return
    col = getattr(mw, "col", None)
    if col is None:
        _set_report_text("Grok Tutor report\n\nNo collection open.\n")
        _mark_updated()
        _write_dump()
        return
    try:
        report = _current_report()
        plain = format_report(report)
        rich = None
        try:
            rich = format_report_html(report)
        except Exception:
            rich = None
        _set_report_text(plain, rich)
    except Exception as e:
        _set_report_text(f"Grok Tutor report\n\nerror={type(e).__name__}: {e}\n")
        tooltip(f"Grok Tutor report failed: {type(e).__name__}", period=5000)
    _mark_updated()
    _write_dump()


def _set_mode(mode: str) -> None:
    global _mode
    _mode = mode
    _sync_mode_buttons()
    refresh()


def _grab_proof(path: str | None = None) -> None:
    """AUTO prove: grab dock (else mw) after refresh. No collection writes."""
    dest_s = path or os.environ.get("GROK_ANKI_BEAT8_PROOF") or os.environ.get(
        "GROK_ANKI_BEAT7_PROOF"
    ) or os.environ.get("GROK_ANKI_BEAT5_PROOF")
    if not dest_s:
        return
    try:
        dest = Path(dest_s)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if _dock is not None:
            _dock.setVisible(True)
            _dock.raise_()
            try:
                narrow = os.environ.get("GROK_ANKI_BEAT8_NARROW") == "1"
                target_w = DOCK_MIN_WIDTH if narrow else 620
                mw.resizeDocks([_dock], [target_w], Qt.Orientation.Horizontal)
            except Exception:
                pass
        try:
            mw.resize(1280, 800)
        except Exception:
            pass
        QApplication.processEvents()
        target = _dock if _dock is not None else mw
        pix = target.grab()
        if pix is None or pix.width() < 300:
            pix = mw.grab()
        if not pix.save(str(dest), "PNG"):
            pix = mw.grab()
            pix.save(str(dest), "PNG")
        _write_dump()
    except Exception as e:
        try:
            Path(dest_s + ".err").write_text(f"{type(e).__name__}: {e}\n", encoding="utf-8")
        except OSError:
            pass


def export_current() -> None:
    """Write quiet report md+json to default dir, then open the folder."""
    col = getattr(mw, "col", None)
    if col is None:
        tooltip("No collection open.", period=4000)
        return
    try:
        report = _current_report()
        dest = default_export_dir(anki_base=_anki_base())
        result = export_report(report, dest)
    except Exception as e:
        tooltip(f"Export failed: {type(e).__name__}", period=5000)
        return
    if _text is not None:
        try:
            _set_report_text(format_report(report), format_report_html(report))
        except Exception:
            pass
    tooltip(f"Saved report: {result.markdown_path}", period=6000)
    _mark_updated()
    if _auto_env() and os.environ.get("GROK_ANKI_BEAT8_REVEAL") != "1" and os.environ.get(
        "GROK_ANKI_BEAT7_REVEAL"
    ) != "1":
        return
    try:
        reveal_in_file_manager(result.markdown_path)
    except Exception:
        pass


def open_in_grok() -> None:
    col = getattr(mw, "col", None)
    if col is None:
        tooltip("No collection open.", period=4000)
        return
    try:
        report = _current_report()
        prompt = build_prompt(report)
        result = open_sanitized(prompt)
    except Exception as e:
        tooltip(f"Open Grok failed: {type(e).__name__}", period=5000)
        dump = os.environ.get("GROK_ANKI_BEAT3_DUMP")
        if dump:
            try:
                Path(dump).write_text(
                    f"path=ERROR\nerror={type(e).__name__}: {e}\n", encoding="utf-8"
                )
            except OSError:
                pass
        return
    if _text is not None:
        try:
            _set_report_text(format_report(report), format_report_html(report))
        except Exception:
            pass
    _dump_beat3(result)
    _mark_updated()


def _on_visibility(visible: bool) -> None:
    _sync_action(visible)
    if visible:
        refresh()


def _mk_btn(parent: QWidget, text: str, tip: str, name: str, handler) -> QPushButton:
    btn = QPushButton(text, parent)
    btn.setObjectName(name)
    btn.setToolTip(tip)
    qconnect(btn.clicked, lambda _=False: handler())
    return btn


def _ensure_dock() -> QDockWidget:
    global _dock, _text, _status, _lib_btn, _deck_btn, _put_back
    if _dock is not None:
        return _dock
    body = QWidget(mw)
    layout = QVBoxLayout(body)
    row = QHBoxLayout()
    btn = _mk_btn(body, BTN_REFRESH, TIP_REFRESH, "grok_anki_refresh", refresh)
    open_btn = _mk_btn(
        body, BTN_OPEN_GROK, TIP_OPEN_GROK, "grok_anki_open_grok", open_in_grok
    )
    export_btn = _mk_btn(body, BTN_EXPORT, TIP_EXPORT, "grok_anki_export", export_current)
    lib_btn = QPushButton(BTN_COLLECTION, body)
    lib_btn.setObjectName("grok_anki_collection")
    lib_btn.setToolTip(TIP_COLLECTION)
    lib_btn.setCheckable(True)
    lib_btn.setChecked(_mode == MODE_COLLECTION)
    qconnect(lib_btn.clicked, lambda _=False: _set_mode(MODE_COLLECTION))
    deck_btn = QPushButton(BTN_THIS_DECK, body)
    deck_btn.setObjectName("grok_anki_this_deck")
    deck_btn.setToolTip(TIP_THIS_DECK)
    deck_btn.setCheckable(True)
    deck_btn.setChecked(_mode == MODE_DECK)
    qconnect(deck_btn.clicked, lambda _=False: _set_mode(MODE_DECK))
    if QButtonGroup is not None:
        mode_grp = QButtonGroup(body)
        mode_grp.setExclusive(True)
        mode_grp.addButton(lib_btn)
        mode_grp.addButton(deck_btn)
    row.addWidget(btn)
    row.addWidget(open_btn)
    row.addWidget(export_btn)
    row.addWidget(lib_btn)
    row.addWidget(deck_btn)
    row.addStretch(1)
    if QTextBrowser is not None:
        text = QTextBrowser(body)
        text.setOpenExternalLinks(False)
        if hasattr(text, "setOpenLinks"):
            text.setOpenLinks(False)
    else:
        text = QTextEdit(body)
    text.setReadOnly(True)
    text.setObjectName("grok_anki_report_text")
    status = QLabel("", body)
    status.setObjectName("grok_anki_status")
    layout.addLayout(row)
    layout.addWidget(status)
    layout.addWidget(text)
    dock = QDockWidget(DOCK_TITLE, mw)
    dock.setObjectName("grok_anki_report")
    dock.setWidget(body)
    mw.addDockWidget(qt_area(current_side()), dock)
    register_dock(dock)
    put_back = make_put_back_button(dock, body, "grok_anki_put_back")
    row.addWidget(put_back)
    qconnect(dock.visibilityChanged, _on_visibility)
    _text = text
    _status = status
    _lib_btn = lib_btn
    _deck_btn = deck_btn
    _put_back = put_back
    _dock = dock
    return dock


def _toggle(checked: bool) -> None:
    dock = _ensure_dock()
    dock.setVisible(checked)
    if checked:
        refresh()


def _open_this_deck() -> None:
    global _mode
    _mode = MODE_DECK
    dock = _ensure_dock()
    dock.setVisible(True)
    _sync_action(True)
    _sync_mode_buttons()
    refresh()


def _float_then_grab() -> None:
    if _dock is None:
        return
    _dock.setFloating(True)
    QApplication.processEvents()
    _write_dump()
    float_proof = os.environ.get("GROK_ANKI_BEAT8_FLOAT_PROOF") or os.environ.get(
        "GROK_ANKI_BEAT7_FLOAT_PROOF"
    )
    if float_proof:
        _grab_proof(float_proof)


def setup() -> None:
    global _action, _did_setup, _mode
    if _did_setup:
        return
    _did_setup = True
    action = QAction(MENU_REPORT, mw)
    action.setCheckable(True)
    action.setToolTip(TIP_REPORT_ACTION)
    qconnect(action.triggered, _toggle)
    add_tutor_action(action, MENU_REPORT)
    _action = action

    deck_action = QAction(MENU_THIS_DECK, mw)
    deck_action.setToolTip(TIP_THIS_DECK_ACTION)
    qconnect(deck_action.triggered, lambda _=False: _open_this_deck())
    add_tutor_action(deck_action, MENU_THIS_DECK)

    auto_report = os.environ.get("GROK_ANKI_BEAT2_AUTO") == "1"
    auto_grok = os.environ.get("GROK_ANKI_BEAT3_AUTO") == "1"
    auto_beat4 = os.environ.get("GROK_ANKI_BEAT4_AUTO") == "1"
    auto_beat5 = os.environ.get("GROK_ANKI_BEAT5_AUTO") == "1"
    auto_beat7 = os.environ.get("GROK_ANKI_BEAT7_AUTO") == "1"
    auto_beat8 = os.environ.get("GROK_ANKI_BEAT8_AUTO") == "1"
    auto_proof = bool(
        (
            os.environ.get("GROK_ANKI_BEAT8_PROOF")
            or os.environ.get("GROK_ANKI_BEAT7_PROOF")
            or os.environ.get("GROK_ANKI_BEAT5_PROOF")
            or ""
        ).strip()
    )
    mode_env = os.environ.get("GROK_ANKI_BEAT8_MODE") or os.environ.get(
        "GROK_ANKI_BEAT7_MODE"
    )
    if mode_env == "deck":
        _mode = MODE_DECK
    if (
        auto_report
        or auto_grok
        or auto_beat4
        or auto_beat5
        or auto_beat7
        or auto_beat8
        or auto_proof
    ):
        from aqt import gui_hooks

        def _auto_open() -> None:
            side_env = (os.environ.get("GROK_ANKI_BEAT8_SIDE") or "").strip().lower()
            if side_env in ("left", "right"):
                set_global_dock_side(side_env)
            dock = _ensure_dock()
            dock.setVisible(True)
            _sync_action(True)
            _sync_mode_buttons()
            refresh()
            if auto_grok:
                open_in_grok()
            if auto_beat5 or auto_beat7 or auto_beat8:
                export_current()
            delay_raw = (
                os.environ.get("GROK_ANKI_BEAT8_PROOF_DELAY_MS")
                or os.environ.get("GROK_ANKI_BEAT7_PROOF_DELAY_MS")
                or os.environ.get("GROK_ANKI_BEAT5_PROOF_DELAY_MS")
                or "800"
            )
            try:
                delay = int(delay_raw)
            except ValueError:
                delay = 800
            if auto_proof:
                QTimer.singleShot(max(0, delay), lambda: _grab_proof())
            float_on = os.environ.get("GROK_ANKI_BEAT8_FLOAT") == "1" or (
                auto_beat7 and os.environ.get("GROK_ANKI_BEAT7_FLOAT") == "1"
            )
            if float_on:
                QTimer.singleShot(max(0, delay) + 400, _float_then_grab)

        gui_hooks.main_window_did_init.append(_auto_open)
