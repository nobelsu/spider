"""The front door (serve/frontdoor.py): a read mapped onto the site's own public API, proven by running it."""

from __future__ import annotations

from typing import Any

from spider.mappers.flowmap.serve.frontdoor import allowed, build, front_door, prove, with_action
from spider.run.confirm import Confirmer
from spider.run.executor import Executor
from spider.store.sessions import InMemorySessionStore


class Proposer:
    """Stands in for Claude's propose_api answer."""

    def __init__(self, answer: dict[str, Any]) -> None:
        self.answer, self.calls = answer, 0
        self.beta = self
        self.messages = self

    async def create(self, **kwargs: Any) -> dict[str, Any]:
        self.calls += 1
        return {"content": [{"type": "tool_use", "name": "propose_api", "input": self.answer}]}


def proposal(url: str, **over: Any) -> dict[str, Any]:
    out = {
        "found": True,
        "url": url,
        "items_path": "$.results[*]",
        "fields": [{"name": "name", "path": "$.name"}, {"name": "price", "path": "$.price"}],
        "description": "Search the shop's products by name.",
        "second_inputs": [{"name": "query", "value": "mug"}],
        "source": "test",
    }
    out.update(over)
    return out


def executor() -> Executor:
    return Executor(InMemorySessionStore(), Confirmer("s"))


async def door(site_url: str, answer: dict[str, Any]) -> Any:
    return await front_door(
        site="127.0.0.1",
        start_url=site_url + "/",
        action="search_products",
        task="search products by name",
        inputs={"query": "lamp"},
        card=None,
        executor=executor(),
        user="u",
        client=Proposer(answer),
    )


async def test_a_proven_public_api_becomes_the_action(site_url: str) -> None:
    out = await door(site_url, proposal(site_url + "/api/products?q={{params.query}}"))
    assert out is not None
    action = out.action
    request = action["steps"][0]["request"]
    assert request["url"] == site_url + "/api/products" and request["query"] == {"q": "{{params.query}}"}
    assert action["output"]["fields"] == {"name": "$.name", "price": "$.price"}
    assert [e["params"] for e in action["examples"]] == [{"query": "lamp"}, {"query": "mug"}]
    assert "public API" in out.reasons[0]


async def test_an_api_that_ignores_the_input_or_gives_nothing_is_not_used(site_url: str) -> None:
    # the input never reaches the request: it would change nothing
    assert await door(site_url, proposal(site_url + "/api/products?q=lamp")) is None
    # a real endpoint, but the second value finds nothing
    nothing = proposal(
        site_url + "/api/products?q={{params.query}}", second_inputs=[{"name": "query", "value": "zz"}]
    )
    assert await door(site_url, nothing) is None
    # no API known
    assert await door(site_url, {"found": False}) is None


async def test_an_input_the_api_ignores_is_caught(site_url: str) -> None:
    """Remote OK's API took location but ignored it; changing the query alone made the results differ, so
    it passed. Each input is changed on its own now."""
    answer = proposal(
        site_url + "/api/products?q={{params.query}}&colour={{params.colour}}",
        second_inputs=[{"name": "query", "value": "mug"}, {"name": "colour", "value": "blue"}],
    )
    out = await front_door(
        site="127.0.0.1",
        start_url=site_url + "/",
        action="search_products",
        task="search products by name and colour",
        inputs={"query": "lamp", "colour": "red"},
        card=None,
        executor=executor(),
        user="u",
        client=Proposer(answer),
    )
    assert out is None


async def test_a_slow_api_is_not_used() -> None:
    """Remote OK's /api answers every job at once and timed out in use; a proof run over 5 seconds fails."""
    from spider.card.envelope import Envelope, Meta, ResultCode

    class Slow:
        async def run_internal(self, card: Any, version: int, name: str, args: Any, user: str) -> Envelope:
            rows = [{"name": f"{args['query']} job {n}"} for n in range(3)]
            return Envelope(
                status=ResultCode.SUCCESS, data=rows, meta=Meta(ms=8_000, tier="http", run_id="r")
            )

    action = build(
        "search_jobs", proposal("https://remoteok.com/api?tag={{params.query}}"), {"query": "react"}
    )
    assert action is not None
    card = with_action(None, "remoteok.com", "https://remoteok.com/", action)
    why = await prove(card, "search_jobs", {"query": "react"}, {"query": "rust"}, Slow(), "u")  # type: ignore[arg-type]
    assert why is not None and "took 8.0s" in why


