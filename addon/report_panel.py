# Local Qt report dock. Grok is embed-first (pane / URL / clipboard).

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
    BTN_GROK,
    BTN_LESSON,
    BTN_REFRESH,
    BTN_THIS_DECK,
    DOCK_MIN_WIDTH,
    DOCK_TITLE,
    HUMAN_VERSION,
    reading_scale,
    MENU_COLLECTION,
    MENU_EXPORT,
    MENU_LESSON,
    MENU_REPORT,
    MENU_THIS_DECK,
    MODE_BUTTON_QSS,
    report_open_width,
    TEXT_SCROLL_QSS,
    TIP_COLLECTION,
    TIP_EXPORT,
    TIP_GROK,
    TIP_LESSON,
    TIP_REFRESH,
    TIP_REPORT_ACTION,
    TIP_THIS_DECK,
    TIP_THIS_DECK_ACTION,
    TOOLS_MENU,
)
from .dock_chrome import (
    all_docks,
    apply_narrow_policy,
    apply_report_title_bar,
    current_side,
    make_nav_buttons,
    make_report_chrome_buttons,
    match_chrome_buttons,
    qt_area,
    raise_report_dock,
    register_dock,
    set_global_dock_side,
    sync_nav_buttons,
)
from .export_report import (
    default_export_dir,
    export_env_dir,
    export_report,
    reveal_in_file_manager,
    timestamped_stem,
)
from .nav_history import HISTORY
from .panel_state import (
    CARD_DOCK,
    REPORT_DOCK,
    is_user_closed,
    mark_user_closed,
    mark_user_opened,
)
from .prefs import anki_base_from_mw, load_prefs, open_on_startup, save_prefs
from .graphs import CHARTJS_VERSION, collect_graph_payload, chartjs_dir
from .lesson_pdf import export_lesson_pdf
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
from .lesson import (
    LessonResult,
    build_lesson_prompt,
    format_lesson_plain,
    fronts_from_col,
    redact_lesson_prompt,
)
from .open_grok import (
    GROK_ORIGIN,
    PATH_LESSON_PANEL,
    OpenResult,
    open_clipboard_bare,
    open_sanitized,
)
from .put_back import make_put_back_button
from .report_html import (
    CHART_RENDERER,
    format_report_html,
    html_without_vendored_js,
    tag_browser_search,
)
from .sanitizer import build_prompt
from .web_profile import grok_web_storage_path, report_web_storage_path

try:
    from aqt.qt import QTextBrowser
except ImportError:  # pragma: no cover - Anki Qt6 always has this
    QTextBrowser = None

try:
    from aqt.qt import QWebEnginePage, QWebEngineProfile, QWebEngineView
except ImportError:
    QWebEngineView = None
    QWebEnginePage = None
    QWebEngineProfile = None

try:
    from aqt.qt import QButtonGroup
except ImportError:
    QButtonGroup = None

from aqt.qt import QTextEdit

_dock: QDockWidget | None = None
_text: QTextEdit | None = None
_view = None
_report_profile = None
_action: QAction | None = None
_lib_btn: QPushButton | None = None
_deck_btn: QPushButton | None = None
_put_back: QPushButton | None = None
_mode: str = MODE_COLLECTION
_did_setup = False
_last_narrow: tuple[int, int, float] | None = None
_last_lesson: LessonResult | None = None
_last_report = None
_last_html: str | None = None
_last_graphs_source: str = ""
_last_pdf_path: str = ""
_last_pdf_method: str = ""
_auto_startup = False  # AUTO prove env owns startup open (Beat 2..13 bats).
_pending_fit = False  # Beat 13g: widen once more after the next page load.
_font_targets: list = []
_applied_scale = 1.0
_screen_hooked = False


if QTextBrowser is not None:
    class _NarrowText(QTextBrowser):
        def minimumSizeHint(self):
            from aqt.qt import QSize

            return QSize(0, 0)

        def sizeHint(self):
            from aqt.qt import QSize

            try:
                h = super().sizeHint().height()
            except Exception:
                h = 80
            return QSize(0, h)
else:  # pragma: no cover
    class _NarrowText(QTextEdit):
        def minimumSizeHint(self):
            from aqt.qt import QSize

            return QSize(0, 0)

        def sizeHint(self):
            from aqt.qt import QSize

            try:
                h = super().sizeHint().height()
            except Exception:
                h = 80
            return QSize(0, h)


if QWebEngineView is not None:
    class _NarrowReportWeb(QWebEngineView):
        def minimumSizeHint(self):
            from aqt.qt import QSize

            return QSize(0, 0)

        def sizeHint(self):
            from aqt.qt import QSize

            try:
                h = super().sizeHint().height()
            except Exception:
                h = 200
            return QSize(0, h)
else:  # pragma: no cover
    _NarrowReportWeb = None


if QWebEnginePage is not None:
    class _ReportPage(QWebEnginePage):
        def acceptNavigationRequest(self, url, nav_type, is_main_frame):  # noqa: ANN001
            try:
                from aqt.qt import QUrl as _QUrl

                q = url if hasattr(url, "scheme") else _QUrl(url)
                scheme = (q.scheme() or "").lower()
            except Exception:
                return True
            if scheme == "grok-anki":
                try:
                    _handle_report_nav_url(q)
                except Exception:
                    pass
                return False
            try:
                return super().acceptNavigationRequest(url, nav_type, is_main_frame)
            except Exception:
                return True
else:  # pragma: no cover
    _ReportPage = None


def _sync_action(visible: bool) -> None:
    if _action is not None:
        _action.setChecked(visible)


def _user_open() -> None:
    """Explicit user open (menu / This deck / Collection / jump): clear user-closed."""
    mark_user_opened(REPORT_DOCK, CARD_DOCK)


def _toolbar_need() -> int:
    """Live width the button rows want (layout sizeHint incl. margins + dock frame)."""
    if _dock is None:
        return 0
    try:
        body = _dock.widget()
        lay = body.layout() if body is not None else None
        need = int(lay.sizeHint().width()) if lay is not None else 0
        frame = max(0, int(_dock.width()) - int(body.width())) if body is not None else 0
        return need + frame
    except Exception:
        return 0


def _resize_dock_to(width: int) -> None:
    if _dock is None or width <= 0:
        return
    try:
        if _dock.isFloating():
            _dock.resize(int(width), int(_dock.height()))
        else:
            mw.resizeDocks([_dock], [int(width)], Qt.Orientation.Horizontal)
    except Exception:
        pass


def _fit_open_width(content_need: int = 0) -> None:
    """Beat 13g: size the dock so nothing scrolls horizontally. Never sets a
    min/fixed width (user can still drag to DOCK_MIN_WIDTH). Never shows."""
    if _dock is None or is_user_closed(REPORT_DOCK) or not _report_visible():
        return
    try:
        mw_w = int(mw.width())
    except Exception:
        mw_w = 0
    target = report_open_width(
        mw_w, toolbar_need=_toolbar_need(), content_need=content_need
    )
    try:
        current = int(_dock.width())
    except Exception:
        current = 0
    if target > current:
        _resize_dock_to(target)


def _schedule_open_width() -> None:
    """Call after an explicit open (hidden → visible): size now-ish, re-check after load."""
    global _pending_fit
    _pending_fit = True
    QTimer.singleShot(0, _fit_open_width)


def _on_report_load_finished(ok: bool = True) -> None:
    global _pending_fit
    if not _pending_fit or _view is None:
        return
    _pending_fit = False

    def _measure() -> None:
        try:
            page = _view.page()
        except Exception:
            return
        js = (
            "(function(){var d=document.documentElement;"
            "return Math.max(0,d.scrollWidth-d.clientWidth);})()"
        )

        def _got(overflow) -> None:
            try:
                extra = int(overflow or 0)
            except (TypeError, ValueError):
                extra = 0
            if extra <= 0 or _dock is None:
                return
            _fit_open_width(int(_dock.width()) + extra + 2)

        try:
            page.runJavaScript(js, _got)
        except Exception:
            pass

    QTimer.singleShot(150, _measure)


