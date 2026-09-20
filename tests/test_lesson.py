"""Beat 9b Lesson prompt. Privacy mode B. Qt-free."""

from __future__ import annotations

from pathlib import Path

import pytest

from addon.lesson import (
    DUMP_FRONT_CHARS,
    FRONTS_HEADER,
    FrontItem,
    build_lesson_prompt,
    cluster_card_ids,
    format_lesson_plain,
    fronts_from_col,
    has_media_leftovers,
    lesson_cap,
    read_question_html,
    redact_lesson_prompt,
    strip_front_html,
    weak_watch_clusters,
)
from addon.open_grok import (
    GROK_LESSON_URL,
    GROK_ORIGIN,
    LESSON_URL_MAX,
    grok_prompt_url,
    open_clipboard_bare,
)
from addon.local_agg import (
    BREAKDOWN_SCHEMA,
    BREAKDOWN_SUBDECK,
    COLLECTION_SCAN_QUERY,
    MODE_COLLECTION,
    MODE_DECK,
    CardRow,
    Cluster,
    Report,
    cluster_from_rows,
    cluster_tier,
    rank_clusters,
)
from addon.sanitizer import UnsafePromptError, build_prompt

ROOT = Path(__file__).resolve().parents[1]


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


def _row(**kw) -> CardRow:
    base = dict(queue=2, factor=2500, lapses=0, ivl=10, deck_name="PA", tags="Med::TOP200")
    base.update(kw)
    return CardRow(**base)


def _weak(**kw) -> Cluster:
    args = dict(
        query="tag:Med::Endeavor::Cardiovascular",
        label="Med::Endeavor::Cardiovascular",
        mean_ease=180.0,
        mean_lapses=4.0,
        mean_interval=3.0,
        dueish=5,
        due_load=1.0,
        mean_reps=6.0,
        overdue_frac=0.2,
        count=5,
        sampled=5,
    )
    args.update(kw)
    return _c(**args)


def _watch(**kw) -> Cluster:
    args = dict(
        query="tag:Med::watch",
        label="Med::watch",
        mean_ease=250.0,
        mean_lapses=1.0,
        mean_interval=10.0,
        mean_reps=5.0,
        due_load=0.0,
        count=5,
        sampled=5,
    )
    args.update(kw)
    return _c(**args)


def _strong(**kw) -> Cluster:
    args = dict(
        query="tag:Med::TOP200",
        label="Med::TOP200",
        mean_ease=260.0,
        mean_lapses=0.0,
        mean_interval=20.0,
        mean_reps=8.0,
        due_load=0.0,
        count=5,
        sampled=5,
    )
    args.update(kw)
    return _c(**args)


def _report(*clusters: Cluster) -> Report:
    cs = list(clusters)
    strengths, weaknesses = rank_clusters(cs)
    return Report(clusters=cs, strengths=strengths, weaknesses=weaknesses)


def test_strip_html_tags_and_entities():
    assert strip_front_html("<b>hello</b> world") == "hello world"
    assert strip_front_html("a&nbsp;b &amp; c") == "a b & c"
    assert strip_front_html("<div>What is <i>x</i>?</div>") == "What is x?"


def test_strip_html_drops_media_and_sound():
    assert strip_front_html('<img src="card.png">Front') == "Front"
    assert "card.png" not in strip_front_html('<img src="card.png">')
    assert strip_front_html("Q [sound:foo.mp3] more") == "Q more"
    assert strip_front_html('<audio src="a.mp3"></audio>text') == "text"
    assert "[sound:" not in strip_front_html("[sound:x.mp3]")
    assert "src=" not in strip_front_html('<img src="x.png">')


def test_strip_html_masks_cloze():
    assert strip_front_html("The {{c1::heart}} pumps") == "The [...] pumps"
    assert strip_front_html("{{c2::foo::hint}}") == "[hint]"
    assert "heart" not in strip_front_html("<div>{{c1::heart}}</div>")


def test_strip_allows_inequality():
    assert strip_front_html("EF < 40%") == "EF < 40%"
    assert not has_media_leftovers(strip_front_html("EF < 40%"))


def test_cap_100_when_pool_le_300():
    weak = _weak(count=250)
    report = _report(weak, _strong())
    fronts = [f"front-{i}" for i in range(250)]

    def loader(cluster: Cluster):
        assert cluster.label == weak.label
        return fronts

    result = build_lesson_prompt(report, loader)
    assert result.pool == 250
    assert result.cap == 100
    assert result.sent == 100
    assert lesson_cap(250) == 100
    assert lesson_cap(300) == 100
    assert FRONTS_HEADER in result.prompt
    assert result.prompt.count("front-") == 100


