"""The four WebArena sites: where they are, and a signed-in session for each.

Every site needs its own host name. spider keeps one card and one sign-in per registrable domain, so
shop.wa.test and admin.wa.test would be one site (wa.test) to it; wa-shop.test and wa-admin.test are two.

The accounts are WebArena's published sandbox ones, read from its checkout when a run starts and never written
here. Sessions are kept in git-ignored harness/work/ and their values are never printed.
"""

from __future__ import annotations

import ast
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit


@dataclass(frozen=True)
class Site:
    name: str
    base: str
    about: str  # what the agent is told the site is
    check: str  # a page only a signed-in user gets
    keyword: str  # text that page holds when signed in ("": staying on the page is enough)
    # What `bench.py --mode map` asks spider to explore: the site's main areas, written from what the site is,
    # not from the tasks.
    areas: tuple[str, ...]

    @property
    def placeholder(self) -> str:
        return f"__{self.name.upper()}__"

    @property
    def host(self) -> str:
        return (urlsplit(self.base).hostname or "").lower()


SITES = {
    s.name: s
    for s in (
        Site(
            "shopping",
            "http://wa-shop.test",
            "an online shop (Magento), signed in as a customer",
            "/wishlist/",
            "",
            (
                "search products and read a product's details",
                "read a product's customer reviews",
                "list my orders and read one order's details",
                "browse a category's products with prices",
            ),
        ),
        Site(
            "shopping_admin",
            "http://wa-admin.test/admin",
            "an online shop's admin panel (Magento), signed in as its administrator",
            "/dashboard",
            "Dashboard",
            (
                "list and search orders",
                "list and search customers and product reviews",
                "read the sales, products and search terms reports",
                "list and search products in the catalog",
            ),
        ),
        Site(
            "gitlab",
            "http://wa-gitlab.test",
            "a GitLab server, signed in as one of its users",
            "/-/profile",
            "",
            (
                "search projects and read a project's details",
                "list a project's commits and contributors",
                "list a project's issues and merge requests",
                "list my own projects, issues and merge requests",
            ),
        ),
        Site(
            "reddit",
            "http://wa-forum.test",
            "a Reddit-like forum (Postmill), signed in as one of its users",
            "/user/{username}/account",
            "Delete",
            (
                "list a forum's submissions, by newest and by top",
                "read a submission with its comments",
                "read a user's submissions and comments",
                "list and search forums",
            ),
        ),
    )
}


def accounts(webarena: Path) -> dict[str, dict[str, str]]:
    """ACCOUNTS from WebArena's browser_env/env_config.py, read without running it."""
    tree = ast.parse((webarena / "browser_env" / "env_config.py").read_text())
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "ACCOUNTS":
            return ast.literal_eval(node.value)
    raise SystemExit("no ACCOUNTS in WebArena's env_config.py")


def provider(host: str) -> tuple[str, str]:
    """The (domain, provider) spider stores a sign-in for this host under."""
    from spider.jobs.map import provider_for
    from spider.mappers.flowmap.infer.actions import registrable

    domain = registrable(host)
    return domain, provider_for(domain)


class Session:
    """A signed-in session for one site: a Playwright storage state file, made again when it has expired."""

    def __init__(self, site: Site, account: dict[str, str], folder: Path) -> None:
        self.site, self.account = site, account
        folder.mkdir(parents=True, exist_ok=True)
        self.path = folder / f"{site.name}.state.json"

    def cookies(self) -> dict[str, str]:
        state = json.loads(self.path.read_text())
        host = self.site.host
        return {c["name"]: c["value"] for c in state["cookies"] if host.endswith(c["domain"].lstrip("."))}

    def for_gateway(self) -> str:
        """DEV_SESSION_COOKIES for a gateway: this site's session, for every user."""
        domain, name = provider(self.site.host)
        return json.dumps({domain: {name: self.cookies()}})

    async def alive(self) -> bool:
        import httpx

        if not self.path.exists():
            return False
        url = self.site.base + self.site.check.format(**self.account)
        async with httpx.AsyncClient(cookies=self.cookies(), follow_redirects=True, timeout=60) as http:
            r = await http.get(url)
        if r.status_code != 200:
            return False
        if self.site.keyword:
            return self.site.keyword in r.text
        return urlsplit(str(r.url)).path.rstrip("/") == urlsplit(url).path.rstrip("/")

    async def ensure(self) -> bool:
        """Sign in if needed. True when the session is a new one."""
        if await self.alive():
            return False
        await self._sign_in()
        if not await self.alive():
            raise SystemExit(f"signing in to {self.site.name} at {self.site.base} didn't work")
        return True

    async def _sign_in(self) -> None:
        from playwright.async_api import async_playwright

        base, who, word = self.site.base, self.account["username"], self.account["password"]
        async with async_playwright() as pw:
            browser = await pw.chromium.launch()
            try:
                context = await browser.new_context()
                page = await context.new_page()
                if self.site.name == "shopping":
                    await page.goto(f"{base}/customer/account/login/")
                    fields = page.get_by_label("Email", exact=True), page.get_by_label("Password", exact=True)
                    button = page.get_by_role("button", name="Sign In")
                elif self.site.name == "shopping_admin":
                    await page.goto(base)
                    fields = page.get_by_placeholder("user name"), page.get_by_placeholder("password")
                    button = page.get_by_role("button", name="Sign in")
                elif self.site.name == "gitlab":
                    await page.goto(f"{base}/users/sign_in")
                    fields = page.get_by_test_id("username-field"), page.get_by_test_id("password-field")
                    button = page.get_by_test_id("sign-in-button")
                else:
                    await page.goto(f"{base}/login")
                    fields = page.get_by_label("Username"), page.get_by_label("Password")
                    button = page.get_by_role("button", name="Log in")
                await fields[0].fill(who)
                await fields[1].fill(word)
                login = page.url
                await button.first.click()
                try:
                    await page.wait_for_url(lambda u: u != login, timeout=60_000)
                except Exception as e:  # the admin signs in on the same address; alive() decides
                    print(
                        f"  {self.site.name}: still on the sign-in address ({type(e).__name__})", flush=True
                    )
                await page.wait_for_load_state("load")
                self.path.touch(mode=0o600)
                await context.storage_state(path=self.path)
            finally:
                await browser.close()


def with_bases(overrides: list[str]) -> dict[str, Site]:
    """SITES, with "name=http://host" overrides (another machine, or a stand-in)."""
    out = dict(SITES)
    for text in overrides:
        name, _, base = text.partition("=")
        if name not in out or not re.match(r"https?://", base):
            raise SystemExit(f"--base takes name=http://host, for one of {', '.join(SITES)}")
        out[name] = Site(**{**_fields(out[name]), "base": base.rstrip("/")})
    return out


def _fields(site: Site) -> dict[str, Any]:
    return {k: getattr(site, k) for k in site.__dataclass_fields__}
