"""Lesson prompt for grok.com. Privacy mode B: sanitized fronts on Lesson press only.

Not card generation. Not a Grok-button path. Grok still uses sanitizer.build_prompt
(aggregates only).

Reading fields (Lesson path only; never notesInfo, never a bulk field dump):
  1. Prefer Anki `card.question()` — renderer question-side HTML. Cloze stays
     blanked. Read-only template cache; does not write the collection.
  2. Else note field 0 only (Basic Front / cloze Text). Never remaining fields,
     never a SQL dump of note fields, never the answer side.
  3. `strip_front_html` then cloze-answer masking if raw `{{cN::}}` survived.

Caps (weakest-first among weak/watch cards in the current report):
  pool ≤ 300 → send ≤ 100 fronts
  pool > 300 → send ≤ 200 fronts
Log: lesson_pool=N lesson_sent=M cap=K. Never a silent full-collection upload.
"""

from __future__ import annotations

import html as html_lib
import logging
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from .grouping import (
    collection_card_grouping_key,
    deck_card_grouping_key,
    display_cluster_label,
    grouping_key,
)
from .local_agg import (
    BREAKDOWN_SUBDECK,
    COLLECTION_CARD_CAP,
    COLLECTION_SCAN_QUERY,
    MODE_COLLECTION,
    MODE_DECK,
    Cluster,
    Report,
    cluster_tier,
    has_review_signal,
)
from .sanitizer import UnsafePromptError, _fmt_cluster, _usable

log = logging.getLogger("grok_anki.lesson")

INSTRUCTION = (
    "Write a generic study lesson that reinforces the weak areas below. "
    "Do not copy the card fronts verbatim as an answer key. "
    "Do not reproduce the list as flashcards. Teach the underlying ideas. "
    "Use cluster labels and scheduling aggregates for emphasis. "
    "The fronts are sanitized prompts of what the student is struggling with "
    "— paraphrase and teach, do not quote them as an answer key."
)

FRONTS_HEADER = "Weak/watch fronts (sanitized):"
WEAK_WATCH = frozenset({"weak", "watch"})
POOL_SMALL = 300
CAP_SMALL = 100
CAP_LARGE = 200
MAX_FRONT_CHARS = 500
DUMP_FRONT_CHARS = 40
ID_CAP = COLLECTION_CARD_CAP

_SOUND = re.compile(r"\[sound:[^\]]*\]", re.IGNORECASE)
_ANKI_PLAY = re.compile(r"\[anki:[^\]]*\]", re.IGNORECASE)
_MEDIA_TAG = re.compile(
    r"<(?:img|audio|video|source|object|embed|picture)\b[^>]*>",
    re.IGNORECASE,
)
_MEDIA_PAIR = re.compile(
    r"<(?:audio|video|object|picture|script|style)\b[^>]*>.*?</(?:audio|video|object|picture|script|style)>",
    re.IGNORECASE | re.DOTALL,
)
_TAG = re.compile(r"<[^>]+>")
_CLOZE = re.compile(r"\{\{c\d+::(.*?)(?:::(.*?))?\}\}", re.DOTALL)
_SRC_HREF = re.compile(r"(?i)\b(?:src|href)\s*=\s*\S+")
_DATA_URI = re.compile(r"(?i)data:(?:image|audio|video|text/html)[^ \t\n]*")
_WS = re.compile(r"\s+")

# Leftover media / markup after strip. Not a lone '<' (EF < 40% is allowed).
_MEDIA_LEFTOVER = (
    "<img",
    "<audio",
    "<video",
    "<source",
    "<script",
    "<style",
    "<div",
    "<span",
    "<table",
    "<br",
    "<p>",
    "</",
    "src=",
    "href=",
    "[sound:",
    "[anki:",
    "data:image",
    "data:audio",
    "javascript:",
)


@dataclass(frozen=True)
class FrontItem:
    """One candidate or sent front. `text` is raw HTML or already-plain."""

    cluster_label: str
    text: str = ""
    lapses: int = 0
    ivl: int = 0
    factor: int = 0
    card_id: int = 0


@dataclass(frozen=True)
class LessonResult:
    prompt: str
    pool: int
    sent: int
    cap: int
    fronts: tuple[str, ...] = ()
    labeled_fronts: tuple[tuple[str, str], ...] = ()


FrontLoader = Callable[[Cluster], Sequence[FrontItem | str]]


def lesson_cap(pool: int) -> int:
    n = max(0, int(pool))
    return CAP_SMALL if n <= POOL_SMALL else CAP_LARGE


