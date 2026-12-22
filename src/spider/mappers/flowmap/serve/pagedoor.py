"""The page door: a read whose results are already in the page's HTML is mapped from one plain request,
with no browser and no model.

Docs, release lists, registries, catalogues and tables are rendered on the server: the page a plain GET
returns already holds every answer on it. Recording such a read with the browser agent costs minutes and a
dozen model calls (the agent re-reads the whole page each turn) for an action that is just "GET this
address, read its content". So before the front door and the browser:

1. the task's page, fetched once: if its main content is in the HTML (not a script-built shell), it is a
   candidate;
2. the inputs: each must be in the page's address (a path segment or a query value, as the recorder matches
   them: ``template_address``, with a value's spaces also matching an address's underscores or dashes),
   carried by a link on the page (``?page=3``, ``/manual/5.4/``), or taken by a plain search form on it (a
   GET form with one text field: submitting it is just opening an address); the page reached that way is
   then the action's. An input only shown in the page's content (a status code in a table, a version in a
   release list) is something to find in the results, not an input, unless its name says it is a search
   term;
3. the results: the page's content blocks (headings, paragraphs, list items, table rows, definitions), in
   order, inside its main content area, read with css: the whole page's facts, row by row;
4. the proof: the action runs through the executor like any card and must return real content.

Behind a sign-in the same steps run with the requester's sign-in and a few more checks (serve/signedin.py).

Anything else (a form that posts, a script-built page, an input nothing carries) goes on to the front door and
the recording agent. The same idea, finding a page's structure in code instead of with a model, is what
makes Atlas's maps take seconds (harness/bench/atlas_ideas.md); this is spider's own version of it.
"""

from __future__ import annotations

import logging
import re
from typing import Any
from urllib.parse import parse_qsl, unquote, urlencode, urljoin, urlsplit

from spider.mappers.flowmap.infer.actions import registrable
from spider.mappers.flowmap.record.agent import template_address
from spider.mappers.flowmap.serve.frontdoor import FrontDoor, with_action
from spider.mappers.flowmap.serve.signedin import SignedIn, has_key
from spider.run.executor import Executor
from spider.signin.identity import SPIDER_USER_AGENT

log = logging.getLogger(__name__)