def _report_visible() -> bool:
    try:
        return bool(_dock is not None and _dock.isVisible())
    except Exception:
        return False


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


def _env_first(*names: str) -> str:
    for n in names:
        v = os.environ.get(n)
        if v:
            return v
    return ""


def _consume_beat13_auto_file() -> bool:
    """Windows Anki launcher may drop env on single-instance handoff.
    Read+delete %APPDATA%/Anki2/grok_anki_beat13_auto.flag (KEY=VAL lines).
    """
    try:
        import os
        from pathlib import Path as _P

        appdata = os.environ.get("APPDATA") or ""
        home = os.environ.get("HOME") or ""
        candidates = []
        if appdata:
            candidates.append(_P(appdata) / "Anki2" / "grok_anki_beat13_auto.flag")
        if home:
            candidates.append(_P(home) / ".local/share/Anki2" / "grok_anki_beat13_auto.flag")
        # Sibling of addons21 (this file lives in addons21/grok_anki_spike1/)
        try:
            candidates.append(_P(__file__).resolve().parents[2] / "grok_anki_beat13_auto.flag")
        except Exception:
            pass
        flag = next((c for c in candidates if c.is_file()), None)
        if flag is None:
            return False
        raw = flag.read_text(encoding="utf-8", errors="replace")
        try:
            flag.unlink()
        except Exception:
            pass
        for line in raw.splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, _, v = line.partition("=")
            k, v = k.strip(), v.strip()
            if k.startswith("GROK_ANKI_"):
                os.environ[k] = v
        os.environ.setdefault("GROK_ANKI_BEAT13_AUTO", "1")
        return True
    except Exception:
        return False


def _auto_env() -> bool:
    keys = (
        "GROK_ANKI_BEAT13_AUTO",
        "GROK_ANKI_BEAT12_AUTO",
        "GROK_ANKI_BEAT11_AUTO",
        "GROK_ANKI_BEAT10_AUTO",
        "GROK_ANKI_BEAT9B_AUTO",
        "GROK_ANKI_BEAT9_AUTO",
        "GROK_ANKI_BEAT8_AUTO",
        "GROK_ANKI_BEAT7_AUTO",
        "GROK_ANKI_BEAT5_AUTO",
        "GROK_ANKI_BEAT4_AUTO",
        "GROK_ANKI_BEAT3_AUTO",
        "GROK_ANKI_BEAT2_AUTO",
    )
    return any(os.environ.get(k) == "1" for k in keys)


def _beat9() -> bool:
    return bool(
        os.environ.get("GROK_ANKI_BEAT9_AUTO") == "1"
        or os.environ.get("GROK_ANKI_BEAT9_PROOF")
        or os.environ.get("GROK_ANKI_BEAT9_DUMP")
        or os.environ.get("GROK_ANKI_BEAT9_NARROW") == "1"
    )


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


def _dump_beat9b(result: OpenResult, lesson: LessonResult) -> None:
    dump = os.environ.get("GROK_ANKI_BEAT9B_DUMP")
    if not dump:
        return
    _write_lesson_dump(dump, result, lesson)


def _dump_beat10(result: OpenResult, lesson: LessonResult) -> None:
    dump = os.environ.get("GROK_ANKI_BEAT10_DUMP")
    if not dump:
        return
    _write_lesson_dump(dump, result, lesson, html=True)


def _write_lesson_dump(
    dump: str, result: OpenResult, lesson: LessonResult, *, html: bool = False
) -> None:
    redacted = redact_lesson_prompt(result.prompt)
    url = result.url or GROK_ORIGIN
    lines = [
        f"path={result.path}",
        f"url={url}",
        f"url_len={len(url)}",
        f"url_has_q={int('?q=' in url or '/?q=' in url)}",
        f"panel={PATH_LESSON_PANEL}",
        f"lesson_pool={lesson.pool} lesson_sent={lesson.sent} cap={lesson.cap}",
        f"web_profile={grok_web_storage_path(_anki_base())}",
        f"version={HUMAN_VERSION}",
        f"mode={_mode}",
    ]
    if _dock is not None:
        body = _dock.widget()
        if body is not None:
            for btn in body.findChildren(QPushButton):
                lines.append(
                    f"btn\t{btn.objectName()}\t{btn.text()}\t"
                    f"visible={int(btn.isVisible())}"
                )
    lines.append("---")
    lines.append(redacted.rstrip("\n"))
    if html and _text is not None:
        lines.append("--- html ---")
        blob = _text.toHtml() if hasattr(_text, "toHtml") else _text.toPlainText()
        lines.append(blob)
    text = "\n".join(lines) + "\n"
    try:
        dest = Path(dump)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8")
    except OSError:
        pass


def _mark_updated() -> str:
    """Quiet refresh stamp. Tab title stays 'Report' (time lives in HTML)."""
    ts = datetime.now().strftime("%H:%M:%S")
    if _dock is not None:
        try:
            _dock.setWindowTitle(DOCK_TITLE)
        except Exception:
            pass
    return ts


def _set_report_text(plain: str, rich: str | None = None) -> None:
    global _last_html
    if rich:
        _last_html = rich
    html = rich or ""
    if _view is not None and html and hasattr(_view, "setHtml"):
        try:
            from aqt.qt import QUrl

            base = QUrl.fromLocalFile(str(chartjs_dir()) + "/")
            _view.setHtml(html, base)
            return
        except Exception:
            try:
                _view.setHtml(html)
                return
            except Exception:
                pass
    if _text is None:
        return
    if rich and hasattr(_text, "setHtml"):
        _text.setHtml(rich)
    else:
        _text.setPlainText(plain)


def _track_base_font(widget) -> None:
    """Remember the unscaled point size so a later screen change does not compound."""
    try:
        if widget.property("_grok_base_tracked"):
            return
    except Exception:
        return
    try:
        f = widget.font()
        widget.setProperty("_grok_base_pt", float(f.pointSizeF()))
        widget.setProperty("_grok_base_px", int(f.pixelSize()))
        widget.setProperty("_grok_base_tracked", True)
        _font_targets.append(widget)
    except Exception:
        pass


def _style_primary(btn: QPushButton) -> None:
    apply_narrow_policy(btn)
    try:
        f = btn.font()
        f.setBold(True)
        btn.setFont(f)
    except Exception:
        pass
    try:
        btn.setStyleSheet("QPushButton { padding: 4px 6px; }")
    except Exception:
        pass
    _track_base_font(btn)


def _style_mode_button(btn: QPushButton) -> None:
    apply_narrow_policy(btn)
    try:
        f = btn.font()
        f.setBold(True)
        btn.setFont(f)
    except Exception:
        pass
    try:
        btn.setStyleSheet(MODE_BUTTON_QSS)
    except Exception:
        pass
    _track_base_font(btn)


def _style_secondary(btn: QPushButton) -> None:
    apply_narrow_policy(btn)
    try:
        btn.setFlat(True)
    except Exception:
        pass
    try:
        f = btn.font()
        if f.pointSize() > 0:
            f.setPointSize(max(8, f.pointSize() - 1))
        btn.setFont(f)
    except Exception:
        pass
    _track_base_font(btn)


def _allow_wrap(text) -> None:
    apply_narrow_policy(text, ignored=True)
    try:
        text.setLineWrapMode(QTextEdit.LineWrapMode.WidgetWidth)
    except Exception:
        pass
    try:
        from aqt.qt import QTextOption

        # WordWrap + <wbr> at ::. Letter-wrap was stacking Card mix and orphaning ).
        text.setWordWrapMode(QTextOption.WrapMode.WordWrap)
    except Exception:
        pass
    try:
        text.setStyleSheet(TEXT_SCROLL_QSS)
    except Exception:
        pass
    try:
        text.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    except Exception:
        pass
    _track_base_font(text)
    try:
        doc = text.document()
        if doc is not None:
            doc.setDocumentMargin(4)
    except Exception:
        pass


