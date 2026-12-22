"""The page door behind a sign-in: pages mapped with the requester's cookies, and what is never mapped."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import HTMLResponse, RedirectResponse, Response
from starlette.routing import Route

from spider.jobs.map import MapRequest
from spider.mappers.flowmap.card.signin import placeholder_provider
from spider.mappers.flowmap.record.browser import BrowserSetup
from spider.mappers.flowmap.serve.pagedoor import page_door
from spider.mappers.flowmap.serve.server import FlowMapper
from spider.mappers.flowmap.serve.signedin import SignedIn, acts, has_key
from spider.run.confirm import Confirmer
from spider.run.executor import Executor
from spider.store.sessions import InMemorySessionStore
from tests.conftest import LiveServer

FILLER = " ".join(["Some words about how orders are packed and sent to customers."] * 8)
NAME = "Emma Lopez"
KEY = "3f9a1c0de5b7428896aa41d2c07be913"
opened: list[str] = []


def member(request: Request) -> bool:
    opened.append(request.url.path)
    return request.cookies.get("sid") == "good"


def html(body: str) -> HTMLResponse:
    return HTMLResponse(f"<html><head><title>{NAME}'s account</title></head><body>{body}</body></html>")


LOGIN = f"<main><h1>Sign in</h1><form method=post><input type=password name=p></form><p>{FILLER}</p></main>"


async def login(request: Request) -> Response:
    return html(LOGIN)


async def orders(request: Request) -> Response:
    if not member(request):
        return RedirectResponse("/login")
    page = request.query_params.get("page", "1")
    rows = "".join(f"<tr><td>#{page}00{i}</td><td>Shipped</td></tr>" for i in range(6))
    return html(
        f"<main><h1>{NAME}'s orders, page {page}</h1><p>{FILLER}</p><table>{rows}</table>"
        f"<span id=emma>{NAME}</span><a href='/orders?page=2'>2</a><a href='/orders/remove/77'>x</a></main>"
    )


async def remove(request: Request) -> Response:
    opened.append(request.url.path)
    return html(f"<main><p>{FILLER}</p><ul><li>Removed 77</li><li>a</li><li>b</li></ul></main>")


async def grid(request: Request) -> Response:
    """An admin page: menus and filters in the HTML, the table's rows written by a script."""
    if not member(request):
        return RedirectResponse("/login")
    filters = "".join(f"<li>Filter {i}: {FILLER[:60]}</li>" for i in range(12))
    script = "for (let i=0;i<20;i++) t.insertAdjacentHTML('beforeend', `<tr><td>Row ${i*7}</td></tr>`)"
    return html(f"<main><h1>Grid</h1><ul>{filters}</ul><table id=t></table><script>{script}</script></main>")


async def panel(request: Request) -> Response:
    """Signed out, a panel shows its sign-in form at the same address."""
    return html(LOGIN)


async def keyed(request: Request) -> Response:
    if not member(request):
        return RedirectResponse("/login")
    items = "".join(f"<li>Report {i}</li>" for i in range(6))
    return html(f"<main><p>{FILLER}</p><ul>{items}</ul></main>")


app = Starlette(
    routes=[
        Route("/login", login),
        Route("/orders", orders),
        Route("/orders/remove/{id}", remove),
        Route("/grid", grid),
        Route("/panel", panel),
        Route("/reports/key/{key}", keyed),
    ]
)


@pytest.fixture(scope="module")
def site() -> Iterator[str]:
    with LiveServer(app) as server:
        yield server.url


def executor(sid: str = "good") -> Executor:
    store = InMemorySessionStore()
    store.put("emma", "127.0.0.1", "site", {"sid": sid})
    return Executor(store, Confirmer("s"))


async def door(url: str, inputs: dict[str, str], lines: list[str] | None = None, sid: str = "good") -> Any:
    ex = executor(sid)
    setup = BrowserSetup(channel="chromium", cookies={"sid": sid}, cookie_url=url)
    opened.clear()
    return await page_door(
        site="127.0.0.1",
        start_url=url,
        action="list_orders",
        task="list my orders",
        inputs=inputs,
        card=None,
        executor=ex,
        user="emma",
        step=(lines if lines is not None else []).append,
        signed_in=SignedIn("127.0.0.1", "emma", placeholder_provider("site", url, url), ex, setup),
    )


@pytest.mark.browser
async def test_a_signed_in_page_is_mapped_and_nothing_it_says_goes_in_the_card(site: str) -> None:
    found = await door(site + "/orders", {})
    assert found is not None
    assert found.action["auth_provider"] == "site"
    text = json.dumps([found.action, found.reasons])
    assert "Emma" not in text and "emma" not in text and "Shipped" not in text


@pytest.mark.browser
async def test_a_pager_link_is_followed_signed_in(site: str) -> None:
    found = await door(site + "/orders", {"page": "2"})
    assert found is not None
    assert found.action["steps"][0]["request"]["query"] == {"page": "{{params.page}}"}


async def test_a_link_that_does_something_is_never_opened(site: str) -> None:
    assert await door(site + "/orders", {"remove": "77"}) is None
    assert "/orders/remove/77" not in opened


@pytest.mark.browser
async def test_a_table_a_script_fills_goes_on_to_the_browser(site: str) -> None:
    lines: list[str] = []
    assert await door(site + "/grid", {}, lines) is None
    assert any("0 of its 20 rows" in line for line in lines), lines


async def test_sign_in_pages_are_not_mapped(site: str) -> None:
    assert await door(site + "/orders", {}, sid="expired") is None  # sent to /login
    assert await door(site + "/panel", {}) is None  # the form is at the same address


async def test_an_address_with_a_session_key_is_not_mapped(site: str) -> None:
    lines: list[str] = []
    assert await door(f"{site}/reports/key/{KEY}", {}, lines) is None
    assert any("session key" in line for line in lines), lines


def test_addresses_that_act_and_addresses_that_read() -> None:
    for url in ("/user/logout", "/cart/remove/item/3", "/list?action=delete&id=3", "/a?do=vote", "/sign_out"):
        assert acts("https://x.test" + url), url
    for url in ("/orders", "/sales/order/view/order_id/5", "/search?q=delete", "/address-book", "/f/new"):
        assert not acts("https://x.test" + url), url


def test_long_names_are_not_session_keys() -> None:
    long_name = "https://x.test/6s-wireless-headphones-over-ear-noise-canceling-hi-fi-bass-foldable.html"
    assert not has_key(long_name, {})
    assert has_key(f"https://x.test/reports/key/{KEY}/", {})
    assert not has_key(f"https://x.test/commit/{KEY}", {"sha": KEY})


@pytest.mark.browser
async def test_a_signed_in_map_job_needs_no_model_and_gets_a_real_sign_in_check(
    site: str, tmp_path: Path
) -> None:
    ex = executor()
    mapper = FlowMapper(ex, tmp_path, channel="chromium", use_llm=False)
    request = MapRequest(
        "m", "127.0.0.1", site + "/orders", "list my orders", "list_orders", {}, "emma", sign_in="site"
    )
    outcome = await mapper.map_site(request, lambda line: None)
    assert outcome.report["source"] == "page door"
    assert outcome.report["sign_in"]["strength"] == "strong"
    provider = outcome.card["connect_providers"][0]
    assert provider["id"] == "site" and "redirect:/login" in provider["logged_out_signals"]
    assert NAME not in json.dumps(outcome.card)
