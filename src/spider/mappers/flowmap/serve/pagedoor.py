"""The page door: a read whose results are already in the page's HTML is mapped from one plain request,
with no browser and no model.

Docs, release lists, registries, catalogues and tables are rendered on the server: the page a plain GET
returns already holds every answer on it. Recording such a read with the browser agent costs minutes and a
dozen model calls (the agent re-reads the whole page each turn) for an action that is just "GET this
address, read its content". So before the front door and the browser:

1. the task's page, fetched once: if its main content is in the HTML (not a script-built shell), it is a
   candidate;
2. the inputs: each must be in the page's address (a path segment or a query value, as the recorder matches
   them: ``template_address``), or carried by a link on the page (``?page=3``, ``/manual/5.4/``), whose
   address is then the action's. An input only shown in the page's content (a status code in a table, a
   version in a release list) is something to find in the results, not an input, unless its name says it
   is a search term;
3. the results: the page's content blocks (headings, paragraphs, list items, table rows, definitions), in
   order, inside its main content area, read with css: the whole page's facts, row by row;
4. the proof: the action runs through the executor like any card and must return real content.

Anything else (a search box, a script-built page, an input nothing carries) goes on to the front door and
the recording agent. The same idea, finding a page's structure in code instead of with a model, is what
makes Atlas's maps take seconds (harness/bench/atlas_ideas.md); this is spider's own version of it.
"""

from __future__ import annotations

import logging
import re
from typing import Any
from urllib.parse import parse_qsl, unquote, urljoin, urlsplit

from spider.mappers.flowmap.infer.actions import registrable
from spider.mappers.flowmap.record.agent import template_address
from spider.mappers.flowmap.serve.frontdoor import FrontDoor, with_action
from spider.run.executor import Executor

log = logging.getLogger(__name__)

