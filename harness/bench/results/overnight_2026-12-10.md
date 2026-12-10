# spider against Atlas, 10 December 2026

All runs use Atlas's grader. The agent model is Sonnet 5.5 for both systems. A cold run starts with no maps; a warm run repeats the task on the maps the cold run left.

## The fair test: new inputs on a site that is already mapped

`pairs_v1` holds ten same-site pairs: a task, then its sibling with new inputs on the maps the first task left. This is Atlas's own `mapped_new` mode, where Atlas copies only the map, not saved answers or plans. Here neither system can win by repeating a cached answer.

| | Passed | Median time | Cost |
|---|---|---|---|
| spider | **10/10** | **5.9 s** | $0.23 |
| Atlas | 8/10 | 14.3 s | $0.19 |

Atlas's `shape` mode (the same store, with its reuse logic on) passed 8/10 in 11.4 s. Its two misses were Open Library, which refused its connections, and HN Algolia.

## Actions alone

Each action is called directly, with no agent and no model. The figures are executor medians over 12 sites, alternating calls:

| | Median per action |
|---|---|
| spider before tonight (new connection per call) | about 250 ms |
| spider now (connections kept open) | **about 100 ms** |
| Atlas replaying its saved request (`exact_http`) | about 120 ms |

Through the full MCP gateway, repeat calls take 100–300 ms. The first call to each site still opens a connection.

## Atlas's 40 tasks (Bench 60 track 1)

| | First run | Yesterday | Tonight |
|---|---|---|---|
| Cold passed | 26/39 | 36/40 | **36/40**, then 37/40 with Apache fixed |
| Warm passed | 25/39 | 37/40 | **36/40**, then 37/40 |
| Wrong answers claimed | 1 | 1 | **0** |
| Cold mapping, total | 144 min | 50 min | **7.8 min** |
| Cold mapping, median per task | 133 s | 37 s | **4.9 s** |
| Cold mapping, longest | 1564 s | 604 s | **90 s** |
| Cold mapping cost | $7.12 | $5.95 | **$0.31** |

The three misses left are saucedemo, which needs a sign-in. spider stops there by design, while Atlas's agent typed the demo password printed on the page.

Apache's LICENSE-2.0.txt was fixed after the run: it maps in 4.1 s and passes cold and warm (`spider_v8_apache`).

On the same 35 tasks Atlas passed 35/35. Its cold runs took 9.4 s median, mapping included, and cost $0.73 in total.

## Varied suite (14 tasks; the 12 that weren't on Open Library)

Open Library refused every connection from this machine for the whole night, to both spider and Atlas. Most likely it is blocking this IP after the runs, or it is down.

| On the same 12 tasks | Cold | Warm |
|---|---|---|
| spider tonight | **10/12**, 0 wrong | **11/12**, 0 wrong |
| Atlas | 7/12, median 22.9 s | 8/12, median 14.6 s |

spider's misses were crates.io: the agent used the crate summary action and didn't ask for a per-version action. TMDB now works for spider on three of its four tasks; yesterday all four failed.

## What changed in spider (commits 0c101d6..7df4ffd)

**Page door** (a read whose content is in the page, mapped from one request with no browser and no model):
- It handles plain GET search forms.
- A value's spaces match underscores or dashes in an address.
- A value with a slash (`library/http.html`) matches a run of whole path segments.
- An input that is itself a path on the site is tried as the page's address.
- Plain-text pages are read line by line.

**Executor:**
- Public requests now carry spider's own name. Sign-ins still present the user's browser.
- Connections stay open between calls.
- Building each row's card on a large page is linear now: Wikipedia's article went from 7 s to well under 1 s.
- Answer caching follows CARD_SPEC, off unless `SPIDER_ANSWER_TTL_S` is set.

**Explore:**
- The planner sees what is already covered.
- At most 4 tasks per explore use the browser recording agent.
- Links to files are skipped.
- Each task starts on the page that holds its content.

**Front door:** an empty field brings in its filled sibling, for example `license` → `license_expression`.

**Benchmark harness:**
- The pairs suite and the `mapped_new` mode.
- The agent abstains instead of finishing with a partial answer.

## Decisions for you

1. **Answer caching is off by default.** The spec says a card's `cache_ttl_s` turns it on, and harmap cards set 120 s. Turning it on everywhere could serve stale prices or news, so it waits for a server switch (`SPIDER_ANSWER_TTL_S`).
2. **The impersonate tier still copies Chrome's TLS fingerprint on public requests.** Its headers now name spider, but the TLS handshake still looks like Chrome.
3. **The recorder still says "Chrome".** Explore's recording browser (and the gateway's browser pool) turns "HeadlessChrome" into "Chrome" in their user-agent. I left both alone because they are in the mapper and sign-in paths.
4. **Open Library** may need a few hours before it accepts this machine again.

## Spend tonight

$12.17 in model calls in total: the pairs runs ($3.38 for both systems), the slow-map check ($2.06), the final runs ($6.68) and the Apache check ($0.06).
