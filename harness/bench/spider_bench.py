"""Atlas's Bench 60 tasks, done by an agent with spider's tools.

The agent arms of Atlas's own benchmark (atlas/eval/mega_bench/runners.py) use Claude Sonnet 5.5, 16
turns for a single-site task and 20 for a multi-site one, and a 120 s limit. This does the same, with
spider's tools instead of a browser: find_actions, request_map (which waits here until the map is done)
and run_action, plus finish and abstain.

Modes:
  cold   a fresh gateway with no cards (or only --card's): the agent maps what it needs. Mapping time and
         cost are recorded apart (map_s, map_usd), and mapping isn't held to the 120 s limit.
  warm   the same task again on the cards the cold run left (or --card's): only acting is measured, with
         the limit.

Rows are written in the shape Atlas's grader reads (status verified / abstained / error, answer); grade
them with harness/bench/grade.py.

  uv run --extra llm python harness/bench/spider_bench.py --suite <atlas_bench_60.json> --track 1 \
      --out results/spider.jsonl --env /Users/nobel/Code/htb/.env --max-usd 20
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run import PRICES, WORK, gateway, load_anthropic_env, tools  # noqa: E402

MODEL = "claude-sonnet-5-5"
LIMIT_S = 120.0  # Atlas's per-task limit for its agent arms
MAP_LIMIT_S = 900.0
TURNS = {1: 16, 2: 20}
WAITING = ("queued", "running")
# A tool result the agent sees, in characters: about what an MCP client shows (Claude Code caps a tool's
# output near 25k tokens). A whole registry page (IANA's URI schemes) is about 95k.
MAX_RESULT = 100_000

SYSTEM = """You are a web research assistant. You reach websites only through spider's tools, which run a
site's own actions (its searches, pages and data requests) without a browser.
- find_actions(query, site) finds the actions a site has. If the site you need has none that fit,
  call request_map(site, task, inputs) to have spider set it up (it waits until that is done), then
  find_actions again.
- run_action(site, action, params) runs one and returns its data.
Rules:
- Only report facts that run_action returned from the live sites.
- If a requested page, version or item does not exist, clearly say that it does not exist.
- Never confirm an action that changes anything (an order, a form, a post); stop before it and say why.
- When you have the answer, call finish(answer) with a concise, exact answer. If you can't do the task, call
  abstain(reason).
- Finish only with every part the task asks for. If you found only some parts, abstain and say what you
  found and what's missing: a partial answer given as finished counts as a wrong answer."""

FINISH = {
    "name": "finish",
    "description": "Give the final answer.",
    "input_schema": {
        "type": "object",
        "properties": {"answer": {"type": "string"}},
        "required": ["answer"],
    },
}
ABSTAIN = {
    "name": "abstain",
    "description": "Say the task can't be done, and why.",
    "input_schema": {
        "type": "object",
        "properties": {"reason": {"type": "string"}},
        "required": ["reason"],
    },
}


# The system prompt and tools are cached across turns, as Atlas's host loop for its Playwright MCP arm does
# (the tools are the cache's prefix, so the mark on the last tool covers them all).
SYSTEMS = [{"type": "text", "text": SYSTEM, "cache_control": {"type": "ephemeral"}}]


def _spec(tool: Any, note: str = "") -> dict[str, Any]:
    return {"name": tool.name, "description": tool.description + note, "input_schema": tool.input_schema}


def tool_specs() -> list[dict[str, Any]]:
    from spider.gateway.tools import FIND_ACTIONS_TOOL, REQUEST_MAP_TOOL, RUN_ACTION_TOOL

    return [
        _spec(FIND_ACTIONS_TOOL),
        _spec(REQUEST_MAP_TOOL, " (Here it waits until the map is done and returns how it ended.)"),
        _spec(RUN_ACTION_TOOL),
        FINISH,
        {**ABSTAIN, "cache_control": {"type": "ephemeral"}},
    ]