# The main content area: the first of these that holds the page's text.
ROOTS = ("main", "[role=main]", "article", "#content", "#main-content", "#main", ".content", "body")
BLOCKS = ("h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "tr", "dt", "dd", "pre", "blockquote", "caption")
MIN_TEXT = 400  # characters of content: less is a script-built shell or an empty page
MIN_ITEMS = 3
MAX_ITEMS = 1000
MAX_MS = 5_000
SEARCHY = re.compile(r"\b(q|query|search|term|keywords?|text|terms)\b")
SPACES = str.maketrans("_-+", "   ")
SKIP_FIELDS = {"submit", "button", "image", "reset", "file", "password"}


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


def blocks_selector(root: str, loose: list[str] | None = None) -> str:
    """The page read: every block of the content area, and the containers of its text no block holds."""
    inner = [*BLOCKS, *(loose or [])]
    return ", ".join(f"{root} {b}" for b in inner) if root != "body" else ", ".join(inner)


SKIP_TAGS = {"a", "button", "label", "option", "script", "style", "noscript", "template", "svg", "title"}
STABLE_CLASS = re.compile(r"[a-z][a-z_-]{1,30}")  # generated class names (css-1x2y3z, sc-AbCd) are left out
MAX_LOOSE = 20


def loose_text(doc: Any, root: str, *, ids: bool = True) -> list[str]:
    """Selectors for the content text no block holds: TMDB's facts line (``<div class="facts"><span
    class="runtime">2h 16m</span>``), stat bars, badges. Each is the outermost element around such text that
    holds no block and sits in none, named by its tag and its stable classes (or its id), and kept only when
    it matches nothing else that would repeat a block's text. At most MAX_LOOSE of them. ``ids``: False on a
    signed-in page, where an element's id can be a person's name."""
    top = doc.css_first(root)
    if top is None:
        return []
    blocks = set(BLOCKS)
    holding: set[int] = set()  # elements with a block inside them, found in one walk up from each block
    for block in top.css(", ".join(BLOCKS)):
        node = block.parent
        while node is not None and node.mem_id not in holding:
            holding.add(node.mem_id)
            node = node.parent

    def in_block(node: Any) -> bool:
        node = node.parent
        while node is not None and node.mem_id != top.mem_id:
            if node.tag in blocks:
                return True
            node = node.parent
        return False

    def holds_block(node: Any) -> bool:
        return node.mem_id in holding

    def name(node: Any) -> str | None:
        ident = (node.attributes.get("id") or "").strip()
        if ids and ident and STABLE_CLASS.fullmatch(ident):
            return f"{node.tag}#{ident}"
        classes = [c for c in (node.attributes.get("class") or "").split() if STABLE_CLASS.fullmatch(c)]
        return f"{node.tag}." + ".".join(classes[:2]) if classes else None

    out: list[str] = []
    for node in top.traverse():
        if node.tag in blocks or node.tag in SKIP_TAGS or node.mem_id == top.mem_id:
            continue
        if len((node.text(deep=False) or "").strip()) < 2 or in_block(node):
            continue
        outer = node  # the outermost element around this text that holds no block
        while (
            outer.parent is not None
            and outer.parent.mem_id != top.mem_id
            and outer.parent.tag not in ("body", "html")
            and not holds_block(outer.parent)
        ):
            outer = outer.parent
        selector = name(outer) or name(node)
        if selector is None or selector in out:
            continue
        matched = top.css(selector)
        if any(m.tag in blocks or in_block(m) or holds_block(m) for m in matched):
            continue
        out.append(selector)
        if len(out) >= MAX_LOOSE:
            break
    return out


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
        templated, found = template_address(href, {name: value}, loose=True)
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


def _as_address(page_url: str, site: str, value: str) -> str | None:
    """A value that is itself a path on the site ("library/http.html", "/wiki/Lua"): its address, relative
    to the page, when it stays on the same site."""
    looks_like_path = "/" in value.strip("/") or value.startswith("/")
    if not looks_like_path or re.search(r"\s", value):
        return None
    href = urljoin(page_url, value).split("#")[0]
    parts = urlsplit(href)
    if parts.scheme not in ("http", "https") or registrable(parts.hostname or "") != site:
        return None
    return href


def _form_address(doc: Any, page_url: str, site: str, value: str) -> str | None:
    """The address a plain search form on the page opens with ``value`` in its one text field: a GET form
    on the same site whose other fields are hidden values, choices and ticked boxes (sent as they are)."""
    for form in doc.css("form"):
        if (form.attributes.get("method") or "get").strip().lower() != "get":
            continue
        action = urljoin(page_url, form.attributes.get("action") or page_url).split("#")[0]
        if registrable(urlsplit(action).hostname or "") != site:
            continue
        pairs: list[tuple[str, str | None]] = []
        for el in form.css("input, select, textarea"):
            name = el.attributes.get("name")
            kind = (el.attributes.get("type") or "text").strip().lower() if el.tag == "input" else el.tag
            if not name or kind in SKIP_FIELDS or el.attributes.get("disabled") is not None:
                continue
            if kind in ("checkbox", "radio") and el.attributes.get("checked") is None:
                continue
            if kind in ("text", "search", "textarea"):
                pairs.append((name, None))
            elif kind == "select":
                chosen = el.css_first("option[selected]") or el.css_first("option")
                if chosen is not None:
                    pairs.append((name, chosen.attributes.get("value") or (chosen.text() or "").strip()))
            else:
                pairs.append((name, el.attributes.get("value") or ""))
        if sum(v is None for _, v in pairs) != 1:
            continue
        query = urlencode([(n, value if v is None else v) for n, v in pairs])
        return f"{action.split('?')[0]}?{query}"
    return None


def _shows(text: str, value: str) -> bool:
    t, v = text.casefold(), value.casefold()
    return v in t or v in t.translate(SPACES)


def _card_url(templated: str, inputs: dict[str, str]) -> tuple[str, dict[str, str]]:
    """A ``template_address`` URL as a card request's url and query, its placeholders as ``params``. A
    path value that spans segments ("library/http.html") goes in as it is: encoding its slashes would
    make it one segment."""
    parts = urlsplit(templated)

    def path_param(m: re.Match[str]) -> str:
        name = m.group(1)
        spans = "/" in inputs.get(name, "").strip("/")
        return "{{params." + name + ("}}" if spans else " | urlencode}}")

    path = re.sub(r"\{\{(\w+)\}\}", path_param, unquote(parts.path))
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
    card_url, query = _card_url(url, inputs)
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


async def _fetch(url: str, *, text: bool = False) -> tuple[str, str] | None:
    """The page's final address and HTML (``text``: or its plain text), or None."""
    import httpx

    try:
        headers = {"user-agent": SPIDER_USER_AGENT}
        async with httpx.AsyncClient(timeout=15, follow_redirects=True, headers=headers) as c:
            page = await c.get(url)
    except httpx.HTTPError:
        return None
    kind = page.headers.get("content-type", "")
    if page.status_code != 200 or not ("html" in kind or (text and kind.startswith("text/plain"))):
        return None
    return str(page.url), page.text


LINES = r"(?m)^[ \t]*(\S[^\r\n]*?)[ \t]*\r?$"  # each non-blank line of a plain-text page, trimmed


def build_text(action: str, url: str, inputs: dict[str, str], description: str) -> dict[str, Any]:
    """A read of a plain-text page (a licence, a README, a changelog): its non-blank lines, in order."""
    out = build(action, url, inputs, "p", description)
    step = out["steps"][0]
    step["request"]["headers"] = {"accept": "text/plain"}
    step["expect"]["content_type"] = "text"
    step["extract"]["items"] = {"from": "body", "type": "regex", "expr": LINES}
    out["output"] = {"from": "steps.page.items", "limit": MAX_ITEMS}
    return out


async def _text_door(
    site: str,
    url: str,
    body: str,
    action: str,
    task: str,
    inputs: dict[str, str],
    card: Any,
    ex: Any,
    user: str,
) -> FrontDoor | None:
    """A plain-text page: every input in its address (or a value only shown in it), read line by line."""
    text = " ".join(body.split())
    if len(text) < MIN_TEXT:
        return None
    templated, found = template_address(url, inputs, loose=True)
    kept = {n: v for n, v in inputs.items() if n in found}
    if any(n not in found and not _shows(text, v) for n, v in inputs.items()):
        return None
    name = urlsplit(url).path.rsplit("/", 1)[-1] or url
    built = build_text(
        action, templated, kept, f'{task.rstrip(".")}. Reads the text file "{name}", line by line.'
    )
    why = await _prove(with_action(card, site, url, built), action, kept, ex, user)
    if why:
        return None
    return FrontDoor(action=built, reasons=[f"the page is plain text: read line by line ({url})"])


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
    signed_in: SignedIn | None = None,
) -> FrontDoor | None:
    """A proven css read of the task's page when its content is in the HTML, or None (try the next way).
    ``signed_in``: the page is behind this sign-in."""
    from selectolax.lexbor import LexborHTMLParser

    note = step or (lambda line: None)
    fetch = signed_in.fetch if signed_in is not None else _fetch
    fetched = await (signed_in.fetch(start_url) if signed_in is not None else _fetch(start_url, text=True))
    if fetched is None:
        return None
    url, html = fetched
    if signed_in is not None and await signed_in.is_login(url, html):
        return None
    if signed_in is None and html.lstrip()[:1] != "<" and "<html" not in html[:2000].casefold():
        door = await _text_door(site, url, html, action, task, inputs, card, executor, user)
        if door is not None:
            note(f"mapped {action} as a read of the text file {urlsplit(url).path}")
        return door
    doc = LexborHTMLParser(html)
    links_doc = LexborHTMLParser(html)  # content_root strips the document; links are read from a copy
    root = content_root(doc)
    if root is None:
        return None
    selector, text = root
    templated, found = template_address(url, inputs, loose=True)
    for name, value in inputs.items():  # one a link or a form on the page carries: that page is the action's
        if name in found:
            continue
        shown = _shows(text, value)
        # A link that carries it under its own name (?page=3 for page) wins over the value merely being shown
        # on the page (a pager's "3"); an unnamed one, or the page's search form, only when the page doesn't
        # show it (or the input is a search term: searching is what the form is for).
        href = _carried_by_link(links_doc, url, site, name, value, named=True)
        if href is None and not shown:
            href = _carried_by_link(links_doc, url, site, name, value, named=False)
        if href is None and not shown:
            href = _as_address(url, site, value)
        searched = None
        if href is None and (not shown or SEARCHY.search(name.replace("_", " ").casefold())):
            searched = href = _form_address(links_doc, url, site, value)
        if href is None:
            continue
        again = await fetch(href)
        if again is None:
            return None
        # A search that jumps straight to one match (Wikipedia's exact title) is still a search: the action
        # opens the form's address, wherever the site then sends it.
        url, html = (searched, again[1]) if searched else again
        doc, links_doc = LexborHTMLParser(html), LexborHTMLParser(html)
        root = content_root(doc)
        if root is None:
            return None
        selector, text = root
        templated, found = template_address(url, inputs, loose=True)
        if searched and not _shows(text, value):
            note(f"the page's search form didn't show {value!r} in what it returned")
            return None
        break
    kept: dict[str, str] = {}
    for name, value in inputs.items():
        if name in found:
            kept[name] = value
        elif _shows(text, value) and not SEARCHY.search(name.replace("_", " ").casefold()):
            note(
                f"{name} = {value!r} is shown on the page, not sent to the site: the action returns the page"
            )
        else:
            return None  # an input the page doesn't take this way: a search box, a form, a script
    if signed_in is not None and has_key(url, inputs):
        note("the page's address holds a session key: it would only work for this sign-in")
        return None
    loose = loose_text(LexborHTMLParser(html), selector, ids=signed_in is None)
    if signed_in is None:
        about = _describe(task, links_doc, url)
    else:  # what a signed-in page says is the user's own: none of it goes in the shared card
        about = (
            f"{task.rstrip('.')}. Reads the page's headings, paragraphs, list items and table rows, in order."
        )
    built = build(action, templated, kept, blocks_selector(selector, loose), about)
    if signed_in is not None:
        built["auth_provider"] = signed_in.provider["id"]
    trial = with_action(card, site, url, built)
    if signed_in is not None:
        trial = signed_in.add_to(trial)
    why = await _prove(trial, action, kept, executor, user)
    if why:
        note(f"reading the page with css didn't hold up ({why})")
        return None
    missing = await signed_in.shown_in_html(url, selector, html) if signed_in is not None else None
    if missing:
        note(f"the page's HTML isn't all it shows ({missing})")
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
    texts = [str(r.get("text") or "") if isinstance(r, dict) else str(r) for r in data]
    if sum(len(t) for t in texts) < MIN_TEXT:
        return "its rows hold too little text"
    return None
