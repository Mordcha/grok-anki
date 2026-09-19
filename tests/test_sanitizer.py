from __future__ import annotations

import pytest

from addon.local_agg import Cluster, Report
from addon.sanitizer import UnsafePromptError, build_prompt, looks_like_html


def _c(**kw) -> Cluster:
    base = dict(
        query="tag:Med::TOP200",
        label="Med::TOP200",
        count=5,
        sampled=5,
        dueish=2,
        mean_ease=250.0,
        mean_lapses=0.1,
        mean_interval=10.0,
        error=None,
    )
    base.update(kw)
    return Cluster(**base)


def _report(*clusters: Cluster, strengths=None, weaknesses=None) -> Report:
    cs = list(clusters)
    return Report(
        clusters=cs,
        strengths=list(strengths) if strengths is not None else cs,
        weaknesses=list(weaknesses) if weaknesses is not None else cs,
    )


def test_prompt_uses_allowlisted_aggregates_only():
    strong = _c(label="Med::TOP200", mean_ease=260.0, mean_lapses=0.0, mean_interval=20.0)
    weak = _c(
        query="tag:Med::Endeavor::Cardiovascular",
        label="Med::Endeavor::Cardiovascular",
        mean_ease=180.0,
        mean_lapses=4.0,
        mean_interval=3.0,
        dueish=5,
        due_load=1.0,
        mean_reps=6.0,
        overdue_frac=0.2,
    )
    prompt = build_prompt(
        _report(strong, weak, strengths=[strong, weak], weaknesses=[weak, strong])
    )
    assert "Analyze these Anki cluster aggregates" in prompt
    assert "Med::TOP200" in prompt
    assert "Med::Endeavor::Cardiovascular" in prompt
    assert "n=5" in prompt
    assert "dueish=5" in prompt
    assert "ease=260.0" in prompt
    assert "lapses=4.00" in prompt
    assert "ivl=3.0" in prompt
    assert "reps=" in prompt
    assert "due_load=" in prompt
    assert "score=" in prompt
    assert "tier=" in prompt
    assert "Strengths:" in prompt
    assert "Weaknesses:" in prompt
    assert "Clusters:" in prompt
    assert "query=" not in prompt
    assert "sampled/" not in prompt
    assert "Weak/watch fronts" not in prompt
    assert "generic study lesson" not in prompt.lower()
    assert "answer key" not in prompt.lower()


def test_prompt_omits_query_and_field_text():
    c = _c(query="tag:Med::TOP200", label="Med::TOP200")
    prompt = build_prompt(_report(c))
    assert "query=" not in prompt
    assert "tag:Med::TOP200" not in prompt
    assert "Front" not in prompt
    assert "Back" not in prompt
    assert "flds" not in prompt
    assert "sfld" not in prompt
    assert "<img" not in prompt
    assert "notesInfo" not in prompt


def test_prompt_skips_error_clusters():
    bad = _c(label="Med::TOP200", error="RuntimeError")
    prompt = build_prompt(_report(bad))
    assert "Med::TOP200" not in prompt
    assert "RuntimeError" not in prompt
    assert "(none)" in prompt


def test_no_review_signal_still_lists_clusters():
    c = _c(
        query="deck:GrokTutor::_smoke",
        label="GrokTutor",
        count=2,
        sampled=2,
        dueish=0,
        mean_ease=0.0,
        mean_lapses=0.0,
        mean_interval=0.0,
    )
    prompt = build_prompt(_report(c))
    assert "(no review signal yet)" in prompt
    assert "GrokTutor" in prompt
    assert "n=2" in prompt
    assert "tier=new" in prompt
    assert "deck:GrokTutor::_smoke" not in prompt


def test_refuses_html_in_label():
    htmlish = [
        '<img src="x">',
        "<div>card</div>",
        "foo src=http://evil",
        "a href=https://x",
        "javascript:alert(1)",
        "data:image/png;base64,aaa",
    ]
    for label in htmlish:
        with pytest.raises(UnsafePromptError, match="HTML-ish"):
            build_prompt(_report(_c(label=label)))


def test_looks_like_html_markers():
    assert looks_like_html("<p>")
    assert looks_like_html('src="foo.png"')
    assert looks_like_html("HREF=http://x")
    assert not looks_like_html("Med::TOP200")
    assert not looks_like_html("GrokTutor")
    assert not looks_like_html("n=2 dueish=0 ease=0.0")


def test_empty_report_is_still_aggregates():
    prompt = build_prompt(Report(clusters=[], strengths=[], weaknesses=[]))
    assert "Clusters:" in prompt
    assert "(none)" in prompt
    assert "<" not in prompt


def test_html_in_query_is_not_exported():
    c = _c(query='tag:<img src="card.png">', label="Med::TOP200")
    prompt = build_prompt(_report(c))
    assert "Med::TOP200" in prompt
    assert "<img" not in prompt
    assert "src=" not in prompt
    assert "card.png" not in prompt