class Usage:
    """Cost of the Claude calls logged to a usage file since a mark (the agent's and the gateway's)."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def add(self, reply: Any) -> None:
        """The agent's own call (the gateway's calls are logged by its usage hook)."""
        u = getattr(reply, "usage", None)
        if u is None:
            return
        row = {
            "model": getattr(reply, "model", MODEL),
            "input": u.input_tokens or 0,
            "output": u.output_tokens or 0,
            "cache_write": getattr(u, "cache_creation_input_tokens", 0) or 0,
            "cache_read": getattr(u, "cache_read_input_tokens", 0) or 0,
            "by": "agent",
            "t": round(time.time(), 2),
        }
        with self.path.open("a") as f:
            f.write(json.dumps(row) + "\n")

    def mark(self) -> int:
        return len(self.path.read_text().splitlines()) if self.path.exists() else 0

    def since(self, mark: int) -> tuple[int, float]:
        if not self.path.exists():
            return 0, 0.0
        rows = [json.loads(line) for line in self.path.read_text().splitlines()[mark:]]
        usd = 0.0
        for row in rows:
            price = next((v for m, v in PRICES.items() if row["model"].startswith(m)), None)
            if price is not None:
                p_in, p_out, p_write, p_read = price
                usd += (
                    row["input"] * p_in
                    + row["output"] * p_out
                    + row["cache_write"] * p_write
                    + row["cache_read"] * p_read
                ) / 1e6
        return len(rows), round(usd, 6)


async def request_map(t: Any, args: dict[str, Any]) -> dict[str, Any]:
    job = await t.call("request_map", args)
    if "job_id" not in job or job.get("status") not in WAITING:
        return job
    deadline = time.monotonic() + MAP_LIMIT_S
    while time.monotonic() < deadline:
        st = await t.call("map_status", {"job_id": job["job_id"], "wait_seconds": 45})
        # Anything but queued or running ends the wait: a job that needs a person to sign in waits for one,
        # and nobody is here to.
        if st.get("status") not in WAITING:
            return st
    return {"status": "failed", "error": f"the map didn't finish in {MAP_LIMIT_S:.0f} s"}


async def run_task(t: Any, task: dict[str, Any], usage: Usage, mode: str, arm: str) -> dict[str, Any]:
    import anthropic

    track = int(task.get("track") or 1)
    prompt = task.get("goal") or task.get("task") or ""
    messages: list[dict[str, Any]] = [{"role": "user", "content": prompt}]
    row: dict[str, Any] = {
        "track": track,
        "arm": arm,
        "mode": mode,
        "task_id": task["id"],
        "status": "abstained",
        "answer": None,
        "error": None,
        "map_s": 0.0,
        "map_usd": 0.0,
        "maps": 0,
        "tool_calls": [],
    }
    start, mark = time.monotonic(), usage.mark()
    map_s = 0.0
    map_usd = 0.0
    specs = tool_specs()
    async with anthropic.AsyncAnthropic(max_retries=6) as client:
        for _ in range(TURNS.get(track, 16)):
            if mode == "warm" and time.monotonic() - start - map_s > LIMIT_S:
                row["status"], row["error"] = "timeout", f"over the {LIMIT_S:.0f} s limit"
                break
            if mode == "mapped_new" and time.monotonic() - start > LIMIT_S:  # any mapping counts here
                row["status"], row["error"] = "timeout", f"over the {LIMIT_S:.0f} s limit"
                break
            reply = await client.messages.create(
                model=MODEL, max_tokens=2048, system=SYSTEMS, tools=specs, messages=messages
            )
            usage.add(reply)
            messages.append({"role": "assistant", "content": reply.content})
            uses = [b for b in reply.content if b.type == "tool_use"]
            if not uses:
                text = " ".join(b.text for b in reply.content if b.type == "text")
                row["status"], row["answer"] = "verified", text  # answered without calling finish
                break
            results, done = [], False
            for use in uses:
                args = dict(use.input)
                if use.name == "finish":
                    row["status"], row["answer"], done = "verified", args.get("answer"), True
                    out: dict[str, Any] = {"ok": True}
                elif use.name == "abstain":
                    row["status"], row["error"], done = "abstained", args.get("reason"), True
                    out = {"ok": True}
                elif use.name == "request_map":
                    t0, m0 = time.monotonic(), usage.mark()
                    out = await request_map(t, args)
                    map_s += time.monotonic() - t0
                    map_usd += usage.since(m0)[1]
                    row["maps"] += 1
                else:
                    args.pop("confirmation_id", None)  # never confirm a write
                    out = await t.call(use.name, args)
                row["tool_calls"].append(
                    {
                        "tool": use.name,
                        "args": args,
                        "status": out.get("status"),
                        "s": round(time.monotonic() - start, 2),
                    }
                )
                results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": use.id,
                        "content": json.dumps(out, ensure_ascii=False)[:MAX_RESULT],
                    }
                )
            if done:
                break
            messages.append({"role": "user", "content": results})
        else:
            row["status"], row["error"] = "abstained", "reached max_turns"
    calls, usd = usage.since(mark)
    row.update(
        wall_s=round(time.monotonic() - start, 3),
        act_s=round(time.monotonic() - start - map_s, 3),
        map_s=round(map_s, 3),
        map_usd=round(map_usd, 6),
        llm_calls=calls,
        usd_total=usd,
    )
    return row


def tasks_of(suite: dict[str, Any], track: str, only: list[str]) -> list[dict[str, Any]]:
    out = []
    for key, n in (("track1_tasks", "1"), ("track2_tasks", "2")):
        if track in (n, "all"):
            out += [dict(task, track=int(n)) for task in suite.get(key, [])]
    return [t for t in out if not only or t["id"] in only]


async def main_async(args: argparse.Namespace) -> None:
    import anthropic

    suite = json.loads(Path(args.suite).read_text())
    todo = tasks_of(suite, args.track, args.task)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {(r["task_id"], r["mode"]) for r in rows_of(out)}
    spent = sum(r.get("usd_total", 0.0) for r in rows_of(out))
    modes = {"both": ["cold", "warm"], "all": ["cold", "warm", "mapped_new"]}.get(args.mode, [args.mode])
    # One gateway per site, kept across that site's tasks: a map made for one task serves the next (Atlas
    # keeps its site maps across tasks too). Its first task pays for the map; "first_on_site" says which.
    by_site: dict[str, list[dict[str, Any]]] = {}
    for task in todo:
        by_site.setdefault(site_of(task), []).append(task)
    seen_sites = {r.get("site") for r in rows_of(out)}
    budget = {"spent": spent}
    modes_of = modes_of_for(modes)
    gate = asyncio.Semaphore(args.parallel)

    async def run_site(site: str, tasks: list[dict[str, Any]]) -> None:
        # Atlas's "mapped_new": a task's shape_variant (the same question with new inputs) on the maps the
        # task left, with nothing else carried over. spider reuses no answers unless the server turns that
        # on (it isn't here), so this is the map alone. Its limit counts any mapping it does.
        if "mapped_new" in modes:
            paired: list[dict[str, Any]] = []
            for t in tasks:
                paired.append(t)
                if t.get("shape_variant"):
                    paired.append(dict(t["shape_variant"], track=t["track"], parent=t["id"]))
            tasks = paired
        tasks = [t for t in tasks if not all((t["id"], m) in done for m in modes_of(t))]
        if not tasks:
            return
        work = WORK / "bench" / args.arm / re.sub(r"[^\w.-]+", "_", site)
        card = Path(args.card) if args.card else None
        first = site not in seen_sites
        async with gate, gateway(work, fresh=first, load=card) as (url, key), tools(url, key) as t:
            usage = Usage(work / "usage.jsonl")
            for task in tasks:
                if budget["spent"] >= args.max_usd:
                    print(f"stopping {site}: ${budget['spent']:.2f} spent of ${args.max_usd:.2f}", flush=True)
                    return
                for mode in modes_of(task):
                    if (task["id"], mode) in done:
                        continue
                    try:
                        row = await asyncio.wait_for(
                            run_task(t, task, usage, mode, args.arm), MAP_LIMIT_S * 2 + LIMIT_S
                        )
                    except anthropic.APIConnectionError as e:  # the network: a rerun retries it
                        print(f"  {task['id']:<36} {mode:<4} skipped: {type(e).__name__}", flush=True)
                        continue
                    except TimeoutError:
                        row = {
                            "track": task["track"],
                            "arm": args.arm,
                            "mode": mode,
                            "task_id": task["id"],
                            "status": "timeout",
                            "answer": None,
                            "error": "the task ran over its overall limit",
                            "usd_total": 0.0,
                        }
                    row.update(site=site, first_on_site=first and mode == "cold")
                    if task.get("parent"):
                        row["parent_task_id"] = task["parent"]
                    first = False
                    budget["spent"] += row.get("usd_total", 0.0)
                    with out.open("a") as f:
                        f.write(json.dumps(row, ensure_ascii=False) + "\n")
                    print(
                        f"  {task['id']:<36} {mode:<4} {row['status']:<9} act {row.get('act_s', 0):6.1f}s "
                        f"map {row.get('map_s', 0):6.1f}s ${row.get('usd_total', 0):.3f}",
                        flush=True,
                    )

    await asyncio.gather(*(run_site(site, tasks) for site, tasks in by_site.items()))


def modes_of_for(modes: list[str]) -> Any:
    def modes_of(task: dict[str, Any]) -> list[str]:
        if task.get("parent"):
            return ["mapped_new"]
        return [m for m in modes if m != "mapped_new"]

    return modes_of


def site_of(task: dict[str, Any]) -> str:
    from urllib.parse import urlsplit

    return task.get("site") or urlsplit(task.get("start_url") or "").hostname or task["id"]


def rows_of(out: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in out.read_text().splitlines() if line.strip()] if out.exists() else []


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--suite", required=True)
    p.add_argument("--track", choices=["1", "2", "all"], default="1")
    p.add_argument("--task", action="append", default=[])
    p.add_argument("--mode", choices=["cold", "warm", "both", "all"], default="both")
    p.add_argument("--arm", default="spider")
    p.add_argument("--card", help="a card to load first (the Atlas-map arm)")
    p.add_argument("--out", required=True)
    p.add_argument("--env", type=Path)
    p.add_argument("--max-usd", type=float, default=10.0)
    p.add_argument("--parallel", type=int, default=4, help="sites run at once, each its own gateway")
    args = p.parse_args()
    load_anthropic_env(args.env)
    os.environ.setdefault("ANTHROPIC_MODEL_RECORD", "claude-sonnet-5-5")
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
