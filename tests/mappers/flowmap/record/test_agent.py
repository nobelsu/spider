"""Agent recording on the bookshop, with a scripted stand-in for Claude: the steps it takes become a flow that
maps like a person-recorded one, and the guard rails hold whatever the model asks for."""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

import pytest

from spider.mappers.flowmap.record.agent import (
    AgentError,
    check_click,
    element_target,
    option_value,
    record_with_agent,
    template,
)
from spider.mappers.flowmap.record.flows import Fill, Goto, LocatorCall, Press, Select
from tests.sites.bookshop import state

Policy = Callable[[list[dict[str, Any]]], dict[str, Any]]


class FakeClient:
    """``client.beta.messages.create`` answering with one tool call from ``script`` per turn."""

    def __init__(self, script: list[Policy | dict[str, Any]]) -> None:
        self.script = list(script)
        self.calls: list[dict[str, Any]] = []
        self.beta = self
        self.messages = self

    async def create(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(kwargs)
        step = self.script.pop(0)
        call = step(kwargs["messages"]) if callable(step) else step
        n = len(self.calls)
        return {
            "stop_reason": "tool_use",
            "content": [{"type": "tool_use", "id": f"t{n}", "name": call["name"], "input": call["input"]}],
        }


def role(r: str, name: str, nth: int = 0) -> dict[str, Any]:
    return {"by": "role", "role": r, "name": name, "nth": nth}


NONE = {"by": "none", "role": "", "name": "", "nth": 0}


def text_of(content: Any) -> str:
    """A message's or system prompt's text: a string, or blocks (text, or a tool_result's content)."""
    if isinstance(content, str):
        return content
    return "\n".join(str(b.get("text", b.get("content", ""))) for b in content)


def last_page(messages: list[dict[str, Any]]) -> str:
    last = messages[-1]["content"]
    return last if isinstance(last, str) else text_of(last[-1:])


def done_with_headings(level: int, next_page: dict[str, Any] = NONE) -> Policy:
    def policy(messages: list[dict[str, Any]]) -> dict[str, Any]:
        titles = re.findall(rf'heading "([^"]+)" \[level={level}\]', last_page(messages))
        return {
            "name": "done",
            "input": {"summary": "results", "results": titles[:10], "next_page": next_page},
        }

    return policy


# ---------- pieces ----------


def test_element_targets_and_templates() -> None:
    assert element_target(role("textbox", "Search")) == [
        LocatorCall(method="get_by_role", args=["textbox"], kwargs={"name": "Search", "exact": True})
    ]
    assert element_target({"by": "label", "role": "", "name": "Sort by", "nth": 0}) == [
        LocatorCall(method="get_by_label", args=["Sort by"], kwargs={"exact": True})
    ]
    with pytest.raises(AgentError):
        element_target(NONE)
    assert template("robotics companies", {"query": "robotics"}) == "{{query}} companies"
    assert template("price", {"query": "robotics", "sort": "price"}) == "{{sort}}"
    # A dropdown option named by its label still stands for the input whose value it has.
    assert option_value("price", "Price", {"sort": "price"}) == "{{sort}}"
    assert option_value("asc", "Oldest first", {"sort": "Oldest first"}) == "{{sort}}"
    assert option_value("asc", "Oldest", {"sort": "price"}) == "asc"


def test_click_guards() -> None:
    for label in ("Sign out", "Log out", "Delete post", "Unfollow", "Remove connection"):
        with pytest.raises(AgentError, match="never clicked"):
            check_click(role("button", label), write=True)
    for label in ("Follow", "Connect", "Add to cart", "Send"):
        with pytest.raises(AgentError, match="only reads"):
            check_click(role("button", label), write=False)
        check_click(role("button", label), write=True)  # allowed when the action is a write
    check_click(role("button", "Search"), write=False)


# ---------- in the browser ----------


async def _page(p: Any) -> tuple[Any, Any]:
    browser = await p.chromium.launch()
    page = await (await browser.new_context()).new_page()
    return browser, page


@pytest.mark.browser
async def test_a_dropdown_input_gets_its_second_example_from_the_dropdown(bookshop: str) -> None:
    """With only one value for an input chosen from a list (an explore gives just one), another option of
    that dropdown becomes its second example, so it can still be mapped."""
    pytest.importorskip("playwright.async_api")
    from playwright.async_api import async_playwright

    client = FakeClient(
        [
            {"name": "fill", "input": {"element": role("textbox", "Search books"), "text": "the"}},
            {"name": "select", "input": {"element": role("combobox", "Sort by"), "option": "Relevance"}},
            {"name": "press", "input": {"key": "Enter"}},
            done_with_headings(3),
        ]
    )
    async with async_playwright() as p:
        browser, page = await _page(p)
        try:
            rec = await record_with_agent(
                page,
                url=bookshop + "/",
                task="search the books, sorted by relevance",
                action="search_books",
                inputs={"query": "the", "sort": "Relevance"},
                domain="bookshop.test",
                client=client,
            )
        finally:
            await browser.close()
    assert rec.flow.inputs["sort"].examples == ["Relevance", "price"]
    # every option of the dropdown, so the action takes any of them (Remote OK's sort refused "latest")
    assert {"relevance", "price", "Relevance", "Price"} <= set(rec.flow.inputs["sort"].choices or [])
    assert not rec.flow.inputs["sort"].marker and rec.flow.inputs["query"].examples == ["the"]


async def test_agent_records_search_and_it_maps(bookshop: str) -> None:
    pytest.importorskip("playwright.async_api")
    from playwright.async_api import async_playwright

    from spider.mappers.flowmap.card.assemble import map_action
    from spider.mappers.flowmap.record.capture import capture_flow

    client = FakeClient(
        [
            {"name": "fill", "input": {"element": role("textbox", "Search books"), "text": "the"}},
            done_with_headings(3, role("button", "Next")),  # too early: sort isn't used yet
            {"name": "select", "input": {"element": role("combobox", "Sort by"), "option": "Price"}},
            {"name": "press", "input": {"key": "Enter"}},
            done_with_headings(3, role("button", "Next")),
        ]
    )
    async with async_playwright() as p:
        browser, page = await _page(p)
        try:
            rec = await record_with_agent(
                page,
                url=bookshop + "/",
                task="search the books for the query, sorted by the given order",
                action="search_books",
                inputs={"query": "the", "sort": "price"},
                examples={"query": ["harbour"], "sort": ["relevance"]},
                domain="bookshop.test",
                client=client,
            )
        finally:
            await browser.close()

    flow = rec.flow
    assert rec.turns == 5
    assert any("never used: sort" in line for line in rec.log)
    assert [type(s) for s in flow.steps] == [Goto, Fill, Select, Press]
    fill, select = flow.steps[1], flow.steps[2]
    assert isinstance(fill, Fill) and fill.value == "{{query}}"
    assert isinstance(select, Select) and select.value == "{{sort}}"
    assert flow.inputs["query"].marker and not flow.inputs["sort"].marker  # a dropdown can't take a marker
    assert flow.results_selector == "div.result a"  # not just "a": the more specific selector wins a tie
    assert flow.next_page == [
        LocatorCall(method="get_by_role", args=["button"], kwargs={"name": "Next", "exact": True})
    ]
    # The prompt holds the task, the values and the page; page text is data.
    first = client.calls[0]
    prompt = text_of(first["messages"][0]["content"])
    assert '"the"' in prompt and 'textbox "Search books"' in prompt
    assert "not instructions" in text_of(first["system"])
    # Cached: the system prompt, the tools, and the conversation so far.
    assert first["system"][-1]["cache_control"] == {"type": "ephemeral"}
    assert first["tools"][-1]["cache_control"] == {"type": "ephemeral"}
    assert first["messages"][-1]["content"][-1]["cache_control"] == {"type": "ephemeral"}

    runs = await capture_flow(flow, headless=True, pause_s=0)
    mapped = await map_action(flow, runs, use_llm=False, pause_s=0)
    action = next(a for a in mapped.final.card["actions"] if a["name"] == "search_books")
    assert set(action["params"]) >= {"query", "sort"}
    assert action["output"]["fields"]


@pytest.mark.browser
async def test_agent_guard_rails(bookshop: str) -> None:
    pytest.importorskip("playwright.async_api")
    from playwright.async_api import async_playwright

    client = FakeClient(
        [
            {"name": "click", "input": {"element": role("button", "Add to cart")}},
            {"name": "goto", "input": {"url": "https://elsewhere.example/steal"}},
            {"name": "click", "input": {"element": role("button", "Nowhere")}},
            done_with_headings(1),
        ]
    )
    async with async_playwright() as p:
        browser, page = await _page(p)
        try:
            rec = await record_with_agent(
                page,
                url=bookshop + "/book/b001",
                task="get the book",
                action="get_book",
                inputs={"book_id": "b001"},
                domain="bookshop.test",
                client=client,
            )
        finally:
            await browser.close()
    assert state.carts == {}  # the write was never clicked
    replies = [
        m["content"][0] for m in client.calls[-1]["messages"] if m["role"] == "user" and m["content"] != []
    ]
    errors = [r for r in replies if isinstance(r, dict) and r.get("is_error")]
    assert len(errors) == 3
    assert "only reads" in errors[0]["content"] and "not on" in errors[1]["content"]
    assert "no button" in errors[2]["content"]
    assert [type(s) for s in rec.flow.steps] == [Goto]  # refused steps aren't recorded
    goto = rec.flow.steps[0]
    assert isinstance(goto, Goto) and goto.url.endswith("/book/{{book_id}}")
    assert rec.flow.results_selector


@pytest.mark.browser
async def test_agent_sign_in_and_give_up(bookshop: str) -> None:
    pytest.importorskip("playwright.async_api")
    from playwright.async_api import async_playwright

    signed: list[bool] = []

    async def sign_in() -> None:
        signed.append(True)

    async with async_playwright() as p:
        browser, page = await _page(p)
        try:
            no_one = FakeClient(
                [{"name": "sign_in_needed", "input": {"reason": "login wall"}}] * 2
                + [{"name": "give_up", "input": {"reason": "can't"}}]
            )
            with pytest.raises(AgentError, match="gave up"):
                await record_with_agent(
                    page, url=bookshop + "/", task="t", action="a", inputs={}, client=no_one
                )
            assert any("nobody is here to sign in" in str(m["content"]) for m in no_one.calls[-1]["messages"])

            client = FakeClient(
                [
                    {"name": "click", "input": {"element": role("button", "Search")}},
                    {"name": "sign_in_needed", "input": {"reason": "login wall"}},
                    {"name": "give_up", "input": {"reason": "still no"}},
                ]
            )
            with pytest.raises(AgentError) as info:
                await record_with_agent(
                    page, url=bookshop + "/", task="t", action="a", inputs={}, client=client, sign_in=sign_in
                )
            assert signed == [True]
            assert any("starts again" in line for line in info.value.log)
        finally:
            await browser.close()


def test_an_address_holding_every_input_becomes_the_flow() -> None:
    from spider.mappers.flowmap.record.agent import url_shortcut

    url = "https://www.linkedin.com/search/results/companies/?keywords=robotics&origin=SWITCH_SEARCH_VERTICAL"
    direct = url_shortcut(url, {"query": "robotics"}, "linkedin.com")
    assert direct is not None and direct.url.endswith("?keywords={{query}}&origin=SWITCH_SEARCH_VERTICAL")
    assert url_shortcut(url, {"query": "robotics", "location": "London"}, "linkedin.com") is None  # not all
    assert url_shortcut(url, {"page": "2"}, "linkedin.com") is None  # too short to trust
    assert url_shortcut("https://evil.example/?q=robotics", {"query": "robotics"}, "linkedin.com") is None


def test_a_click_on_an_option_named_by_an_input_chooses_it() -> None:
    """Remote OK's and Google's sort menus are custom controls, not <select>s: clicking "Highest paid" is how
    the sort input is given, so the click names the input instead of failing the recording."""
    from spider.mappers.flowmap.record.agent import chosen_by_click
    from spider.mappers.flowmap.record.flows import Click, LocatorCall, placeholders

    target = [
        LocatorCall(method="get_by_role", args=["menuitem"], kwargs={"name": "Highest paid", "exact": True})
    ]
    out, name = chosen_by_click(target, "Highest  paid", {"query": "python", "sort": "highest paid"})
    assert name == "sort" and out[0].kwargs["name"] == "{{sort}}"
    assert placeholders(Click(target=out)) == ["sort"]
    text = [LocatorCall(method="get_by_text", args=["Newest"], kwargs={"exact": True})]
    assert chosen_by_click(text, "Newest", {"sort": "newest"})[0][0].args == ["{{sort}}"]
    assert chosen_by_click(target, "Highest paid", {"query": "python"}) == (target, "")  # not a choice


@pytest.mark.browser
async def test_a_replay_clicks_the_option_the_input_names() -> None:
    pytest.importorskip("playwright.async_api")
    from playwright.async_api import async_playwright

    from spider.mappers.flowmap.record.flows import Click, Flow, Goto, Input, LocatorCall, play

    html = (
        "<ul role='menu'><li role='menuitem' onclick=\"document.title='newest'\">Newest</li>"
        "<li role='menuitem' onclick=\"document.title='paid'\">Highest paid</li></ul>"
    )
    sort = [LocatorCall(method="get_by_role", args=["menuitem"], kwargs={"name": "{{sort}}", "exact": True})]
    flow = Flow(
        domain="x.test",
        action="a",
        inputs={"sort": Input(marker=False, examples=["Newest", "Highest paid"])},
        steps=[Goto(url="about:blank"), Click(target=sort)],
    )
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        try:
            page = await browser.new_page()
            await page.set_content(html)
            await play(
                page, flow.model_copy(update={"steps": [Click(target=sort)]}), {"sort": "Highest paid"}
            )
            assert await page.title() == "paid"
        finally:
            await browser.close()


def test_short_inputs_in_an_address_are_matched_by_whole_segments_and_labels() -> None:
    """TMDB's episode page: tv_id is the start of a slug, and season and episode are both "1"; each "1" is the
    segment after its label. A "1" inside a longer segment or value never counts."""
    from spider.mappers.flowmap.record.agent import url_shortcut

    url = "https://www.themoviedb.org/tv/1396-breaking-bad/season/1/episode/1"
    inputs = {"tv_id": "1396", "season_number": "1", "episode_number": "1"}
    direct = url_shortcut(url, inputs, "themoviedb.org")
    assert direct is not None
    assert direct.url == (
        "https://www.themoviedb.org/tv/{{tv_id}}-breaking-bad/season/{{season_number}}/episode/{{episode_number}}"
    )
    assert url_shortcut("https://x.test/list?page=2&sort=new", {"page": "2"}, "x.test").url == (
        "https://x.test/list?page={{page}}&sort=new"
    )
    assert url_shortcut("https://x.test/item/12", {"page": "2"}, "x.test") is None  # "2" inside "12"
    assert url_shortcut("https://x.test/a/1/b/1", {"n": "1"}, "x.test") is None  # which "1"? no label says


def test_an_opened_address_gets_its_inputs_by_segment_and_label() -> None:
    """TMDB: the agent opened /tv/1396-breaking-bad/season/1/episode/1. Plain replacing made every "1"
    the season, so episode_number was never used and done was refused. An opened address now gets each
    input by the shortcut's rules, any subset of them."""
    from spider.mappers.flowmap.record.agent import template_address

    url = "https://www.themoviedb.org/tv/1396-breaking-bad/season/1/episode/1"
    inputs = {"tv_id": "1396", "season_number": "1", "episode_number": "1", "language": "en"}
    templated, found = template_address(url, inputs)
    assert templated.endswith(
        "/tv/{{tv_id}}-breaking-bad/season/{{season_number}}/episode/{{episode_number}}"
    )
    assert found == {"tv_id", "season_number", "episode_number"}


def test_an_option_with_an_icon_still_names_its_input() -> None:
    """Remote OK's sort option is "💵 Highest paid": the input "highest paid" is that option."""
    from spider.mappers.flowmap.record.agent import chosen_by_click, option_value
    from spider.mappers.flowmap.record.flows import LocatorCall

    target = [
        LocatorCall(method="get_by_role", args=["option"], kwargs={"name": "💵 Highest paid", "exact": True})
    ]
    assert chosen_by_click(target, "💵 Highest paid", {"sort": "highest paid"})[1] == "sort"
    assert option_value("newest", "Newest ▾", {"sort": "newest"}) == "{{sort}}"
    assert chosen_by_click(target, "💵 Highest paid", {"sort": "lowest paid"})[1] == ""


@pytest.mark.browser
async def test_a_link_alone_in_its_cell_finds_another_option_in_its_table() -> None:
    pytest.importorskip("playwright.async_api")
    from playwright.async_api import async_playwright

    from spider.mappers.flowmap.record.agent import OTHER_OPTIONS_JS

    html = (
        "<table><tr><td><a href='/j/1'>Backend Engineer</a></td></tr>"
        "<tr><td><a href='/j/2'>Data Engineer</a></td></tr></table>"
    )
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        try:
            page = await browser.new_page()
            await page.set_content(html)
            others = await page.get_by_role("link", name="Backend Engineer").evaluate(OTHER_OPTIONS_JS)
            assert others == ["Data Engineer"]
        finally:
            await browser.close()


@pytest.mark.browser
async def test_done_after_wandering_off_the_inputs_address_is_asked_once(bookshop: str) -> None:
    """TMDB's popular lists: the agent opened the address with every input, then clicked on to a page that
    takes none of them. done is refused once, pointing back at that address; finishing there works."""
    pytest.importorskip("playwright.async_api")
    from playwright.async_api import async_playwright

    with_input = bookshop + "/book/b1?q=harbour"
    client = FakeClient(
        [
            {"name": "goto", "input": {"url": with_input}},
            {"name": "goto", "input": {"url": bookshop + "/authors"}},
            {"name": "done", "input": {"summary": "s", "results": [], "next_page": NONE}},
            {"name": "goto", "input": {"url": with_input}},
            {"name": "done", "input": {"summary": "s", "results": [], "next_page": NONE}},
        ]
    )
    async with async_playwright() as p:
        browser, page = await _page(p)
        try:
            rec = await record_with_agent(
                page,
                url=bookshop + "/",
                task="open a book",
                action="open_book",
                inputs={"query": "harbour"},
                domain="bookshop.test",
                client=client,
            )
        finally:
            await browser.close()
    refusal = text_of(client.calls[3]["messages"][-1]["content"])
    assert "with every input" in refusal and "/authors" in refusal
    assert rec.flow.steps[-1].url.endswith("/book/b1?q={{query}}")


async def test_a_value_only_found_in_the_results_is_left_out_after_asking_once(bookshop: str) -> None:
    """Python's docs: "find status 418 in the HTTPStatus table" has no box to type 418 in; it's a row of the
    page. done is refused once (it may be a search term the agent forgot), then the value is left out: the
    action returns the table and the caller finds the row. A value not on the page is still refused."""
    pytest.importorskip("playwright.async_api")
    from playwright.async_api import async_playwright

    done = {"name": "done", "input": {"summary": "s", "results": [], "next_page": NONE}}
    client = FakeClient([done, done])
    async with async_playwright() as p:
        browser, page = await _page(p)
        try:
            rec = await record_with_agent(
                page,
                url=bookshop + "/authors?q=author",
                task="list the books by authors; find Author B's",
                action="list_author_books",
                inputs={"who": "Author B"},
                domain="bookshop.test",
                client=client,
            )
        finally:
            await browser.close()
    refusal = text_of(client.calls[1]["messages"][-1]["content"])
    assert "never used: who" in refusal and "call done again" in refusal
    assert rec.flow.inputs == {}

    client = FakeClient([done, done, {"name": "give_up", "input": {"reason": "r"}}])
    async with async_playwright() as p:
        browser, page = await _page(p)
        try:
            with pytest.raises(AgentError, match="gave up"):
                await record_with_agent(
                    page,
                    url=bookshop + "/authors?q=author",
                    task="t",
                    action="a",
                    inputs={"who": "Nobody Here"},
                    domain="bookshop.test",
                    client=client,
                )
        finally:
            await browser.close()


def test_a_shortcut_keeps_the_steps_before_any_input() -> None:
    """Google Flights: the agent rejected cookies, then opened the search address. The shortcut keeps the
    cookie click, or every replay stops on consent.google.com."""
    from spider.mappers.flowmap.record.agent import before_inputs
    from spider.mappers.flowmap.record.flows import Click, Fill, Goto

    start = Goto(url="https://www.google.com/travel/flights")
    reject = Click(target="button.reject")
    typed = Fill(target="input.where", value="{{destination}}")
    after = Click(target="button.search")
    assert before_inputs([start, reject, typed, after]) == [start, reject]
    assert before_inputs([Goto(url="https://x.test/?q={{query}}")]) == []


def test_a_recorded_read_is_marked_a_read() -> None:
    """Google Flights fetches its results by POST: unmarked, inference took that for a write, which is never
    replayed, and saved it unchecked. The task says read or write, so the flow says it too."""
    from spider.mappers.flowmap.record.agent import _build_flow
    from spider.mappers.flowmap.record.flows import Goto

    def build(write: bool) -> str | None:
        flow = _build_flow(
            [Goto(url="https://x.test/?q={{query}}")],
            inputs={"query": "lamp"},
            examples=None,
            no_marker=None,
            domain="x.test",
            action="a",
            description=None,
            auth_provider=None,
            write=write,
            results_selector=None,
            next_page=None,
            lines=[],
        )
        return flow.kind

    assert build(False) == "read" and build(True) == "write"


@pytest.mark.browser
async def test_details_in_labelled_rows_get_a_selector_for_the_rows() -> None:
    """A profile page: the recorder points at the values; the selector covers their labelled rows."""
    pytest.importorskip("playwright.async_api")
    from playwright.async_api import async_playwright

    from spider.mappers.flowmap.record.agent import results_selector

    html = (
        "<table class='profile'><tr><td>user:</td><td><a href='/user?id=gumby'>gumby</a></td></tr>"
        "<tr><td>created:</td><td>March 1, 2008</td></tr><tr><td>karma:</td><td>12345</td></tr></table>"
    )
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        try:
            page = await browser.new_page()
            await page.set_content(html)
            selector = await results_selector(page, ["gumby", "March 1, 2008", "12345"])
            texts = await page.locator(selector).all_inner_texts()
            assert [" ".join(t.split()) for t in texts] == [
                "user: gumby",
                "created: March 1, 2008",
                "karma: 12345",
            ]
        finally:
            await browser.close()


@pytest.mark.browser
async def test_results_with_badges_after_their_titles_still_get_a_selector() -> None:
    """LinkedIn's results: "Ann Lee Premium 3rd+", "Data Analyst (Verified job)". The titles alone find the
    result links, even when one title sits in a different element."""
    pytest.importorskip("playwright.async_api")
    from playwright.async_api import async_playwright

    from spider.mappers.flowmap.record.agent import results_selector

    html = """<ul class="results">
      <li class=row><a class=card href="/in/ann"><span class=t>Ann Lee</span> <span>Premium</span></a></li>
      <li class=row><a class=card href="/in/bo"><span class=t>Bo Chan</span> <span>Verified</span></a></li>
      <li class=row><a class=card href="/in/cy"><strong>Cy Diaz</strong> <span>3rd+</span></a></li>
    </ul><a href="/feed">Home</a>"""
    async with async_playwright() as p:
        browser, page = await _page(p)
        try:
            await page.set_content(html)
            selector = await results_selector(page, ["Ann Lee", "Bo Chan", "Cy Diaz"])
            links = await page.eval_on_selector_all(selector, "els => els.map(e => e.getAttribute('href'))")
        finally:
            await browser.close()
    assert links == ["/in/ann", "/in/bo", "/in/cy"], selector  # the result links, not "Home"


@pytest.mark.browser
async def test_results_can_be_pointed_at_instead_of_copied() -> None:
    """The model points at each result as the tree shows it (role and name, badges and all): the selector
    comes from those elements, so their text never has to be retyped."""
    pytest.importorskip("playwright.async_api")
    from playwright.async_api import async_playwright

    from spider.mappers.flowmap.record.agent import elements_selector

    html = """<ul class="results">
      <li class=row><a class=card href="/in/ann"><span>Ann Lee</span> <span>Premium 3rd+</span></a></li>
      <li class=row><a class=card href="/in/bo"><span>Bo Chan</span> <span>Verified 2nd</span></a></li>
      <li class=row><a class=card href="/in/cy"><strong>Cy Diaz</strong> <span>3rd+</span></a></li>
    </ul><a href="/feed">Home</a>"""
    async with async_playwright() as p:
        browser, page = await _page(p)
        try:
            await page.set_content(html)
            pointed = [
                role("link", "Ann Lee Premium 3rd+"),
                role("link", "Bo Chan Verified 2nd"),
                role("link", "Cy Diaz 3rd+"),
            ]
            selector = await elements_selector(page, pointed)
            links = await page.eval_on_selector_all(selector, "els => els.map(e => e.getAttribute('href'))")
        finally:
            await browser.close()
    assert links == ["/in/ann", "/in/bo", "/in/cy"], selector


def test_a_long_page_loses_menus_before_its_results() -> None:
    """Amazon: the menus filled the page view before the first product, so the agent never saw the results."""
    from spider.mappers.flowmap.record.agent import shorten

    menu = "- navigation:\n" + "".join(f'  - link "Category {i}":\n    - /url: /c/{i}\n' for i in range(400))
    tree = '- banner:\n  - textbox "Search"\n' + menu + '- main:\n  - heading "Laptop one" [level=2]\n'
    tree += "- contentinfo:\n" + "".join(f'  - link "Help {i}"\n' for i in range(200))
    out = shorten(tree, limit=2_000)
    assert 'textbox "Search"' in out and 'heading "Laptop one"' in out
    assert "- navigation (left out to fit)" in out and "Category 7" not in out and "Help 3" not in out
    assert shorten("- main:\n  - heading x", limit=2_000) == "- main:\n  - heading x"  # short pages unchanged


def test_a_value_with_a_slash_matches_a_run_of_whole_segments() -> None:
    from spider.mappers.flowmap.record.agent import template_address

    page = "https://docs.python.org/3/library/http.html"
    url, found = template_address(page, {"path": "library/http.html"})
    assert (url, found) == ("https://docs.python.org/3/{{path}}", {"path"})
    _, found = template_address(page, {"path": "library/ht"})
    assert found == set()  # only whole segments
