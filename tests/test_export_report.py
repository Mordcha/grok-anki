from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from addon.export_report import (
    ENV_EXPORT_DIR,
    ENV_EXPORT_DIR_BEAT7,
    ENV_EXPORT_DIR_BEAT8,
    ENV_EXPORT_DIR_BEAT9,
    ENV_EXPORT_DIR_BEAT10,
    ENV_EXPORT_DIR_BEAT11,
    ENV_EXPORT_DIR_BEAT12,
    cluster_record,
    default_export_dir,
    export_json,
    export_markdown,
    export_report,
    format_export_markdown,
    report_record,
    timestamped_stem,
)
from addon.local_agg import collection_cap_header
from addon.local_agg import (
    MODE_DECK,
    MODE_LIBRARY,
    CardRow,
    Cluster,
    Report,
    build_report,
    cluster_from_rows,
    format_cluster_line,
    rank_clusters,
    weakness_score,
)


def _row(**kw) -> CardRow:
    base = dict(queue=2, factor=2500, lapses=0, ivl=10, deck_name="PA", tags="Med::TOP200")
    base.update(kw)
    return CardRow(**base)


class FakeSource:
    def __init__(self, by_query: dict[str, list[CardRow]]) -> None:
        self._ids: dict[str, list[int]] = {}
        self._rows: dict[int, CardRow] = {}
        n = 1
        for q, rows in by_query.items():
            ids = []
            for row in rows:
                ids.append(n)
                self._rows[n] = row
                n += 1
            self._ids[q] = ids

    def find_cards(self, query: str) -> list[int]:
        return list(self._ids.get(query, []))

    def card_rows(self, ids: list[int]) -> list[CardRow]:
        return [self._rows[i] for i in ids]


def _pair_report() -> Report:
    weak = cluster_from_rows(
        "tag:Med::Endeavor::Cardiovascular",
        5,
        [_row(factor=1800, lapses=4, ivl=3, reps=6, tags="Med::Endeavor::Cardiovascular")] * 5,
    )
    strong = cluster_from_rows(
        "tag:Med::TOP200",
        5,
        [_row(factor=2600, lapses=0, ivl=20, reps=8, tags="Med::TOP200")] * 5,
    )
    strengths, weaknesses = rank_clusters([weak, strong])
    return Report(clusters=[weak, strong], strengths=strengths, weaknesses=weaknesses)


_FORBIDDEN = (
    "query=",
    "n=5/5",
    "Sample counts",
    "cards evaluated",
    "Front",
    "Back",
    "flds",
    "sfld",
    "notesInfo",
    "<img",
    "card HTML",
)


def test_markdown_quiet_strengths_weaknesses():
    report = _pair_report()
    text = format_export_markdown(report)
    assert text.startswith("# Grok Tutor report")
    assert "Collection" in text
    assert collection_cap_header() in text
    assert "Library sample" not in text
    assert "## Strengths" in text
    assert "## Weaknesses" in text
    assert format_cluster_line(report.strengths[0]) in text
    assert format_cluster_line(report.weaknesses[0]) in text
    assert "Med::TOP200" in text
    assert "Med::Endeavor::Cardiovascular" in text
    for s in _FORBIDDEN:
        assert s not in text
    assert "tag:Med::TOP200" not in text
    assert "tag:Med::Endeavor::Cardiovascular" not in text
    assert "n=5/5" not in text
    assert "sampled/" not in text.lower()


def test_markdown_this_deck_scope():
    report = _pair_report()
    deck = Report(
        clusters=report.clusters,
        strengths=report.strengths,
        weaknesses=report.weaknesses,
        mode=MODE_DECK,
        scope="Japanese Takoboto N2",
    )
    text = format_export_markdown(deck)
    assert "This deck: Japanese Takoboto N2" in text
    assert "Library sample" not in text
    assert "Collection" not in text
    assert "Sampled up to" not in text
    assert "query=" not in text


def test_markdown_hides_samples_even_if_env(monkeypatch):
    monkeypatch.setenv("GROK_ANKI_SHOW_SAMPLES", "1")
    text = format_export_markdown(_pair_report())
    assert "Sample counts" not in text
    assert "query=" not in text


def test_markdown_no_review_signal():
    rows = [
        _row(queue=0, factor=0, lapses=0, ivl=0, tags="grok-smoke", deck_name="GrokTutor::_smoke")
    ] * 2
    report = build_report(
        FakeSource({"deck:GrokTutor::_smoke": rows}),
        queries=["deck:GrokTutor::_smoke"],
    )
    text = format_export_markdown(report)
    assert "(no review signal yet)" in text
    assert "Sample counts" not in text
    assert "deck:GrokTutor::_smoke" not in text
    assert "query=" not in text


