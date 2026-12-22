"""Check what spider can do on real sites: map each site's actions on a private gateway, run them, grade them.

    uv run --extra llm python harness/run.py --site news.ycombinator.com
    uv run --extra llm python harness/run.py --all
    uv run --extra llm python harness/run.py --site news.ycombinator.com --only search_stories

Each run starts its own gateway (a scratch registry, profiles and flows under harness/work/, a free port), so
it never touches another gateway or runtime.db. It needs ANTHROPIC_API_KEY (from the environment or --env).
Results: a pass/fail table on stdout, harness/status.md (latest per site), one line per site in
harness/history.tsv. The site files are in harness/sites/ (format: harness/README.md).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SITES = HERE / "sites"
WORK = HERE / "work"
STATUS_JSON = WORK / "status.json"
STATUS_MD = HERE / "status.md"
HISTORY = HERE / "history.tsv"
HISTORY_HEAD = (
    "time\tcommit\tsite\tactions\tcompound\tsearch_top1\tsearch_top3\tminutes\tnote\tcalls\tcost_usd\n"
)

# USD per million tokens (input, output, cache write 5m, cache read), from
# https://platform.claude.com/docs/en/about-claude/pricing on 2026-11-13.
# A model not listed is counted, not priced.
PRICES = {
    "claude-opus-5-5": (4.0, 20.0, 5.0, 0.20),
    "claude-opus-5": (5.0, 25.0, 6.25, 0.50),
    "claude-sonnet-5-5": (2.0, 10.0, 2.50, 0.10),
    "claude-haiku-5-5": (0.10, 0.50, 0.125, 0.01),  # search re-ranking; no cache writes (1.25x input)
    "claude-fable-5-1": (10.0, 50.0, 12.50, 0.25),
}
USAGE_HOOK = HERE / "usage"

MAP_TIMEOUT_S = 900
ACTION_TIMEOUT_S = 1500  # mapping (15 min at most) plus the checks
COMPOUND_TURNS = 12
MIN_TEXT = 3
REAL_SHARE = 0.8
JUNK = re.compile(r"cookie|consent|sign in to|log in to|enable javascript|captcha|access denied", re.I)


@dataclass
class Result:
    name: str
    kind: str
    ok: bool
    why: str = ""


@dataclass
class SiteReport:
    site: str
    results: list[Result] = field(default_factory=list)
    top1: int = 0
    top3: int = 0
    searches: int = 0
    minutes: float = 0.0
    calls: int = 0
    tokens: dict[str, int] = field(default_factory=dict)
    cost: float = 0.0
    unpriced: set[str] = field(default_factory=set)

    def count(self, kind: str) -> tuple[int, int]:
        rs = [r for r in self.results if r.kind == kind]
        return sum(r.ok for r in rs), len(rs)


# ---------- the private gateway ----------


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def load_anthropic_env(env_file: Path | None) -> None:
    """Only the ANTHROPIC_* values of ``env_file``: the harness makes its own keys for everything else."""
    from dotenv import dotenv_values

    for k, v in (dotenv_values(env_file) if env_file else {}).items():
        if k.startswith("ANTHROPIC_") and v and k not in os.environ:
            os.environ[k] = v
    if not os.environ.get("ANTHROPIC_API_KEY") and not os.environ.get("ANTHROPIC_AUTH_TOKEN"):
        sys.exit("ANTHROPIC_API_KEY is needed (set it, or pass --env with a .env that has it)")


def _env(work: Path, port: int, key: str) -> dict[str, str]:
    from spider.store.sessions import new_session_key

    env = dict(os.environ)
    env.update(
        GATEWAY_API_KEY=key,
        CONFIRMATION_SECRET=secrets.token_hex(32),
        SESSION_KEY=new_session_key(),
        REGISTRY_DB=str(work / "registry.db"),
        PROFILES_DIR=str(work / "profiles"),
        FLOWS_DIR=str(work / "flows"),
        CAPTURES_DIR=str(work / "captures"),
        PUBLIC_BASE_URL=f"http://127.0.0.1:{port}",
        MAPPER="flowmap",
        REMAPPER="flowmap",
        NEKO_ENABLED="0",
        MAP_ALLOW_LOCAL="0",
        HEALTH_CHECK_INTERVAL_S="0",
        SIGNUP_CODE="",
        DEV_SESSION_COOKIES="",
        HARNESS_USAGE=str(work / "usage.jsonl"),
        PYTHONPATH=os.pathsep.join(p for p in (str(USAGE_HOOK), os.environ.get("PYTHONPATH", "")) if p),
    )
    return env


@asynccontextmanager
async def gateway(
    work: Path, fresh: bool = True, load: Path | None = None, extra: dict[str, str] | None = None
):
    """A gateway on a free port; yields (mcp url, api key). ``fresh``: an empty work folder (no cards);
    otherwise the cards the last run mapped are kept. ``load``: a card saved on startup. ``extra``: more
    settings for its environment."""
    import httpx

    if fresh and work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True, exist_ok=True)
    port, key = _free_port(), secrets.token_urlsafe(24)
    log = (work / "gateway.log").open("w" if fresh else "a")
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "spider.gateway",
            "--port",
            str(port),
            *(["--load", str(load)] if load else []),
        ],
        cwd=work,
        env=_env(work, port, key) | (extra or {}),
        stdout=log,
        stderr=subprocess.STDOUT,
    )
    try:
        for _ in range(120):
            if proc.poll() is not None:
                sys.exit(f"the gateway stopped on startup; see {work / 'gateway.log'}")
            try:
                if httpx.get(f"http://127.0.0.1:{port}/", timeout=1).status_code < 500:
                    break
            except httpx.HTTPError:
                pass
            await asyncio.sleep(0.5)
        yield f"http://127.0.0.1:{port}/mcp", key
    finally:
        proc.terminate()
        try:
            proc.wait(10)
        except subprocess.TimeoutExpired:
            proc.kill()
        log.close()


class Tools:
    """The gateway's MCP tools, called as an agent would. A dropped connection is one failed call, not the
    end of the run: the next call opens a fresh MCP session."""

    def __init__(self, url: str, key: str) -> None:
        self.url, self.key = url, key
        self.client: Any = None
        self._task: asyncio.Task[None] | None = None
        self._stop = asyncio.Event()

    async def _open(self) -> None:
        """Run one MCP session in its own task, so its transport failing can't take the run down with it."""
        import httpx2
        from mcp import Client
        from mcp.client.streamable_http import streamable_http_client

        ready: asyncio.Future[Any] = asyncio.get_running_loop().create_future()
        self._stop = asyncio.Event()

        async def session() -> None:
            # No read timeout: actions and map jobs take minutes; check_action's own limit catches a hang.
            http = httpx2.AsyncClient(
                headers={"Authorization": f"Bearer {self.key}"}, timeout=httpx2.Timeout(30, read=None)
            )
            try:
                async with (
                    http,
                    Client(
                        streamable_http_client(self.url, http_client=http), mode="auto", cache=None
                    ) as client,
                ):
                    ready.set_result(client)
                    await self._stop.wait()
            except BaseException as e:  # noqa: BLE001 - the transport's errors end this session only
                if not ready.done():
                    ready.set_exception(RuntimeError(f"MCP session failed: {type(e).__name__}"))
            finally:
                self.client = None

        self._task = asyncio.create_task(session())
        self.client = await ready

    async def close(self) -> None:
        self._stop.set()
        if self._task is not None:
            await asyncio.gather(self._task, return_exceptions=True)

    async def call(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        try:
            if self.client is None:
                await self.close()
                await self._open()
            result = await self.client.call_tool(name, args)
        except Exception as e:
            return {"status": "ERROR", "error": f"{name} failed: {type(e).__name__}: {str(e)[:200]}"}
        text = result.content[-1].text if result.content else "{}"
        try:
            return json.loads(text)
        except ValueError:
            return {"status": "ERROR", "error": text[:300]}


@asynccontextmanager
async def tools(url: str, key: str):
    t = Tools(url, key)
    await t._open()
    try:
        yield t
    finally:
        await t.close()


# ---------- grading ----------


def _texts(row: Any) -> list[str]:
    if isinstance(row, dict):
        return [t for v in row.values() for t in _texts(v)]
    if isinstance(row, list):
        return [t for v in row for t in _texts(v)]
    return [str(row)] if isinstance(row, (str, int, float)) and not isinstance(row, bool) else []


def real_rows(data: list[Any]) -> str | None:
    """Why the rows aren't real results, or None. Real: most rows carry text, not just links or blanks, and
    the rows aren't a cookie banner or a sign-in page."""
    if not data:
        return "no rows"
    texty = [
        r for r in data if any(len(t.strip()) >= MIN_TEXT and not t.startswith("http") for t in _texts(r))
    ]
    if len(texty) < REAL_SHARE * len(data):
        return f"{len(data) - len(texty)} of {len(data)} rows have no text"
    joined = " ".join(" ".join(_texts(r)) for r in data[:10])
    if JUNK.search(joined) and len(set(map(json.dumps, data))) <= 3:
        return "the rows look like a cookie banner or a sign-in page"
    return None


def grade_check(env: dict[str, Any], check: dict[str, Any]) -> str | None:
    if env.get("status") != "SUCCESS":
        return f"{env.get('status')}: {str(env.get('error') or '')[:160]}"
    data = env.get("data") or []
    if not isinstance(data, list):
        data = [data]
    if len(data) < check.get("min_items", 1):
        return f"{len(data)} rows, wanted {check.get('min_items', 1)}"
    why = real_rows(data)
    if why:
        return why
    hay = json.dumps(data, ensure_ascii=False).lower()
    missing = [t for t in check.get("contains", []) if t.lower() not in hay]
    return f"missing {missing}" if missing else None


async def map_action(t: Tools, site: dict[str, Any], action: dict[str, Any]) -> str | None:
    job = await t.call(
        "request_map",
        {
            "site": action.get("url", site["url"]),
            "action": action["name"],
            "task": action["task"],
            "inputs": action["map_inputs"],
            "write": bool(action.get("write")),
        },
    )
    if "job_id" not in job:
        return f"request_map: {str(job)[:200]}"
    deadline = time.monotonic() + MAP_TIMEOUT_S
    while time.monotonic() < deadline:
        st = await t.call("map_status", {"job_id": job["job_id"], "wait_seconds": 45})
        if st.get("status") == "succeeded":
            return None
        if st.get("status") == "failed":
            return str((st.get("result") or {}).get("error") or st.get("user_message"))[:300]
    return "the map didn't finish in time"


async def reachable(url: str, wait_s: int = 600) -> bool:
    """Whether ``url`` answers, waiting up to ``wait_s`` for the network or the site to come back."""
    import httpx

    deadline = time.monotonic() + wait_s
    while True:
        try:
            async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:
                if (await client.get(url)).status_code < 500:
                    return True
        except httpx.HTTPError:
            pass
        if time.monotonic() > deadline:
            return False
        await asyncio.sleep(30)


async def home_status(url: str) -> int:
    """The HTTP status a plain request to ``url`` gets (0 when it gets none)."""
    import httpx

    try:
        async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:
            return (await client.get(url)).status_code
    except httpx.HTTPError:
        return 0


async def check_action(t: Tools, site: dict[str, Any], action: dict[str, Any]) -> Result:
    name, domain = action["name"], site["site"]
    why = await map_action(t, site, action)
    if why and why.startswith("internal error"):
        # A crash is most often the network or the site going away mid-run (net::ERR_INTERNET_DISCONNECTED):
        # wait for it to answer, then map again once; if it never does, the rest of the site isn't tested.
        if not await reachable(action.get("url", site["url"])):
            site["_down"] = True
            return Result(name, "skipped", False, f"not run: {site['url']} didn't answer for 10 minutes")
        why = await map_action(t, site, action)
    if why:
        return Result(name, "action", False, f"map: {why}")
    found = await t.call("find_actions", {"site": domain})
    if name not in {a.get("action") for a in found.get("actions", [])}:
        return Result(name, "action", False, "mapped, but find_actions doesn't list it")
    if action.get("write"):
        inputs = action["checks"][0]["inputs"] if action.get("checks") else action["map_inputs"]
        env = await t.call("run_action", {"site": domain, "action": name, "params": inputs})
        ok = env.get("status") == "NEEDS_CONFIRMATION"
        return Result(
            name, "action", ok, "" if ok else f"a write gave {env.get('status')}, not a confirmation"
        )
    seen: list[str] = []
    for i, check in enumerate(action["checks"]):
        env = await t.call("run_action", {"site": domain, "action": name, "params": check["inputs"]})
        why = grade_check(env, check)
        if why:
            return Result(name, "action", False, f"check {i + 1} {check['inputs']}: {why}")
        seen.append(json.dumps(env.get("data"), sort_keys=True))
    distinct_inputs = len({json.dumps(c["inputs"], sort_keys=True) for c in action["checks"]})
    if distinct_inputs > 1 and len(set(seen)) == 1:  # the same inputs twice may well give the same results
        return Result(name, "action", False, "different inputs gave the same results")
    return Result(name, "action", True)


COMPOUND_SYSTEM = """You do tasks on websites for a user, using only the tools find_actions and run_action.
Start with find_actions. Never confirm a write. When done, give the answer in one short paragraph with the
specific values you found. If the tools can't do it, say so."""


async def check_compound(t: Tools, task: dict[str, Any], trail: Path | None = None) -> Result:
    """``trail``: where a failed task's tool calls are written, to see what the agent did."""
    import anthropic

    calls: list[dict[str, Any]] = []
    async with anthropic.AsyncAnthropic() as client:  # closed here, before the event loop ends
        result = await _compound(t, task, client, calls)
    if trail is not None and not result.ok:
        with trail.open("a") as f:
            f.write(json.dumps({"task": task["task"], "why": result.why, "calls": calls}) + "\n")
    return result


async def _compound(
    t: Tools, task: dict[str, Any], client: Any, calls: list[dict[str, Any]] | None = None
) -> Result:

    from spider.gateway.tools import FIND_ACTIONS_TOOL, RUN_ACTION_TOOL

    specs = [
        {"name": tool.name, "description": tool.description, "input_schema": tool.input_schema}
        for tool in (FIND_ACTIONS_TOOL, RUN_ACTION_TOOL)
    ]
    # The compound agent only calls find_actions and run_action: it stands in for any agent, so a cheaper
    # model than spider's recorder is enough (HARNESS_AGENT_MODEL picks another).
    model = os.environ.get("HARNESS_AGENT_MODEL") or "claude-sonnet-5-5"
    messages: list[dict[str, Any]] = [{"role": "user", "content": task["task"]}]
    seen = ""  # what successful run_action calls returned: the answer's facts must come from here
    for _ in range(COMPOUND_TURNS):
        reply = await client.messages.create(
            model=model, max_tokens=4000, system=COMPOUND_SYSTEM, tools=specs, messages=messages
        )
        messages.append({"role": "assistant", "content": reply.content})
        uses = [b for b in reply.content if b.type == "tool_use"]
        if not uses:
            answer = " ".join(b.text for b in reply.content if b.type == "text")
            missing = [p for p in task["expect"] if not re.search(p, answer, re.I)]
            unseen = [p for p in task["expect"] if p not in missing and not re.search(p, seen, re.I)]
            why = (
                f"answer lacks {missing}: {answer[:200]}"
                if missing
                else f"the answer has {unseen}, but no run_action returned it (known, not looked up)"
                if unseen
                else ""
            )
            return Result(task["task"][:60], "compound", not why, why)
        results = []
        for use in uses:
            args = dict(use.input)
            args.pop("confirmation_id", None)
            out = await t.call(use.name, args)
            if calls is not None:
                shown = out.get("actions") or out.get("data") or out.get("error")
                calls.append(
                    {
                        "tool": use.name,
                        "args": args,
                        "status": out.get("status"),
                        "out": json.dumps(shown, ensure_ascii=False)[:600],
                    }
                )
            if use.name == "run_action" and out.get("status") == "SUCCESS":
                seen += json.dumps(out.get("data"), ensure_ascii=False) + "\n"
            results.append(
                {"type": "tool_result", "tool_use_id": use.id, "content": json.dumps(out)[:20_000]}
            )
        messages.append({"role": "user", "content": results})
    return Result(task["task"][:60], "compound", False, f"no answer in {COMPOUND_TURNS} turns")


async def check_search(t: Tools, report: SiteReport, searches: list[dict[str, Any]]) -> None:
    for s in searches:
        found = await t.call("find_actions", {"query": s["query"]})
        names = [a.get("action") for a in found.get("actions", [])]
        want = s.get("expect")
        report.searches += 1
        if want is None:  # nothing on the site does it: nothing should come back
            report.top1 += not names
            report.top3 += not names
            if names:
                report.results.append(
                    Result(f"search: {s['query']}", "search", False, f"wanted nothing, got {names[:3]}")
                )
                print(f"  FAIL  search: {s['query']}  wanted nothing, got {names[:3]}", flush=True)
            continue
        report.top1 += names[:1] == [want]
        report.top3 += want in names[:3]
        if want not in names[:3]:
            report.results.append(Result(f"search: {s['query']}", "search", False, f"got {names[:3]}"))
            print(f"  FAIL  search: {s['query']}  wanted {want}, got {names[:3]}", flush=True)


async def check_site(
    site: dict[str, Any], only: str | None, again: bool = False, search: bool = False
) -> SiteReport:
    """``again``: only the compound tasks and searches, on the cards the last run mapped. ``search``: only
    the searches on those cards (nothing reaches the site)."""
    again = again or search
    report = SiteReport(site["site"])
    start = time.monotonic()
    work = WORK / site["site"]
    async with gateway(work, fresh=not again) as (url, key), tools(url, key) as t:
        use_hook(work / "usage.jsonl")
        for action in site["actions"]:
            if again or (only and action["name"] not in only.split(",")):
                continue
            if site.get("_down"):
                report.results.append(Result(action["name"], "skipped", False, "not run: the site was down"))
                continue
            try:  # one stuck map (a hung call) mustn't hold up the whole round
                result = await asyncio.wait_for(check_action(t, site, action), ACTION_TIMEOUT_S)
            except TimeoutError:
                result = Result(
                    action["name"], "action", False, f"no result in {ACTION_TIMEOUT_S // 60} minutes"
                )
            recent = [r for r in report.results if r.kind == "action"][-2:] + [result]
            if not result.ok and len(recent) == 3 and not any(r.ok for r in recent):
                status = await home_status(site["url"])
                if status in (403, 429, 503):  # the site is turning us away (Hacker News's "Sorry.", 403)
                    site["_down"] = True
                    result = Result(result.name, "skipped", False, f"not run: the site answers {status}")
            mark = "skip" if result.kind == "skipped" else "pass" if result.ok else "FAIL"
            print(f"  {mark}  {result.name}  {result.why}", flush=True)
            report.results.append(result)
        if not only:
            for task in [] if search else site.get("compound", []):
                result = await check_compound(t, task, work / "compound-trail.jsonl")
                print(
                    f"  {'pass' if result.ok else 'FAIL'}  compound: {result.name}  {result.why}", flush=True
                )
                report.results.append(result)
            await check_search(t, report, site.get("search", []))
    report.minutes = round((time.monotonic() - start) / 60, 1)
    tally(report, work / "usage.jsonl")
    return report


def use_hook(path: Path) -> None:
    """Record this process's Claude calls (the compound agent) in ``path`` too, as the gateway does."""
    import importlib.util

    os.environ["HARNESS_USAGE"] = str(path)
    spec = importlib.util.spec_from_file_location("harness_usage", USAGE_HOOK / "sitecustomize.py")
    if spec and spec.loader:
        spec.loader.exec_module(importlib.util.module_from_spec(spec))


def tally(report: SiteReport, path: Path) -> None:
    """Calls, tokens and cost from the usage file."""
    if not path.exists():
        return
    totals = {"input": 0, "output": 0, "cache_write": 0, "cache_read": 0}
    for line in path.read_text().splitlines():
        row = json.loads(line)
        report.calls += 1
        for k in totals:
            totals[k] += row[k]
        price = next((v for m, v in PRICES.items() if row["model"].startswith(m)), None)
        if price is None:
            report.unpriced.add(row["model"])
            continue
        p_in, p_out, p_write, p_read = price
        report.cost += (
            row["input"] * p_in
            + row["output"] * p_out
            + row["cache_write"] * p_write
            + row["cache_read"] * p_read
        ) / 1e6
    report.tokens = totals
    report.cost = round(report.cost, 2)


def cost_line(report: SiteReport) -> str:
    t = report.tokens
    if not report.calls:
        return "no Claude calls recorded"
    extra = f" (not priced: {', '.join(sorted(report.unpriced))})" if report.unpriced else ""
    return (
        f"{report.calls} Claude calls, tokens: {t['input'] / 1e6:.2f}M in, "
        f"{t['cache_write'] / 1e6:.2f}M cache writes, {t['cache_read'] / 1e6:.2f}M cache reads, "
        f"{t['output'] / 1e6:.2f}M out; ${report.cost:.2f}{extra}"
    )


# ---------- records ----------


def _commit() -> str:
    out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True)
    dirty = subprocess.run(["git", "status", "--porcelain", "src"], cwd=ROOT, capture_output=True, text=True)
    return out.stdout.strip() + ("+" if dirty.stdout.strip() else "")


