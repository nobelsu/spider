"""WebArena's signed-in read tasks (suites/webarena_reads.json), done by two agents that differ only in tools.

  spider      find_actions, request_map (which waits here until the map is done) and run_action
  playwright  a plain browser: every tool of Playwright MCP, headless, with the same signed-in session

Both use the same model, prompt rules, 30 steps (WebArena's limit; one tool call is one step), cut on a tool
result and starting session, and both finish with an answer or abstain. Time isn't limited, only recorded.

spider's modes:
  map    explore each site's main areas (sites.py) and keep the cards. Run it on its own copy of the sites and
         reset them after: exploring leaves traces (Magento reports every search made).
  warm   the tasks on the cards `map` left. A task may still map what's missing; that's counted in its time.
  cold   the tasks from no cards, mapping as needed. Later tasks on a site reuse earlier tasks' maps.

  uv run --extra llm python harness/bench/webarena/bench.py --arm spider --mode warm --webarena <checkout> \
      --out harness/work/webarena/spider_warm.jsonl --env /Users/nobel/Code/htb/.env --max-usd 35

Rows hold answers, not grades: grade them with grade.py. Running again with the same --out carries on.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import shutil
import sys
import time
from collections.abc import Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[1])]
from run import WORK, gateway, load_anthropic_env, tools  # noqa: E402
from sites import Session, Site, accounts, with_bases  # noqa: E402
from spider_bench import ABSTAIN, FINISH, MODEL, Usage, request_map, rows_of  # noqa: E402

SUITE = HERE.parent / "suites" / "webarena_reads.json"
STEPS = 30
# Characters of a tool result an agent sees, in both arms. Above run_action's own 30k parts, so its "next
# part" note is never cut off.
MAX_RESULT = 40_000
TASK_LIMIT_S = 2400.0  # only stops a run that hangs
PLAYWRIGHT_MCP = "@playwright/mcp@0.0.86"

RULES = """Rules:
- Only report facts you read from the site in this task.
- The task only asks for information. Never change anything on the site: no orders, posts, forms that save, or
  settings.
- When you have the answer, call finish(answer) with only what was asked for, short and exact, in the site's
  own wording and format. If it asks for several things, give them all.
- If the site shows that what's asked doesn't exist or can't be done there, call finish with exactly "N/A".
- If you can't work it out, for example because a tool keeps failing, call abstain(reason). Don't guess."""

INTRO = {
    "spider": """You answer questions about a website. You reach it only through spider's tools, which run the
site's own actions (its searches, pages and data requests) without a browser.
- find_actions(query, site) finds the actions a site has. If none fits, call request_map(site, task, inputs)
  to have spider set it up (it waits until that is done), then find_actions again.
- run_action(site, action, params) runs one and returns its data.
You are already signed in.
""",
    "playwright": """You answer questions about a website, using a browser through its tools. The browser is