def test_cap_200_when_pool_gt_300():
    weak = _weak(count=350)
    report = _report(weak, _strong())
    fronts = [f"front-{i}" for i in range(350)]
    result = build_lesson_prompt(report, lambda _c: fronts)
    assert result.pool == 350
    assert result.cap == 200
    assert result.sent == 200
    assert lesson_cap(301) == 200
    assert result.prompt.count("front-") == 200


def test_only_weak_and_watch_clusters():
    strong = _strong()
    weak = _weak()
    watch = _watch()
    newish = _c(
        query="tag:Med::new",
        label="Med::new",
        mean_ease=0.0,
        mean_lapses=0.0,
        mean_interval=0.0,
        mean_reps=0.0,
        due_load=0.0,
        count=9,
        sampled=9,
    )
    assert cluster_tier(weak) == "weak"
    assert cluster_tier(watch) == "watch"
    assert cluster_tier(strong) == "strong"
    assert cluster_tier(newish) == "new"
    called: list[str] = []

    def loader(cluster: Cluster):
        called.append(cluster.label)
        return [f"FRONT::{cluster.label}"]

    result = build_lesson_prompt(_report(strong, weak, watch, newish), loader)
    assert set(called) == {weak.label, watch.label}
    assert strong.label not in called
    assert newish.label not in called
    labels = {c.label for c in weak_watch_clusters(_report(strong, weak, watch, newish))}
    assert labels == {weak.label, watch.label}
    assert "FRONT::Med::Endeavor::Cardiovascular" in result.prompt
    assert "FRONT::Med::watch" in result.prompt
    assert "FRONT::Med::TOP200" not in result.prompt
    assert "FRONT::Med::new" not in result.prompt


def test_grok_path_never_gets_fronts():
    weak = _weak()
    strong = _strong()
    report = _report(weak, strong)
    grok = build_prompt(report)
    lesson = build_lesson_prompt(
        report, lambda c: [f"secret-front-{c.label}", "<b>HTML</b> card"]
    )
    assert "secret-front" not in grok
    assert "HTML" not in grok
    assert FRONTS_HEADER not in grok
    assert "generic study lesson" not in grok.lower()
    assert "Do not request card text" in grok
    assert FRONTS_HEADER in lesson.prompt
    assert "secret-front" in lesson.prompt
    assert "<b>" not in lesson.prompt
    assert "HTML card" in lesson.prompt


def test_lesson_refuses_htmlish_media_leftovers():
    report = _report(_weak())
    with pytest.raises(UnsafePromptError, match="HTML-ish"):
        build_lesson_prompt(report, lambda _c: ["javascript:alert(1)"])
    with pytest.raises(UnsafePromptError, match="HTML-ish"):
        build_lesson_prompt(report, lambda _c: ["see [sound:leaked.mp3 leftover"])
    # strip must have already dropped the img; leftover-free text is ok
    ok = build_lesson_prompt(report, lambda _c: ['<img src="x.png">plain front'])
    assert "plain front" in ok.prompt
    assert "<img" not in ok.prompt
    assert "src=" not in ok.prompt


def test_weakest_first_among_fronts():
    weak = _weak()
    items = [
        FrontItem(cluster_label=weak.label, text="easy", lapses=0, ivl=30, factor=2500),
        FrontItem(cluster_label=weak.label, text="hard", lapses=8, ivl=2, factor=1300),
        FrontItem(cluster_label=weak.label, text="mid", lapses=2, ivl=10, factor=2000),
    ]
    result = build_lesson_prompt(_report(weak), lambda _c: items, pool=250)
    assert result.cap == 100
    # all three sent (pool 250 but only 3 items)
    assert result.sent == 3
    body = result.prompt.split(FRONTS_HEADER, 1)[1]
    assert body.index("hard") < body.index("mid") < body.index("easy")


def test_logs_pool_sent_cap(capsys):
    report = _report(_weak())
    build_lesson_prompt(report, lambda _c: [f"f{i}" for i in range(12)])
    out = capsys.readouterr().out
    assert "lesson_pool=12" in out
    assert "lesson_sent=12" in out
    assert "cap=100" in out