def test_only_the_sites_own_hosts_are_allowed() -> None:
    assert allowed("https://openlibrary.org/search.json", "openlibrary.org", [])
    assert allowed("https://hn.algolia.com/api/v1/search", "ycombinator.com", ["hn.algolia.com"])
    assert not allowed("https://evil.example/api", "ycombinator.com", ["hn.algolia.com"])


def test_a_proposal_needs_a_secure_url_and_fields() -> None:
    good = proposal("https://openlibrary.org/search.json?q={{params.query}}")
    assert build("search_books", good, {"query": "dune"}) is not None
    assert (
        build(
            "search_books",
            {**good, "url": "http://openlibrary.org/search.json?q={{params.query}}"},
            {"query": "x"},
        )
        is None
    )
    assert build("search_books", {**good, "fields": []}, {"query": "dune"}) is None


async def test_an_empty_field_brings_in_its_filled_sibling() -> None:
    """PyPI's license is empty for Flask and license_expression holds it: an empty field picked from the API
    brings in the result's other keys named like it that hold a value."""
    from starlette.applications import Starlette
    from starlette.responses import JSONResponse
    from starlette.routing import Route

    from spider.mappers.flowmap.serve.frontdoor import fill_empty_fields
    from tests.conftest import LiveServer

    async def package(request: Any) -> JSONResponse:
        name = request.path_params["name"]
        return JSONResponse(
            {"info": {"name": name, "license": None, "license_expression": "BSD-3-Clause", "license_x": True}}
        )

    with LiveServer(Starlette(routes=[Route("/pypi/{name}/json", package)])) as server:
        action = build(
            "get_package",
            proposal(
                server.url + "/pypi/{{params.name}}/json",
                items_path="$.info",
                fields=[{"name": "name", "path": "$.name"}, {"name": "license", "path": "$.license"}],
            ),
            {"name": "flask"},
        )
        assert action is not None
        card = with_action(None, "127.0.0.1", server.url, action)
        added = await fill_empty_fields(card, action, {"name": "flask"}, executor(), "u")
    assert added == ["license_expression"]  # a flag (license_x) isn't a value
    assert action["output"]["fields"]["license_expression"] == "$.license_expression"


async def test_inputs_that_only_hold_together_are_proven_together() -> None:
    """crates.io's /api/v1/crates/{name}/{version}: tokio at serde's version 1.0.230 doesn't exist, so
    changing the name alone is refused. The refusal shows the name is read; the second set as a whole must
    still work. An input that changes nothing is still caught."""
    from starlette.applications import Starlette
    from starlette.responses import JSONResponse
    from starlette.routing import Route

    from tests.conftest import LiveServer

    versions = {"serde": {"1.0.230": "2025-01-01", "1.0.0": "2017-04-20"}, "tokio": {"1.40.0": "2024-08-30"}}

    async def version(request: Any) -> JSONResponse:
        name, vers = request.path_params["name"], request.path_params["vers"]
        if vers not in versions.get(name, {}):
            return JSONResponse({"errors": [{"detail": "Not Found"}]}, status_code=404)
        return JSONResponse({"version": {"crate": name, "num": vers, "created_at": versions[name][vers]}})

    async def ignores(request: Any) -> JSONResponse:  # reads the name, never the version
        name = request.path_params["name"]
        if name not in versions:
            return JSONResponse({"errors": []}, status_code=404)
        return JSONResponse({"version": {"crate": name, "num": "latest", "created_at": "2025-01-01"}})

    routes = [Route("/api/{name}/{vers}", version), Route("/ignores/{name}/{vers}", ignores)]
    with LiveServer(Starlette(routes=routes)) as server:
        inputs, second = {"name": "serde", "version": "1.0.230"}, {"name": "tokio", "version": "1.40.0"}

        async def why(path: str, second: dict[str, str]) -> str | None:
            action = build(
                "get_crate_version",
                proposal(
                    server.url + path + "/{{params.name}}/{{params.version}}",
                    items_path="$.version",
                    fields=[{"name": "num", "path": "$.num"}, {"name": "created_at", "path": "$.created_at"}],
                ),
                inputs,
            )
            assert action is not None
            card = with_action(None, "127.0.0.1", server.url, action)
            return await prove(card, "get_crate_version", inputs, second, executor(), "u")

        assert await why("/api", second) is None
        assert await why("/api", {"name": "tokio", "version": "9.9.9"}) is not None  # the second set fails
        assert await why("/ignores", second) is not None  # the version changes nothing
