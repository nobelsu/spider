"""Pacing (run/pacing.py): requests to one site are spaced out, and push-back widens the space."""

from __future__ import annotations

import pytest

from spider.run import executor
from spider.run.pacing import MAX_GAP_S, MAX_HOLD_S, Pacer
from spider.run.tiers.http import TransportTimeout

HN = "https://news.ycombinator.com/"


class Clock:
    def __init__(self) -> None:
        self.t = 100.0

    def __call__(self) -> float:
        return self.t


def test_requests_to_one_site_take_turns_and_other_sites_dont_wait() -> None:
    pacer = Pacer(0.5, Clock())
    assert pacer.claim(HN) == 0
    assert pacer.claim(HN + "item?id=1") == pytest.approx(0.5)
    assert pacer.claim("https://www.news.ycombinator.com/newest") == pytest.approx(1.0)  # www: same site
    assert pacer.claim("https://openlibrary.org/") == 0
    pacer.report("http://127.0.0.1:8000/", 429, retry_after="60")
    assert pacer.delay("http://127.0.0.1:8000/x") == 0  # this machine's sites aren't paced


def test_pushback_widens_the_gap_and_holds_then_fine_answers_narrow_it() -> None:
    """Hacker News answered "Sorry." to a map that loaded hundreds of its pages in a few minutes."""
    clock = Clock()
    pacer = Pacer(0.5, clock)
    pacer.claim(HN)
    pacer.report(HN, 429, retry_after="30")
    assert pacer.delay(HN) == pytest.approx(30)
    clock.t += 30
    pacer.report(HN, 200, blocked=True)  # a bot-block page: no hold (a stronger tier may retry at once)...
    assert pacer.delay(HN) == pytest.approx(0)
    assert pacer.claim(HN) == 0 and pacer.claim(HN) == pytest.approx(4)  # ...but the gap doubled from 2
    for _ in range(20):
        pacer.report(HN, 503)
    assert pacer.delay(HN) <= MAX_HOLD_S and pacer._site(HN).gap == MAX_GAP_S
    for _ in range(100):
        pacer.report(HN, 200)
    assert pacer._site(HN).gap == pytest.approx(0.5)


async def test_a_site_held_past_the_time_left_fails_without_sending(monkeypatch: pytest.MonkeyPatch) -> None:
    pacer = Pacer(0.0)
    pacer.report(HN, 429, retry_after="60")
    monkeypatch.setattr(executor, "PACER", pacer)

    class Built:
        url = HN + "item?id=1"

    class Never:
        async def send(self, built: object, timeout_s: float) -> object:
            raise AssertionError("sent while the site was held")

    with pytest.raises(TransportTimeout, match="pushed back"):
        await executor.paced_send(Never(), Built(), 30, None)  # type: ignore[arg-type]


def test_being_sent_to_a_bot_check_holds_the_site() -> None:
    """Open Library redirected its pages to /verify_human (a 200), then refused every connection."""
    clock = Clock()
    pacer = Pacer(0.5, clock)
    pacer.report("https://openlibrary.org/verify_human?next=/lists", 200)
    assert pacer.delay("https://openlibrary.org/search.json") == pytest.approx(2)
    assert pacer._site("https://openlibrary.org/").gap == 2
    pacer.report("https://openlibrary.org/books/challenger-deep", 200)  # a title, not a check
    assert pacer._site("https://openlibrary.org/").gap < 2