def test_empty_pool_still_aggregates_no_upload():
    report = _report(_strong())
    result = build_lesson_prompt(report, lambda _c: ["should-not-load"])
    assert result.pool == 0
    assert result.sent == 0
    assert result.cap == 100
    assert "(none)" in result.prompt
    assert "should-not-load" not in result.prompt
    assert "Med::TOP200" in result.prompt
    assert "generic study lesson" in result.prompt.lower()


def test_redact_truncates_fronts():
    report = _report(_weak())
    long_front = "X" * 80
    result = build_lesson_prompt(report, lambda _c: [long_front])
    redacted = redact_lesson_prompt(result.prompt, max_front_chars=40)
    assert FRONTS_HEADER in redacted
    assert "X" * 80 not in redacted
    assert "…" in redacted
    front_lines = [ln for ln in redacted.splitlines() if ln.startswith("- [")]
    assert front_lines
    assert len(front_lines[0]) <= DUMP_FRONT_CHARS + 1


def test_question_prefers_renderer_not_all_fields():
    class Note:
        fields = ["FRONT0", "BACK1", "EXTRA2"]

    class Card:
        def question(self):
            return "<div>rendered cloze {{c1::secret}}</div>"

        def note(self):
            raise AssertionError("question() worked; must not dump note")

        def answer(self):
            raise AssertionError("must not read answer")

    html = read_question_html(Card())
    assert "rendered cloze" in html
    plain = strip_front_html(html)
    assert "secret" not in plain
    assert "[...]" in plain

    class FieldCard:
        def note(self):
            return Note()

    assert read_question_html(FieldCard()) == "FRONT0"


def test_fronts_from_col_caps_and_skips_strong():
    weak = _weak(query="tag:Med::weak", label="Med::weak")
    strong = _strong()
    report = _report(weak, strong)

    class Card:
        def __init__(self, cid, lapses, html):
            self.cid = cid
            self.lapses = lapses
            self.ivl = 3
            self.factor = 1800
            self.queue = 2
            self.nid = cid
            self.did = 1
            self._html = html

        def question(self):
            return self._html

        def note(self):
            raise AssertionError("question() available")

        def answer(self):
            raise AssertionError("no answer")

    cards = {
        1: Card(1, 9, "<b>hard</b>"),
        2: Card(2, 1, "mid"),
        3: Card(3, 0, "easy"),
        99: Card(99, 99, "STRONG-FRONT"),
    }

    class Col:
        def find_cards(self, query: str):
            if query == "tag:Med::weak":
                return [1, 2, 3]
            if query == "tag:Med::TOP200":
                return [99]
            return []

        def get_card(self, cid):
            return cards[cid]

        class db:
            @staticmethod
            def scalar(sql, *args):
                assert "flds" not in sql.lower()
                assert "sfld" not in sql.lower()
                assert "notesinfo" not in sql.lower()
                return " Med::weak "

            @staticmethod
            def list(sql, *args):
                raise AssertionError("no collection scan on tag query")

        class decks:
            @staticmethod
            def name(did):
                return "PA"

    items, pool = fronts_from_col(Col(), report)
    assert pool == 3
    assert all("STRONG-FRONT" not in (it.text or "") for it in items)
    plains = [strip_front_html(it.text) for it in items]
    assert plains[0] == "hard"
    assert "STRONG-FRONT" not in plains


def test_cluster_card_ids_collection_filters_by_label():
    rows = {
        1: _row(tags="Med::Endeavor::Cardiovascular", deck_name="PA"),
        2: _row(tags="Med::TOP200", deck_name="PA"),
        3: _row(tags="Med::Endeavor::Cardiovascular", deck_name="PA"),
    }

    class Src:
        def find_cards(self, query: str):
            raise AssertionError(f"no find_cards for collection ({query!r})")

        def collection_card_ids(self, cap: int):
            return [1, 2, 3][:cap]

        def card_rows(self, ids):
            return [rows[i] for i in ids]

    cluster = _weak(query=COLLECTION_SCAN_QUERY, label="Med::Endeavor::Cardiovascular")
    report = Report(
        clusters=[cluster],
        strengths=[],
        weaknesses=[cluster],
        mode=MODE_COLLECTION,
        breakdown=BREAKDOWN_SCHEMA,
    )
    ids = cluster_card_ids(Src(), report, cluster)
    assert ids == [1, 3]


