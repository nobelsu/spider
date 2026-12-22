"""WebArena's signed-in read tasks as one suite file: harness/bench/suites/webarena_reads.json.

The 230 single-site tasks on Shopping, Shopping Admin, GitLab and Reddit whose only check is the answer text
(`eval_types == ["string_match"]`). Tasks whose right answer is "N/A" are marked, to be reported on their own.
Intents, start pages and checks are WebArena's own, unchanged (Apache 2.0, github.com/web-arena-x/webarena).

  python3 harness/bench/webarena/tasks.py <webarena checkout>
"""

from __future__ import annotations

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

SUITE = Path(__file__).resolve().parents[1] / "suites" / "webarena_reads.json"
SITES = ("shopping", "shopping_admin", "gitlab", "reddit")
KEPT = ("sites", "task_id", "start_url", "intent", "intent_template_id", "eval")


def is_read(task: dict[str, Any]) -> bool:
    return (
        task["eval"]["eval_types"] == ["string_match"]
        and len(task["sites"]) == 1
        and task["sites"][0] in SITES
    )


def main() -> None:
    repo = Path(sys.argv[1])
    raw = json.loads((repo / "config_files" / "test.raw.json").read_text())
    commit = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()
    tasks = []
    for task in filter(is_read, raw):
        kept = {k: task[k] for k in KEPT}
        kept["na"] = task["eval"]["reference_answers"].get("fuzzy_match") == "N/A"
        tasks.append(kept)
    suite = {
        "source": "https://github.com/web-arena-x/webarena config_files/test.raw.json (Apache 2.0)",
        "commit": commit,
        "tasks": tasks,
    }
    SUITE.write_text(json.dumps(suite, ensure_ascii=False, indent=1) + "\n")
    print(
        len(tasks), "tasks,", sum(t["na"] for t in tasks), "N/A", dict(Counter(t["sites"][0] for t in tasks))
    )


if __name__ == "__main__":
    main()
