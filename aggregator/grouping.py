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


def _tags(tags: Sequence[str] | str | None) -> list[str]:
    if tags is None:
        return []
    if isinstance(tags, str):
        return tags.split()
    return [t for t in tags if t]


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
