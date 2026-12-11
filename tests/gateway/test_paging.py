"""A long result in parts (gateway/paging.py): what run_action sends when an action's data is a long list."""

from __future__ import annotations

from typing import Any

from spider.gateway import paging


def envelope(n: int, size: int = 100) -> dict[str, Any]:
    rows = [{"text": f"{2026 - i // 12}-01 (3.{n - i}.0) " + "x" * size} for i in range(n)]
    return {"status": "SUCCESS", "data": rows, "meta": {"ms": 5}}


def test_a_short_result_is_sent_whole() -> None:
    env = envelope(5)
    assert paging.view(env) is env


def test_a_long_result_comes_in_parts_with_how_to_get_the_rest() -> None:
    env = envelope(1000)  # about 130k characters, like SQLite's release history
    first = paging.view(env)
    part = first["part"]
    assert 0 < part["shown"] < 1000 and part["total"] == 1000 and part["next_offset"] == part["shown"]
    assert "offset=" in part["note"] and "filter" in part["note"]
    assert len(str(first["data"])) <= paging.MAX_CHARS + 200
    second = paging.view(env, offset=part["next_offset"])
    assert second["data"][0] == env["data"][part["shown"]] and second["part"]["from"] == part["shown"]
    last = paging.view(env, offset=990)
    assert last["part"]["shown"] == 10 and "next_offset" not in last["part"]


def test_a_filter_keeps_the_items_holding_every_word() -> None:
    env = envelope(1000)
    out = paging.view(env, "3.40.0")
    assert [row["text"][:15] for row in out["data"]] == ["1946-01 (3.40.0"]
    assert out["part"]["total"] == 1 and out["part"]["of_all"] == 1000
    assert paging.view(env, "(3.40.0) XXX")["part"]["total"] == 1  # words, any case, any order
    none = paging.view(env, "3.40.0 nowhere")
    assert none["data"] == [] and "fewer" in none["part"]["note"]


def test_a_result_that_isnt_a_list_or_a_single_huge_item_is_left_alone() -> None:
    one = {"status": "SUCCESS", "data": {"name": "serde"}, "meta": {}}
    assert paging.view(one, "x") is one
    huge = {"status": "SUCCESS", "data": [{"text": "x" * 50_000}, {"text": "y"}], "meta": {}}
    assert paging.view(huge)["data"] == [{"text": "x" * 50_000}]  # the first item always comes
