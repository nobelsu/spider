"""The page door: reads whose results are in the page's HTML, mapped from one request with no model."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import HTMLResponse, PlainTextResponse, RedirectResponse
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
    """A site search: a plain GET form (with a hidden field) whose results page lists what matched."""
    q = request.query_params.get("q", "")
    found = "".join(f"<li>{q} result {i}: {FILLER[:80]}</li>" for i in range(5)) if q else ""
    return HTMLResponse(
        "<html><body><main><h1>Search</h1><form action=/search><input type=hidden name=lang value=en>"
        f"<input name=q><input type=submit value=Go></form><p>{FILLER} python</p><ul>{found}</ul></main>"
        "</body></html>"
    )


async def posting(request: Request) -> HTMLResponse:
    return HTMLResponse(
        f"<html><body><main><h1>Find</h1><form method=post action=/find><input name=q></form><p>{FILLER}</p>"
        "</main></body></html>"
    )


async def wiki(request: Request) -> HTMLResponse | RedirectResponse:
    """Wikipedia's addresses: a title's spaces are underscores, and a title with spaces is sent there."""
    title = request.path_params["title"]
    if " " in title:
        return RedirectResponse("/wiki/" + title.replace(" ", "_"), status_code=301)
    return HTMLResponse(
        f"<html><body><main><h1>{title.replace('_', ' ')}</h1><p>{FILLER}</p><p>Capital: Ouagadougou</p>"
        "<p>More.</p></main></body></html>"
    )


async def docs(request: Request) -> HTMLResponse:
    rest = request.path_params["rest"]
    return HTMLResponse(
        f"<html><body><main><h1>{rest}</h1><p>{FILLER}</p><p>One.</p><p>Two.</p></main></body></html>"
    )


async def movie(request: Request) -> HTMLResponse:
    """TMDB's film page: the runtime is in a facts line of spans, in no paragraph or list."""
    return HTMLResponse(
        f"<html><body><main><h2>The Matrix (1999)</h2><div class='facts'><span class='certification'>R</span>"
        "<span class='release'>03/31/1999 (US)</span><span class='runtime'>2h 16m</span></div>"
        f"<div class='css-1x2y3z'>made-up class</div><p>{FILLER}</p><ul><li>Lana Wachowski</li></ul>"
        "</main></body></html>"
    )


async def licence(request: Request) -> PlainTextResponse:
    version = request.path_params["version"]
    clauses = "\n\n".join(f"   {i}. A clause of licence {version}: {FILLER[:120]}" for i in range(1, 8))
    return PlainTextResponse(f"Licence {version}\n\n{clauses}\n")


app = Starlette(
    routes=[
        Route("/codes", codes),
        Route("/laptops", laptops),
        Route("/shell", shell),
        Route("/search", search),
        Route("/find", posting),
        Route("/wiki/{title}", wiki),
        Route("/docs/{rest:path}", docs),
        Route("/licenses/LICENSE-{version}.txt", licence),
        Route("/movie/{id}", movie),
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
    the page, even when the page happens to show it, and a form that posts isn't just an address."""
    assert await door(pages + "/shell", {}) is None
    assert await door(pages + "/find", {"query": "python"}) is None
    assert await door(pages + "/codes", {"status_code": "999"}) is None  # nothing carries or shows it


async def test_a_search_term_goes_through_the_pages_plain_search_form(pages: str) -> None:
    """A GET form with one text field is an address: the action opens it with the term (and the form's
    hidden values as they are), and reads the results page."""
    found = await door(pages + "/search", {"query": "python"})
    assert found is not None
    request = found.action["steps"][0]["request"]
    assert request["url"] == pages + "/search"
    assert request["query"] == {"lang": "en", "q": "{{params.query}}"}


async def test_a_values_spaces_match_an_addresss_underscores(pages: str) -> None:
    """Wikipedia's /wiki/Burkina_Faso holds the title "Burkina Faso": the action sends it as given, and the
    proof shows the site takes it that way."""
    found = await door(pages + "/wiki/Burkina_Faso", {"title": "Burkina Faso"})
    assert found is not None
    assert found.action["steps"][0]["request"]["url"] == pages + "/wiki/{{params.title | urlencode}}"
    assert found.action["params"]["title"]["example"] == "Burkina Faso"


async def test_an_input_that_is_a_path_on_the_site_is_the_pages_address(pages: str) -> None:
    """Python's docs: path = "library/http.html", asked for from the home page that doesn't link to it. The
    value is an address on the site; it spans two segments, so it goes into the URL as it is."""
    found = await door(pages + "/codes", {"path": "docs/library/http.html"})
    assert found is not None
    assert found.action["steps"][0]["request"]["url"] == pages + "/{{params.path}}"
    assert await door(pages + "/codes", {"path": "elsewhere words"}) is None  # not a path


async def test_a_plain_text_page_is_read_line_by_line(pages: str) -> None:
    """Apache's LICENSE-2.0.txt is plain text, not HTML: the action reads its lines (a regex over the
    body), and an input in its address is still a parameter."""
    found = await door(pages + "/licenses/LICENSE-2.0.txt", {"version": "2.0"})
    assert found is not None
    step = found.action["steps"][0]
    assert step["request"]["url"] == pages + "/licenses/LICENSE-{{params.version | urlencode}}.txt"
    assert step["expect"]["content_type"] == "text" and step["extract"]["items"]["type"] == "regex"


async def test_text_in_no_block_is_read_too(pages: str) -> None:
    """TMDB's runtime is in <div class=facts><span class=runtime>, in no paragraph, list or heading; the page
    read missed it and the agent couldn't answer. Its container is read as well, named by its stable class."""
    found = await door(pages + "/movie/603-the-matrix", {})
    assert found is not None
    expr = found.action["steps"][0]["extract"]["items"]["expr"]
    assert "main div.facts" in expr and "css-1x2y3z" not in expr
    from spider.card import validate_card
    from spider.mappers.flowmap.serve.frontdoor import with_action

    card = validate_card(with_action(None, "127.0.0.1", pages, found.action)).card
    assert card is not None
    env = await Executor(InMemorySessionStore(), Confirmer("s")).run_internal(card, 0, "read_page", {}, "u")
    texts = [row["text"] for row in env.data]
    assert texts[:2] == ["The Matrix (1999)", "R 03/31/1999 (US) 2h 16m"] and "Lana Wachowski" in texts