def _force_narrow() -> tuple[int, int, float]:
    """Resize report + Grok docks to ≤25% of the main window. Returns dock, mw, pct."""
    global _last_narrow
    try:
        mw.resize(1280, 800)
    except Exception:
        pass
    QApplication.processEvents()
    mw_w = max(1, int(mw.width()))
    cap25 = max(1, int(mw_w * 0.25))
    target = min(cap25, max(DOCK_MIN_WIDTH, int(mw_w * 0.20)))
    docks = []
    try:
        docks = [d for d in all_docks() if d is not None]
    except Exception:
        docks = [_dock] if _dock is not None else []
    if docks:
        try:
            mw.resizeDocks(docks, [target] * len(docks), Qt.Orientation.Horizontal)
        except Exception:
            for d in docks:
                try:
                    d.resize(target, d.height())
                except Exception:
                    pass
    QApplication.processEvents()
    dock_w = int(_dock.width()) if _dock is not None else 0
    mw_w = max(1, int(mw.width()))
    pct = 100.0 * dock_w / mw_w
    _last_narrow = (dock_w, mw_w, pct)
    return dock_w, mw_w, pct


def _chrome_dump() -> str:
    lines = [
        f"version={HUMAN_VERSION}",
        f"mode={_mode}",
        f"dock_side={current_side()}",
        f"min_width={_dock.minimumWidth() if _dock is not None else DOCK_MIN_WIDTH}",
        f"dock_min_const={DOCK_MIN_WIDTH}",
        f"tools_menu={TOOLS_MENU}",
        f"chart_renderer={CHART_RENDERER}",
        f"chartjs_version={CHARTJS_VERSION}",
        f"graphs_source={_last_graphs_source or 'unset'}",
        f"pdf_path={_last_pdf_path}",
        f"pdf_method={_last_pdf_method}",
        "status_flash=0",
        "status_widget=0",
        f"web_profile={grok_web_storage_path(_anki_base())}",
        f"report_profile={report_web_storage_path(_anki_base())}",
    ]
    try:
        from .tutor_menu import menu_dump_lines

        lines.extend(menu_dump_lines())
    except Exception as e:
        lines.append(f"menu_dump_error={type(e).__name__}")
    if _dock is not None:
        lines.append(f"dock_title={_dock.windowTitle()}")
        lines.append(f"floating={int(bool(_dock.isFloating()))}")
        lines.append(f"dock_width={_dock.width()}")
    try:
        lines.append(f"mw_width={mw.width()}")
    except Exception:
        lines.append("mw_width=0")
    if _dock is not None:
        try:
            mw_w = max(1, int(mw.width()))
            pct = 100.0 * int(_dock.width()) / mw_w
        except Exception:
            pct = 0.0
        lines.append(f"dock_pct={pct:.1f}")
        lines.append(f"narrow_ok={int(pct <= 25.5)}")
    if _last_narrow is not None:
        dw, mw_w, pct = _last_narrow
        lines.append(f"narrow_dock_width={dw}")
        lines.append(f"narrow_mw_width={mw_w}")
        lines.append(f"narrow_pct={pct:.1f}")
    try:
        from . import grok_pane as gp

        gd = getattr(gp, "_dock", None)
        if gd is not None:
            lines.append(f"grok_dock_width={gd.width()}")
            lines.append(f"grok_dock_min={gd.minimumWidth()}")
    except Exception:
        pass
    body = _dock.widget() if _dock is not None else None
    if body is not None:
        for btn in body.findChildren(QPushButton):
            lines.append(
                f"btn\t{btn.objectName()}\t{btn.text()}\t{btn.toolTip()}\t"
                f"visible={int(btn.isVisible())}"
            )
    lines.append("--- html ---")
    html = _last_html
    if not html and _text is not None:
        html = _text.toHtml() if hasattr(_text, "toHtml") else _text.toPlainText()
    if html:
        lines.append(html_without_vendored_js(html))
    return "\n".join(lines) + "\n"


def _lesson_dump_paths() -> set[str]:
    """Beat 10 / 9b dump files are Lesson path dumps (`_write_lesson_dump`)."""
    return {
        p
        for p in (
            os.environ.get("GROK_ANKI_BEAT10_DUMP"),
            os.environ.get("GROK_ANKI_BEAT9B_DUMP"),
        )
        if p
    }


def _chrome_sidecar_path() -> str:
    dest = (
        os.environ.get("GROK_ANKI_BEAT13_CHROME_DUMP")
        or os.environ.get("GROK_ANKI_BEAT12_CHROME_DUMP")
        or os.environ.get("GROK_ANKI_BEAT11_CHROME_DUMP")
        or os.environ.get("GROK_ANKI_BEAT10_CHROME_DUMP")
        or ""
    )
    if dest:
        return dest
    beat10 = os.environ.get("GROK_ANKI_BEAT10_DUMP") or ""
    if beat10:
        return f"{beat10}.chrome.txt"
    return ""


def _write_chrome_sidecar() -> None:
    dest = _chrome_sidecar_path()
    if not dest or dest in _lesson_dump_paths():
        return
    try:
        path = Path(dest)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_chrome_dump(), encoding="utf-8")
    except OSError:
        pass


def _write_dump() -> None:
    # Never write to GROK_ANKI_BEAT10_DUMP or GROK_ANKI_BEAT9B_DUMP.
    _write_chrome_sidecar()
    dump = _env_first(
        "GROK_ANKI_BEAT13_DUMP",
        "GROK_ANKI_BEAT12_DUMP",
        "GROK_ANKI_BEAT11_DUMP",
        "GROK_ANKI_BEAT9_DUMP",
        "GROK_ANKI_BEAT8_DUMP",
        "GROK_ANKI_BEAT7_DUMP",
        "GROK_ANKI_BEAT2_DUMP",
        "GROK_ANKI_BEAT5_DUMP",
    )
    if not dump or dump in _lesson_dump_paths():
        return
    try:
        if _env_first(
            "GROK_ANKI_BEAT13_DUMP",
            "GROK_ANKI_BEAT12_DUMP",
            "GROK_ANKI_BEAT11_DUMP",
            "GROK_ANKI_BEAT9_DUMP",
            "GROK_ANKI_BEAT8_DUMP",
            "GROK_ANKI_BEAT7_DUMP",
        ):
            Path(dump).write_text(_chrome_dump(), encoding="utf-8")
        elif _text is not None:
            Path(dump).write_text(_text.toPlainText(), encoding="utf-8")
    except OSError:
        pass


def refresh() -> None:
    """Always rebuild + show an updated cue. Never a silent no-op."""
    global _text, _last_graphs_source
    if _dock is None:
        _ensure_dock()
    if _view is None and _text is None:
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
        payload = None
        try:
            payload = collect_graph_payload(col, report)
            _last_graphs_source = payload.source
        except Exception:
            payload = None
            _last_graphs_source = "fallback"
        try:
            ts = datetime.now().strftime("%H:%M:%S")
            rich = format_report_html(report, graphs=payload, refreshed=ts)
        except Exception:
            rich = None
        _set_report_text(plain, rich)
    except Exception as e:
        _set_report_text(f"Grok Tutor report\n\nerror={type(e).__name__}: {e}\n")
        tooltip(f"Grok Tutor report failed: {type(e).__name__}", period=5000)
    _mark_updated()
    _write_dump()


