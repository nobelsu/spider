"""Grade benchmark rows with Atlas's own grader, so every arm is judged by the same rules.

Run with Atlas's Python, from anywhere:
  <atlas>/.venv/bin/python harness/bench/grade.py --atlas <atlas repo> --suite <suite.json> rows.jsonl
Each row gains "grade" (passed, false_accept, reason); prints pass counts per arm and mode.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--atlas", required=True, help="the Atlas repo root")
    p.add_argument("--suite", required=True)
    p.add_argument("rows", nargs="+")
    args = p.parse_args()
    sys.path.insert(0, str(Path(args.atlas).resolve()))
    from atlas.eval.mega_bench.grader import grade_row

    suite = json.loads(Path(args.suite).read_text())
    tasks = {t["id"]: dict(t, track=1) for t in suite.get("track1_tasks", [])}
    tasks |= {t["id"]: dict(t, track=2) for t in suite.get("track2_tasks", [])}
    # a task's shape_variant (the same question with new inputs) is graded on its own checks
    tasks |= {
        t["shape_variant"]["id"]: dict(t["shape_variant"], track=1)
        for t in list(tasks.values())
        if t.get("shape_variant")
    }
    tally: dict[tuple[str, str], list[int]] = defaultdict(lambda: [0, 0, 0])
    for path in map(Path, args.rows):
        rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
        for row in rows:
            task = tasks.get(row["task_id"])
            if task is None:
                continue
            row["grade"] = grade_row(task, row)
            t = tally[(row["arm"], row["mode"])]
            t[0] += bool(row["grade"]["passed"])
            t[1] += 1
            t[2] += bool(row["grade"]["false_accept"])
        path.with_suffix(".graded.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
        )
    for (arm, mode), (ok, n, fa) in sorted(tally.items()):
        print(f"{arm:<18} {mode:<10} passed {ok}/{n}  wrong answers claimed {fa}")


if __name__ == "__main__":
    main()
