# spider on WebArena

WebArena's 230 signed-in read tasks (shop 88, shop admin 88, GitLab 43, forum 11; 30 of them have "N/A" as the right answer), done by two agents that differ only in their tools: spider's, or a plain browser through Playwright MCP. Why these tasks: [public_benchmarks.md](../public_benchmarks.md).

It's a subset, so a score here is not a WebArena leaderboard score.

| File | What it does |
|---|---|
| `env/` | the four sites in Docker, each on its own host name, with a full reset |
| `tasks.py` | builds `suites/webarena_reads.json` from WebArena's task file |
| `sites.py` | addresses, sign-in, and the areas `--mode map` explores |
| `bench.py` | runs an arm: `spider` (map, warm, cold) or `playwright` |
| `grade.py` | WebArena's own answer check, with one Claude judge for every arm |

## Machine

Linux on x86, 8 cores, 32 GB of memory, 150 GB of disk, with Docker, Google Chrome, Node, uv and this repo. Run the benchmark on the same machine as the sites: they listen on 127.0.0.1 only, because the sandbox accounts are public.

## Run

```bash
git clone --depth 1 https://github.com/web-arena-x/webarena ~/webarena
echo "127.0.0.1 wa-shop.test wa-admin.test wa-gitlab.test wa-forum.test" | sudo tee -a /etc/hosts
uv run playwright install chromium
harness/bench/webarena/env/env.sh up

mkdir -p harness/work/webarena
B="uv run --extra llm python harness/bench/webarena/bench.py --webarena $HOME/webarena --env .env"
R=harness/work/webarena

# a small trial first
$B --arm spider --mode cold --limit 3 --out $R/trial_spider.jsonl --max-usd 5
$B --arm playwright --limit 3 --out $R/trial_playwright.jsonl --max-usd 5

# the full run: reset before each part, since each leaves traces
harness/bench/webarena/env/env.sh reset; $B --arm spider --mode map  --out $R/map.jsonl  --max-usd 40
harness/bench/webarena/env/env.sh reset; $B --arm spider --mode warm --out $R/spider_warm.jsonl --max-usd 35
harness/bench/webarena/env/env.sh reset; $B --arm spider --mode cold --out $R/spider_cold.jsonl --max-usd 60
harness/bench/webarena/env/env.sh reset; $B --arm playwright --out $R/playwright.jsonl --max-usd 90

uv run --extra llm --with nltk==3.9.2 --with beartype==0.22.9 python harness/bench/webarena/grade.py \
  --webarena ~/webarena --env .env $R/spider_warm.jsonl $R/spider_cold.jsonl $R/playwright.jsonl
```

A stopped run carries on when started again with the same `--out`. `--max-usd` starts no new task once that much is spent.

## Same for both arms

- Claude Sonnet 5.5, the same rules in the prompt, 30 steps (one tool call is one step), and the same signed-in account.
- A tool result is cut at 40,000 characters. Our earlier Playwright MCP runs used 16,000, but `run_action` sends parts of up to 30,000 and a lower cut would remove its note on how to get the rest.
- Neither may change anything on a site. spider's writes stop before they are confirmed; for the browser it's an instruction only.
- Grading: WebArena's `StringEvaluator`, unchanged. Its model judge is Claude Sonnet 5.5 here instead of `gpt-4-1106-preview`.

## Checked so far

Both arms, all of spider's modes, an expired sign-in and the grader ran end to end against the repo's bookshop test site. `grade.py --self-check` scores 45 known answers as expected. **Not yet run:** the Docker sites, their sign-in pages, and any real WebArena task.