def weak_watch_clusters(report: Report) -> list[Cluster]:
    out: list[Cluster] = []
    seen: set[str] = set()
    for cluster in report.clusters:
        if cluster.error:
            continue
        if cluster_tier(cluster) not in WEAK_WATCH:
            continue
        key = (cluster.label, cluster.query)
        if key in seen:
            continue
        seen.add(key)
        out.append(cluster)
    return out


def rank_fronts(items: Sequence[FrontItem]) -> list[FrontItem]:
    """Weakest first: high lapses, short ivl, low factor. Stable for ties."""
    indexed = list(enumerate(items))
    indexed.sort(key=lambda p: (-p[1].lapses, p[1].ivl, p[1].factor, p[0]))
    return [it for _i, it in indexed]


def strip_front_html(html: str) -> str:
    """Plain text: drop tags, media/audio refs, cloze answers. No images."""
    s = html or ""
    if not s:
        return ""
    s = _MEDIA_PAIR.sub(" ", s)
    s = _MEDIA_TAG.sub(" ", s)
    s = _SOUND.sub(" ", s)
    s = _ANKI_PLAY.sub(" ", s)
    s = _TAG.sub(" ", s)
    s = html_lib.unescape(s)
    # Second pass if entities decoded into tags (`&lt;img src=...`).
    s = _MEDIA_PAIR.sub(" ", s)
    s = _MEDIA_TAG.sub(" ", s)
    s = _TAG.sub(" ", s)
    s = _SOUND.sub(" ", s)
    s = _ANKI_PLAY.sub(" ", s)
    s = _SRC_HREF.sub(" ", s)
    s = _DATA_URI.sub(" ", s)
    s = _mask_cloze(s)
    s = _WS.sub(" ", s).strip()
    s = re.sub(r"\s+([?!,.;:])", r"\1", s)
    if len(s) > MAX_FRONT_CHARS:
        s = s[:MAX_FRONT_CHARS].rstrip()
    return s


def has_media_leftovers(text: str) -> bool:
    low = (text or "").lower()
    return any(m in low for m in _MEDIA_LEFTOVER)


def _mask_cloze(text: str) -> str:
    def repl(m: re.Match[str]) -> str:
        hint = m.group(2)
        return f"[{hint}]" if hint else "[...]"

    return _CLOZE.sub(repl, text)


def _as_items(raw: Sequence[FrontItem | str] | None, cluster: Cluster) -> list[FrontItem]:
    out: list[FrontItem] = []
    for item in raw or ():
        if isinstance(item, FrontItem):
            label = item.cluster_label or cluster.label
            out.append(
                FrontItem(
                    cluster_label=label,
                    text=item.text,
                    lapses=item.lapses,
                    ivl=item.ivl,
                    factor=item.factor,
                    card_id=item.card_id,
                )
            )
        else:
            out.append(
                FrontItem(
                    cluster_label=cluster.label,
                    text=str(item),
                )
            )
    return out


def _dedup(items: Sequence[FrontItem]) -> list[FrontItem]:
    out: list[FrontItem] = []
    seen_ids: set[int] = set()
    seen_text: set[tuple[str, str]] = set()
    for it in items:
        if it.card_id:
            if it.card_id in seen_ids:
                continue
            seen_ids.add(it.card_id)
            out.append(it)
            continue
        key = (it.cluster_label, it.text)
        if key in seen_text:
            continue
        seen_text.add(key)
        out.append(it)
    return out


def _refuse_leftovers(text: str, where: str) -> None:
    if has_media_leftovers(text):
        raise UnsafePromptError(f"refusing HTML-ish media leftovers in {where}")


def log_lesson_counts(pool: int, sent: int, cap: int) -> str:
    line = f"lesson_pool={pool} lesson_sent={sent} cap={cap}"
    log.info(line)
    print(line, flush=True)
    return line


def redact_lesson_prompt(prompt: str, *, max_front_chars: int = DUMP_FRONT_CHARS) -> str:
    """AUTO dump helper. Truncate lines under the fronts header."""
    lines = (prompt or "").splitlines()
    out: list[str] = []
    in_fronts = False
    for line in lines:
        if line.strip() == FRONTS_HEADER:
            in_fronts = True
            out.append(line)
            continue
        if in_fronts and len(line) > max_front_chars:
            out.append(line[:max_front_chars] + "…")
        else:
            out.append(line)
    text = "\n".join(out)
    if (prompt or "").endswith("\n") and (not text.endswith("\n")):
        text += "\n"
    return text