def _set_mode(mode: str) -> None:
    """Collection / This deck button clicks (user actions only)."""
    global _mode
    _mode = mode
    _user_open()
    _sync_mode_buttons()
    try:
        raise_report_dock()
    except Exception:
        pass
    refresh()
    if mode == MODE_COLLECTION:
        _open_deck_browser()


def _set_mode_visible(mode: str) -> None:
    """Menu → Collection: explicit user open."""
    _user_open()
    was_visible = _report_visible()
    dock = _ensure_dock()
    dock.setVisible(True)
    if not was_visible:
        _schedule_open_width()
    _sync_action(True)
    _set_mode(mode)


def _id_for_deck_name(col, name: str):
    """Resolve did without creating a deck. decks.id() may create — avoid it."""
    decks = getattr(col, "decks", None)
    if decks is None:
        return None
    fn = getattr(decks, "id_for_name", None)
    if callable(fn):
        try:
            did = fn(name)
            if did:
                return did
        except Exception:
            pass
    by_name = getattr(decks, "by_name", None)
    if callable(by_name):
        try:
            d = by_name(name)
            if isinstance(d, dict) and d.get("id"):
                return d.get("id")
            ident = getattr(d, "id", None) if d is not None else None
            if ident:
                return ident
        except Exception:
            pass
    return None


def _open_deck_overview() -> None:
    """Open the selected deck's overview in Anki's main window.

    Anki 26.x API: `mw.onOverview()` is `moveToState("overview")`, which
    runs `_overviewState` → `_selectedDeck()` then `overview.show()`.
    `decks.select(did)` must run first so overview is that deck. Falls
    back to `mw.moveToState("overview")` if `onOverview` is missing.
    Not a note/field write.
    """
    try:
        fn = getattr(mw, "onOverview", None)
        if callable(fn):
            fn()
            return
    except Exception:
        pass
    try:
        mw.moveToState("overview")
    except Exception:
        pass


def _open_deck_browser() -> None:
    """Show Anki's decks list. Anki 26.x has no `onDeckBrowser`.

    API: `mw.moveToState("deckBrowser")` → `_deckBrowserState` →
    `deckBrowser.show()`. Optional `onDeckBrowser` if a future Anki adds it.
    """
    try:
        fn = getattr(mw, "onDeckBrowser", None)
        if callable(fn):
            fn()
            return
    except Exception:
        pass
    try:
        mw.moveToState("deckBrowser")
    except Exception:
        pass


def jump_to_deck(name: str, *, push: bool = True) -> None:
    """Select that deck (curDeck), open overview, refresh This deck. Not a note write."""
    text = (name or "").strip()
    if not text:
        return
    col = getattr(mw, "col", None)
    if col is not None:
        did = _id_for_deck_name(col, text)
        if did:
            try:
                col.decks.select(did)
            except Exception:
                pass
            _open_deck_overview()
            try:
                if getattr(mw, "state", "") == "deckBrowser":
                    mw.deckBrowser.refresh()
            except Exception:
                pass
    if push:
        HISTORY.push(text)
        sync_nav_buttons()
    _open_this_deck(push=False)


def jump_to_tag(tag: str) -> None:
    """Open Anki Browser with search tag:\"ExactTag\" only. No report-scope change."""
    text = (tag or "").strip()
    if not text:
        return
    query = tag_browser_search(text)
    col = getattr(mw, "col", None)
    if col is not None:
        try:
            from anki.collection import SearchNode

            built = col.build_search_string(SearchNode(tag=text))
            if built:
                query = built
        except Exception:
            pass

    def _open_browser() -> None:
        browser = None
        try:
            import aqt as _aqt

            opener = getattr(getattr(_aqt, "dialogs", None), "open", None)
            if callable(opener):
                browser = opener("Browser", mw)
        except Exception:
            browser = None
        if browser is None:
            try:
                on_browse = getattr(mw, "onBrowse", None)
                if callable(on_browse):
                    on_browse()
                import aqt as _aqt

                opener = getattr(getattr(_aqt, "dialogs", None), "open", None)
                if callable(opener):
                    browser = opener("Browser", mw)
            except Exception:
                return
        try:
            search_for = getattr(browser, "search_for", None)
            if callable(search_for):
                search_for(query)
                return
            search_terms = getattr(browser, "search_for_terms", None)
            if callable(search_terms):
                search_terms(query)
        except Exception:
            pass

    QTimer.singleShot(0, _open_browser)


def nav_back() -> None:
    name = HISTORY.back()
    sync_nav_buttons()
    if name:
        jump_to_deck(name, push=False)


def nav_forward() -> None:
    name = HISTORY.forward()
    sync_nav_buttons()
    if name:
        jump_to_deck(name, push=False)


def _handle_report_nav_url(url) -> None:
    """Intercept grok-anki:jump?deck=… and grok-anki:tag?tag=…."""
    from urllib.parse import parse_qs, unquote, urlparse

    raw = ""
    try:
        raw = url.toString() if hasattr(url, "toString") else str(url)
    except Exception:
        raw = str(url)
    host = ""
    path = ""
    try:
        host = url.host() if callable(getattr(url, "host", None)) else ""
    except Exception:
        host = ""
    try:
        path = url.path() if callable(getattr(url, "path", None)) else ""
    except Exception:
        path = ""
    blob = " ".join([raw, str(host or ""), str(path or "")]).lower()
    query = ""
    try:
        query = url.query() if hasattr(url, "query") else ""
    except Exception:
        query = ""
    parsed = urlparse(raw)
    qs = parse_qs(query or parsed.query or "")
    kind = (parsed.path or parsed.netloc or str(path or "") or str(host or "")).lstrip("/").lower()
    if not kind:
        if "jump" in blob:
            kind = "jump"
        elif "tag" in blob:
            kind = "tag"

    def _qs_get(key: str) -> str:
        if key in qs and qs[key]:
            return unquote(qs[key][0] or "")
        try:
            for k, v in url.queryItems():
                if str(k) == key:
                    return unquote(v or "")
        except Exception:
            pass
        return ""

    if kind.startswith("jump") or (kind != "tag" and "jump" in blob):
        deck = _qs_get("deck")
        if deck:
            QTimer.singleShot(0, lambda d=deck: jump_to_deck(d))
        return
    if kind.startswith("tag") or "tag" in blob:
        tag = _qs_get("tag")
        if tag:
            QTimer.singleShot(0, lambda t=tag: jump_to_tag(t))


_handle_jump_url = _handle_report_nav_url


def _dump_chart_pngs() -> None:
    """AUTO: canvas toDataURL → out/beat12-{pie,stability,retrievability,difficulty}.png."""
    if _view is None:
        return
    page = getattr(_view, "page", lambda: None)()
    if page is None or not hasattr(page, "runJavaScript"):
        return
    dest_dir = _env_first("GROK_ANKI_BEAT13_GRAPH_DIR", "GROK_ANKI_BEAT12_GRAPH_DIR")
    if not dest_dir:
        dump = (
            os.environ.get("GROK_ANKI_BEAT13_DUMP")
            or os.environ.get("GROK_ANKI_BEAT13_PROOF")
            or os.environ.get("GROK_ANKI_BEAT12_DUMP")
            or os.environ.get("GROK_ANKI_BEAT12_PROOF")
        )
        dest_dir = str(Path(dump).parent) if dump else "out"
    names = {
        "grok-chart-pie": "beat12-pie.png",
        "grok-chart-stability": "beat12-stability.png",
        "grok-chart-retrievability": "beat12-retrievability.png",
        "grok-chart-difficulty": "beat12-difficulty.png",
    }

    def _got(raw) -> None:
        import json as _json

        try:
            payload = _json.loads(raw) if isinstance(raw, str) else {}
        except Exception:
            payload = {}
        out = Path(dest_dir)
        try:
            out.mkdir(parents=True, exist_ok=True)
        except OSError:
            return
        for cid, fname in names.items():
            uri = payload.get(cid) or ""
            if not isinstance(uri, str) or "," not in uri:
                continue
            try:
                import base64 as _b64

                blob = _b64.b64decode(uri.split(",", 1)[1])
            except Exception:
                continue
            if len(blob) < 40:
                continue
            try:
                (out / fname).write_bytes(blob)
            except OSError:
                pass

    try:
        page.runJavaScript(
            "(window.grokDumpCharts ? window.grokDumpCharts() : '{}')",
            _got,
        )
    except Exception:
        pass


