"""Grade webarena/bench.py's rows with WebArena's own answer check (StringEvaluator), the same for every arm.

evaluators.py is loaded unchanged from a WebArena checkout. Its other imports (its browser, its model clients)
are stand-ins, since an answer check uses none of them. One thing differs: answers it sends to a model
(`fuzzy_match`, and the reason given for an "N/A") go to one fixed Claude model instead of gpt-4-1106-preview,
with WebArena's own prompts. Judgements are kept in a file beside the rows, so grading again is free and gives
the same result. A row without an answer (abstained, out of steps, timeout) is a miss and isn't judged.

  uv run --extra llm --with nltk==3.9.2 --with beartype==0.22.9 python harness/bench/webarena/grade.py \
      --webarena <checkout> --env /Users/nobel/Code/htb/.env rows.jsonl [more.jsonl]
  ... --self-check   grade known right and wrong answers instead
"""

from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import sys
import tempfile
import threading
import types
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1])]
from run import WORK, load_anthropic_env  # noqa: E402

SUITE = HERE.parent / "suites" / "webarena_reads.json"
JUDGE = "claude-sonnet-5-5"
AT_ONCE = 8  # answers graded at a time: nearly all of the time is the judge's


class Judge:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.kept: dict[str, str] = json.loads(path.read_text()) if path.exists() else {}
        self.calls = 0
        self.lock = threading.Lock()

    def __call__(self, *, messages: list[dict[str, str]], **_: Any) -> str:
        """Stands in for WebArena's generate_from_openai_chat_completion."""
        import anthropic

        system, user = messages[0]["content"], messages[1]["content"]
        key = hashlib.sha256(f"{JUDGE}\n{system}\n{user}".encode()).hexdigest()
        if key not in self.kept:
            reply = anthropic.Anthropic(max_retries=6).messages.create(
                model=JUDGE, max_tokens=2048, system=system, messages=[{"role": "user", "content": user}]
            )
            with self.lock:
                self.kept[key] = " ".join(b.text for b in reply.content if b.type == "text")
                self.calls += 1
                self.path.parent.mkdir(parents=True, exist_ok=True)
                self.path.write_text(json.dumps(self.kept, ensure_ascii=False, indent=1))
        return self.kept[key]


def official_evaluator(webarena: Path, judge: Judge) -> Any:
    """WebArena's StringEvaluator, with ``judge`` as its model."""

    def module(name: str, **attrs: Any) -> None:
        m = types.ModuleType(name)
        m.__dict__.update(attrs)
        sys.modules[name] = m

    module("browser_env", __path__=[])
    module("browser_env.actions", Action=dict)
    module("browser_env.utils", StateInfo=dict)
    urls = ("ACCOUNTS", "GITLAB", "MAP", "REDDIT", "SHOPPING", "SHOPPING_ADMIN", "WIKIPEDIA")
    module("browser_env.env_config", **{u: "" for u in urls})
    module("llms", __path__=[])
    module("llms.providers", __path__=[])
    module("llms.providers.openai_utils", generate_from_openai_chat_completion=judge)
    module("requests")  # only its site helpers use it
    sys.path.insert(0, str(webarena.resolve()))

    import nltk

    try:
        nltk.data.find("tokenizers/punkt_tab")
    except LookupError:
        nltk.download("punkt_tab", quiet=True)
    from evaluation_harness.evaluators import StringEvaluator

    return StringEvaluator()


def score(evaluator: Any, task: dict[str, Any], answer: str | None) -> float:
    if not (answer or "").strip():
        return 0.0
    with tempfile.NamedTemporaryFile("w", suffix=".json") as f:
        json.dump(task, f)
        f.flush()
        return float(evaluator([{"answer": answer}], f.name))


def scores(evaluator: Any, pairs: list[tuple[dict[str, Any], str | None]]) -> list[float]:
    with ThreadPoolExecutor(AT_ONCE) as pool:
        return list(pool.map(lambda pair: score(evaluator, *pair), pairs))


