"""Report PDF = print the same Chart.js HTML (QWebEnginePage.printToPdf).

Offscreen view ~800px. md/json are sidecars. No collection writes.
"""

from __future__ import annotations

from pathlib import Path

EXPORT_WIDTH_PX = 800
EXPORT_HEIGHT_PX = 1400
PRINT_TIMEOUT_MS = 15000
CHART_PAINT_MS = 1500


def print_report_pdf(
    html: str,
    dest: str | Path,
    *,
    timeout_ms: int = PRINT_TIMEOUT_MS,
    width: int = EXPORT_WIDTH_PX,
) -> Path | None:
    """Write `dest` via printToPdf. None if WebEngine is unavailable."""
    path = Path(dest)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        from aqt.qt import (
            QColor,
            QEventLoop,
            QSize,
            QTimer,
            QUrl,
            QWebEnginePage,
            QWebEngineProfile,
            QWebEngineView,
        )
    except Exception:
        return None
    try:
        from aqt.qt import QWebEngineSettings
    except Exception:
        QWebEngineSettings = None  # type: ignore[assignment]

    view = None
    loop = QEventLoop()
    ok_holder = {"ok": False}

    def _quit() -> None:
        if loop.isRunning():
            loop.quit()

    try:
        view = QWebEngineView()
        view.resize(QSize(int(width), EXPORT_HEIGHT_PX))
        try:
            view.show()
        except Exception:
            pass
        profile = QWebEngineProfile("grok_anki_report_export", view)
        try:
            profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.MemoryHttpCache)
        except Exception:
            pass
        page = QWebEnginePage(profile, view)
        try:
            page.setBackgroundColor(QColor("#2c2c2c"))
        except Exception:
            pass
        if QWebEngineSettings is not None:
            try:
                settings = page.settings()
                attr = QWebEngineSettings.WebAttribute
                settings.setAttribute(attr.JavascriptEnabled, True)
                settings.setAttribute(attr.LocalContentCanAccessFileUrls, True)
            except Exception:
                pass
        view.setPage(page)

        def _after_paint() -> None:
            try:
                page.runJavaScript("window.scrollTo(0, 0);")
            except Exception:
                pass
            try:
                page.printToPdf(str(path))
            except Exception:
                _quit()

        def _loaded(_ok: bool) -> None:
            QTimer.singleShot(CHART_PAINT_MS, _after_paint)

        def _printed(_file: str, success: bool) -> None:
            ok_holder["ok"] = bool(success) and path.is_file() and path.stat().st_size > 40
            _quit()

        try:
            page.loadFinished.connect(_loaded)
        except Exception:
            page.loadFinished.connect(lambda ok: _loaded(bool(ok)))
        try:
            page.pdfPrintingFinished.connect(_printed)
        except Exception:
            return None

        from .graphs import chartjs_dir

        base = QUrl.fromLocalFile(str(chartjs_dir()) + "/")
        page.setHtml(html or "", base)
        QTimer.singleShot(max(500, int(timeout_ms)), _quit)
        loop.exec()
        if ok_holder["ok"]:
            return path
        if path.is_file() and path.stat().st_size > 40:
            return path
        return None
    except Exception:
        return None
    finally:
        if view is not None:
            try:
                view.deleteLater()
            except Exception:
                pass


def write_fallback_pdf(dest: str | Path, note: str = "") -> Path:
    """Tiny Helvetica PDF so Export still produces a file if printToPdf fails."""
    from .lesson_pdf import write_simple_pdf

    body = note or (
        "Grok Tutor report\n\n"
        "Graph PDF requires QWebEnginePage.printToPdf.\n"
        "Markdown and JSON sidecars sit next to this file."
    )
    return write_simple_pdf(Path(dest), "Grok Tutor report", body)