def _grab_proof(path: str | None = None) -> None:
    """AUTO prove: grab mw after optional narrow resize. No collection writes."""
    dest_s = path or _env_first(
        "GROK_ANKI_BEAT13_PROOF",
        "GROK_ANKI_BEAT12_PROOF",
        "GROK_ANKI_BEAT11_PROOF",
        "GROK_ANKI_BEAT10_PROOF",
        "GROK_ANKI_BEAT9B_PROOF",
        "GROK_ANKI_BEAT9_PROOF",
        "GROK_ANKI_BEAT8_PROOF",
        "GROK_ANKI_BEAT7_PROOF",
        "GROK_ANKI_BEAT5_PROOF",
    )
    if not dest_s:
        return
    try:
        dest = Path(dest_s)
        dest.parent.mkdir(parents=True, exist_ok=True)
        # AUTO prove only (env-gated) and never over a user close.
        if _dock is not None and not is_user_closed(REPORT_DOCK):
            _dock.setVisible(True)
            _dock.raise_()
            try:
                raise_report_dock()
            except Exception:
                pass
        narrow_on = (
            os.environ.get("GROK_ANKI_BEAT13_NARROW") == "1"
            or os.environ.get("GROK_ANKI_BEAT12_NARROW") == "1"
            or os.environ.get("GROK_ANKI_BEAT11_NARROW") == "1"
            or os.environ.get("GROK_ANKI_BEAT9_NARROW") == "1"
            or _beat9()
            or os.environ.get("GROK_ANKI_BEAT8_NARROW") == "1"
        )
        if narrow_on:
            _force_narrow()
        else:
            try:
                mw.resize(1280, 800)
                mw.resizeDocks([_dock], [620], Qt.Orientation.Horizontal)
            except Exception:
                pass
        QApplication.processEvents()
        floating = bool(_dock is not None and _dock.isFloating())
        if floating and _dock is not None:
            pix = _dock.grab()
            if pix is None or pix.width() < 50:
                pix = mw.grab()
        else:
            # Whole-window grab so dock-vs-mw ratio is visible (narrow prove).
            pix = mw.grab()
            if pix is None or pix.width() < 200:
                target = _dock if _dock is not None else mw
                pix = target.grab()
        if not pix.save(str(dest), "PNG"):
            pix = mw.grab()
            pix.save(str(dest), "PNG")
        # Chrome sidecar only — never overwrite Lesson path dump.
        _write_chrome_sidecar()
        _write_dump()
        try:
            _dump_chart_pngs()
        except Exception:
            pass
    except Exception as e:
        try:
            Path(dest_s + ".err").write_text(f"{type(e).__name__}: {e}\n", encoding="utf-8")
        except OSError:
            pass


def export_current() -> None:
    """Write PDF with graphs (md/json sidecar), then open the folder.

    Interactive: QFileDialog every time. AUTO / BEAT*_EXPORT_DIR skips the dialog.
    """
    global _last_pdf_path, _last_pdf_method, _last_graphs_source
    col = getattr(mw, "col", None)
    if col is None:
        tooltip("No collection open.", period=4000)
        return
    try:
        report = _current_report()
        payload = None
        try:
            payload = collect_graph_payload(col, report)
            _last_graphs_source = payload.source
        except Exception:
            payload = None
        ts = datetime.now().strftime("%H:%M:%S")
        html = format_report_html(
            report, lesson=_last_lesson, graphs=payload, refreshed=ts
        )
        skip_dialog = _auto_env() or bool(export_env_dir())
        if skip_dialog:
            dest = default_export_dir(anki_base=_anki_base())
            result = export_report(report, dest, lesson=_last_lesson, html=html)
        else:
            from aqt.qt import QFileDialog

            prefs = load_prefs(_anki_base())
            last = (prefs.get("last_export_dir") or "").strip()
            start = Path(last) if last else default_export_dir(anki_base=_anki_base())
            suggested = str(start / (timestamped_stem() + ".pdf"))
            chosen, _filt = QFileDialog.getSaveFileName(
                mw, "Export Grok Tutor report", suggested, "PDF (*.pdf)"
            )
            if not chosen:
                return
            pdf_path = Path(chosen)
            if pdf_path.suffix.lower() != ".pdf":
                pdf_path = pdf_path.with_suffix(".pdf")
            save_prefs(_anki_base(), {"last_export_dir": str(pdf_path.parent)})
            result = export_report(
                report,
                pdf_path.parent,
                lesson=_last_lesson,
                html=html,
                pdf_path=pdf_path,
            )
    except Exception as e:
        tooltip(f"Export failed: {type(e).__name__}", period=5000)
        return
    _last_pdf_path = str(result.report_pdf_path or "")
    _last_pdf_method = result.pdf_method or ""
    try:
        plain = format_report(report)
        if _last_lesson is not None:
            plain = plain.rstrip() + "\n\n" + format_lesson_plain(_last_lesson)
        _set_report_text(plain, html)
    except Exception:
        pass
    extra = ""
    if result.lesson_pdf_path is not None:
        extra = f" + {result.lesson_pdf_path.name}"
    shown = result.report_pdf_path or result.markdown_path
    tooltip(f"Saved PDF: {shown}{extra}", period=6000)
    _mark_updated()
    # Beat 13c: never auto-open Explorer/xdg-open after export (focus steal /
    # minimize). Leave Anki as the user had it. Opt-in: GROK_ANKI_*_REVEAL=1.
    if (
        os.environ.get("GROK_ANKI_BEAT9_REVEAL") != "1"
        and os.environ.get("GROK_ANKI_BEAT8_REVEAL") != "1"
        and os.environ.get("GROK_ANKI_BEAT7_REVEAL") != "1"
        and os.environ.get("GROK_ANKI_BEAT13_REVEAL") != "1"
    ):
        return
    try:
        reveal_in_file_manager(result.report_pdf_path or result.markdown_path)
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
        tooltip(f"Grok failed: {type(e).__name__}", period=5000)
        dump = os.environ.get("GROK_ANKI_BEAT3_DUMP")
        if dump:
            try:
                Path(dump).write_text(
                    f"path=ERROR\nerror={type(e).__name__}: {e}\n", encoding="utf-8"
                )
            except OSError:
                pass
        return
    try:
        _set_report_text(format_report(report), format_report_html(report))
    except Exception:
        pass
    try:
        from . import grok_pane

        grok_pane.focus_pane()
    except Exception:
        pass
    _dump_beat3(result)
    _mark_updated()