def _aggregates_block(report: Report) -> str:
    clusters = _usable(report.clusters)
    strengths = _usable(report.strengths)
    weaknesses = _usable(report.weaknesses)
    signal = has_review_signal(clusters)
    lines = ["Strengths:"]
    if not signal:
        lines.append("(no review signal yet)")
    elif not strengths:
        lines.append("(none)")
    else:
        for c in strengths:
            lines.append(f"- {display_cluster_label(c.label) or c.label}")
    lines.append("")
    lines.append("Weaknesses:")
    if not signal:
        lines.append("(no review signal yet)")
    elif not weaknesses:
        lines.append("(none)")
    else:
        for c in weaknesses:
            lines.append(f"- {display_cluster_label(c.label) or c.label}")
    lines.append("")
    lines.append("Clusters:")
    if not clusters:
        lines.append("(none)")
    else:
        for c in clusters:
            shown = display_cluster_label(c.label) or c.label
            line = _fmt_cluster(c)
            if c.label and shown != c.label:
                line = line.replace(c.label, shown, 1)
            lines.append(f"- {line}")
    return "\n".join(lines)


def build_lesson_prompt(
    report: Report,
    front_loader: FrontLoader,
    *,
    pool: int | None = None,
) -> LessonResult:
    """Build a grok.com lesson prompt from the current report + capped fronts.

    `front_loader(cluster)` is called only for weak/watch clusters. Optional
    `pool` is the pre-cap candidate count when the loader already selected
    the weakest fronts (Anki path). Otherwise pool = unique loaded items.
    """
    loaded: list[FrontItem] = []
    for cluster in weak_watch_clusters(report):
        loaded.extend(_as_items(front_loader(cluster), cluster))
    loaded = _dedup(loaded)
    n_pool = int(pool) if pool is not None else len(loaded)
    cap = lesson_cap(n_pool)
    chosen = rank_fronts(loaded)[:cap]

    sent_lines: list[str] = []
    sent_plain: list[str] = []
    labeled: list[tuple[str, str]] = []
    for item in chosen:
        plain = strip_front_html(item.text)
        if not plain:
            continue
        _refuse_leftovers(plain, "front")
        raw_label = (item.cluster_label or "").strip() or "untagged"
        _refuse_leftovers(raw_label, "cluster.label")
        label = display_cluster_label(raw_label) or raw_label
        _refuse_leftovers(label, "cluster.label")
        sent_lines.append(f"- [{label}] {plain}")
        sent_plain.append(plain)
        labeled.append((label, plain))

    lines = [INSTRUCTION, "", _aggregates_block(report), "", FRONTS_HEADER]
    if sent_lines:
        lines.extend(sent_lines)
    else:
        lines.append("(none)")
    prompt = "\n".join(lines) + "\n"
    _refuse_leftovers(prompt, "prompt")

    sent = len(sent_plain)
    log_lesson_counts(n_pool, sent, cap)
    return LessonResult(
        prompt=prompt,
        pool=n_pool,
        sent=sent,
        cap=cap,
        fronts=tuple(sent_plain),
        labeled_fronts=tuple(labeled),
    )


def format_lesson_plain(lesson: LessonResult) -> str:
    """Local panel/export text. Same fronts as the prompt; no extra fields."""
    lines = [
        "Lesson",
        f"weak/watch fronts {lesson.sent} of {lesson.pool} (cap {lesson.cap})",
        "",
    ]
    if lesson.labeled_fronts:
        for lab, text in lesson.labeled_fronts:
            lines.append(f"  [{lab}] {text}")
    else:
        lines.append("  (none)")
    return "\n".join(lines) + "\n"


def _ids_matching_label(
    source,
    ids: Sequence[int],
    label: str,
    key_fn,
) -> list[int]:
    if not ids:
        return []
    try:
        rows = list(source.card_rows(ids))
    except Exception:
        return list(ids)
    want = (label or "").strip()
    out: list[int] = []
    for cid, row in zip(ids, rows):
        key = key_fn(getattr(row, "tags", ""), getattr(row, "deck_name", ""))
        if key == want:
            out.append(int(cid))
    return out


