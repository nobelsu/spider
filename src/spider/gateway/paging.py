"""A large result in parts: what run_action hands back when an action's data is a long list.

A page read whole (SQLite's release history is about 1000 blocks, 150k characters) is more than an agent's
context should take in one tool result, and more than MCP clients show (Claude Code cuts a tool result near
25k tokens). So a list longer than MAX_CHARS comes back in parts that fit, with how to get the rest: the next
`offset`, or a `filter` that keeps only the items holding some words. The data itself is unchanged: this only
chooses which of its items are sent, after the executor ran (so answer reuse is the same whatever is shown).
"""

from __future__ import annotations

import json
import re
from typing import Any

MAX_CHARS = 30_000  # about 8k tokens of items in one result


def _size(item: Any) -> int:
    return len(json.dumps(item, ensure_ascii=False)) + 2


def _holds(item: Any, words: list[str]) -> bool:
    text = json.dumps(item, ensure_ascii=False).casefold()
    return all(w in text for w in words)


def view(payload: dict[str, Any], filter_text: str | None = None, offset: int = 0) -> dict[str, Any]:
    """``payload`` (a run_action envelope) with its list data cut to the part asked for. Unchanged when the
    data isn't a list, or when it fits whole and nothing was asked of it."""
    data = payload.get("data")
    if not isinstance(data, list):
        return payload
    words = [w for w in re.split(r"\s+", (filter_text or "").casefold()) if w]
    items = [i for i in data if _holds(i, words)] if words else data
    offset = max(0, offset)
    shown: list[Any] = []
    size = 0
    for item in items[offset:]:
        n = _size(item)
        if shown and size + n > MAX_CHARS:
            break
        shown.append(item)
        size += n
    if not words and offset == 0 and len(shown) == len(data):
        return payload
    part: dict[str, Any] = {"total": len(items), "from": offset, "shown": len(shown)}
    if words:
        part["filter"] = filter_text
        part["of_all"] = len(data)
    end = offset + len(shown)
    if end < len(items):
        part["next_offset"] = end
        part["note"] = (
            f"Only items {offset + 1}-{end} of {len(items)} are here. For the rest, call run_action again "
            f"with the same params and offset={end}, or pass filter='some words' to keep only the items "
            "that hold them."
        )
    elif words and not shown:
        part["note"] = "No item holds every word of the filter; try fewer or other words, or no filter."
    return {**payload, "data": shown, "part": part}