def open_lesson() -> None:
    """Privacy mode B: sanitized weak/watch fronts, current report scope only.

    Never grok.com/?q= (HTTP 414). Copy prompt + load bare grok.com in the
    existing pane. Render the same content in the Tutor panel. Write Lesson PDF.
    """
    global _last_lesson, _last_report
    col = getattr(mw, "col", None)
    if col is None:
        tooltip("No collection open.", period=4000)
        return
    try:
        report = _current_report()
        items, pool = fronts_from_col(col, report)
        by_label: dict[str, list] = {}
        for it in items:
            by_label.setdefault(it.cluster_label, []).append(it)

        def _loader(cluster):
            return by_label.get(cluster.label, [])

        lesson = build_lesson_prompt(report, _loader, pool=pool)
        hint = f"Lesson: {lesson.sent} fronts copied — paste Lesson (Ctrl+V)"
        try:
            from . import grok_pane as _gp

            _gp.schedule_paste(lesson.prompt)
        except Exception:
            pass
        result = open_clipboard_bare(lesson.prompt, hint=hint)
    except Exception as e:
        tooltip(f"Lesson failed: {type(e).__name__}", period=5000)
        dump = _env_first("GROK_ANKI_BEAT10_DUMP", "GROK_ANKI_BEAT9B_DUMP")
        if dump:
            try:
                Path(dump).write_text(
                    f"path=ERROR\nerror={type(e).__name__}: {e}\n",
                    encoding="utf-8",
                )
            except OSError:
                pass
        return
    _last_lesson = lesson
    _last_report = report
    try:
        plain = format_report(report).rstrip() + "\n\n" + format_lesson_plain(lesson)
        ts = datetime.now().strftime("%H:%M:%S")
        rich = format_report_html(report, lesson=lesson, refreshed=ts)
        _set_report_text(plain, rich)
    except Exception:
        pass
    try:
        dest = default_export_dir(anki_base=_anki_base())
        export_lesson_pdf(lesson, dest)
    except Exception:
        pass
    try:
        from . import grok_pane

        grok_pane.focus_pane(enlarge=True)
    except Exception:
        pass
    _dump_beat9b(result, lesson)
    _dump_beat10(result, lesson)
    _mark_updated()


def _screen_of(widget):
    if widget is None:
        return None
    try:
        handle = widget.windowHandle()
    except Exception:
        return None
    if handle is None:
        return None
    try:
        return handle.screen()
    except Exception:
        return None


def _screen_reading_scale() -> float | None:
    """Scale for the screen Anki's window is actually on.

    None means the window has no screen yet — caller keeps the current factor.
    Do not fall back to the primary monitor: the owner uses a large desktop and
    a laptop, and the primary display is not always the one Anki is on.
    """
    screen = _screen_of(_dock)
    if screen is None:
        screen = _screen_of(mw)
    if screen is None:
        return None
    try:
        geo = screen.geometry()
        dpr = float(screen.devicePixelRatio() or 1.0)
        phys = screen.physicalSize()
        return reading_scale(
            width_px=float(geo.width()) * dpr,
            height_px=float(geo.height()) * dpr,
            width_mm=float(phys.width()),
            height_mm=float(phys.height()),
            device_pixel_ratio=dpr,
        )
    except Exception:
        return None


def _apply_font_scale(scale: float) -> None:
    for widget in list(_font_targets):
        try:
            base_pt = widget.property("_grok_base_pt")
            base_px = widget.property("_grok_base_px")
            f = widget.font()
            if base_pt is not None and float(base_pt) > 0:
                f.setPointSizeF(float(base_pt) * scale)
            elif base_px is not None and int(base_px) > 0:
                f.setPixelSize(max(1, int(round(int(base_px) * scale))))
            else:
                continue
            widget.setFont(f)
        except Exception:
            pass


def _rematch_nav() -> None:
    if _dock is None:
        return
    try:
        back = _dock.findChild(QPushButton, "grok_anki_nav_back")
        fwd = _dock.findChild(QPushButton, "grok_anki_nav_forward")
        grok = _dock.findChild(QPushButton, "grok_anki_open_grok")
        undock = _dock.findChild(QPushButton, "grok_anki_report_undock")
        close = _dock.findChild(QPushButton, "grok_anki_report_close")
    except Exception:
        return
    if back is None or fwd is None or grok is None:
        return
    match_nav_height(back, fwd, grok)
    if undock is not None and close is not None:
        match_chrome_buttons(undock, close, back)


def _ensure_screen_hook() -> None:
    global _screen_hooked
    if _screen_hooked:
        return
    handle = None
    for widget in (_dock, mw):
        try:
            handle = widget.windowHandle() if widget is not None else None
        except Exception:
            handle = None
        if handle is not None:
            break
    if handle is None:
        return
    try:
        handle.screenChanged.connect(lambda *_: _apply_reading_scale())
        _screen_hooked = True
    except Exception:
        pass


def _apply_reading_scale() -> float:
    """Zoom the report HTML and toolbar fonts. 1.0 on a large desktop is a no-op.

    The report view is raw CSS px inside QWebEngine; setZoomFactor scales the
    report, the tree, and the chart text together. The toolbar is Qt, so it
    gets the same factor on its point size. PDF export uses its own view and
    is left at 1.0. The Grok pane (grok.com) is not touched.
    """
    global _applied_scale, _pending_fit
    scale = _screen_reading_scale()
    if scale is None:
        return _applied_scale
    if abs(scale - _applied_scale) < 0.005:
        return scale
    prev = _applied_scale
    _apply_font_scale(scale)
    if _view is not None:
        try:
            _view.setZoomFactor(scale)
        except Exception:
            pass
    _applied_scale = scale
    _rematch_nav()
    if scale > prev + 0.01 and _report_visible():
        _fit_open_width()
        # Zoom shrinks the CSS viewport. Re-measure once so 13g still avoids h-scroll.
        _pending_fit = True
        _on_report_load_finished(True)
    return scale


def _on_visibility(visible: bool) -> None:
    """Sync menu checkmark only. Do NOT refresh — refocus/unminimize must keep scroll."""
    _sync_action(visible)
    if visible:
        _ensure_screen_hook()
        _apply_reading_scale()
        _rematch_nav()


def match_nav_height(btn_back, btn_fwd, ref_btn) -> int:
    """Pin nav button height to the reference (Grok) button's height."""
    try:
        # Drop a previous pin so a font scale can grow the row, then re-pin.
        ref_btn.setMinimumHeight(0)
        ref_btn.setMaximumHeight(16777215)
    except Exception:
        pass
    try:
        h = int(ref_btn.sizeHint().height())
    except Exception:
        return 0
    if h <= 0:
        return 0
    for b in (btn_back, btn_fwd):
        try:
            b.setFixedHeight(h)
        except Exception:
            pass
    try:
        ref_btn.setFixedHeight(h)
    except Exception:
        pass
    return h


def _mk_btn(parent: QWidget, text: str, tip: str, name: str, handler) -> QPushButton:
    btn = QPushButton(text, parent)
    btn.setObjectName(name)
    btn.setToolTip(tip)
    apply_narrow_policy(btn)
    qconnect(btn.clicked, lambda _=False: handler())
    return btn


def _make_report_webview(parent):
    """QWebEngineView with a named profile that does not clobber grok_anki_web."""
    global _report_profile
    if QWebEngineView is None:
        return None
    try:
        view = _NarrowReportWeb(parent) if _NarrowReportWeb is not None else QWebEngineView(parent)
        apply_narrow_policy(view, ignored=True)
        view.setObjectName("grok_anki_report_web")
        if QWebEngineProfile is None or QWebEnginePage is None:
            return view
        storage = report_web_storage_path(_anki_base())
        storage.mkdir(parents=True, exist_ok=True)
        profile = QWebEngineProfile("grok_anki_report", parent)
        profile.setPersistentStoragePath(str(storage))
        try:
            profile.setCachePath(str(storage / "cache"))
        except Exception:
            pass
        page_cls = _ReportPage if _ReportPage is not None else QWebEnginePage
        page = page_cls(profile, view)
        try:
            from aqt.qt import QColor

            page.setBackgroundColor(QColor("#2c2c2c"))
        except Exception:
            pass
        try:
            from aqt.qt import QWebEngineSettings

            settings = page.settings()
            attr = QWebEngineSettings.WebAttribute
            settings.setAttribute(attr.JavascriptEnabled, True)
            settings.setAttribute(attr.LocalContentCanAccessFileUrls, True)
        except Exception:
            pass
        view.setPage(page)
        _report_profile = profile
        return view
    except Exception:
        return None


