"""Search re-ranking (store/rerank.py): Claude orders find_actions results by meaning; any failure keeps
the word ranking."""

from __future__ import annotations

import asyncio
import copy
import dataclasses
from typing import Any

import pytest

from spider.card import load_card
from spider.store import rerank
from spider.store.cards import StoredCard
from spider.store.rerank import find_actions

DOMAIN = "films.test"


class Block:
    def __init__(self, ids: list[str] | None) -> None:
        self.type, self.name = "tool_use", "rank_actions"
        self.input = {} if ids is None else {"ids": ids}


class Response:
    def __init__(self, ids: list[str] | None) -> None:
        self.content = [Block(ids)]


class Claude:
    """Stands in for the API: answers with ``ids``, or raises, or hangs."""

    def __init__(
        self, ids: list[str] | None = None, fail: bool = False, hang: bool = False, empty: bool = False
    ) -> None:
        self.ids, self.fail, self.hang, self.calls = None if empty else ids or [], fail, hang, []
        self.messages = self

    async def create(self, **kwargs: Any) -> Response:
        self.calls.append(kwargs)
        if self.fail:
            raise RuntimeError("overloaded")
        if self.hang:
            await asyncio.sleep(60)
        return Response(self.ids)


@pytest.fixture(autouse=True)
def _fresh_cache() -> None:
    rerank._cache.clear()


@pytest.fixture
def cards(fixture_card: dict[str, Any]) -> dict[str, StoredCard]:
    card = copy.deepcopy(fixture_card)
    base = next(a for a in card["actions"] if a["name"] == "search_products")
    actions = []
    for name, desc in [
        ("search_movies", "Search the site's movies by title."),
        ("get_collection_details", "Open a collection page: every movie in it."),
        ("search_people", "Search actors and crew by name."),
    ]:
        a = copy.deepcopy(base)
        a.update(name=name, description=desc)
        actions.append(a)
    card["actions"] = actions
    return {DOMAIN: StoredCard(DOMAIN, 1, load_card({**card, "domain": DOMAIN}), True, "now", None)}


async def test_claude_finds_what_words_miss(cards: dict[str, StoredCard]) -> None:
    """ "film" and "franchise" share no word with search_movies or get_collection_details."""
    claude = Claude([f"{DOMAIN}/get_collection_details", f"{DOMAIN}/search_movies"])
    out = await find_actions(cards, "all films in the star wars franchise", None, client=claude)
    assert [a["action"] for a in out["actions"]][:2] == ["get_collection_details", "search_movies"]
    sent = claude.calls[0]["messages"][0]["content"]
    assert "films.test/search_people" in sent  # a small catalog is sent whole


async def test_word_matches_claude_left_out_still_follow(cards: dict[str, StoredCard]) -> None:
    out = await find_actions(cards, "search people", None, client=Claude([f"{DOMAIN}/search_movies"]))
    names = [a["action"] for a in out["actions"]]
    assert names[0] == "search_movies" and "search_people" in names


async def test_none_fits_means_no_results(cards: dict[str, StoredCard]) -> None:
    """Hacker News: "buy a hacker news t-shirt" shares words with its actions but none of them sells anything.
    An id Claude made up counts for nothing too."""
    for answer in ([], ["evil.test/x"]):
        rerank._cache.clear()
        out = await find_actions(cards, "search people for a t-shirt", None, client=Claude(answer))
        assert out["actions"] == [] and "nothing matched" in out["hint"]


@pytest.mark.parametrize("claude", [Claude(fail=True), Claude(hang=True), Claude(empty=True)])
async def test_a_failure_keeps_the_word_ranking(
    cards: dict[str, StoredCard], claude: Claude, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(rerank, "TIMEOUT_S", 0.05)
    out = await find_actions(cards, "search people", None, client=claude)
    assert out["actions"][0]["action"] == "search_people"


async def test_answers_are_cached_and_no_query_asks_nothing(cards: dict[str, StoredCard]) -> None:
    claude = Claude([f"{DOMAIN}/search_movies"])
    await find_actions(cards, "find a film", None, client=claude)
    await find_actions(cards, "Find a film", None, client=claude)
    assert len(claude.calls) == 1
    listed = await find_actions(cards, None, DOMAIN, client=claude)
    assert len(listed["actions"]) == 3 and len(claude.calls) == 1


async def test_off_without_a_key_or_when_turned_off(
    cards: dict[str, StoredCard], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    monkeypatch.delenv("SEARCH_RERANK", raising=False)
    assert not rerank.enabled()
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    assert rerank.enabled()
    monkeypatch.setenv("SEARCH_RERANK", "0")
    assert not rerank.enabled()
    out = await find_actions(cards, "search people", None)  # no client, turned off: words only
    assert out["actions"][0]["action"] == "search_people"


async def test_one_small_site_is_listed_whole_without_asking(cards: dict[str, StoredCard]) -> None:
    """Naming a site whose catalog fits in one answer gives every action (best words first) and asks no second
    model: the agent can judge three actions itself, and asking took 1 to 3 s a search."""
    claude = Claude([f"{DOMAIN}/search_people"])
    out = await find_actions(cards, "every film in a franchise", DOMAIN, client=claude, can_map=True)
    assert claude.calls == []
    assert {a["action"] for a in out["actions"]} == {
        "search_movies",
        "get_collection_details",
        "search_people",
    }
    assert "request_map" in out["note"]
    out = await find_actions(cards, "search people", DOMAIN, client=claude)
    assert out["actions"][0]["action"] == "search_people" and "request_map" not in out["note"]


async def test_a_big_site_is_still_re_ranked(cards: dict[str, StoredCard]) -> None:
    card = cards[DOMAIN].card
    extra = [card.actions[0].model_copy(update={"name": f"filler_{i}"}) for i in range(10)]
    big = {
        DOMAIN: dataclasses.replace(
            cards[DOMAIN], card=card.model_copy(update={"actions": [*card.actions, *extra]})
        )
    }
    claude = Claude([f"{DOMAIN}/get_collection_details"])
    out = await find_actions(big, "every film in a franchise", DOMAIN, client=claude)
    assert len(claude.calls) == 1 and out["actions"][0]["action"] == "get_collection_details"