def test_json_aggregates_only_no_query():
    report = _pair_report()
    payload = report_record(report)
    blob = json.dumps(payload)
    assert payload["title"] == "Grok Tutor report"
    assert payload["mode"] == MODE_LIBRARY
    assert payload["scope"] == ""
    assert payload["has_review_signal"] is True
    assert payload["strengths"][0]["label"] == "Med::TOP200"
    assert payload["weaknesses"][0]["label"] == "Med::Endeavor::Cardiovascular"
    rec = payload["clusters"][0]
    assert "query" not in rec
    assert set(rec) >= {
        "label",
        "count",
        "dueish",
        "mean_ease",
        "mean_lapses",
        "mean_interval",
        "mean_reps",
        "due_load",
        "overdue_frac",
        "score",
        "tier",
    }
    assert rec["count"] == 5
    assert "query" not in payload
    assert "tag:Med::TOP200" not in blob
    assert "tag:Med::Endeavor::Cardiovascular" not in blob
    for s in _FORBIDDEN:
        assert s not in blob
    weak = next(c for c in payload["clusters"] if c["label"] == "Med::Endeavor::Cardiovascular")
    assert weak["tier"] == "weak"
    assert weak["score"] == weakness_score(report.clusters[0])


def test_cluster_record_omits_query_and_sampled():
    c = cluster_from_rows("tag:Med::TOP200", 5, [_row(reps=3)] * 5)
    rec = cluster_record(c)
    assert "query" not in rec
    assert "sampled" not in rec
    assert rec["label"] == "Med::TOP200"
    assert rec["tier"] in {"strong", "watch", "weak", "new"}


def test_error_cluster_in_markdown_and_json():
    err = Cluster(
        query="tag:CNC::g/m-code",
        label="CNC::g/m-code",
        count=0,
        sampled=0,
        dueish=0,
        mean_ease=0.0,
        mean_lapses=0.0,
        mean_interval=0.0,
        error="RuntimeError",
    )
    report = Report(clusters=[err], strengths=[], weaknesses=[])
    text = format_export_markdown(report)
    assert "## Errors" in text
    assert "error=RuntimeError" in text
    rec = cluster_record(err)
    assert rec["error"] == "RuntimeError"
    assert "query" not in rec


def test_export_writes_md_and_json(tmp_path, monkeypatch):
    monkeypatch.delenv("GROK_ANKI_SHOW_SAMPLES", raising=False)
    now = datetime(2026, 9, 18, 19, 50, 1)
    report = _pair_report()
    result = export_report(report, tmp_path, now=now)
    assert result.markdown_path.name == "grok-tutor-report-20260918-195001.md"
    assert result.json_path.name == "grok-tutor-report-20260918-195001.json"
    md = result.markdown_path.read_text(encoding="utf-8")
    js = json.loads(result.json_path.read_text(encoding="utf-8"))
    assert md.startswith("# Grok Tutor report")
    assert "Sample counts" not in md
    assert js["strengths"][0]["label"] == "Med::TOP200"
    assert "query" not in js["clusters"][0]


def test_export_markdown_mkdir(tmp_path):
    dest = tmp_path / "nested" / "out.md"
    path = export_markdown(_pair_report(), dest)
    assert path.is_file()
    assert "Strengths" in path.read_text(encoding="utf-8")


def test_export_json_mkdir(tmp_path):
    dest = tmp_path / "nested" / "out.json"
    path = export_json(_pair_report(), dest)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["title"] == "Grok Tutor report"


def test_timestamped_stem():
    assert timestamped_stem(datetime(2026, 1, 2, 3, 4, 5)) == "grok-tutor-report-20260102-030405"


def test_default_export_dir_env_wins(monkeypatch, tmp_path):
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT12, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT11, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT10, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT9, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT8, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT7, raising=False)
    monkeypatch.setenv(ENV_EXPORT_DIR, str(tmp_path / "auto"))
    monkeypatch.setenv("ANKI_BASE", str(tmp_path / "anki"))
    assert default_export_dir(anki_base=tmp_path / "profile") == tmp_path / "auto"


def test_default_export_dir_beat7_env_wins(monkeypatch, tmp_path):
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT12, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT11, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT10, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT9, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT8, raising=False)
    monkeypatch.setenv(ENV_EXPORT_DIR_BEAT7, str(tmp_path / "beat7"))
    monkeypatch.setenv(ENV_EXPORT_DIR, str(tmp_path / "beat5"))
    assert default_export_dir() == tmp_path / "beat7"


def test_default_export_dir_beat8_env_wins(monkeypatch, tmp_path):
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT12, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT11, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT10, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT9, raising=False)
    monkeypatch.setenv(ENV_EXPORT_DIR_BEAT8, str(tmp_path / "beat8"))
    monkeypatch.setenv(ENV_EXPORT_DIR_BEAT7, str(tmp_path / "beat7"))
    monkeypatch.setenv(ENV_EXPORT_DIR, str(tmp_path / "beat5"))
    assert default_export_dir() == tmp_path / "beat8"