def _ensure_dock() -> QDockWidget:
    global _dock, _text, _view, _lib_btn, _deck_btn, _put_back
    if _dock is not None:
        return _dock
    body = QWidget(mw)
    apply_narrow_policy(body, ignored=True)
    layout = QVBoxLayout(body)
    layout.setContentsMargins(6, 4, 6, 4)
    layout.setSpacing(4)
    try:
        from aqt.qt import QLayout

        layout.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
    except Exception:
        pass

    primary = QHBoxLayout()
    primary.setSpacing(4)
    export_btn = _mk_btn(body, BTN_EXPORT, TIP_EXPORT, "grok_anki_export", export_current)
    _style_primary(export_btn)
    lib_btn = QPushButton(BTN_COLLECTION, body)
    lib_btn.setObjectName("grok_anki_collection")
    lib_btn.setToolTip(TIP_COLLECTION)
    lib_btn.setCheckable(True)
    lib_btn.setChecked(_mode == MODE_COLLECTION)
    qconnect(lib_btn.clicked, lambda _=False: _set_mode(MODE_COLLECTION))
    _style_mode_button(lib_btn)
    deck_btn = QPushButton(BTN_THIS_DECK, body)
    deck_btn.setObjectName("grok_anki_this_deck")
    deck_btn.setToolTip(TIP_THIS_DECK)
    deck_btn.setCheckable(True)
    deck_btn.setChecked(_mode == MODE_DECK)
    qconnect(deck_btn.clicked, lambda _=False: _open_this_deck())
    _style_mode_button(deck_btn)
    if QButtonGroup is not None:
        mode_grp = QButtonGroup(body)
        mode_grp.setExclusive(True)
        mode_grp.addButton(lib_btn)
        mode_grp.addButton(deck_btn)
    lesson_btn = _mk_btn(body, BTN_LESSON, TIP_LESSON, "grok_anki_lesson", open_lesson)
    _style_primary(lesson_btn)
    for _b in (export_btn, deck_btn, lib_btn, lesson_btn):
        try:
            _b.setMaximumWidth(120)
            _b.setMinimumWidth(72)
        except Exception:
            pass
    primary.addStretch(1)
    primary.addWidget(export_btn, 0)
    primary.addWidget(deck_btn, 0)
    primary.addWidget(lib_btn, 0)
    primary.addWidget(lesson_btn, 0)
    primary.addStretch(1)

    view = _make_report_webview(body)
    text = None
    if view is None:
        text = _NarrowText(body)
        if QTextBrowser is not None and isinstance(text, QTextBrowser):
            text.setOpenExternalLinks(False)
            if hasattr(text, "setOpenLinks"):
                text.setOpenLinks(False)
        text.setReadOnly(True)
        text.setObjectName("grok_anki_report_text")
        _allow_wrap(text)
        surface = text
    else:
        surface = view

    layout.addLayout(primary)
    layout.addWidget(surface, 1)
    dock = QDockWidget(DOCK_TITLE, mw)
    dock.setObjectName("grok_anki_report")
    dock.setWidget(body)
    # Native title strip (the "Report" label and the tiny Undock/Close buttons)
    # is replaced by this toolbar. The tab title stays "Report".
    title_bar = apply_report_title_bar(dock)
    title_row = title_bar.row()
    title_row.setSpacing(4)
    # Locals must not shadow module nav_back()/nav_forward() (UnboundLocalError).
    btn_back, btn_fwd = make_nav_buttons(title_bar, nav_back, nav_forward)
    grok_btn = _mk_btn(title_bar, BTN_GROK, TIP_GROK, "grok_anki_open_grok", open_in_grok)
    _style_secondary(grok_btn)
    refresh_btn = _mk_btn(title_bar, BTN_REFRESH, TIP_REFRESH, "grok_anki_refresh", refresh)
    _style_secondary(refresh_btn)
    undock_btn, close_btn = make_report_chrome_buttons(title_bar, dock)
    # Beat 13e: nav height matches Grok. 13l: Undock and Close match Back/Forward.
    match_nav_height(btn_back, btn_fwd, grok_btn)
    match_chrome_buttons(undock_btn, close_btn, btn_back)
    title_row.addWidget(btn_back)
    title_row.addWidget(btn_fwd)
    title_row.addWidget(grok_btn)
    title_row.addWidget(refresh_btn)
    title_row.addStretch(1)
    mw.addDockWidget(qt_area(current_side()), dock)
    register_dock(dock)
    put_back = make_put_back_button(dock, title_bar, "grok_anki_put_back")
    _style_secondary(put_back)
    title_row.addWidget(put_back)
    title_row.addWidget(undock_btn)
    title_row.addWidget(close_btn)
    _text = text
    _view = view
    _lib_btn = lib_btn
    _deck_btn = deck_btn
    _put_back = put_back
    _dock = dock
    qconnect(dock.visibilityChanged, _on_visibility)
    if view is not None:
        try:
            qconnect(view.loadFinished, _on_report_load_finished)
        except Exception:
            pass
    _ensure_screen_hook()
    _apply_reading_scale()
    # Layout may not have run yet. Pin Undock/Close to Back/Forward again
    # once the row has a real size (screen scale uses this same path).
    _rematch_nav()
    try:
        QTimer.singleShot(0, _rematch_nav)
    except Exception:
        pass
    return dock


def _toggle(checked: bool) -> None:
    """Menu → Report (checkable). Uncheck = user close; check = explicit open."""
    if checked:
        _user_open()
    else:
        mark_user_closed(REPORT_DOCK)
    was_visible = _report_visible()
    dock = _ensure_dock()
    dock.setVisible(checked)
    if checked and not was_visible:
        _schedule_open_width()
    if checked:
        try:
            raise_report_dock()
        except Exception:
            pass
        refresh()


def _open_this_deck(*, push: bool = True) -> None:
    """Menu / button → This deck (or a deck jump click): explicit user open."""
    global _mode
    _mode = MODE_DECK
    _user_open()
    was_visible = _report_visible()
    dock = _ensure_dock()
    dock.setVisible(True)
    if not was_visible:
        _schedule_open_width()
    _sync_action(True)
    _sync_mode_buttons()
    try:
        raise_report_dock()
    except Exception:
        pass
    if push:
        col = getattr(mw, "col", None)
        if col is not None:
            try:
                HISTORY.push(current_deck_name(col))
                sync_nav_buttons()
            except Exception:
                pass
    refresh()


def _float_then_grab() -> None:
    if _dock is None:
        return
    _dock.setFloating(True)
    QApplication.processEvents()
    _write_dump()
    float_proof = _env_first(
        "GROK_ANKI_BEAT9_FLOAT_PROOF",
        "GROK_ANKI_BEAT8_FLOAT_PROOF",
        "GROK_ANKI_BEAT7_FLOAT_PROOF",
    )
    if float_proof:
        _grab_proof(float_proof)