def cluster_card_ids(source, report: Report, cluster: Cluster) -> list[int]:
    """Card ids for one weak/watch cluster. Scheduling sample only (no fields)."""
    q = (cluster.query or "").strip()
    if not q:
        return []
    ids: list[int]
    if q == COLLECTION_SCAN_QUERY:
        getter = getattr(source, "collection_card_ids", None)
        if not callable(getter):
            return []
        try:
            ids = list(getter(ID_CAP))[:ID_CAP]
        except Exception:
            return []
        return _ids_matching_label(
            source, ids, cluster.label, collection_card_grouping_key
        )
    try:
        ids = list(source.find_cards(q))
    except Exception:
        return []
    if len(ids) > ID_CAP:
        ids = ids[:ID_CAP]
    shared = sum(1 for c in report.clusters if (c.query or "").strip() == q)
    if report.mode == MODE_COLLECTION:
        return _ids_matching_label(
            source, ids, cluster.label, collection_card_grouping_key
        )
    if report.mode == MODE_DECK and report.breakdown != BREAKDOWN_SUBDECK:
        return _ids_matching_label(source, ids, cluster.label, deck_card_grouping_key)
    if shared > 1:
        return _ids_matching_label(source, ids, cluster.label, grouping_key)
    return [int(x) for x in ids]


def read_question_html(card: object) -> str:
    """Question-side HTML. See module docstring. Never notesInfo / answer()."""
    for attr in ("question",):
        fn = getattr(card, attr, None)
        if not callable(fn):
            continue
        html = None
        try:
            html = fn()
        except TypeError:
            try:
                html = fn(False)
            except Exception:
                html = None
        except Exception:
            html = None
        if isinstance(html, str) and html.strip():
            return html
    note_fn = getattr(card, "note", None)
    if not callable(note_fn):
        return ""
    try:
        note = note_fn()
    except Exception:
        return ""
    fields = getattr(note, "fields", None)
    if not fields:
        return ""
    try:
        return str(fields[0] or "")
    except Exception:
        return ""


def _sched_map(col: object, ids: Sequence[int]) -> dict[int, tuple[int, int, int]]:
    """id -> (lapses, ivl, factor). Scheduling columns only."""
    out: dict[int, tuple[int, int, int]] = {}
    if not ids:
        return out
    db = getattr(col, "db", None)
    if db is not None:
        try:
            in_list = ",".join(str(int(i)) for i in ids)
            sql = (
                "select id, lapses, ivl, factor from cards "
                f"where id in ({in_list}) "
                "order by lapses desc, ivl asc, factor asc"
            )
            rows = None
            if hasattr(db, "all"):
                rows = db.all(sql)
            elif hasattr(db, "execute"):
                rows = db.execute(sql)
            if rows:
                for row in rows:
                    try:
                        cid = int(row[0])
                        out[cid] = (int(row[1]), int(row[2]), int(row[3]))
                    except (TypeError, ValueError, IndexError):
                        continue
                if out:
                    return out
        except Exception:
            out = {}
    get_card = getattr(col, "get_card", None)
    if not callable(get_card):
        return out
    for cid in ids:
        try:
            card = get_card(cid)
        except Exception:
            continue
        try:
            out[int(cid)] = (
                int(getattr(card, "lapses", 0) or 0),
                int(getattr(card, "ivl", 0) or 0),
                int(getattr(card, "factor", 0) or 0),
            )
        except (TypeError, ValueError):
            continue
    return out


def fronts_from_col(col: object, report: Report) -> tuple[list[FrontItem], int]:
    """Capped weakest FrontItems with question HTML + true pool count.

    Enumerates weak/watch cluster ids (scheduling only), ranks, then reads
    question text for the capped set only.
    """
    from .local_agg import AnkiColSource

    source = AnkiColSource(col)
    candidates: list[FrontItem] = []
    seen: set[int] = set()
    for cluster in weak_watch_clusters(report):
        for cid in cluster_card_ids(source, report, cluster):
            if cid in seen:
                continue
            seen.add(cid)
            candidates.append(
                FrontItem(cluster_label=cluster.label, card_id=int(cid))
            )
    pool = len(candidates)
    if not candidates:
        return [], pool
    sched = _sched_map(col, [it.card_id for it in candidates])
    scored: list[FrontItem] = []
    for it in candidates:
        lapses, ivl, factor = sched.get(it.card_id, (0, 0, 0))
        scored.append(
            FrontItem(
                cluster_label=it.cluster_label,
                card_id=it.card_id,
                lapses=lapses,
                ivl=ivl,
                factor=factor,
            )
        )
    cap = lesson_cap(pool)
    chosen = rank_fronts(scored)[:cap]
    get_card = getattr(col, "get_card", None)
    filled: list[FrontItem] = []
    for it in chosen:
        html = ""
        if callable(get_card):
            try:
                html = read_question_html(get_card(it.card_id))
            except Exception:
                html = ""
        filled.append(
            FrontItem(
                cluster_label=it.cluster_label,
                text=html,
                lapses=it.lapses,
                ivl=it.ivl,
                factor=it.factor,
                card_id=it.card_id,
            )
        )
    return filled, pool