already signed in.
""",
}

Call = Callable[[str, dict[str, Any]], Awaitable[tuple[Any, str | None]]]


def cached(specs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [*specs, FINISH, {**ABSTAIN, "cache_control": {"type": "ephemeral"}}]


def spider_specs() -> list[dict[str, Any]]:
    from spider_bench import tool_specs

    return cached([s for s in tool_specs() if s["name"] not in ("finish", "abstain")])


def cut(content: Any) -> Any:
    """A tool result within MAX_RESULT characters: text, or a list of text and image blocks."""
    if isinstance(content, str):
        return content[:MAX_RESULT]
    left, out = MAX_RESULT, []
    for block in content:
        if block["type"] == "text":
            block = {**block, "text": block["text"][:left]}
            left -= len(block["text"])
            if not block["text"]:
                continue
        out.append(block)
    return out or "(empty)"


def prompt_of(task: dict[str, Any], site: Site) -> str:
    start = task["start_url"].replace(site.placeholder, site.base)
    return f"The site is {site.host}: {site.about}.\nStart page: {start}\n\nTask: {task['intent']}"


async def run_task(arm: str, call: Call, specs: list[Any], prompt: str, usage: Usage) -> dict[str, Any]:
    import anthropic

    system = [{"type": "text", "text": INTRO[arm] + RULES, "cache_control": {"type": "ephemeral"}}]
    messages: list[dict[str, Any]] = [{"role": "user", "content": prompt}]
    row: dict[str, Any] = {"status": "abstained", "answer": None, "error": None, "tool_calls": []}
    start, mark, steps = time.monotonic(), usage.mark(), 0
    map_s = map_usd = 0.0
    async with anthropic.AsyncAnthropic(max_retries=6) as client:
        while row["answer"] is None and row["error"] is None:
            reply = await client.messages.create(
                model=MODEL, max_tokens=4096, system=system, tools=specs, messages=messages
            )
            usage.add(reply)
            messages.append({"role": "assistant", "content": reply.content})
            uses = [b for b in reply.content if b.type == "tool_use"]
            if not uses:  # answered without calling finish
                text = " ".join(b.text for b in reply.content if b.type == "text")
                row["status"], row["answer"] = "answered", text
                break
            results = []
            for use in uses:
                args = dict(use.input)
                if use.name == "finish":
                    row["status"], row["answer"] = "answered", str(args.get("answer") or "")
                    break
                if use.name == "abstain":
                    row["error"] = str(args.get("reason") or "no reason given")
                    break
                if steps >= STEPS:
                    row["status"], row["error"] = "out_of_steps", f"used all {STEPS} steps"
                    break
                steps += 1
                t0, m0 = time.monotonic(), usage.mark()
                content, status = await call(use.name, args)
                if use.name == "request_map":
                    map_s += time.monotonic() - t0
                    map_usd += usage.since(m0)[1]
                row["tool_calls"].append(
                    {
                        "tool": use.name,
                        "args": args,
                        "status": status,
                        "s": round(time.monotonic() - start, 2),
                    }
                )
                results.append({"type": "tool_result", "tool_use_id": use.id, "content": cut(content)})
            messages.append({"role": "user", "content": results})
    calls, usd = usage.since(mark)
    row.update(
        steps=steps,
        wall_s=round(time.monotonic() - start, 3),
        map_s=round(map_s, 3),
        map_usd=round(map_usd, 6),
        maps=sum(c["tool"] == "request_map" for c in row["tool_calls"]),
        llm_calls=calls,
        usd_total=usd,
    )
    return row


# ---------- the arms: each yields (call, tool specs, usage) ----------


def spider_call(t: Any) -> Call:
    async def call(name: str, args: dict[str, Any]) -> tuple[Any, str | None]:
        if name == "request_map":
            out = await request_map(t, args)
        else:
            args = {k: v for k, v in args.items() if k != "confirmation_id"}  # never confirm a write
            out = await t.call(name, args)
        return json.dumps(out, ensure_ascii=False), out.get("status")

    return call


@asynccontextmanager
async def spider_arm(work: Path, session: Session, fresh: bool):
    env = {"MAP_ALLOW_LOCAL": "1", "DEV_SESSION_COOKIES": session.for_gateway()}
    async with gateway(work, fresh=fresh, extra=env) as (url, key), tools(url, key) as t:
        yield spider_call(t), spider_specs(), Usage(work / "usage.jsonl")


@asynccontextmanager
async def playwright_arm(work: Path, session: Session):
    """Playwright MCP on a browser of its own, so no task sees another's tabs or history."""
    from mcp import Client
    from mcp.client.stdio import StdioServerParameters, stdio_client

    out = work / "browser"
    out.mkdir(parents=True, exist_ok=True)
    flags = ["--headless", "--isolated", "--storage-state", str(session.path), "--output-dir", str(out)]
    server = StdioServerParameters(command="npx", args=["-y", PLAYWRIGHT_MCP, *flags], cwd=str(out))
    with (work / "playwright_mcp.log").open("a") as log:
        async with Client(stdio_client(server, errlog=log), cache=None) as client:
            listed = (await client.list_tools()).tools
            specs = [
                {"name": t.name, "description": t.description or "", "input_schema": t.input_schema}
                for t in listed
            ]

            async def call(name: str, args: dict[str, Any]) -> tuple[Any, str | None]:
                try:
                    result = await client.call_tool(name, args)
                except Exception as e:
                    return f"{name} failed: {type(e).__name__}: {str(e)[:300]}", "ERROR"
                blocks: list[dict[str, Any]] = []
                for b in result.content:
                    if b.type == "text":
                        blocks.append({"type": "text", "text": b.text})
                    elif b.type == "image":
                        source = {"type": "base64", "media_type": b.mime_type, "data": b.data}
                        blocks.append({"type": "image", "source": source})
                return blocks, "ERROR" if result.is_error else "OK"

            yield call, cached(specs), Usage(work / "usage.jsonl")


# ---------- a run ----------