def record(report: SiteReport, note: str, partial: bool) -> None:
    a, an = report.count("action")
    c, cn = report.count("compound")
    if not HISTORY.exists():
        HISTORY.write_text(HISTORY_HEAD)
    with HISTORY.open("a") as f:
        f.write(
            f"{datetime.now():%Y-%m-%d %H:%M}\t{_commit()}\t{report.site}\t{a}/{an}\t{c}/{cn}\t"
            f"{report.top1}/{report.searches}\t{report.top3}/{report.searches}\t{report.minutes}\t{note}\t"
            f"{report.calls}\t{report.cost:.2f}\n"
        )
    if partial:
        return
    status = json.loads(STATUS_JSON.read_text()) if STATUS_JSON.exists() else {}
    status[report.site] = {
        "time": f"{datetime.now():%Y-%m-%d %H:%M}",
        "commit": _commit(),
        "actions": [a, an],
        "compound": [c, cn],
        "search": [report.top1, report.top3, report.searches],
        "failures": [f"{r.name}: {r.why}" for r in report.results if not r.ok],
        "cost": report.cost,
        "minutes": report.minutes,
    }
    STATUS_JSON.parent.mkdir(parents=True, exist_ok=True)
    STATUS_JSON.write_text(json.dumps(status, indent=1))
    lines = [
        "# Harness status",
        "",
        "| Site | Actions | Compound | Search top-1 | Search top-3 | Cost | Run |",
        "|---|---|---|---|---|---|---|",
    ]
    for name, s in sorted(status.items()):
        t1, t3, n = s["search"]
        lines.append(
            f"| {name} | {s['actions'][0]}/{s['actions'][1]} | {s['compound'][0]}/{s['compound'][1]} | "
            f"{t1}/{n} | {t3}/{n} | ${s.get('cost', 0):.2f} | {s['time']} {s['commit']} |"
        )
    for name, s in sorted(status.items()):
        if s["failures"]:
            lines += ["", f"## {name}", ""] + [f"- {f}" for f in s["failures"]]
    STATUS_MD.write_text("\n".join(lines) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--site", help="a site file's name in harness/sites/, without .json")
    group.add_argument("--all", action="store_true")
    parser.add_argument(
        "--again", action="store_true", help="only compound tasks and searches, on the last run's cards"
    )
    parser.add_argument("--search", action="store_true", help="only searches, on the last run's cards")
    parser.add_argument("--only", help="check these actions, comma-separated (not recorded in status.md)")
    parser.add_argument("--env", type=Path, help="a .env to take ANTHROPIC_* from")
    parser.add_argument("--note", default="")
    args = parser.parse_args()
    load_anthropic_env(args.env)
    names = sorted(p.stem for p in SITES.glob("*.json")) if args.all else [args.site]
    for name in names:
        site = json.loads((SITES / f"{name}.json").read_text())
        print(f"{name}:", flush=True)
        report = asyncio.run(check_site(site, args.only, args.again, args.search))
        record(report, args.note, partial=bool(args.only or args.again or args.search))
        a, an = report.count("action")
        c, cn = report.count("compound")
        print(
            f"{name}: actions {a}/{an}, compound {c}/{cn}, search top-1 {report.top1}/{report.searches} "
            f"top-3 {report.top3}/{report.searches}, {report.minutes} min",
            flush=True,
        )
        print(f"{name}: {cost_line(report)}", flush=True)


if __name__ == "__main__":
    main()
