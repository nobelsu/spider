"""The page door: reads whose results are in the page's HTML, mapped from one request with no model."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import HTMLResponse
from starlette.routing import Route

from spider.mappers.flowmap.serve.pagedoor import page_door
from spider.run.confirm import Confirmer
from spider.run.executor import Executor
from spider.store.sessions import InMemorySessionStore
from tests.conftest import LiveServer

FILLER = " ".join(["Some words about the release history of this little language."] * 8)
CODES = [("200", "OK"), ("404", "NOT_FOUND"), ("418", "IM_A_TEAPOT"), ("429", "TOO_MANY_REQUESTS")]


async def codes(request: Request) -> HTMLResponse:
    rows = "".join(f"<tr><td>{c}</td><td>{n}</td></tr>" for c, n in CODES)
    return HTMLResponse(
        f"<html><head><title>Status codes</title></head><body><nav><a href='/'>home</a></nav><main>"
        f"<h1>Status codes</h1><p>{FILLER}</p><table>{rows}</table></main></body></html>"
    )


async def laptops(request: Request) -> HTMLResponse:
    page = int(request.query_params.get("page", "1"))
    items = "".join(f"<li>Laptop {page}-{i}, ${300 + page * 10 + i}</li>" for i in range(6))
    pager = "".join(f"<a href='/laptops?page={n}'>{n}</a> " for n in range(1, 5))
    return HTMLResponse(
        f"<html><body><main><h1>Laptops, page {page}</h1><p>{FILLER}</p><ul>{items}</ul>"
        f"<div class=pager>{pager}</div></main></body></html>"
    )


async def shell(request: Request) -> HTMLResponse:
    return HTMLResponse("<html><body><div id=app></div><script>render()</script></body></html>")


async def search(request: Request) -> HTMLResponse:
    return HTMLResponse(
        "<html><body><main><h1>Search</h1><form><input name=q></form>"
        f"<p>{FILLER} python</p></main></body></html>"
    )


app = Starlette(
    routes=[
        Route("/codes", codes),
        Route("/laptops", laptops),
        Route("/shell", shell),
        Route("/search", search),
    ]
)


@pytest.fixture(scope="module")
def pages() -> Iterator[str]:
    with LiveServer(app) as server:
        yield server.url


async def door(url: str, inputs: dict[str, str], lines: list[str] | None = None):  # type: ignore[no-untyped-def]
    return await page_door(
        site="127.0.0.1",
        start_url=url,
        action="read_page",
        task="read the page",
        inputs=inputs,
        card=None,
        executor=Executor(InMemorySessionStore(), Confirmer("s")),
        user="u",
        step=(lines if lines is not None else []).append,
    )


async def test_a_value_shown_in_a_table_is_found_in_the_results_not_sent(pages: str) -> None:
    """Python's docs: "status 418 in the HTTPStatus table" is a row of the page; the action reads the page
    and returns every row, the 418 one among them."""
    lines: list[str] = []
    found = await door(pages + "/codes", {"status_code": "418"}, lines)
    assert found is not None
    action = found.action
    assert action["params"] == {}
    assert action["steps"][0]["request"]["url"] == pages + "/codes"
    assert action["steps"][0]["extract"]["items"]["type"] == "css"
    assert any("shown on the page" in line for line in lines)


async def test_a_page_number_a_link_carries_becomes_a_param(pages: str) -> None:
    """webscraper.io's catalogue: page 3 is reached by the pager's ?page=3, though "3" is also shown on the
    page: a link carrying it under the input's own name wins."""
    found = await door(pages + "/laptops", {"page": "3"})
    assert found is not None
    request = found.action["steps"][0]["request"]
    assert request["url"] == pages + "/laptops" and request["query"] == {"page": "{{params.page}}"}
    assert found.action["params"]["page"]["example"] == "3"


async def test_a_script_built_page_and_a_search_term_go_on_to_the_browser(pages: str) -> None:
    """A page whose content a script builds has nothing to read; a search term isn't a value to look for in
    the page, even when the page happens to show it."""
    assert await door(pages + "/shell", {}) is None
    assert await door(pages + "/search", {"query": "python"}) is None
    assert await door(pages + "/codes", {"status_code": "999"}) is None  # nothing carries or shows it
