"""Actions alone, with the map in place: spider's actions called directly, no agent and no model.

For each task the warm agent run finished, the run_action calls it made that succeeded are called again
straight through the gateway, on the cards that run left (one work folder per site), each a few times.
This times spider itself: the request to the site and reading its answer, nothing else. Each call's result
is also checked against the task's own checks (Atlas's grader): does the data the action returns hold the
answer? Tasks whose answer is "it doesn't exist" are left out (an action returns data, not absence).

Run it when nothing else is using the work folders (the agent run keeps a gateway open per site).

  uv run --extra llm python harness/bench/action_bench.py --rows results/spider_t1.jsonl \
      --out results/spider_actions_t1.jsonl --repeats 3
Then grade it like the others (arm spider_action, mode direct).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import statistics
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run import WORK, gateway, tools  # noqa: E402

GAP_S = 1.0  # between calls to one site: longer than spider's pacing gap, so no call waits on it


def calls_of(rows: list[dict[str, Any]]) -> dict[str, list[tuple[str, dict[str, Any]]]]:
    """site folder -> (task id, run_action args) for each successful action call of a finished warm run."""
    out: dict[str, list[tuple[str, dict[str, Any]]]] = {}
    for r in rows:
        if r.get("mode") != "warm" or r.get("status") != "verified":
            continue
        for c in r.get("tool_calls") or []:
            if c["tool"] == "run_action" and c.get("status") == "SUCCESS":
                out.setdefault(r["site"], []).append((r["task_id"], c["args"]))
    return out


async def main_async(args: argparse.Namespace) -> None:
    rows = [json.loads(line) for line in Path(args.rows).read_text().splitlines() if line.strip()]
    arm = rows[0]["arm"] if rows else "spider"
    out = Path(args.out)
    results: list[dict[str, Any]] = []
    for site, calls in calls_of(rows).items():
        work = WORK / "bench" / arm / re.sub(r"[^\w.-]+", "_", site)
        if not work.exists():
            continue
        async with gateway(work, fresh=False) as (url, key), tools(url, key) as t:
            await t.call("find_actions", {"query": "warm up"})  # the MCP session, not timed
            tasks: dict[str, list[dict[str, Any]]] = {}
            for task_id, call in calls:
                tasks.setdefault(task_id, []).append(call)
            for task_id, task_calls in tasks.items():
                timed: list[dict[str, Any]] = []
                data: list[Any] = []
                for call in task_calls:
                    ms: list[float] = []
                    last: dict[str, Any] = {}
                    for _ in range(args.repeats):
                        t0 = time.perf_counter()
                        last = await t.call("run_action", call)
                        ms.append(round((time.perf_counter() - t0) * 1000, 1))
                        await asyncio.sleep(GAP_S)
                    timed.append({"action": call.get("action"), "status": last.get("status"), "ms": ms})
                    data.append(last.get("data", last))
                ok = all(c["status"] == "SUCCESS" for c in timed)
                row = {
                    "track": 1,
                    "arm": "spider_action",
                    "mode": "direct",
                    "task_id": task_id,
                    "site": site,
                    "status": "verified" if ok else "error",
                    "calls": timed,
                    # one task's actions, run one after another: the time for all of them
                    "task_ms": round(sum(statistics.median(c["ms"]) for c in timed), 1),
                    "answer": json.dumps(data, ensure_ascii=False)[:100_000],
                    "llm_calls": 0,
                    "usd_total": 0.0,
                }
                results.append(row)
                print(
                    f"  {task_id:<34} {len(timed)} call(s) {row['task_ms']:8.1f} ms  "
                    + ", ".join(f"{c['action']} {c['status']} {c['ms']}" for c in timed),
                    flush=True,
                )
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in results))
    if results:
        call_ms = sorted(m for r in results for c in r["calls"] for m in c["ms"])
        task_ms = sorted(r["task_ms"] for r in results)
        print(
            f"{len(results)} tasks, {len(call_ms)} calls: per call median "
            f"{statistics.median(call_ms):.0f} ms, "
            f"p95 {call_ms[int(0.95 * (len(call_ms) - 1))]:.0f} ms; per task median "
            f"{statistics.median(task_ms):.0f} ms"
        )


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--rows", required=True, help="the agent run's rows (spider_bench.py --out)")
    p.add_argument("--out", required=True)
    p.add_argument("--repeats", type=int, default=3)
    asyncio.run(main_async(p.parse_args()))


if __name__ == "__main__":
    main()
