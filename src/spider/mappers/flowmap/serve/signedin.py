"""The page door behind a sign-in: what it needs on top of a public page's read (serve/pagedoor.py).

A signed-in page is the user's own, and the card made from it is shared with everyone, so:

- **fetching** goes through the executor with the requester's stored sign-in (its cookies, device identity and
  proxy), the way the mapped action will run, and only to addresses that read: a link that logs out, removes
  or votes acts on the user's account as soon as it's opened, so none is followed;
- **a sign-in page isn't the page**: one sent elsewhere, or with a password field and the same content for a
  signed-out visitor, is left to the recording agent, which stops the job for a sign-in;
- **no session key in the card**: some sites put one in their addresses (Magento's admin: ``/key/<hash>/``).
  The address asked for is kept, not the one the site sent it on to, and one that holds a key is refused;
- **nothing the page says goes in the card**: its headings can be the user's name or their order numbers. (The
  fixed values in its address are checked with every other new action's, card/privacy.py);
- **the content is really in the HTML**: signed-in apps often send their menus and an empty table that a
  script fills. The page is opened once in the browser, and what it shows there must be in the HTML too.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import parse_qsl, unquote, urlsplit

from spider.mappers.flowmap.infer.actions import registrable
from spider.mappers.flowmap.record.agent import settle
from spider.mappers.flowmap.record.browser import BrowserSetup, new_page
from spider.run.executor import Executor
from spider.run.tiers.http import HttpResponse

log = logging.getLogger(__name__)

# Address words that do something when opened. Whole words of the path and of the query's names (and the value
# of an action=... one), so a search for "delete" is still a search.
ACTS = re.compile(
    r"(?<![a-z])(log[-_]?out|sign[-_]?out|delete|destroy|remove|add|edit|update|save|cancel|reorder|clear|reset"
    r"|subscribe|unsubscribe|follow|unfollow|vote|upvote|downvote|like|unlike|star|unstar|join|leave|toggle"
    r"|buy|checkout|pay|confirm|approve|reject|accept|decline|invite|revoke|submit|send|create)(?![a-z])",
    re.I,
)
VERB_KEYS = {"action", "act", "do", "op", "cmd", "method", "_method"}
KEY = re.compile(r"[0-9a-f]{20,}|(?=[^\W_]*\d)(?=[^\W_]*[A-Za-z])[^\W_]{24,}", re.I)
SHOWN_SHARE = 0.8  # of the rendered page's lines, and of its table rows, that the HTML must hold

# The rendered page's text by line and by table row, without its menus.
READ_JS = """(selector) => {
  const root = document.querySelector(selector) || document.body;
  const lines = el => (el.innerText || "").split("\\n").map(s => s.trim()).filter(s => s.length > 1);
  const menus = new Set();
  for (const el of root.querySelectorAll("nav, header, footer, aside, [role=navigation], [role=menu]"))
    for (const line of lines(el)) menus.add(line);
  return {
    lines: lines(root).filter(line => !menus.has(line)).slice(0, 3000),
    rows: [...root.querySelectorAll("tr")].map(r => lines(r).join(" ")).filter(Boolean).slice(0, 1000),
  };
}"""


def acts(url: str) -> bool:
    """Opening this address may change something (or end the sign-in)."""
    parts = urlsplit(url)
    pairs = parse_qsl(parts.query, keep_blank_values=True)
    words = [unquote(parts.path), *(k for k, _ in pairs), *(v for k, v in pairs if k.lower() in VERB_KEYS)]
    return any(ACTS.search(w) for w in words)


def has_key(url: str, inputs: dict[str, str]) -> bool:
    """The address holds what looks like a session key, and it isn't one of the inputs."""
    parts = urlsplit(url)
    values = [*unquote(parts.path).split("/"), *(v for _, v in parse_qsl(parts.query))]
    return any(KEY.fullmatch(v) and v not in inputs.values() for v in values)


def _squash(text: str) -> str:
    return re.sub(r"\s+", "", text).casefold()


@dataclass
class SignedIn:
    """The requester's sign-in, for mapping a page behind it."""

    site: str
    user: str
    provider: dict[str, Any]  # the card's connect provider, or a placeholder while a new one is worked out
    executor: Executor
    setup: BrowserSetup

    def add_to(self, card: dict[str, Any]) -> dict[str, Any]:
        """``card`` with this sign-in's provider, when it has none under that id."""
        if any(p["id"] == self.provider["id"] for p in card["connect_providers"]):
            return card
        return {**card, "connect_providers": [*card["connect_providers"], self.provider]}

    async def fetch(self, url: str, *, signed_out: bool = False) -> tuple[str, str] | None:
        """The address asked for and the page's HTML, or None when it isn't a page there to read."""
        from spider.card import validate_card
        from spider.mappers.flowmap.serve.frontdoor import with_action
        from spider.mappers.flowmap.serve.pagedoor import build

        name = self.provider["id"]
        cookies = {} if signed_out else self.executor.sessions.get(self.user, self.site, name)
        if cookies is None or acts(url) or registrable(urlsplit(url).hostname or "") != self.site:
            return None
        check = {
            "method": "GET",
            "url": url,
            "headers": {"accept": "text/html"},
            "expect": {"status": [200], "content_type": "html"},
        }
        card = with_action(None, self.site, url, build("read_page", url, {}, "p", "Reads the page."))
        card["connect_providers"] = [{**self.provider, "session_check": check}]
        report = validate_card(card)
        if not report.ok or report.card is None:
            return None
        got = await self.executor.session_response(report.card, name, self.user, dict(cookies), tier="http")
        if not isinstance(got, HttpResponse) or got.status != 200:
            return None
        if "html" not in got.headers.get("content-type", ""):
            return None
        asked, final = urlsplit(url), urlsplit(got.final_url)
        if registrable(final.hostname or "") != self.site:
            return None
        if not final.path.rstrip("/").startswith(asked.path.rstrip("/")):
            return None  # sent to another page: a sign-in page, a dashboard
        return url, got.text

    async def is_login(self, url: str, html: str) -> bool:
        """It asks for a password, and a signed-out visitor gets the same page."""
        from selectolax.lexbor import LexborHTMLParser

        from spider.mappers.flowmap.serve.pagedoor import content_root

        doc = LexborHTMLParser(html)
        if doc.css_first("input[type=password]") is None:
            return False
        out = await self.fetch(url, signed_out=True)
        return out is not None and content_root(LexborHTMLParser(out[1])) == content_root(doc)

    async def shown_in_html(self, url: str, selector: str, html: str) -> str | None:
        """None when what the browser shows on this page is in its HTML; else what's missing."""
        from playwright.async_api import async_playwright
        from selectolax.lexbor import LexborHTMLParser

        try:
            async with async_playwright() as p:
                browser = await self.setup.launch(p)
                try:
                    page = await new_page(await browser.new_context())
                    await page.goto(url, timeout=30_000)
                    await settle(page)
                    shown = await page.evaluate(READ_JS, selector)
                finally:
                    await browser.close()
        except Exception as e:
            return f"the page couldn't be opened to compare ({type(e).__name__})"
        doc = LexborHTMLParser(html)
        for junk in doc.css("script, style, noscript, template"):
            junk.decompose()
        text = _squash(doc.body.text(separator=" ") if doc.body is not None else "")
        for kind in ("rows", "lines"):
            seen = shown[kind]
            held = sum(_squash(s) in text for s in seen)
            if seen and held < SHOWN_SHARE * len(seen):
                return f"a script writes much of it: {held} of its {len(seen)} {kind} are in the HTML"
        return None
