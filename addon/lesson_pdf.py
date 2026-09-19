"""Lesson PDF. Qt print-to-PDF when Anki is running; tiny Helvetica fallback.

No extra deps. No collection writes. Fronts only from an in-memory LessonResult.
"""

from __future__ import annotations

from pathlib import Path

from .lesson import LessonResult, format_lesson_plain
from .report_html import format_lesson_html


def format_lesson_export_html(lesson: LessonResult) -> str:
    body = format_lesson_html(lesson)
    return (
        '<html><body style="font-family: sans-serif; font-size: 12px;">'
        "<h1>Grok Tutor lesson</h1>\n"
        f"{body}\n"
        "</body></html>\n"
    )


def _qt_write_pdf(html: str, dest: Path) -> bool:
    try:
        from aqt.qt import QPdfWriter, QPageSize, QTextDocument
    except Exception:
        QPdfWriter = None  # type: ignore[assignment]
        QTextDocument = None  # type: ignore[assignment]
        QPageSize = None  # type: ignore[assignment]
    if QPdfWriter is not None and QTextDocument is not None:
        try:
            writer = QPdfWriter(str(dest))
            if QPageSize is not None:
                try:
                    writer.setPageSize(QPageSize(QPageSize.PageSizeId.Letter))
                except Exception:
                    pass
            doc = QTextDocument()
            doc.setHtml(html)
            fn = getattr(doc, "print", None) or getattr(doc, "print_", None)
            if callable(fn):
                fn(writer)
                return dest.is_file() and dest.stat().st_size > 20
        except Exception:
            pass
    try:
        from aqt.qt import QPrinter, QTextDocument
    except Exception:
        return False
    try:
        printer = QPrinter()
        printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
        printer.setOutputFileName(str(dest))
        doc = QTextDocument()
        doc.setHtml(html)
        fn = getattr(doc, "print", None) or getattr(doc, "print_", None)
        if not callable(fn):
            return False
        fn(printer)
        return dest.is_file() and dest.stat().st_size > 20
    except Exception:
        return False


def _pdf_escape(text: str) -> str:
    out = []
    for ch in text.replace("\r", ""):
        o = ord(ch)
        if ch == "\\":
            out.append("\\\\")
        elif ch == "(":
            out.append("\\(")
        elif ch == ")":
            out.append("\\)")
        elif 32 <= o <= 126:
            out.append(ch)
        elif o == 0x2013:  # en-dash
            out.append("-")
        else:
            out.append("?")
    return "".join(out)


def _wrap_lines(body: str, width: int = 90) -> list[str]:
    lines: list[str] = []
    for raw in (body or "").splitlines() or [""]:
        s = raw.replace("\t", "    ")
        if not s:
            lines.append("")
            continue
        while len(s) > width:
            cut = s.rfind(" ", 0, width)
            if cut < 20:
                cut = width
            lines.append(s[:cut])
            s = s[cut:].lstrip()
        lines.append(s)
    return lines


def write_simple_pdf(path: Path, title: str, body: str) -> Path:
    """Minimal PDF 1.4 (Helvetica). Non-Latin becomes '?' — Qt path is live."""
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    wrapped = _wrap_lines(body)
    # Letter 612x792, 1" margin, 11pt, 14pt leading → ~48 lines/page.
    per = 48
    pages = [wrapped[i : i + per] or [""] for i in range(0, max(1, len(wrapped)), per)]
    if not pages:
        pages = [[""]]

    font_obj = 3 + 2 * len(pages)
    objs: dict[int, bytes] = {}
    kids: list[int] = []
    next_id = 3
    for page_lines in pages:
        content_id = next_id + 1
        page_id = next_id
        kids.append(page_id)
        bits = ["BT", "/F1 11 Tf", "72 720 Td"]
        first = True
        for line in page_lines:
            esc = _pdf_escape(line)
            if first:
                bits.append(f"({esc}) Tj")
                first = False
            else:
                bits.append("0 -14 Td")
                bits.append(f"({esc}) Tj")
        bits.append("ET")
        stream = "\n".join(bits).encode("latin-1", "replace")
        objs[content_id] = (
            f"<< /Length {len(stream)} >>\nstream\n".encode("ascii")
            + stream
            + b"\nendstream\n"
        )
        objs[page_id] = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Contents {content_id} 0 R "
            f"/Resources << /Font << /F1 {font_obj} 0 R >> >> >>\n"
        ).encode("ascii")
        next_id += 2

    kids_s = " ".join(f"{k} 0 R" for k in kids)
    objs[1] = b"<< /Type /Catalog /Pages 2 0 R >>\n"
    objs[2] = (
        f"<< /Type /Pages /Kids [{kids_s}] /Count {len(pages)} >>\n"
    ).encode("ascii")
    objs[font_obj] = (
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\n"
    )

    buf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = {0: 0}
    max_id = max(objs)
    for i in range(1, max_id + 1):
        offsets[i] = len(buf)
        body_obj = objs.get(i, b"<< >>\n")
        buf.extend(f"{i} 0 obj\n".encode("ascii"))
        buf.extend(body_obj)
        if not body_obj.endswith(b"\n"):
            buf.extend(b"\n")
        buf.extend(b"endobj\n")
    xref_at = len(buf)
    buf.extend(f"xref\n0 {max_id + 1}\n".encode("ascii"))
    buf.extend(b"0000000000 65535 f \n")
    for i in range(1, max_id + 1):
        buf.extend(f"{offsets[i]:010d} 00000 n \n".encode("ascii"))
    buf.extend(
        (
            f"trailer << /Size {max_id + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_at}\n%%EOF\n"
        ).encode("ascii")
    )
    dest.write_bytes(bytes(buf))
    return dest


def export_lesson_pdf(
    lesson: LessonResult,
    dest_dir: str | Path,
    *,
    now=None,
    stem: str | None = None,
) -> Path:
    from datetime import datetime

    dest = Path(dest_dir)
    dest.mkdir(parents=True, exist_ok=True)
    dt = now or datetime.now()
    name = stem or f"grok-tutor-lesson-{dt.strftime('%Y%m%d-%H%M%S')}"
    path = dest / f"{name}.pdf"
    html = format_lesson_export_html(lesson)
    if _qt_write_pdf(html, path):
        return path
    text = "Grok Tutor lesson\n\n" + format_lesson_plain(lesson)
    return write_simple_pdf(path, "Grok Tutor lesson", text)
