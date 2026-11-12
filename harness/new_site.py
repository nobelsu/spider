"""Draft a harness site file: Claude looks at the site and lists what a user could do there.

    uv run --extra llm python harness/new_site.py https://news.ycombinator.com/ --kind server-rendered

Writes harness/sites/<domain>.json (never over an existing one). Read it before using it: fix any check whose
`contains` won't really appear, and drop anything that needs a sign-in the harness doesn't have.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from run import load_anthropic_env  # noqa: E402

SNAPSHOT = """() => {
  const pick = (sel, n) => [...document.querySelectorAll(sel)].slice(0, n);
  const text = (e) => (e.innerText || e.getAttribute('aria-label') || e.value || '').trim().slice(0, 80);
  return {
    title: document.title,
    url: location.href,
    headings: pick('h1, h2, h3', 40).map(text).filter(Boolean),
    links: pick('a[href]', 150).map((a) => [text(a), a.href]).filter(([t]) => t),
    fields: pick('input, select, textarea', 40).map((e) => [e.tagName.toLowerCase(), e.type || '',
      e.name || '', e.placeholder || e.getAttribute('aria-label') || '']),
    buttons: pick('button, [role=button]', 40).map(text).filter(Boolean),
  };
}"""

TOOL = {
    "name": "site_file",
    "description": "The harness file for this site.",
    "input_schema": {
        "type": "object",
        "required": ["actions", "compound", "search"],
        "properties": {
            "actions": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["name", "task", "map_inputs", "checks"],
                    "properties": {
                        "name": {"type": "string", "description": "snake_case, e.g. search_stories"},
                        "task": {"type": "string", "description": "what it does and what each result shows"},
                        "url": {
                            "type": "string",
                            "description": "the page to start on, if not the home page",
                        },
                        "write": {"type": "boolean", "description": "true if it changes something"},
                        "map_inputs": {"type": "object", "description": "input name -> value used to map it"},
                        "checks": {
                            "type": "array",
                            "description": "two runs with other real inputs (one for a write)",
                            "items": {
                                "type": "object",
                                "required": ["inputs"],
                                "properties": {
                                    "inputs": {"type": "object"},
                                    "min_items": {"type": "integer"},
                                    "contains": {
                                        "type": "array",
                                        "items": {"type": "string"},
                                        "description": "words sure to appear in the results (often an input)",
                                    },
                                },
                            },
                        },
                    },
                },
            },
            "compound": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["task", "expect"],
                    "properties": {
                        "task": {"type": "string", "description": "a multi-step goal chaining actions"},
                        "expect": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "regexes a right answer matches (stable facts, not live values)",
                        },
                    },
                },
            },
            "search": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["query"],
                    "properties": {
                        "query": {"type": "string"},
                        "expect": {"type": ["string", "null"], "description": "action name, null for none"},
                    },
                },
            },
        },
    },
}

PROMPT = """This is a snapshot of {url} (a {kind} site):

{snapshot}

List every use case a person could want on this site that needs no sign-in, as actions: every search,
filter, sort, page of results, detail view and related list, and the writes (mark them write: true; they're
mapped with the send held back and never sent). Each action gets map_inputs and checks with other real
inputs. Then add 3 to 5 compound tasks that chain the actions (search, pick one, open its details), with
regexes for stable facts in a right answer. Then 8 to 12 search phrases a person might type, in varied
wording, each naming the action it should find; include 2 that no action fits (expect null).
Answer with site_file."""


async def snapshot(url: str) -> dict[str, Any]:
    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        browser = await p.chromium.launch(channel=os.environ.get("BROWSER_CHANNEL", "chrome"), headless=True)
        page = await browser.new_page(locale="en-US")
        await page.goto(url, wait_until="domcontentloaded")
        await page.wait_for_timeout(3000)
        snap = await page.evaluate(SNAPSHOT)
        await browser.close()
        return snap


async def draft(url: str, kind: str) -> dict[str, Any]:
    import anthropic

    snap = await snapshot(url)
    client = anthropic.AsyncAnthropic()
    async with client.messages.stream(
        model=os.environ.get("ANTHROPIC_MODEL") or "claude-opus-5-5",
        max_tokens=16_000,
        tools=[TOOL],
        tool_choice={"type": "auto"},  # forcing a tool isn't supported on every model
        messages=[{"role": "user", "content": PROMPT.format(url=url, kind=kind, snapshot=json.dumps(snap))}],
    ) as stream:
        reply = await stream.get_final_message()
    block = next((b for b in reply.content if b.type == "tool_use"), None)
    if block is None:
        sys.exit(f"Claude didn't answer with site_file: {reply.stop_reason}")
    return dict(block.input)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("url")
    parser.add_argument("--kind", default="general", help="e.g. server-rendered, json-app, hard")
    parser.add_argument("--env", type=Path, help="a .env to take ANTHROPIC_* from")
    args = parser.parse_args()
    load_anthropic_env(args.env)
    from spider.mappers.flowmap.infer.actions import registrable

    host = (urlsplit(args.url).hostname or "").removeprefix("www.")
    out = HERE / "sites" / f"{host}.json"
    if out.exists():
        sys.exit(f"{out} exists already")
    body = asyncio.run(draft(args.url, args.kind))
    site = {"site": registrable(host), "url": args.url, "kind": args.kind, **body}
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(site, indent=1, ensure_ascii=False) + "\n")
    n = len(site["actions"])
    print(f"wrote {out}: {n} actions, {len(site['compound'])} compound, {len(site['search'])} searches")


if __name__ == "__main__":
    main()