# The main content area: the first of these that holds the page's text.
ROOTS = ("main", "[role=main]", "article", "#content", "#main-content", "#main", ".content", "body")
BLOCKS = ("h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "tr", "dt", "dd", "pre", "blockquote", "caption")
MIN_TEXT = 400  # characters of content: less is a script-built shell or an empty page
MIN_ITEMS = 3
MAX_ITEMS = 1000
MAX_MS = 5_000
SEARCHY = re.compile(r"\b(q|query|search|term|keywords?|text|terms)\b")


def content_root(doc: Any) -> tuple[str, str] | None:
    """The selector of the page's main content area and its text, or None when the page has too little."""
    for junk in doc.css("script, style, noscript, template, svg"):
        junk.decompose()
    for selector in ROOTS:
        node = doc.css_first(selector)
        if node is None:
            continue
        text = " ".join((node.text(separator=" ") or "").split())
        if len(text) >= MIN_TEXT:
            return selector, text
    return None


def blocks_selector(root: str) -> str:
    return ", ".join(f"{root} {b}" for b in BLOCKS) if root != "body" else ", ".join(BLOCKS)


def _carried_by_link(doc: Any, page_url: str, site: str, name: str, value: str, *, named: bool) -> str | None:
    """The address of a link on the page that carries ``value`` as a whole path segment or query value
    (``?page=3``, ``/manual/5.4/``), on the same site. ``named``: only where the input's name labels it (the
    query key, or the path segment before it: ``page`` in ``?page=3``)."""
    words = set(re.split(r"[_\W]+", name.casefold()))
    for a in doc.css("a[href]"):
        href = urljoin(page_url, a.attributes.get("href") or "")
        host = urlsplit(href).hostname or ""
        if not host or registrable(host) != site or href.split("#")[0] == page_url.split("#")[0]:
            continue
        templated, found = template_address(href, {name: value})
        if name not in found:
            continue
        if named:
            parts = urlsplit(templated)
            keys = [k for k, v in parse_qsl(parts.query) if "{{" + name + "}}" in v]
            segs = parts.path.split("/")
            before = [segs[i - 1] for i, seg in enumerate(segs) if "{{" + name + "}}" in unquote(seg) and i]
            if not any(label.casefold() in words for label in keys + before):
                continue
        return href.split("#")[0]
    return None


def _card_url(templated: str) -> tuple[str, dict[str, str]]:
    """A ``template_address`` URL as a card request's url and query, its placeholders as ``params``."""
    parts = urlsplit(templated)
    path = re.sub(r"\{\{(\w+)\}\}", r"{{params.\1 | urlencode}}", unquote(parts.path))
    query = {
        k: re.sub(r"\{\{(\w+)\}\}", r"{{params.\1}}", v)
        for k, v in parse_qsl(unquote(parts.query), keep_blank_values=True)
    }
    return f"{parts.scheme}://{parts.netloc}{path}", query


def _describe(task: str, doc: Any, url: str) -> str:
    head = doc.css_first("title") or doc.css_first("h1")
    title = " ".join((head.text() if head is not None else "").split())
    heads = [" ".join((h.text() or "").split()) for h in doc.css("h1, h2")[:10]]
    heads = [h for h in heads if h][:8]
    out = f'{task.rstrip(".")}. Reads the page "{title or urlsplit(url).path}"'
    if heads:
        out += f" (sections: {'; '.join(heads)})"
    return (out + ": its headings, paragraphs, list items and table rows, in order.")[:600]


def build(action: str, url: str, inputs: dict[str, str], selector: str, description: str) -> dict[str, Any]:
    card_url, query = _card_url(url)
    request: dict[str, Any] = {"method": "GET", "url": card_url, "headers": {"accept": "text/html"}}
    if query:
        request["query"] = query
    return {
        "name": action,
        "description": description,
        "kind": "read",
        "spends": False,
        "idempotent": True,
        "requires_confirmation": False,
        "params": {
            n: {"type": "string", "required": True, "description": n.replace("_", " "), "example": v}
            for n, v in inputs.items()
        },
        "steps": [
            {
                "id": "page",
                "request": request,
                "expect": {"status": [200], "content_type": "html", "paths": []},
                "extract": {"items": {"from": "body", "type": "css", "expr": selector}},
            }
        ],
        "output": {
            "from": "steps.page.items",
            "fields": {"text": "$.text", "link": "$.href"},
            "limit": MAX_ITEMS,
        },
        "examples": [{"params": dict(inputs), "min_items": MIN_ITEMS}],
        "tier": "http",
    }


async def _fetch(url: str) -> tuple[str, str] | None:
    import httpx

    try:
        async with httpx.AsyncClient(timeout=15, follow_redirects=True) as c:
            page = await c.get(url)
    except httpx.HTTPError:
        return None
    if page.status_code != 200 or "html" not in page.headers.get("content-type", ""):
        return None
    return str(page.url), page.text


async def page_door(
    *,
    site: str,
    start_url: str,
    action: str,
    task: str,
    inputs: dict[str, str],
    card: dict[str, Any] | None,
    executor: Executor,
    user: str,
    step: Any = None,
) -> FrontDoor | None:
    """A proven css read of the task's page when its content is in the HTML, or None (try the next way)."""
    from selectolax.lexbor import LexborHTMLParser

    note = step or (lambda line: None)
    fetched = await _fetch(start_url)
    if fetched is None:
        return None
    url, html = fetched
    doc = LexborHTMLParser(html)
    links_doc = LexborHTMLParser(html)  # content_root strips the document; links are read from a copy
    root = content_root(doc)
    if root is None:
        return None
    selector, text = root
    templated, found = template_address(url, inputs)
    for name, value in inputs.items():  # an input a link on the page carries: that page is the action's
        if name in found:
            continue
        # A link that carries it under its own name (?page=3 for page) wins over the value merely being shown
        # on the page (a pager's "3"); an unnamed one only when the page doesn't show it.
        href = _carried_by_link(links_doc, url, site, name, value, named=True)
        if href is None and value.casefold() not in text.casefold():
            href = _carried_by_link(links_doc, url, site, name, value, named=False)
        if href is None:
            continue
        again = await _fetch(href)
        if again is None:
            return None
        url, html = again
        doc, links_doc = LexborHTMLParser(html), LexborHTMLParser(html)
        root = content_root(doc)
        if root is None:
            return None
        selector, text = root
        templated, found = template_address(url, inputs)
        break
    kept: dict[str, str] = {}
    for name, value in inputs.items():
        if name in found:
            kept[name] = value
        elif value.casefold() in text.casefold() and not SEARCHY.search(name.replace("_", " ").casefold()):
            note(
                f"{name} = {value!r} is shown on the page, not sent to the site: the action returns the page"
            )
        else:
            return None  # an input the page doesn't take this way: a search box, a form, a script
    built = build(action, templated, kept, blocks_selector(selector), _describe(task, links_doc, url))
    trial = with_action(card, site, url, built)
    why = await _prove(trial, action, kept, executor, user)
    if why:
        note(f"reading the page with css didn't hold up ({why})")
        return None
    note(f"mapped {action} as a read of {urlsplit(url).path or '/'} (its content is in the page's HTML)")
    return FrontDoor(action=built, reasons=[f"the page's content is in its HTML: read with css ({url})"])


async def _prove(
    card: dict[str, Any], name: str, inputs: dict[str, str], executor: Executor, user: str
) -> str | None:
    from spider.card import validate_card
    from spider.card.envelope import ResultCode

    report = validate_card(card)
    if not report.ok or report.card is None:
        return f"the card isn't valid ({'; '.join(report.errors[:2])})"
    env = await executor.run_internal(report.card, 0, name, dict(inputs), user)
    data = env.data if isinstance(env.data, list) else []
    if env.status != ResultCode.SUCCESS or len(data) < MIN_ITEMS:
        return f"it gave {env.status} with {len(data)} rows"
    if env.meta.ms > MAX_MS:
        return f"it took {env.meta.ms / 1000:.1f}s (at most {MAX_MS / 1000:.0f}s)"
    texts = [str(r.get("text") or "") for r in data if isinstance(r, dict)]
    if sum(len(t) for t in texts) < MIN_TEXT:
        return "its rows hold too little text"
    return None
