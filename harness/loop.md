You keep spider getting better at real websites until it maps sites it has never seen, first try. The
harness checks what it can do; you fix what fails. One round per run of this prompt. Read
`harness/README.md`, `harness/batches.md` and `harness/status.md` first.

## Batches

Work goes in batches of five sites, recorded in `harness/batches.md` (create it in the first round):

```
## Batch 1 (started <date>)
| Site | Kind | First try | Now |
|---|---|---|---|
| news.ycombinator.com | server-rendered | 3/13 actions, 0/3 compound | 13/13, 3/3 |
```

- **Choosing a batch.** Pick five sites at random, one of each kind: server-rendered (wiki, news, forum), JSON
  app (results fetched as you use it), filters and paging (marketplace, job or property search), list to
  detail (film, recipe or book database), hard (cookie wall, bot protection, results filled in by scripts).
  Public, no sign-in. Never a site from an earlier batch, and vary the domains (not five news sites).
  Batch 1 already has news.ycombinator.com as its server-rendered site; choose the other four.
- **Drafting.** `harness/new_site.py <url> --kind <kind>` for each, then review every file as the README says.
- **First try.** Run all five before changing any code, and write each result in the First try column. This
  is the real measure: how well spider maps a site it has never seen.
- **Fixing.** Then do rounds (below) until all five pass every action, compound task and search check
  (or what's left is removed with evidence, see the rules).
- **Next batch.** When a batch passes, choose a fresh batch of five and run its first try.
- **Done** when a fresh batch passes everything on its first try, with no fixes in between. Then write a
  summary at the top of `batches.md` (batches run, first-try scores per batch, the fixes that mattered) and
  stop the loop. Until then there is always a next round.

## Budget and cost

- Keep each run cheap. Re-run only the actions a fix should change (`--only <action>`, several runs if
  needed) while working on it; run a whole site only to confirm a kept fix, and the whole batch every few
  fixes.
- Models are set per step (`ANTHROPIC_MODEL_RECORD`, `_EXPLORE`, `_LABEL`, `_PRIVACY`, and
  `HARNESS_AGENT_MODEL` for the compound agent). Use the cheapest model that doesn't lose passes: when you
  try a cheaper one, compare it on the same site against the last run's score, and keep it only if no
  action that passed now fails. Record the choice and the comparison in `batches.md`.
- Before each round, add up `cost_usd` in `harness/history.tsv` for rows since 2026-11-13 03:00. Over $100,
  run nothing that calls Claude: keep working without the API (root causes from the logs and recordings
  already in `harness/work/`, fixes with unit tests, the next batch's site files reviewed by hand), and
  send one push notification saying the budget is used up. Never stop the loop for the budget alone.

## A round

1. Pick the site in the current batch with the most failures in `harness/status.md`. Run it:
   `ANTHROPIC_MODEL_RECORD=claude-sonnet-5-5 uv run --extra llm python harness/run.py --site <name> --env /Users/nobel/Code/htb/.env`
   (the recorder on Sonnet 5.5: as good as Opus on Hacker News, about half the cost; see batches.md)
   (about a minute per action; run it in the background and wait for it).
2. Group the failures across the batch by cause and pick the cause behind the most of them (several
   sites if possible), not the easiest one. Find its root cause before changing anything (the
   systematic-debugging skill):
   `harness/work/<site>/gateway.log` has the map job's steps, `harness/work/<site>/flows/` the recordings.
   Re-run just that action while you work: `--only <action>`.
3. Fix the general mechanism in `src/spider/` (flowmap, the executor, find_actions), as generally as you
   can: one fix that handles the whole class of problem (every kind of input that isn't typed, every
   response format that isn't plain JSON) beats several narrow patches. Before writing it, name the other
   sites and failures it should also fix; if it only fixes this one case, look one level deeper. Never code
   for one site: no domains, selectors or site names in `src/`.
4. Add a unit test that fails before the fix. `uv run pytest -q` and `uv run ruff check src tests harness`
   must pass.
5. Re-run the site. Keep the change only if something new passes and nothing that passed now fails;
   otherwise revert it and try another cause. Every few fixes, re-run the batch's other sites too.
6. Commit what you keep on this branch, one fix per commit, saying what failed and why. Update
   `batches.md`. No Claude credit lines, no push.

## Rules

- Never edit what a site file expects so a failure passes. Change a site file only when the site itself
  changed or the check was wrong, and say so in the commit.
- Something that truly can't work (a CAPTCHA wall, sign-in only): remove it from the site file with the
  evidence in the commit message. Keep these rare; a batch where most of a site is removed doesn't pass.
- Never get past a CAPTCHA or human-verification page, in the harness or in spider: no clicking, solving
  or working around it. A site that shows one is skipped for that run.
- Never send, post, buy, follow, delete or create accounts on a live site. Writes are only mapped, and a
  write passes on NEEDS_CONFIRMATION; never confirm one.
- Never touch `/Users/nobel/Code/htb/runtime.db`, its gateway, or anyone's sign-ins. The harness runs its
  own gateway.
- Never commit `harness/work/`, captures, flows of real sites, `.env` or cookies. Never print cookie values
  or auth headers.
- Go easy on sites: one harness run per site at a time (different sites can run side by side), and no
  tight retry loops. Leave at least 2 hours between
  full runs of the same site (`history.tsv` has the times) and work on another site meanwhile; Hacker
  News, Open Library and Google all started turning us away after a few runs close together. A site that
  answers 403/429 gets skipped as "not run"; leave it for a few hours. Before a full run, fetch one of
  the site file's own pages with curl and check it shows real content (Hacker News serves "Sorry." with
  status 200 while it's limiting us); if it doesn't, run another site. At most 3 full runs of a site per day
  (TMDB answered 429 after about ten on 2026-11-14); between them, check only the actions a fix touches.