def test_cluster_card_ids_subdeck_uses_query():
    class Src:
        def find_cards(self, query: str):
            assert query == 'deck:"N2" -deck:"N2::*"'
            return [10, 11]

        def card_rows(self, ids):
            raise AssertionError("subdeck exact query needs no grouping filter")

    cluster = _weak(query='deck:"N2" -deck:"N2::*"', label="N2")
    report = Report(
        clusters=[cluster],
        strengths=[],
        weaknesses=[cluster],
        mode=MODE_DECK,
        breakdown=BREAKDOWN_SUBDECK,
        scope="N2",
    )
    assert cluster_card_ids(Src(), report, cluster) == [10, 11]


def test_no_notesinfo_or_field_dump_in_lesson_module():
    src = (ROOT / "addon/lesson.py").read_text(encoding="utf-8")
    assert "notesInfo(" not in src
    assert ".notesInfo" not in src
    assert "select flds" not in src.lower()
    assert "sfld" not in src
    assert "cardsInfo(" not in src
    assert ".answer(" not in src
    panel = (ROOT / "addon/report_panel.py").read_text(encoding="utf-8")
    assert "notesInfo" not in panel
    # Refresh / Export must not load fronts.
    refresh = panel[panel.find("def refresh"): panel.find("def _set_mode")]
    export = panel[panel.find("def export_current"): panel.find("def open_in_grok")]
    assert "fronts_from_col" not in refresh
    assert "build_lesson_prompt" not in refresh
    assert "fronts_from_col" not in export
    assert "build_lesson_prompt" not in export


def test_lesson_prompt_uses_leaf_deck_label():
    long_path = (
        "Linguistics::Japanese::Vocabulary N#::"
        "Takoboto Vocabulary N1 (advanced)::Takoboto Vocabulary N2 (almost there)"
    )
    weak = _weak(query='deck:"N2"', label=long_path)
    result = build_lesson_prompt(_report(weak), lambda _c: ["hiragana drill"])
    assert "Takoboto Vocabulary N2 (almost there)" in result.prompt
    assert "hiragana drill" in result.prompt
    assert long_path not in result.prompt
    assert result.labeled_fronts == (("Takoboto Vocabulary N2 (almost there)", "hiragana drill"),)
    plain = format_lesson_plain(result)
    assert "Takoboto Vocabulary N2 (almost there)" in plain
    assert "Lesson" in plain


def test_lesson_open_path_never_builds_q_with_fronts():
    panel = (ROOT / "addon/report_panel.py").read_text(encoding="utf-8")
    lesson_fn = panel[panel.find("def open_lesson") : panel.find("def _on_visibility")]
    assert "open_clipboard_bare" in lesson_fn
    assert "open_sanitized" not in lesson_fn
    assert "grok_prompt_url" not in lesson_fn
    og = (ROOT / "addon/open_grok.py").read_text(encoding="utf-8")
    assert "PATH_CLIPBOARD_BARE" in og
    assert "def open_clipboard_bare" in og
    assert "grok_prompt_url" in og
    weak = _weak()
    lesson = build_lesson_prompt(_report(weak), lambda _c: [f"front-{i}" for i in range(50)])
    would = grok_prompt_url(lesson.prompt)
    assert would is not None and "?q=" in would
    assert len(would) > LESSON_URL_MAX
    copied = []
    result = open_clipboard_bare(
        lesson.prompt,
        embed=lambda u: True,
        open_url=lambda u: False,
        copy_text=lambda t: copied.append(t),
        notify=lambda m: None,
    )
    assert result.url in (GROK_ORIGIN, GROK_LESSON_URL)
    assert "?q=" not in result.url
    assert result.url.startswith(GROK_ORIGIN)
    assert len(result.url) <= LESSON_URL_MAX
    if "?" in result.url:
        assert "mode=auto" in result.url
    assert copied
    grok = __import__("addon.sanitizer", fromlist=["build_prompt"]).build_prompt(_report(weak, _strong()))
    grok_url = grok_prompt_url(grok)
    assert grok_url is not None
    assert grok_url.startswith("https://grok.com/?q=")
    assert "front-" not in grok
    assert FRONTS_HEADER not in grok


def test_web_profile_dirname_untouched():
    src = (ROOT / "addon/web_profile.py").read_text(encoding="utf-8")
    assert 'PROFILE_DIRNAME = "grok_anki_web"' in src
    lesson = (ROOT / "addon/lesson.py").read_text(encoding="utf-8")
    assert "grok_anki_web" not in lesson
    assert "PROFILE_DIRNAME" not in lesson