def setup() -> None:
    global _action, _did_setup, _mode, _auto_startup
    if _did_setup:
        return
    _did_setup = True
    action = QAction(MENU_REPORT, mw)
    action.setCheckable(True)
    action.setToolTip(TIP_REPORT_ACTION)
    qconnect(action.triggered, _toggle)
    add_tutor_action(action, MENU_REPORT)
    _action = action

    coll_action = QAction(MENU_COLLECTION, mw)
    coll_action.setToolTip(TIP_COLLECTION)
    qconnect(coll_action.triggered, lambda _=False: _set_mode_visible(MODE_COLLECTION))
    add_tutor_action(coll_action, MENU_COLLECTION)

    export_action = QAction(MENU_EXPORT, mw)
    export_action.setToolTip(TIP_EXPORT)
    qconnect(export_action.triggered, lambda _=False: export_current())
    add_tutor_action(export_action, MENU_EXPORT)

    lesson_action = QAction(MENU_LESSON, mw)
    lesson_action.setToolTip(TIP_LESSON)
    qconnect(lesson_action.triggered, lambda _=False: open_lesson())
    add_tutor_action(lesson_action, MENU_LESSON)

    deck_action = QAction(MENU_THIS_DECK, mw)
    deck_action.setToolTip(TIP_THIS_DECK_ACTION)
    qconnect(deck_action.triggered, lambda _=False: _open_this_deck())
    add_tutor_action(deck_action, MENU_THIS_DECK)

    _consume_beat13_auto_file()
    try:
        _mk = os.environ.get("GROK_ANKI_BEAT13_DUMP")
        if _mk and os.environ.get("GROK_ANKI_BEAT13_AUTO") == "1":
            from pathlib import Path as _P
            _P(_mk).parent.mkdir(parents=True, exist_ok=True)
            _P(str(_mk) + ".setup.txt").write_text("setup auto13=1\n", encoding="utf-8")
    except Exception:
        pass
    auto_report = os.environ.get("GROK_ANKI_BEAT2_AUTO") == "1"
    auto_grok = os.environ.get("GROK_ANKI_BEAT3_AUTO") == "1"
    auto_beat4 = os.environ.get("GROK_ANKI_BEAT4_AUTO") == "1"
    auto_beat5 = os.environ.get("GROK_ANKI_BEAT5_AUTO") == "1"
    auto_beat7 = os.environ.get("GROK_ANKI_BEAT7_AUTO") == "1"
    auto_beat8 = os.environ.get("GROK_ANKI_BEAT8_AUTO") == "1"
    auto_beat9 = os.environ.get("GROK_ANKI_BEAT9_AUTO") == "1"
    auto_beat9b = os.environ.get("GROK_ANKI_BEAT9B_AUTO") == "1"
    auto_beat10 = os.environ.get("GROK_ANKI_BEAT10_AUTO") == "1"
    auto_beat11 = os.environ.get("GROK_ANKI_BEAT11_AUTO") == "1"
    auto_beat12 = os.environ.get("GROK_ANKI_BEAT12_AUTO") == "1"
    auto_beat13 = os.environ.get("GROK_ANKI_BEAT13_AUTO") == "1"
    auto_proof = bool(
        _env_first(
            "GROK_ANKI_BEAT13_PROOF",
            "GROK_ANKI_BEAT12_PROOF",
            "GROK_ANKI_BEAT11_PROOF",
            "GROK_ANKI_BEAT10_PROOF",
            "GROK_ANKI_BEAT9B_PROOF",
            "GROK_ANKI_BEAT9_PROOF",
            "GROK_ANKI_BEAT8_PROOF",
            "GROK_ANKI_BEAT7_PROOF",
            "GROK_ANKI_BEAT5_PROOF",
        ).strip()
    )
    mode_env = _env_first(
        "GROK_ANKI_BEAT13_MODE",
        "GROK_ANKI_BEAT12_MODE",
        "GROK_ANKI_BEAT11_MODE",
        "GROK_ANKI_BEAT10_MODE",
        "GROK_ANKI_BEAT9B_MODE",
        "GROK_ANKI_BEAT9_MODE",
        "GROK_ANKI_BEAT8_MODE",
        "GROK_ANKI_BEAT7_MODE",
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
        or auto_beat9
        or auto_beat9b
        or auto_beat10
        or auto_beat11
        or auto_beat12
        or auto_beat13
        or auto_proof
    ):
        _auto_startup = True
        from aqt import gui_hooks

        def _auto_open() -> None:
            side_env = _env_first("GROK_ANKI_BEAT9_SIDE", "GROK_ANKI_BEAT8_SIDE").strip().lower()
            if side_env in ("left", "right"):
                set_global_dock_side(side_env)
            dock = _ensure_dock()
            if not is_user_closed(REPORT_DOCK):
                dock.setVisible(True)
                _sync_action(True)
            _sync_mode_buttons()
            refresh()
            if auto_grok:
                open_in_grok()
            if auto_beat9b or auto_beat10:
                open_lesson()
            delay_raw = _env_first(
                "GROK_ANKI_BEAT13_PROOF_DELAY_MS",
                "GROK_ANKI_BEAT12_PROOF_DELAY_MS",
                "GROK_ANKI_BEAT11_PROOF_DELAY_MS",
                "GROK_ANKI_BEAT10_PROOF_DELAY_MS",
                "GROK_ANKI_BEAT9B_PROOF_DELAY_MS",
                "GROK_ANKI_BEAT9_PROOF_DELAY_MS",
                "GROK_ANKI_BEAT8_PROOF_DELAY_MS",
                "GROK_ANKI_BEAT7_PROOF_DELAY_MS",
                "GROK_ANKI_BEAT5_PROOF_DELAY_MS",
            ) or ("2000" if (auto_beat12 or auto_beat13) else "800")
            try:
                delay = int(delay_raw)
            except ValueError:
                delay = 800
            if auto_proof:
                QTimer.singleShot(max(0, delay), lambda: _grab_proof())
            float_on = os.environ.get("GROK_ANKI_BEAT9_FLOAT") == "1" or os.environ.get(
                "GROK_ANKI_BEAT8_FLOAT"
            ) == "1" or (auto_beat7 and os.environ.get("GROK_ANKI_BEAT7_FLOAT") == "1")
            if float_on:
                QTimer.singleShot(max(0, delay) + 400, _float_then_grab)
            # Beat 13d: never close Anki just because AUTO prove is on.
            # Interactive Export must never schedule mw.close. Prove bats opt in:
            # GROK_ANKI_AUTO_CLOSE=1.
            if os.environ.get("GROK_ANKI_AUTO_CLOSE") == "1":
                extra = 400 if float_on else 0
                QTimer.singleShot(max(0, delay) + extra + 2200, mw.close)
            # Export AFTER scheduling proof/close so printToPdf cannot block AUTO prove.
            if auto_beat5 or auto_beat7 or auto_beat8 or auto_beat9 or auto_beat10 or auto_beat11 or auto_beat12 or auto_beat13:
                def _auto_export() -> None:
                    try:
                        export_current()
                    except Exception as e:
                        try:
                            _mk = os.environ.get("GROK_ANKI_BEAT13_DUMP")
                            if _mk:
                                from pathlib import Path as _P
                                _P(_mk).write_text(
                                    f"export failed: {type(e).__name__}: {e}\n",
                                    encoding="utf-8",
                                )
                        except Exception:
                            pass
                QTimer.singleShot(400, _auto_export)

        gui_hooks.main_window_did_init.append(_auto_open)
        # Anki 26 may finish main_window_did_init before addons; run once if already up.
        try:
            if getattr(mw, "col", None) is not None:
                QTimer.singleShot(500, _auto_open)
        except Exception:
            pass
    _setup_startup_open()


def _startup_open() -> None:
    """Beat 13f: on profile open, show Report only if prefs open_on_startup is True.

    Not a reviewer/state hook; runs once per profile open. Never overrides a
    user close in this session. AUTO prove env keeps its own opener.
    """
    if _auto_startup:
        return
    if getattr(mw, "col", None) is None:
        return
    if not open_on_startup(anki_base_from_mw(mw)):
        return
    if is_user_closed(REPORT_DOCK) or _report_visible():
        return
    dock = _ensure_dock()
    dock.setVisible(True)
    _schedule_open_width()
    _sync_action(True)
    _sync_mode_buttons()
    refresh()


def _setup_startup_open() -> None:
    try:
        from aqt import gui_hooks
    except Exception:
        return
    hook = getattr(gui_hooks, "profile_did_open", None)
    if hook is not None:
        hook.append(_startup_open)
    # Anki 26 may open the profile before add-ons finish loading.
    try:
        if getattr(mw, "col", None) is not None:
            QTimer.singleShot(600, _startup_open)
    except Exception:
        pass
