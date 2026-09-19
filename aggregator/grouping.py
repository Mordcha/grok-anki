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
    """This-deck clusters: longest tag path with '::', else full deck name, else untagged.

    SCHEMA grouping_key still owns Med:: library sample. This path is for an
    arbitrary current deck (e.g. Japanese Takoboto N2) that may not use Med::.
    """
    hier = [t for t in _tags(tags) if "::" in t]
    if hier:
        return max(hier, key=lambda t: (len(t), t))
    name = str(deck_name or "").strip()
    return name if name else UNTAGGED
