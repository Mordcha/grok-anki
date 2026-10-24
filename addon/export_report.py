"""Private local report files. Allowlisted aggregates only.

Markdown = Beat 4 quiet UX (headings + format_cluster_line).
JSON = label + counts/rates + score + tier. No query, no fields/HTML.
No collection writes.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .grouping import leaf_deck_label
from .local_agg import (
    BREAKDOWN_SUBDECK,
    MODE_DECK,
    Cluster,
    Report,
    cluster_tier,
    collection_cap_header,
    format_cluster_line,
    has_review_signal,
    weakness_score,
)

ENV_EXPORT_DIR = "GROK_ANKI_BEAT5_EXPORT_DIR"
ENV_EXPORT_DIR_BEAT7 = "GROK_ANKI_BEAT7_EXPORT_DIR"
ENV_EXPORT_DIR_BEAT8 = "GROK_ANKI_BEAT8_EXPORT_DIR"
ENV_EXPORT_DIR_BEAT9 = "GROK_ANKI_BEAT9_EXPORT_DIR"
ENV_EXPORT_DIR_BEAT10 = "GROK_ANKI_BEAT10_EXPORT_DIR"
ENV_EXPORT_DIR_BEAT11 = "GROK_ANKI_BEAT11_EXPORT_DIR"
ENV_EXPORT_DIR_BEAT12 = "GROK_ANKI_BEAT12_EXPORT_DIR"
ENV_EXPORT_DIR_BEAT13 = "GROK_ANKI_BEAT13_EXPORT_DIR"
FILENAME_PREFIX = "grok-tutor-report"
EXPORTS_SUBDIR = "grok-anki-exports"
EXPORT_ENV_KEYS = (
    ENV_EXPORT_DIR_BEAT13,
    ENV_EXPORT_DIR_BEAT12,
    ENV_EXPORT_DIR_BEAT11,
    ENV_EXPORT_DIR_BEAT10,
    ENV_EXPORT_DIR_BEAT9,
    ENV_EXPORT_DIR_BEAT8,
    ENV_EXPORT_DIR_BEAT7,
    ENV_EXPORT_DIR,
)


@dataclass(frozen=True)
class ExportResult:
    markdown_path: Path
    json_path: Path
    lesson_pdf_path: Path | None = None
    report_pdf_path: Path | None = None
    pdf_method: str = ""


def default_export_dir(*, anki_base: str | Path | None = None) -> Path:
    """AUTO env, then Anki data dir, else ~/Documents/GrokTutor.

    Interactive: last_export_dir or this default, then QFileDialog.
    AUTO: GROK_ANKI_BEAT13_EXPORT_DIR (or older BEAT5…BEAT12) wins; no dialog.
    """
    env = ""
    for key in EXPORT_ENV_KEYS:
        env = (os.environ.get(key) or "").strip()
        if env:
            break
    if env:
        return Path(env)
    if anki_base:
        return Path(anki_base) / EXPORTS_SUBDIR
    base = (os.environ.get("ANKI_BASE") or "").strip()
    if base:
        return Path(base) / EXPORTS_SUBDIR
    return Path.home() / "Documents" / "GrokTutor"


def timestamped_stem(now: datetime | None = None) -> str:
    dt = now or datetime.now()
    return f"{FILENAME_PREFIX}-{dt.strftime('%Y%m%d-%H%M%S')}"


def format_export_markdown(report: Report) -> str:
    """Always quiet. No Sample counts, no query=, no n=sampled/count."""
    lines = ["# Grok Tutor report", ""]
    if report.mode == MODE_DECK:
        scope = leaf_deck_label(report.scope) or report.scope
        lines.append(f"This deck: {scope}".rstrip())
        if report.breakdown == BREAKDOWN_SUBDECK:
            lines.append("Subdecks included")
        lines.append("")
    else:
        lines.append("Collection")
        lines.append(collection_cap_header())
        lines.append("")
    signal = has_review_signal(report.clusters)

    def _section(title: str, clusters: list[Cluster]) -> None:
        lines.append(f"## {title}")
        if not signal:
            lines.append("(no review signal yet)")
        elif not clusters:
            lines.append("(none)")
        else:
            for c in clusters:
                lines.append(format_cluster_line(c))
        lines.append("")

    _section("Strengths", report.strengths)
    _section("Weaknesses", report.weaknesses)
    if report.tag_clusters:
        lines.append("## Tags")
        for c in report.tag_clusters:
            lines.append(format_cluster_line(c))
        lines.append("")
    errors = [c for c in report.clusters if c.error]
    if errors:
        lines.append("## Errors")
        for c in errors:
            lines.append(format_cluster_line(c))
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def cluster_record(cluster: Cluster) -> dict[str, object]:
    """JSON object: label + counts/rates + score + tier. Never query/fields/HTML."""
    from .grouping import display_cluster_label

    rec: dict[str, object] = {
        "label": display_cluster_label(cluster.label) or cluster.label,
        "count": cluster.count,
        "dueish": cluster.dueish,
        "mean_ease": cluster.mean_ease,
        "mean_lapses": cluster.mean_lapses,
        "mean_interval": cluster.mean_interval,
        "mean_reps": cluster.mean_reps,
        "due_load": cluster.due_load,
        "overdue_frac": cluster.overdue_frac,
        "n_new": cluster.n_new,
        "n_learn": cluster.n_learn,
        "n_relearn": cluster.n_relearn,
        "n_young": cluster.n_young,
        "n_mature": cluster.n_mature,
        "mean_difficulty": cluster.mean_difficulty,
        "mean_stability": cluster.mean_stability,
        "mean_retrievability": cluster.mean_retrievability,
        "score": weakness_score(cluster),
        "tier": cluster_tier(cluster),
    }
    shown = display_cluster_label(cluster.label) or cluster.label
    rec["label"] = shown
    if shown != cluster.label:
        rec["label_full"] = cluster.label
    if cluster.error:
        rec["error"] = cluster.error
    return rec


def report_record(report: Report) -> dict[str, object]:
    return {
        "title": "Grok Tutor report",
        "mode": report.mode,
        "scope": report.scope,
        "has_review_signal": has_review_signal(report.clusters),
        "strengths": [cluster_record(c) for c in report.strengths],
        "weaknesses": [cluster_record(c) for c in report.weaknesses],
        "clusters": [cluster_record(c) for c in report.clusters],
    }


def reveal_in_file_manager(
    path: str | Path,
    *,
    platform: str | None = None,
    runner: Callable[..., object] | None = None,
    startfile: Callable[[str], object] | None = None,
) -> list[str]:
    """Open the saved file in Explorer (Windows) or the folder (Linux).

    Windows: `explorer /select,<file>`. Fallback `os.startfile` on the folder.
    Linux: `xdg-open` the parent directory. Returns argv (tests mock runner).
    """
    p = Path(path)
    plat = platform if platform is not None else sys.platform
    run = runner if runner is not None else subprocess.Popen
    if plat == "win32":
        cmd = ["explorer", f"/select,{p}"]
        try:
            run(cmd)
        except Exception:
            sf = startfile if startfile is not None else getattr(os, "startfile", None)
            if callable(sf):
                sf(str(p.parent))
        return cmd
    cmd = ["xdg-open", str(p.parent)]
    run(cmd)
    return cmd


def export_markdown(report: Report, path: str | Path) -> Path:
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(format_export_markdown(report), encoding="utf-8")
    return dest


def export_json(report: Report, path: str | Path) -> Path:
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(report_record(report), indent=2, ensure_ascii=False)
    if not body.endswith("\n"):
        body += "\n"
    dest.write_text(body, encoding="utf-8")
    return dest


def export_env_dir() -> str:
    """First set GROK_ANKI_BEAT*_EXPORT_DIR, else empty (dialog path)."""
    for key in EXPORT_ENV_KEYS:
        env = (os.environ.get(key) or "").strip()
        if env:
            return env
    return ""


def export_report(
    report: Report,
    dest_dir: str | Path | None = None,
    *,
    now: datetime | None = None,
    anki_base: str | Path | None = None,
    lesson=None,
    html: str | None = None,
    pdf_printer=None,
    pdf_path: str | Path | None = None,
) -> ExportResult:
    if pdf_path is not None:
        pdf_dest = Path(pdf_path)
        dest = pdf_dest.parent
        dest.mkdir(parents=True, exist_ok=True)
        stem = pdf_dest.stem
    else:
        dest = Path(dest_dir) if dest_dir is not None else default_export_dir(anki_base=anki_base)
        dest.mkdir(parents=True, exist_ok=True)
        stem = timestamped_stem(now)
        pdf_dest = dest / f"{stem}.pdf"
    md = export_markdown(report, dest / f"{stem}.md")
    js = export_json(report, dest / f"{stem}.json")
    lesson_pdf = None
    if lesson is not None:
        from .lesson_pdf import export_lesson_pdf

        lesson_pdf = export_lesson_pdf(
            lesson, dest, now=now, stem=stem.replace("report", "lesson")
        )
    report_pdf = None
    pdf_method = ""
    body = html
    if body is None:
        try:
            from .report_html import format_report_html

            body = format_report_html(report, lesson=lesson)
        except Exception:
            body = None
    if body:
        pdf_path = pdf_dest
        if pdf_printer is not None:
            try:
                got = pdf_printer(body, pdf_path)
            except Exception:
                got = None
            if got is not None:
                report_pdf = Path(got)
                pdf_method = "printer"
        else:
            from .report_pdf import print_report_pdf, write_fallback_pdf

            got = print_report_pdf(body, pdf_path)
            if got is not None:
                report_pdf = Path(got)
                pdf_method = "printToPdf"
            else:
                report_pdf = write_fallback_pdf(pdf_path)
                pdf_method = "fallback"
    return ExportResult(
        markdown_path=md,
        json_path=js,
        lesson_pdf_path=lesson_pdf,
        report_pdf_path=report_pdf,
        pdf_method=pdf_method,
    )
