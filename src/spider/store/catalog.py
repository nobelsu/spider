"""The action catalog behind the generic `find_actions` tool: every active card's actions, searchable."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any
from urllib.parse import urlsplit

from spider.card.model import Action, Card
from spider.card.params import input_schema, tool_description
from spider.store.cards import StoredCard

MAX_RESULTS = 10
_WORD = re.compile(r"[a-z0-9]+")


def _words(text: str) -> set[str]:
    return set(_WORD.findall(text.lower()))


def _needs_sign_in(card: Card, action: Action) -> bool:
    return action.effective_auth_provider(card.defaults) is not None


def describe_action(card: Card, action: Action) -> dict[str, Any]:
    """What an agent needs to call `run_action` for this action."""
    return {
        "site": card.domain,
        "action": action.name,
        "description": tool_description(action),
        "kind": action.kind,
        "needs_sign_in": _needs_sign_in(card, action),
        "requires_confirmation": action.requires_confirmation,
        "params": input_schema(action.params, requires_confirmation=False),
    }


def describe_site(card: Card) -> dict[str, Any]:
    return {
        "site": card.domain,
        "actions": len(card.actions),
        "needs_sign_in": any(_needs_sign_in(card, a) for a in card.actions),
        "examples": [a.name for a in card.actions[:6]],
    }


# Words that say nothing about which action is meant.
STOP = frozenset(
    _WORD.findall(
        "a an the of on in at to for from by with and or my me i you it its is are be this that these "
        "those what which who how do does show give get find all some any about"
    )
)


def _action_words(card: Card, action: Action) -> tuple[set[str], set[str]]:
    """An action's name words, and every other word that describes it: its description, its params and
    their descriptions, and the names of the fields it returns (``birth_date`` for "birthday")."""
    name = _words(action.name.replace("_", " "))
    text = _words(action.description) | _words(" ".join(action.params).replace("_", " "))
    for spec in action.params.values():
        text |= _words(spec.description or "")
    text |= _words(" ".join(action.output.fields).replace("_", " "))
    return name, text - STOP


def _matches(word: str, words: set[str]) -> bool:
    return word in words or any(
        len(w) > 3 and len(word) > 3 and (w.startswith(word) or word.startswith(w)) for w in words
    )  # plural/singular and partial words ("orders" ~ "order", "birthday" ~ "birth")


def _score(card: Card, action: Action, query_words: set[str], weight: Mapping[str, float]) -> float:
    """A rare word counts more than one most actions share ("movie" on a film site)."""
    name_words, text_words = _action_words(card, action)
    site_words = _words(card.domain)
    score = 0.0
    for word in query_words:
        w = weight.get(word, 1.0)
        if _matches(word, name_words):
            score += 3 * w
        elif word in site_words:
            score += 2
        elif _matches(word, text_words):
            score += w
    return score


def _weights(pool: list[StoredCard], query_words: set[str]) -> dict[str, float]:
    """1 + log(actions / actions the word matches), per query word: rare words weigh more."""
    import math

    actions = [(s.card, a) for s in pool for a in s.card.actions]
    out = {}
    for word in query_words:
        hits = sum(1 for card, a in actions if any(_matches(word, ws) for ws in _action_words(card, a)))
        out[word] = 1.0 + math.log((len(actions) + 1) / (hits + 1))
    return out


def ranked(pool: list[StoredCard], query: str) -> list[tuple[float, Card, Action]]:
    """Every action in ``pool`` with its word score, best first (unmatched ones last, by name)."""
    query_words = _words(query) - STOP
    weight = _weights(pool, query_words)
    scored = [(_score(s.card, a, query_words, weight), s.card, a) for s in pool for a in s.card.actions]
    scored.sort(key=lambda t: (-t[0], t[1].domain, t[2].name))
    return scored


def search_pool(cards: Mapping[str, StoredCard], site: str | None) -> list[StoredCard]:
    """The cards a search looks in: the one site's, or all of them."""
    if site is not None:
        key = site_key(site, cards)
        return [cards[key]] if key in cards else []
    return [s for _, s in sorted(cards.items())]


def site_key(site: str, cards: Mapping[str, StoredCard]) -> str:
    """The registry key for what an agent typed: "https://www.linkedin.com/feed" finds linkedin.com."""
    text = site.strip().lower()
    host = (urlsplit(text if "://" in text else "//" + text).hostname or text).strip(".")
    for candidate in (host, host.removeprefix("www.")):
        if candidate in cards:
            return candidate
    parts = host.split(".")
    for i in range(len(parts) - 1):  # m.shop.example -> shop.example
        if ".".join(parts[i:]) in cards:
            return ".".join(parts[i:])
    return host.removeprefix("www.")


def find_actions(
    cards: Mapping[str, StoredCard],
    query: str | None = None,
    site: str | None = None,
    *,
    can_map: bool = False,
) -> dict[str, Any]:
    """No arguments: the sites. `site` only: all its actions. `query` (and maybe `site`): best matches.
    ``can_map``: the server can set up a site it doesn't have (request_map): say so instead of failing."""
    if site is not None:
        site = site_key(site, cards)
    if site is not None and site not in cards:
        if can_map:
            return {
                "site": site,
                "actions": [],
                "set_up": False,
                "next_step": f"{site} isn't set up yet. Call request_map(site={site!r}) now (add the task "
                "when you know what the user wants there); it sets the site up in a few minutes. Don't open "
                "a browser.",
            }
        known = ", ".join(sorted(cards)) or "none"
        return {"error": f"unknown site {site!r}; known sites: {known}"}
    if not query and site is None:
        return {"sites": [describe_site(s.card) for _, s in sorted(cards.items())]}
    pool = search_pool(cards, site)
    if not query:
        return {"actions": [describe_action(s.card, a) for s in pool for a in s.card.actions]}
    if whole_site(pool, site):
        # The site's whole catalog fits in one answer: all of it, best word matches first. The agent asking is
        # a model that can judge them itself, so nothing is left out and no second model is asked.
        return {
            "actions": [describe_action(card, action) for _, card, action in ranked(pool, query)],
            "note": whole_site_note(pool[0].card.domain, can_map),
        }
    found = [describe_action(card, action) for score, card, action in ranked(pool, query) if score > 0]
    found = found[:MAX_RESULTS]
    out: dict[str, Any] = {"actions": found}
    if not found:
        out["hint"] = no_match_hint(can_map)
    return out


def whole_site(pool: list[StoredCard], site: str | None) -> bool:
    """A search on one site whose every action fits in one answer."""
    return site is not None and len(pool) == 1 and len(pool[0].card.actions) <= MAX_RESULTS


def whole_site_note(domain: str, can_map: bool) -> str:
    note = f"These are all of {domain}'s actions, best word matches first."
    if can_map:
        note += (
            f" If none of them does what you need, call request_map(site={domain!r}, task=...) to add an "
            "action for it instead of making do with a near miss"
        )
    return note


def no_match_hint(can_map: bool) -> str:
    hint = "nothing matched; call find_actions with no arguments to see the available sites"
    if can_map:
        hint += (
            ". If the site you need isn't set up, call request_map(site=...) to set it up instead of "
            "using a browser"
        )
    return hint
