# Harness

A checklist of real websites and what spider should do on each. `run.py` maps each site's actions on a
private gateway, runs them and grades the results; `loop.md` is the prompt that fixes what fails, one round
at a time (`/loop` or a scheduled task). It works in batches of five sites it chooses itself
(`batches.md`): fix until a batch passes, then try a fresh five, until a fresh five pass on the first try.

```bash
uv run --extra llm python harness/run.py --site news.ycombinator.com --env /Users/nobel/Code/htb/.env
uv run --extra llm python harness/run.py --site news.ycombinator.com --only get_item --env ...
uv run --extra llm python harness/run.py --all --env ...
uv run --extra llm python harness/new_site.py https://example.com/ --kind json-app --env ...
```

`--env` is only read for `ANTHROPIC_*`. Each run starts a fresh gateway with its own registry, profiles,
flows and keys under `harness/work/<site>/` (never committed), on a free port, so it never touches another
gateway. A site's run takes about a minute per action.

## Results

- stdout: pass or FAIL per check, with the reason.
- `status.md`: the latest full run of each site, and its failures.
- Cost: every Claude call (the gateway's mapping and the compound agent) is recorded by `usage/sitecustomize.py`
  in `work/<site>/usage.jsonl` (model and token counts only), and priced with `PRICES` in `run.py`.
- `history.tsv`: one line per run (time, commit, site, actions, compound, search top-1 and top-3, minutes,
  Claude calls, cost in USD).
  A commit ending in `+` had uncommitted changes in `src/`.

## Site files (`sites/<host>.json`)

```json
{
  "site": "ycombinator.com",
  "url": "https://news.ycombinator.com/",
  "kind": "server-rendered",
  "actions": [
    {"name": "get_user_profile", "task": "open a user's profile: karma, created date, about",
     "url": "https://news.ycombinator.com/user", "map_inputs": {"id": "PaulHoule"},
     "checks": [{"inputs": {"id": "gumby"}, "min_items": 1, "contains": ["gumby"]}]}
  ],
  "compound": [{"task": "Open pg's profile and give its karma", "expect": ["(?i)karma"]}],
  "search": [{"query": "how much karma does this user have", "expect": "get_user_profile"},
             {"query": "buy a t-shirt", "expect": null}]
}
```

- `site` is the registrable domain the cards are saved under.
- **An action passes** when it maps, `find_actions` lists it, and every check runs with `SUCCESS`, at least
  `min_items` rows, rows that hold real text (not blanks, bare links, a cookie banner or a sign-in page),
  every `contains` word somewhere in the results, and different results for different inputs. A `write`
  passes when running it returns `NEEDS_CONFIRMATION`; it is never confirmed.
- **A compound task passes** when an agent using only `find_actions` and `run_action` answers it and the
  answer matches every `expect` regex, and each match also appears in what a successful `run_action`
  returned (so a fact the agent already knew doesn't count). Use stable facts, not today's front page.
- **Search** asks `find_actions` each query with no site; `expect` is the action that should come first
  (top-1) or in the first three (top-3), or `null` when nothing should match.

## Reviewing a drafted site file

`new_site.py` drafts a file from one look at the site. Before using it: drop actions on another domain or
that need a sign-in, drop account creation, drop `contains` words that won't surely appear, and make the
compound tasks about stable facts.
