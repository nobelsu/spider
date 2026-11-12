You keep spider getting better at real websites. The harness checks what it can do; you fix what fails.
One round per run of this prompt. Read `harness/README.md` and `harness/status.md` first.

## A round

1. Pick the site with the most failures in `harness/status.md` (a site never run counts as all failing).
   Run it: `uv run --extra llm python harness/run.py --site <name> --env /Users/nobel/Code/htb/.env`
   (about a minute per action; run it in the background and wait for it).
2. Pick one failure. Find its root cause before changing anything (the systematic-debugging skill):
   `harness/work/<site>/gateway.log` has the map job's steps, `harness/work/<site>/flows/` the recordings.
   Re-run just that action while you work: `--only <action>`.
3. Fix the general mechanism in `src/spider/` (flowmap, the executor, find_actions). Never code for one
   site: no domains, selectors or site names in `src/`.
4. Add a unit test that fails before the fix. `uv run pytest -q` and `uv run ruff check src tests harness`
   must pass.
5. Re-run the site. Keep the change only if something new passes and nothing that passed now fails;
   otherwise revert it and try another cause.
6. Commit what you keep on this branch, one fix per commit, saying what failed and why. No Claude credit
   lines, no push.

When a site passes everything, add a new one of a kind the harness lacks (server-rendered, JSON app,
filters and paging, list to detail, a hard one): `harness/new_site.py <url> --kind <kind>`, then review the
file as the README says before running it.

## Rules

- Never edit what a site file expects so a failure passes. Change a site file only when the site itself
  changed or the check was wrong, and say so in the commit.
- Never send, post, buy, follow, delete or create accounts on a live site. Writes are only mapped, and a
  write passes on NEEDS_CONFIRMATION; never confirm one.
- Never touch `/Users/nobel/Code/htb/runtime.db`, its gateway, or anyone's sign-ins. The harness runs its
  own gateway.
- Never commit `harness/work/`, captures, flows of real sites, `.env` or cookies. Never print cookie values
  or auth headers.
- Go easy on sites: one harness run at a time, and no tight retry loops.
- Something that truly can't work (a CAPTCHA wall, a sign-in only): remove it from the site file with the
  evidence in the commit message.