def summary(rows: list[dict[str, Any]]) -> None:
    groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for r in rows:
        groups.setdefault((r["arm"], r["mode"]), []).append(r)
    for (arm, mode), rs in groups.items():
        print(f"\n{arm} {mode}")
        real = [r for r in rs if not r["na"]]
        parts = [(s, [r for r in real if r["site"] == s]) for s in dict.fromkeys(r["site"] for r in real)]
        for name, part in [*parts, ("all with an answer", real), ("N/A tasks", [r for r in rs if r["na"]])]:
            if not part:
                continue
            passed = sum(r["score"] == 1.0 for r in part)
            wrong = sum(r["score"] != 1.0 and r["status"] == "answered" for r in part)
            print(
                f"  {name:<20}{passed:>4}/{len(part):<4} wrong {wrong:<4}"
                f"median {statistics.median(r.get('wall_s', 0) for r in part):6.1f} s   "
                f"${sum(r.get('usd_total', 0) for r in part):.2f}"
            )


def self_check(evaluator: Any, tasks: dict[int, dict[str, Any]]) -> bool:
    """Known answers through the real tasks: each kind of check, right and wrong."""

    def first(kind: str, na: bool = False) -> list[dict[str, Any]]:
        return [t for t in tasks.values() if kind in t["eval"]["reference_answers"] and t["na"] is na]

    cases: list[tuple[str, dict[str, Any], str, float]] = []
    for t in first("exact_match")[:5]:
        ref = t["eval"]["reference_answers"]["exact_match"]
        cases += [("exact", t, ref, 1.0), ("exact", t, ref + " and more", 0.0)]
    for t in first("must_include")[:5]:
        refs = t["eval"]["reference_answers"]["must_include"]
        cases += [("include", t, "It is " + ", ".join(refs) + " .", 1.0), ("include", t, "I don't know", 0.0)]
    for t in first("fuzzy_match")[:5]:
        refs = t["eval"]["reference_answers"]["fuzzy_match"]
        cases += [("judged", t, " and ".join(refs), 1.0), ("judged", t, "a purple bicycle", 0.0)]
    for t in first("fuzzy_match", na=True)[:5]:
        cases += [
            ("n/a", t, "N/A", 1.0),
            ("n/a reason", t, t["eval"]["string_note"], 1.0),
            ("n/a", t, "The answer is 42.", 0.0),
        ]
    bad = 0
    results = scores(evaluator, [(t, answer) for _, t, answer, _ in cases])
    for (kind, t, answer, want), got in zip(cases, results, strict=True):
        if got != want:
            bad += 1
            print(f"  {kind} task {t['task_id']}: {answer!r} scored {got}, expected {want}")
    print(f"self-check: {len(cases) - bad}/{len(cases)} as expected")
    return not bad


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--webarena", type=Path, required=True)
    p.add_argument("--suite", type=Path, default=SUITE)
    p.add_argument("--judgements", type=Path, help="default: judgements.json beside the first rows file")
    p.add_argument("--env", type=Path)
    p.add_argument("--self-check", action="store_true")
    p.add_argument("rows", type=Path, nargs="*")
    args = p.parse_args()
    if not args.rows and not args.self_check:
        p.error("give rows files to grade, or --self-check")
    load_anthropic_env(args.env)
    folder = args.rows[0].parent if args.rows else WORK / "webarena"
    judge = Judge(args.judgements or folder / "judgements.json")
    evaluator = official_evaluator(args.webarena, judge)
    tasks = {t["task_id"]: t for t in json.loads(args.suite.read_text())["tasks"]}
    if args.self_check:
        sys.exit(0 if self_check(evaluator, tasks) else 1)
    graded = []
    for path in args.rows:
        rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
        answers = [r for r in rows if r["mode"] != "map"]
        results = scores(evaluator, [(tasks[r["task_id"]], r.get("answer")) for r in answers])
        for r, result in zip(answers, results, strict=True):
            r["score"] = result
        graded += answers
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    summary(graded)
    print(f"\n{judge.calls} new judgements by {JUDGE}")


if __name__ == "__main__":
    main()
