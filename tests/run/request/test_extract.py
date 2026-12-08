"""CSS extracts (CARD_SPEC "Extraction", ``css``): results read from a page rendered on the server."""

from __future__ import annotations

import copy
from typing import Any

from spider.card import validate_card
from spider.run.request.extract import css_items, html_selector

PAGE = """<div class="hit"><h3><a href="/book/b1">The  Quiet
  Harbour</a></h3></div><div class="hit"><h3>No link</h3></div>"""


def test_each_match_is_its_text_and_link() -> None:
    assert css_items(PAGE, ".hit h3") == [
        {"text": "The Quiet Harbour", "href": "/book/b1", "card": "The Quiet Harbour"},
        {"text": "No link", "href": None, "card": "No link"},
    ]
    assert css_items(PAGE, ".hit a") == [
        {"text": "The Quiet Harbour", "href": "/book/b1", "card": "The Quiet Harbour"}
    ]
    assert css_items(PAGE, ".nothing") == []


def test_an_element_with_no_text_gives_its_aria_label() -> None:
    """Google Flights' result rows are empty divs: the whole flight is in their aria-label."""
    page = '<div class="row" aria-label="From 15 British pounds. Nonstop flight with Ryanair UK."></div>'
    assert [(i["text"], i["href"]) for i in css_items(page, ".row")] == [
        ("From 15 British pounds. Nonstop flight with Ryanair UK.", None)
    ]
    shown = '<div class="row" aria-label="label">Shown text</div>'
    assert css_items(shown, ".row")[0]["text"] == "Shown text"  # the text wins when there is some


def test_a_result_named_only_by_its_title_or_image_is_read() -> None:
    """TMDB's people and films are poster links with no text: the name is the link's title or the image's alt.
    The selector builder finds them by that name too."""
    page = (
        '<div class="card"><a class="result" href="/person/287" title="Brad Pitt"><img src="a.jpg"></a></div>'
        '<div class="card"><a class="result" href="/person/1"><img alt="Meryl Streep" src="b.jpg"></a></div>'
        '<div class="card"><a class="result" href="/person/2"><img alt="Tom Hanks" src="c.jpg"></a></div>'
    )
    assert [i["text"] for i in css_items(page, "a.result")] == ["Brad Pitt", "Meryl Streep", "Tom Hanks"]
    selector = html_selector(page, ["Brad Pitt", "Meryl Streep", "Tom Hanks"])
    assert selector is not None and len(css_items(page, selector)) == 3


def test_a_detail_in_a_labelled_row_is_read_with_its_label() -> None:
    """Hacker News's profile: "karma:" | "1234" rows. The selector built from the values covers the rows,
    so each item says what it is; a list whose first cell isn't a label (rank, title) keeps its cells."""
    profile = (
        "<table><tr><td>user:</td><td><a href='/user?id=gumby'>gumby</a></td></tr>"
        "<tr><td>created:</td><td>March 1, 2008</td></tr>"
        "<tr><td>karma:</td><td>12345</td></tr></table>"
    )
    selector = html_selector(profile, ["gumby", "March 1, 2008", "12345"])
    assert selector is not None
    texts = [i["text"] for i in css_items(profile, selector)]
    assert texts == ["user: gumby", "created: March 1, 2008", "karma: 12345"]
    listing = (
        "<table><tr><td>1.</td><td><a class='t' href='/a'>First story</a></td></tr>"
        "<tr><td>2.</td><td><a class='t' href='/b'>Second story</a></td></tr></table>"
    )
    selector = html_selector(listing, ["First story", "Second story"])
    assert [i["text"] for i in css_items(listing, selector or "")] == ["First story", "Second story"]


def test_a_fragment_of_table_rows_is_read() -> None:
    """Remote OK loads its results as bare <tr> rows with no table around them; a parser drops those, so
    nothing was found and a JSON file was taken for the results."""
    rows = "".join(
        f'<tr class="job"><td class="company position"><a class="preventLink" href="/j/{n}">{t}</a></td></tr>'
        for n, t in enumerate(["Data Engineer", "Senior Vue Developer", "Software Engineer"])
    )
    selector = "td.company.position a.preventLink"
    assert [i["text"] for i in css_items(rows, selector)] == [
        "Data Engineer",
        "Senior Vue Developer",
        "Software Engineer",
    ]
    built = html_selector(rows, ["Data Engineer", "Senior Vue Developer", "Software Engineer"])
    assert built is not None and len(css_items(rows, built)) == 3


def test_each_match_carries_its_whole_card() -> None:
    """TMDB's cast list: the name link is the result, the character sits beside it in the same card. The
    card is read too, so "who plays Neo" can be answered; the name stays clean for chaining."""
    page = "".join(
        f'<li class="person"><a class="name" href="/p/{n}">{name}</a><p class="role">{role}</p></li>'
        for n, (name, role) in enumerate([("Keanu Reeves", "Neo"), ("Laurence Fishburne", "Morpheus")])
    )
    items = css_items(f"<ul>{page}</ul>", "li.person a.name")
    assert [(i["text"], i["card"]) for i in items] == [
        ("Keanu Reeves", "Keanu Reeves Neo"),
        ("Laurence Fishburne", "Laurence Fishburne Morpheus"),
    ]


def test_css_extracts_are_checked(fixture_card: dict[str, Any]) -> None:
    card = copy.deepcopy(fixture_card)
    step = card["actions"][0]["steps"][0]
    step["extract"]["items"] = {"from": "body", "type": "css", "expr": ".hit h3"}
    assert validate_card(card).ok
    step["extract"]["items"] = {"from": "body", "type": "css", "expr": "div["}
    assert any("bad CSS selector" in e for e in validate_card(card).errors)
    step["extract"]["items"] = {"from": "headers", "type": "css", "expr": "h3"}
    assert any("css extract reads the body" in e for e in validate_card(card).errors)


def test_thousands_of_matches_take_a_moment_not_seconds() -> None:
    """A long article read row by row: finding each row's card is one walk up per match."""
    import time

    rows = "".join(f"<div><p>row {i}</p></div>" for i in range(3000))
    t0 = time.monotonic()
    items = css_items(f"<html><body><main><section>{rows}</section></main></body></html>", "main p")
    assert len(items) == 3000 and items[5]["card"] == "row 5"
    assert time.monotonic() - t0 < 2
