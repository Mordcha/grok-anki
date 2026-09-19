"""Build a grok.com prompt from allowlisted Report aggregates only.

Allowed off-box: cluster labels, counts/rates, short instruction text.
Forbidden: card HTML, note fields, images/audio, full export, OE cookies.
Never put field text, queries, or card HTML in the prompt.
"""

from __future__ import annotations

from collections.abc import Iterable

from .local_agg import Cluster, Report, cluster_tier, has_review_signal, weakness_score

INSTRUCTION = (
    "Analyze these Anki cluster aggregates (labels and scheduling rates only). "
    "Identify strengths and weaknesses. Do not request card text."
)

# Substrings that mean we accidentally picked up HTML / media / fields.
_HTMLISH = (
    "<",
    "</",
    "src=",
    "href=",
    "&lt;",
    "onerror=",
    "javascript:",
    "data:image",
    "data:audio",
    "data:text/html",
)


class UnsafePromptError(ValueError):
    """Prompt or cluster string looks like HTML / media, not aggregates."""


def looks_like_html(text: str) -> bool:
    s = text or ""
    low = s.lower()
    if "<" in s:
        return True
    return any(m in low for m in _HTMLISH if m != "<" and m != "</")


def _refuse_html(text: str, where: str) -> None:
    if looks_like_html(text):
        raise UnsafePromptError(f"refusing HTML-ish {where}")


def _fmt_cluster(cluster: Cluster) -> str:
    return (
        f"{cluster.label}  n={cluster.count}  dueish={cluster.dueish}  "
        f"ease={cluster.mean_ease:.1f}  lapses={cluster.mean_lapses:.2f}  "
        f"ivl={cluster.mean_interval:.1f}  reps={cluster.mean_reps:.1f}  "
        f"due_load={cluster.due_load:.2f}  overdue={cluster.overdue_frac:.2f}  "
        f"score={weakness_score(cluster):.2f}  tier={cluster_tier(cluster)}"
    )


def _usable(clusters: Iterable[Cluster]) -> list[Cluster]:
    out: list[Cluster] = []
    for c in clusters:
        if c.error:
            continue
        label = (c.label or "").strip()
        if not label:
            continue
        _refuse_html(label, "cluster.label")
        out.append(c)
    return out


def build_prompt(report: Report) -> str:
    """Return a grok.com prompt from Report/Cluster aggregates only.

    Fields used: label, count (n), dueish, mean_ease, mean_lapses,
    mean_interval, mean_reps, due_load, overdue_frac, score, tier,
    strengths/weaknesses names. Raises UnsafePromptError if any string
    looks like HTML. Never query= or field text.
    """
    _refuse_html(INSTRUCTION, "instruction")
    clusters = _usable(report.clusters)
    strengths = _usable(report.strengths)
    weaknesses = _usable(report.weaknesses)
    signal = has_review_signal(clusters)

    lines = [INSTRUCTION, "", "Strengths:"]
    if not signal:
        lines.append("(no review signal yet)")
    elif not strengths:
        lines.append("(none)")
    else:
        for c in strengths:
            lines.append(f"- {c.label}")

    lines.append("")
    lines.append("Weaknesses:")
    if not signal:
        lines.append("(no review signal yet)")
    elif not weaknesses:
        lines.append("(none)")
    else:
        for c in weaknesses:
            lines.append(f"- {c.label}")

    lines.append("")
    lines.append("Clusters:")
    if not clusters:
        lines.append("(none)")
    else:
        for c in clusters:
            lines.append(f"- {_fmt_cluster(c)}")

    prompt = "\n".join(lines) + "\n"
    _refuse_html(prompt, "prompt")
    return prompt
