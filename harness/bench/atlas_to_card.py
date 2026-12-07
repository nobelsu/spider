"""Turn an Atlas site map into a spider card: the benchmark's "spider mapped from Atlas" arm.

An Atlas map (maps/<site>/vN.json) describes a site's page types: an address pattern with slots
(/catalogue/{p}/index.html), CSS selectors for the page's single fields, lists and key-value tables, and
its GET forms (a search box). Each becomes a spider read action: a GET of that address with the slots as
params, its results read with CSS. Only Atlas's output (JSON) is read; none of its code is used.

What it can't carry: a page whose lists the page's scripts fill in (Atlas reads the finished page in a
browser; spider replays the HTTP request), POST forms (Atlas never submits them), and per-field selectors
inside a list item (spider's css extract gives each item's text, link and card). The benchmark agent can
still map those with request_map.

  python harness/bench/atlas_to_card.py <atlas map.json> -o card.json
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlsplit

SLOT = re.compile(r"\{(\w+)\}")


def _name(text: str) -> str:
    out = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return out if out and out[0].isalpha() else f"page_{out}"


def _selector(template: dict[str, Any]) -> tuple[str, str] | None:
    """The CSS for a page's results, and what they are: its single fields, its key-value rows and its most
    reliable list (Atlas's stability and how often it was seen), together. ``verify`` then keeps the parts
    that match the page the server sends."""
    fields = [
        f["selector"] for f in template.get("fields") or [] if f.get("selector") and not f.get("optional")
    ]
    kv_rows = [f"{kv['selector']} tr" for kv in template.get("kv") or [] if kv.get("selector")]

    def reliable(lst: dict[str, Any]) -> tuple[float, float, int]:
        seen, _, total = str(lst.get("seen") or "0/1").partition("/")
        share = int(seen) / max(1, int(total)) if seen.isdigit() and total.isdigit() else 0.0
        return float(lst.get("stability") or 0), share, len(lst.get("fields") or [])

    lists = [lst for lst in template.get("lists") or [] if not lst.get("optional")]
    best = max(lists, key=reliable) if lists else None
    parts = fields + kv_rows + ([best["item_selector"]] if best else [])
    if not parts:
        return None
    what = (
        (best.get("description") or best.get("name") or "items").rstrip(".") if best else "the page's details"
    )
    return ", ".join(dict.fromkeys(parts)), what


def _example(template: dict[str, Any], pattern: str, slots: list[str]) -> dict[str, str] | None:
    """Slot values from one of the template's example addresses."""
    rx = "^" + re.escape(pattern).replace(r"\{", "{").replace(r"\}", "}") + r"(\?.*)?$"
    rx = SLOT.sub(lambda m: f"(?P<{m.group(1)}>[^/]+)", rx)
    for url in template.get("examples") or []:
        m = re.match(rx, urlsplit(url).path)
        if m:
            return {s: m.group(s) for s in slots}
    return None


def _action(
    name: str,
    description: str,
    url: str,
    params: dict[str, Any],
    query: dict[str, str],
    css: str,
    example: dict[str, Any],
) -> dict[str, Any]:
    request: dict[str, Any] = {"method": "GET", "url": url}
    if query:
        request["query"] = query
    return {
        "name": name,
        "description": description,
        "kind": "read",
        "spends": False,
        "idempotent": True,
        "requires_confirmation": False,
        "params": params,
        "steps": [
            {
                "id": "page",
                "request": request,
                "expect": {"status": [200], "content_type": "html", "paths": []},
                "extract": {"items": {"from": "body", "type": "css", "expr": css}},
            }
        ],
        "output": {
            "from": "steps.page.items",
            "fields": {"text": "$.text", "link": "$.href", "card": "$.card"},
        },
        "examples": [{"params": example, "min_items": 1}],
        "tier": "http",
    }


def translate(atlas_map: dict[str, Any]) -> dict[str, Any]:
    base = atlas_map["base_url"].rstrip("/")
    domain = (urlsplit(base).hostname or "").removeprefix("www.")
    templates = {t["id"]: t for t in atlas_map.get("templates") or []}
    actions: list[dict[str, Any]] = []
    seen: set[str] = set()

    def add(action: dict[str, Any]) -> None:
        name, n = action["name"], 2
        while action["name"] in seen:
            action["name"] = f"{name}_{n}"
            n += 1
        seen.add(action["name"])
        actions.append(action)

    for t in templates.values():
        found = _selector(t)
        if found is None:
            continue
        css, what = found
        meanings = {p.get("slot"): p.get("meaning") for p in t.get("url_params") or []}
        for pattern in t.get("patterns") or []:
            slots = list(dict.fromkeys(SLOT.findall(pattern)))
            example = _example(t, pattern, slots)
            if example is None:
                continue
            url = "{{base_url}}" + SLOT.sub(lambda m: "{{params." + m.group(1) + " | urlencode}}", pattern)
            params = {
                s: {
                    "type": "string",
                    "required": True,
                    "description": meanings.get(s) or s,
                    "example": example[s],
                }
                for s in slots
            }
            purpose = (t.get("purpose") or t.get("name") or "a page").rstrip(".")
            add(
                _action(
                    f"get_{_name(t.get('name') or t['id'])}",
                    f"{purpose}. Returns {what}.",
                    url,
                    params,
                    {},
                    css,
                    example,
                )
            )

    for sa in atlas_map.get("site_actions") or []:
        if sa.get("kind") != "form" or not sa.get("params"):
            continue
        landing = urljoin(sa.get("source_page") or base + "/", sa.get("form_action") or "")
        path = urlsplit(landing).path
        target = next(
            (t for t in templates.values() if any(re.match(rx, path) for rx in t.get("regexes") or [])), None
        )
        found = _selector(target) if target else None
        if found is None:
            continue
        css, what = found
        params = {
            p["name"]: {
                "type": "string",
                "required": True,
                "description": p.get("description") or p["name"],
                "example": "python",
            }
            for p in sa["params"]
        }
        query = {p["name"]: "{{params." + p["name"] + "}}" for p in sa["params"]}
        url = "{{base_url}}" + path
        add(
            _action(
                _name(sa["name"]),
                f"{sa.get('description') or 'Search the site'}. Returns {what}.",
                url,
                params,
                query,
                css,
                {k: v["example"] for k, v in params.items()},
            )
        )

    return {
        "schema_version": "0.4",
        "domain": domain,
        "tool_prefix": _name(domain.split(".")[0]),
        "base_url": base,
        "blocked_signals": [],
        "changed_signals": [],
        "provenance": {
            "mapped_at": atlas_map.get("created_at") or "",
            "source": f"atlas map {domain} v{atlas_map.get('version', '?')}",
            "mapper_version": "atlas-to-card-0.1",
        },
        "connect_providers": [],
        "defaults": {"tier": "http"},
        "actions": actions,
    }


def verify(card: dict[str, Any]) -> dict[str, Any]:
    """Keep the selectors that match each action's example page as the server sends it (Atlas reads the page
    as its browser renders it, so some of its selectors find nothing in the HTML); drop actions with none."""
    import httpx

    from spider.run.request.extract import css_items

    kept = []
    with httpx.Client(follow_redirects=True, timeout=20, headers={"user-agent": "Mozilla/5.0"}) as http:
        for action in card["actions"]:
            step = action["steps"][0]
            url = step["request"]["url"].replace("{{base_url}}", card["base_url"])
            for name, spec in action["params"].items():
                url = re.sub(r"\{\{params\." + name + r"[^}]*\}\}", str(spec["example"]), url)
            query = {k: action["params"][k]["example"] for k in step["request"].get("query", {})}
            try:
                html = http.get(url, params=query).text
            except httpx.HTTPError:
                continue
            parts = [p.strip() for p in step["extract"]["items"]["expr"].split(",")]
            good = [p for p in parts if css_items(html, p)]
            if good:
                step["extract"]["items"]["expr"] = ", ".join(good)
                kept.append(action)
    return dict(card, actions=kept)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("map", type=Path)
    p.add_argument("-o", "--out", type=Path, required=True)
    p.add_argument("--no-verify", action="store_true", help="skip checking selectors against the live pages")
    args = p.parse_args()
    card = translate(json.loads(args.map.read_text()))
    if not args.no_verify:
        card = verify(card)
    args.out.write_text(json.dumps(card, indent=1, ensure_ascii=False) + "\n")
    print(f"{card['domain']}: {len(card['actions'])} actions -> {args.out}")


if __name__ == "__main__":
    main()