class Run:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.sites = with_bases(args.base)
        self.accounts = accounts(args.webarena)
        self.out: Path = args.out
        self.out.parent.mkdir(parents=True, exist_ok=True)
        self.spent = sum(r.get("usd_total", 0.0) for r in rows_of(self.out))
        self.root = WORK / "webarena"

    def session(self, site: Site) -> Session:
        return Session(site, self.accounts[site.name], self.root / "sessions")

    def over_budget(self, site: Site) -> bool:
        if self.spent < self.args.max_usd:
            return False
        print(f"stopping {site.name}: ${self.spent:.2f} spent of ${self.args.max_usd:.2f}", flush=True)
        return True

    def save(self, row: dict[str, Any]) -> None:
        self.spent += row.get("usd_total", 0.0)
        with self.out.open("a") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(
            f"  {row['site']:<15}{str(row['task_id']):<6}{row['status']:<13}{row.get('wall_s', 0):7.1f}s "
            f"(map {row.get('map_s', 0):.0f}s) ${row.get('usd_total', 0):.3f}",
            flush=True,
        )

    async def map_site(self, site: Site) -> None:
        """--mode map: explore each area, one after the other, into the cards `warm` uses."""
        session = self.session(site)
        await session.ensure()
        done = {r["task_id"] for r in rows_of(self.out)}
        work = self.root / "spider" / "mapped" / site.name
        for n, area in enumerate(site.areas):
            if f"map {n + 1}" in done or self.over_budget(site):
                continue
            await session.ensure()
            async with spider_arm(work, session, fresh=not (work / "registry.db").exists()) as (
                call,
                _,
                usage,
            ):
                t0, mark = time.monotonic(), usage.mark()
                text, status = await call("request_map", {"site": site.base + "/", "task": area})
                calls, usd = usage.since(mark)
            row = {"task_id": f"map {n + 1}", "area": area, "status": status, "result": json.loads(text)}
            wall = round(time.monotonic() - t0, 3)
            row.update(arm="spider", mode="map", site=site.name, wall_s=wall, map_s=wall)
            row.update(usd_total=usd, llm_calls=calls)
            self.save(row)

    async def run_site(self, site: Site, tasks: list[dict[str, Any]]) -> None:
        arm, mode = self.args.arm, self.args.mode
        done = {r["task_id"] for r in rows_of(self.out)}
        started = any(r["site"] == site.name for r in rows_of(self.out))
        todo = [t for t in tasks if t["task_id"] not in done]
        session = self.session(site)
        work = self.root / arm / ("mapped" if mode == "warm" else mode) / site.name
        if arm == "spider" and mode == "warm" and not (work / "registry.db").exists():
            raise SystemExit(f"no cards for {site.name}: run --mode map first")
        fresh = arm == "spider" and mode == "cold" and not started
        if arm == "playwright" and not started and work.exists():
            shutil.rmtree(work)
        while todo and not self.over_budget(site):
            await session.ensure()
            if arm == "playwright":
                async with playwright_arm(work, session) as parts:
                    self.save(await self.one(site, todo.pop(0), *parts))
                continue
            async with spider_arm(work, session, fresh=fresh) as parts:
                fresh = False
                while todo and not self.over_budget(site):
                    self.save(await self.one(site, todo.pop(0), *parts))
                    if not await session.alive():  # the gateway needs the new session: start it again
                        break

    async def one(
        self, site: Site, task: dict[str, Any], call: Call, specs: Any, usage: Usage
    ) -> dict[str, Any]:
        head = {
            "task_id": task["task_id"],
            "site": site.name,
            "arm": self.args.arm,
            "mode": self.args.mode,
            "na": task["na"],
        }
        mark = usage.mark()
        try:
            row = await asyncio.wait_for(
                run_task(self.args.arm, call, specs, prompt_of(task, site), usage), TASK_LIMIT_S
            )
        except TimeoutError:
            error = f"stopped after {TASK_LIMIT_S:.0f} s"
            row = {"status": "timeout", "answer": None, "error": error, "wall_s": TASK_LIMIT_S}
            row["usd_total"] = usage.since(mark)[1]
        return head | row


async def main_async(args: argparse.Namespace) -> None:
    run = Run(args)
    tasks = json.loads(args.suite.read_text())["tasks"]
    if args.task:
        tasks = [t for t in tasks if t["task_id"] in args.task]
    by_site: dict[str, list[dict[str, Any]]] = {}
    for t in tasks:
        if not args.site or t["sites"][0] in args.site:
            by_site.setdefault(t["sites"][0], []).append(t)
    gate = asyncio.Semaphore(args.parallel)

    async def guarded(name: str, todo: list[dict[str, Any]]) -> None:
        async with gate:
            site = run.sites[name]
            await (run.map_site(site) if args.mode == "map" else run.run_site(site, todo[: args.limit]))

    await asyncio.gather(*(guarded(name, todo) for name, todo in by_site.items()))
    print(f"${run.spent:.2f} spent in {args.out}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--arm", choices=["spider", "playwright"], required=True)
    p.add_argument("--mode", choices=["map", "warm", "cold"], default="cold", help="playwright: always cold")
    p.add_argument("--webarena", type=Path, required=True, help="a checkout of web-arena-x/webarena")
    p.add_argument("--suite", type=Path, default=SUITE)
    p.add_argument("--site", action="append", default=[])
    p.add_argument("--task", type=int, action="append", default=[])
    p.add_argument("--limit", type=int, help="the first N tasks of each site")
    p.add_argument("--base", action="append", default=[], help="name=http://host, instead of sites.py's")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--env", type=Path)
    p.add_argument("--max-usd", type=float, required=True, help="no new task starts once this is spent")
    p.add_argument("--parallel", type=int, default=4, help="sites run at once; a site's tasks run in order")
    args = p.parse_args()
    if args.arm == "playwright" and args.mode != "cold":
        p.error("a plain browser keeps nothing between tasks: --arm playwright is always cold")
    load_anthropic_env(args.env)
    os.environ.setdefault("ANTHROPIC_MODEL_RECORD", MODEL)
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
