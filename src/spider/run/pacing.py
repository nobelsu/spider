"""Pacing: requests to one site are spaced out, and the space widens when the site pushes back.

Hacker News answered "Sorry." to a map that loaded hundreds of its pages in a few minutes, while a person
reading it was fine. So every request we make to a site (the mapper's browser loading pages, the executor
running an action) waits its turn: at least ``SITE_GAP_S`` after the previous one to that host.

Push-back doubles the gap (up to ``MAX_GAP_S``): a 429, a 503, a bot-block page, or being sent to a bot
check (Open Library's /verify_human, a captcha page). All but a block page also hold the site for its
Retry-After; a block page doesn't, so the executor can still retry it on a stronger tier at once. Each answer
that comes back fine narrows the gap again. One pacer per process, so map jobs and actions share it. Sites on
this machine (localhost, test sites) aren't paced: nobody there rate-limits us.
"""

from __future__ import annotations

import asyncio
import os
import re
import time
from dataclasses import dataclass
from urllib.parse import urlsplit

MAX_GAP_S = 10.0
MAX_HOLD_S = 120.0
PUSHBACK = frozenset({429, 503})


def base_gap() -> float:
    try:
        return max(0.0, float(os.environ.get("SITE_GAP_S", "0.5")))
    except ValueError:
        return 0.5


# A page whose address says it is a bot check (Open Library redirected to /verify_human with a 200).
BOT_CHECK = re.compile(
    r"captcha|verify[_-]?human|human[_-]?verification|are[_-]?you[_-]?(a[_-]?)?(robot|human)|"
    r"/(challenge|sorry|blocked)(/|$|\?)",
    re.IGNORECASE,
)


def bot_check(url: str) -> bool:
    parts = urlsplit(url)
    return bool(BOT_CHECK.search(parts.path + "?" + parts.query))


LOCAL = frozenset({"localhost", "127.0.0.1", "::1"})


def site_of(url: str) -> str:
    host = (urlsplit(url).hostname or "").lower()
    return host.removeprefix("www.")


def paced(url: str) -> bool:
    site = site_of(url)
    return bool(site) and site not in LOCAL and not site.endswith((".localhost", ".test"))


@dataclass
class _Site:
    gap: float
    next_at: float = 0.0


class Pacer:
    def __init__(self, gap_s: float | None = None, clock: object = None) -> None:
        self._gap = gap_s
        self._sites: dict[str, _Site] = {}
        self._now = clock or time.monotonic

    def _site(self, url: str) -> _Site:
        key = site_of(url)
        if key not in self._sites:
            self._sites[key] = _Site(self.gap_floor)
        return self._sites[key]

    @property
    def gap_floor(self) -> float:
        return base_gap() if self._gap is None else self._gap

    def delay(self, url: str) -> float:
        """How long a request to ``url`` would wait now."""
        if not paced(url):
            return 0.0
        return max(0.0, self._site(url).next_at - self._now())  # type: ignore[operator]

    def claim(self, url: str) -> float:
        """Take the next turn for ``url``'s site; returns how long to sleep before sending."""
        site, now = self._site(url), self._now()  # type: ignore[operator]
        start = max(now, site.next_at)
        site.next_at = start + site.gap
        return start - now

    async def wait(self, url: str) -> None:
        if not paced(url):
            return
        pause = self.claim(url)
        if pause > 0:
            await asyncio.sleep(pause)

    def report(self, url: str, status: int, retry_after: str | None = None, blocked: bool = False) -> None:
        """What the site answered: push-back widens its gap and holds it; a fine answer narrows the gap."""
        if not paced(url):
            return
        site, now = self._site(url), self._now()  # type: ignore[operator]
        checked = bot_check(url)  # sent to a bot check: as good as a 429, and retrying elsewhere won't help
        if status in PUSHBACK or blocked or checked:
            site.gap = min(MAX_GAP_S, max(site.gap * 2, 2.0))
        if status in PUSHBACK or checked:
            hold = _seconds(retry_after)
            site.next_at = max(site.next_at, now + min(MAX_HOLD_S, hold if hold is not None else site.gap))
        elif status < 400 and not blocked:  # (checked holds, so it never gets here)
            site.gap = max(self.gap_floor, site.gap * 0.8)


def _seconds(value: str | None) -> float | None:
    try:
        return float(value) if value is not None else None
    except ValueError:
        return None  # an HTTP date: fall back to the gap


PACER = Pacer()
