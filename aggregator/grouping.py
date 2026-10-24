"""Grouping key for v1 weakness units.

Schema lock: docs/COLLECTION_SCHEMA.md @8e640cb.

Longest matching allowlisted hierarchical tag, else deck root (depth-1),
else "untagged". medicine:: / CORE:: / flat B&B are not prefixes.
"""

from __future__ import annotations

from collections.abc import Sequence

# Schema prefixes. Do not add medicine:: or CORE:: (parallel, do not merge).
ALLOWLIST_PREFIXES: tuple[str, ...] = (
    "Med::",
    "UG::",
    "linguistics::",
    "CNC::",
)

# Bot VM throwaway only. Not a schema weakness unit. Plumbing verify.
BOT_SMOKE_TAG = "grok-smoke"

UNTAGGED = "untagged"


def deck_root(deck_name: str | None) -> str:
    if not deck_name or not str(deck_name).strip():
        return ""
    return str(deck_name).split("::", 1)[0].strip()


def leaf_deck_label(name: str | None) -> str:
    """Last `::` segment. Deck trees only at the call site (not tag schemas)."""
    s = str(name or "").strip()
    if not s or "::" not in s:
        return s
    leaf = s.rsplit("::", 1)[-1].strip()
    return leaf or s


def is_schema_tag_label(name: str | None) -> bool:
    """True for allowlisted tag trees (Med:: / UG:: / linguistics:: / CNC::)."""
    s = str(name or "").strip()
    return any(s.startswith(p) for p in ALLOWLIST_PREFIXES)


def display_cluster_label(name: str | None) -> str:
    """Show leaf deck name; keep hierarchical tag schemas intact."""
    s = str(name or "").strip()
    if not s:
        return ""
    if is_schema_tag_label(s):
        return s
    return leaf_deck_label(s)


# Repeated schema heads that add no unique identity once siblings share them.
KNOWN_REDUNDANT_HEADS: tuple[str, ...] = ("Med::Endeavor::",)


def _hierarchical_parts(label: str) -> list[str]:
    return [p for p in str(label or "").split("::") if p != ""]


def shared_label_prefix(labels: Sequence[str]) -> str:
    """Longest shared `seg::seg::` head across labels, or empty.

    Never consumes a label's last remaining segment (keeps Med::TOP200 intact
    when stripping would leave a single token / empty).
    """
    hier = [str(x or "").strip() for x in labels if "::" in str(x or "")]
    if len(hier) < 2:
        return ""
    parts_list = [_hierarchical_parts(h) for h in hier]
    parts_list = [p for p in parts_list if p]
    if len(parts_list) < 2:
        return ""
    common: list[str] = []
    for segs in zip(*parts_list):
        if len(set(segs)) == 1:
            common.append(segs[0])
        else:
            break
    if not common:
        return ""
    min_len = min(len(p) for p in parts_list)
    strip_n = min(len(common), min_len - 1)
    if strip_n <= 0:
        return ""
    return "::".join(common[:strip_n]) + "::"


def strip_shared_label_prefix(labels: Sequence[str]) -> list[str]:
    """Drop a shared hierarchical head. Short schema tags stay intact."""
    raw = [str(x or "").strip() for x in labels]
    prefix = shared_label_prefix(raw)
    if not prefix:
        return list(raw)
    out: list[str] = []
    for lab in raw:
        if lab.startswith(prefix) and lab[len(prefix) :]:
            rest = lab[len(prefix) :]
            # Med::TOP200-style short tags: two segments, keep the schema prefix.
            if is_schema_tag_label(lab) and len(_hierarchical_parts(lab)) <= 2:
                out.append(lab)
            else:
                out.append(rest)
        else:
            out.append(lab)
    return out


