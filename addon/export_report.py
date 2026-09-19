"""Private local report files. Allowlisted aggregates only.

Markdown = Beat 4 quiet UX (headings + format_cluster_line).
JSON = label + counts/rates + score + tier. No query, no fields/HTML.
No collection writes.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .local_agg import (
    Cluster,
    Report,
    cluster_tier,
    format_cluster_line,
    has_review_signal,
    weakness_score,
)

ENV_EXPORT_DIR = "GROK_ANKI_BEAT5_EXPORT_DIR"
FILENAME_PREFIX = "grok-tutor-report"
EXPORTS_SUBDIR = "grok-anki-exports"


@dataclass(frozen=True)
class ExportResult:
    markdown_path: Path
    json_path: Path


def default_export_dir(*, anki_base: str | Path | None = None) -> Path:
    """AUTO env, then Anki data dir, else ~/Documents/GrokTutor.

    Interactive: this path + tooltip (no QFileDialog).
    AUTO: GROK_ANKI_BEAT5_EXPORT_DIR wins; no dialog.
    """
    env = (os.environ.get(ENV_EXPORT_DIR) or "").strip()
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
    errors = [c for c in report.clusters if c.error]
    if errors:
        lines.append("## Errors")
        for c in errors:
            lines.append(format_cluster_line(c))
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def cluster_record(cluster: Cluster) -> dict[str, object]:
    """JSON object: label + counts/rates + score + tier. Never query/fields/HTML."""
    rec: dict[str, object] = {
        "label": cluster.label,
        "count": cluster.count,
        "dueish": cluster.dueish,
        "mean_ease": cluster.mean_ease,
        "mean_lapses": cluster.mean_lapses,
        "mean_interval": cluster.mean_interval,
        "mean_reps": cluster.mean_reps,
        "due_load": cluster.due_load,
        "overdue_frac": cluster.overdue_frac,
        "score": weakness_score(cluster),
        "tier": cluster_tier(cluster),
    }
    if cluster.error:
        rec["error"] = cluster.error
    return rec


def report_record(report: Report) -> dict[str, object]:
    return {
        "title": "Grok Tutor report",
        "has_review_signal": has_review_signal(report.clusters),
        "strengths": [cluster_record(c) for c in report.strengths],
        "weaknesses": [cluster_record(c) for c in report.weaknesses],
        "clusters": [cluster_record(c) for c in report.clusters],
    }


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


def export_report(
    report: Report,
    dest_dir: str | Path | None = None,
    *,
    now: datetime | None = None,
    anki_base: str | Path | None = None,
) -> ExportResult:
    dest = Path(dest_dir) if dest_dir is not None else default_export_dir(anki_base=anki_base)
    dest.mkdir(parents=True, exist_ok=True)
    stem = timestamped_stem(now)
    md = export_markdown(report, dest / f"{stem}.md")
    js = export_json(report, dest / f"{stem}.json")
    return ExportResult(markdown_path=md, json_path=js)