def test_default_export_dir_beat9_env_wins(monkeypatch, tmp_path):
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT12, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT11, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT10, raising=False)
    monkeypatch.setenv(ENV_EXPORT_DIR_BEAT9, str(tmp_path / "beat9"))
    monkeypatch.setenv(ENV_EXPORT_DIR_BEAT8, str(tmp_path / "beat8"))
    monkeypatch.setenv(ENV_EXPORT_DIR_BEAT7, str(tmp_path / "beat7"))
    monkeypatch.setenv(ENV_EXPORT_DIR, str(tmp_path / "beat5"))
    assert default_export_dir() == tmp_path / "beat9"


def test_default_export_dir_beat10_env_wins(monkeypatch, tmp_path):
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT12, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT11, raising=False)
    monkeypatch.setenv(ENV_EXPORT_DIR_BEAT10, str(tmp_path / "beat10"))
    monkeypatch.setenv(ENV_EXPORT_DIR_BEAT9, str(tmp_path / "beat9"))
    assert default_export_dir() == tmp_path / "beat10"


def test_default_export_dir_beat11_env_wins(monkeypatch, tmp_path):
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT12, raising=False)
    monkeypatch.setenv(ENV_EXPORT_DIR_BEAT11, str(tmp_path / "beat11"))
    monkeypatch.setenv(ENV_EXPORT_DIR_BEAT10, str(tmp_path / "beat10"))
    assert default_export_dir() == tmp_path / "beat11"


def test_export_lesson_pdf_with_report(tmp_path):
    from addon.lesson import LessonResult
    from addon.lesson_pdf import export_lesson_pdf

    lesson = LessonResult(
        prompt="Write a generic study lesson\n",
        pool=12,
        sent=2,
        cap=100,
        fronts=("alpha", "beta"),
        labeled_fronts=(("Med::watch", "alpha"), ("Med::watch", "beta")),
    )
    pdf = export_lesson_pdf(lesson, tmp_path, stem="grok-tutor-lesson-test")
    assert pdf.is_file()
    raw = pdf.read_bytes()
    assert raw.startswith(b"%PDF")
    report = _pair_report()
    result = export_report(report, tmp_path, lesson=lesson)
    assert result.lesson_pdf_path is not None
    assert result.lesson_pdf_path.is_file()
    assert result.lesson_pdf_path.read_bytes().startswith(b"%PDF")


def test_default_export_dir_beat12_env_wins(monkeypatch, tmp_path):
    monkeypatch.setenv(ENV_EXPORT_DIR_BEAT12, str(tmp_path / "beat12"))
    monkeypatch.setenv(ENV_EXPORT_DIR_BEAT11, str(tmp_path / "beat11"))
    assert default_export_dir() == tmp_path / "beat12"


def test_export_pdf_primary_with_printer(tmp_path):
    report = _pair_report()

    def printer(html, dest):
        dest.write_bytes(b"%PDF-1.4\n% canvas chartjs\n%%EOF\n")
        return dest

    result = export_report(
        report, tmp_path, html="<canvas id='grok-chart-pie'></canvas>", pdf_printer=printer
    )
    assert result.report_pdf_path is not None
    assert result.report_pdf_path.read_bytes().startswith(b"%PDF")
    assert result.pdf_method == "printer"
    assert result.markdown_path.is_file()
    assert result.json_path.is_file()


def test_default_export_dir_anki_base_arg(monkeypatch, tmp_path):
    monkeypatch.delenv(ENV_EXPORT_DIR, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT7, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT8, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT9, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT10, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT11, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT12, raising=False)
    monkeypatch.delenv("ANKI_BASE", raising=False)
    assert default_export_dir(anki_base=tmp_path / "Anki2") == tmp_path / "Anki2" / "grok-anki-exports"


def test_default_export_dir_anki_base_env(monkeypatch, tmp_path):
    monkeypatch.delenv(ENV_EXPORT_DIR, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT7, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT8, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT9, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT10, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT11, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT12, raising=False)
    monkeypatch.setenv("ANKI_BASE", str(tmp_path / "Anki2"))
    assert default_export_dir() == tmp_path / "Anki2" / "grok-anki-exports"


def test_default_export_dir_documents(monkeypatch, tmp_path):
    monkeypatch.delenv(ENV_EXPORT_DIR, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT7, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT8, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT9, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT10, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT11, raising=False)
    monkeypatch.delenv(ENV_EXPORT_DIR_BEAT12, raising=False)
    monkeypatch.delenv("ANKI_BASE", raising=False)
    monkeypatch.setattr("addon.export_report.Path.home", lambda: tmp_path)
    assert default_export_dir() == tmp_path / "Documents" / "GrokTutor"