def compact_labels(labels: Sequence[str]) -> list[str]:
    """User-facing names: known redundant heads, else shared prefix.

    Remaining path must stay non-empty. Med::TOP200 is not stripped to TOP200
    when that would drop the schema prefix from a short tag.
    """
    raw = [str(x or "").strip() for x in labels]
    knowned: list[str] = []
    for lab in raw:
        nxt = lab
        for head in KNOWN_REDUNDANT_HEADS:
            if lab.startswith(head) and lab[len(head) :]:
                nxt = lab[len(head) :]
                break
        knowned.append(nxt)
    if knowned and len(set(knowned)) == len(knowned):
        return knowned
    return strip_shared_label_prefix(raw)


def compact_cluster_label(name: str | None, *, siblings: Sequence[str] = ()) -> str:
    """Compact one label in the context of a section's sibling labels."""
    s = str(name or "").strip()
    if not s:
        return ""
    shown = display_cluster_label(s) or s
    pool = [display_cluster_label(x) or str(x or "") for x in siblings]
    if shown not in pool:
        pool = [shown, *pool]
    compacted = compact_labels(pool)
    try:
        return compacted[pool.index(shown)]
    except ValueError:
        return compacted[0] if compacted else shown


def _tags(tags: Sequence[str] | str | None) -> list[str]:
    if tags is None:
        return []
    if isinstance(tags, str):
        return tags.split()
    return [t for t in tags if t]


def note_tag_list(tags: Sequence[str] | str | None) -> list[str]:
    """Every tag on the note, including short flat tags such as N5.

    No allowlist and no `::` requirement. First-seen order. This is the
    panel list, not the single weakness-unit key.
    """
    out: list[str] = []
    seen: set[str] = set()
    for raw in _tags(tags):
        tag = str(raw).strip()
        if not tag or tag in seen:
            continue
        seen.add(tag)
        out.append(tag)
    return out


def is_flat_tag(tag: str | None) -> bool:
    """A tag with no `::`. N5 is flat. `linguistics::japanese::common` is not."""
    s = str(tag or "").strip()
    return bool(s) and "::" not in s


# Short flat tags are the ones a `::` / allowlist key always dropped (N5–N1
# are length 2). The cap below only reserves panel rows for them. Longer
# flat tags are still listed until the frequency cap fills.
SHORT_FLAT_TAG_MAX = 4


def is_short_flat_tag(tag: str | None) -> bool:
    s = str(tag or "").strip()
    return is_flat_tag(s) and len(s) <= SHORT_FLAT_TAG_MAX


def _allowlisted(tag: str) -> bool:
    return any(tag.startswith(p) for p in ALLOWLIST_PREFIXES)


def grouping_key(tags: Sequence[str] | str | None, deck_name: str | None) -> str:
    """Longest allowlisted hierarchical tag, else deck root, else untagged."""
    matches = [t for t in _tags(tags) if _allowlisted(t)]
    if matches:
        return max(matches, key=lambda t: (len(t), t))
    root = deck_root(deck_name)
    return root if root else UNTAGGED


def deck_card_grouping_key(
    tags: Sequence[str] | str | None, deck_name: str | None
) -> str:
    """This-deck clusters (no subdeck tree): longest tag path with '::', else full deck name.

    SCHEMA grouping_key still owns Med:: Collection mode. This path is for an
    arbitrary current deck (e.g. Japanese Takoboto N2) that may not use Med::.
    When the current deck has children, local_agg breaks down by subdeck path
    instead of this key.
    """
    hier = [t for t in _tags(tags) if "::" in t]
    if hier:
        return max(hier, key=lambda t: (len(t), t))
    name = str(deck_name or "").strip()
    return name if name else UNTAGGED


def collection_card_grouping_key(
    tags: Sequence[str] | str | None, deck_name: str | None
) -> str:
    """Whole-collection clusters: SCHEMA grouping_key when allowlisted tags exist.

    Else full deck/subdeck path (not deck root). Else untagged. Not a field dump.
    """
    matches = [t for t in _tags(tags) if _allowlisted(t)]
    if matches:
        return max(matches, key=lambda t: (len(t), t))
    name = str(deck_name or "").strip()
    return name if name else UNTAGGED
