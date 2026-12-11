# Atlas's efficiency ideas, and what spider takes from them

Atlas (github.com/advcode118/atlas-computer-use) has no license: none of its code is used here. These are its
ideas, in our words, read from its notes and module descriptions on 2026-12-08. Most are general techniques;
some came from spider in the first place (Atlas includes an AGPL copy of spider).

## What Atlas does, briefly

| # | Idea | Atlas's numbers |
|---|---|---|
| 1 | **One page digest, no model.** A script in the page lists every candidate: repeated siblings (lists, table rows with their headers), label/value rows, short text leaves with an id or class, headings, forms, link groups, paging links. Generated class names are dropped. Nothing else can be picked. | |
| 2 | **Names from code, not a model.** Each candidate is named from its id, class or tag; checking on other pages removes what doesn't hold. | 15/15 tasks with code names vs 14/15 with model names; mapping $0 vs $1.74, 201 s vs 639 s |
| 3 | **Probing search boxes.** Type a sample term into GET search inputs, record the requests and where it lands; the term becomes a slot only as a whole query value or path segment. POST forms are never touched. | found Wikipedia's JSON search with no recording |
| 4 | **Crawl budget.** 60 s for a full crawl, 6 to 60 pages, at most 10 per address shape, spread across shapes, robots.txt obeyed, images, media and fonts blocked. | |
| 5 | **Fast first contact.** For a new site, 1 page (the task's) or up to 3; 5 s crawl, 8 s map. A static page is mapped from one plain GET with no browser at all. One mapper per site; a failed attempt isn't retried at once. | the 1–2 s maps in the benchmark |
| 6 | **Templates by address shape, then page skeleton.** A page joins a template when it holds 90% of the tokens 70% of the template's pages share. Slots in addresses only with 3 or more examples. | books 27 pages → 2 templates |
| 7 | **Page and link index.** Every page and link seen is indexed for full-text search, so a task can jump straight to a deep page. | |
| 8 | **Three reuse tiers.** Exact repeat (no model), same shape with new values, else write fresh. | repeat median 3.0 s vs 19.1 s first; 35/40 repeats with no model call |
| 9 | **Shape matching.** A task is stored with a question template and slots. A new task fills them by regex from the same wording, or by word overlap plus a page-structure check; otherwise one small model call. Every new value is verified. | about 10 s vs about 30 s for a write |
| 10 | **Map versions.** Every script is tied to a map version; re-mapping invalidates it. Drift: selectors, page fingerprint, JSON key shapes; only elements on 95% of pages can mark a template broken; a 5xx is an outage, not drift. Heal re-maps only broken templates. | heal $0.011, about 20 s |
| 12 | **HTTP replay compiled from a browser run**, only when provably safe (no typing, the answer is in a plain GET); a browser canary every 10th run. | 0.46 s median where it applies |
| 13 | **Warm browser** in its own process, fresh context per run; media blocked. | replay 2.2 s → 0.73 s |
| 14 | **Short timeouts.** 10 s per action and wait, 30 s per navigation; never wait for "network idle". | stalled runs 30 s → 10 s |
| 15 | **Escalation ladder.** Repair from what the run showed, then a short look-around (3 hops, 60 s), then a quoted fallback, then abstain. | 6 → 7 of 10, 0 wrong |
| 17 | **Small map context.** Full-text search picks the top 8 actions; only those get details. | |
| 18 | **Checking on held-out pages.** Selectors under 30% coverage are dropped, under 80% optional; over-specific ones are loosened. | infobox selector 12% → 100% |
| 19 | **Grounding on every reuse.** The answer must be on the final page, from the same template, in the same form. | 0 wrong answers accepted |
| 20 | **Absence needs evidence:** an explicit "no results" or 404 page, or a full index without the item. | |
| 21 | **Sign-in and blocks.** One map per sign-in state; a plain probe tells "site down", "bot check" and "refused" apart so nothing retries into a block. | |

## For spider

Where spider spends today is in `profile.md` (the step that made each Claude call). The ideas that cut it most:

1. **Static pages need no recording agent (5, 1, 2, 18).** A page whose results are in its HTML becomes a css
   read action from one plain GET: candidates found by code, named by code, checked on a second page.
   spider's executor already reads HTML with css; what's missing is a mapper that builds such actions without
   a browser agent.
2. **Search boxes need no recording agent (3).** Fill a GET search box with a sample term and watch the
   requests: that is the action, with the term as its one input.
3. **A budget for every map (4, 5, 14, 21)**: a plain probe first (down, bot check, sign-in wall: stop at
   once), then a time budget per job.
4. **Reuse at the gateway (8, 9)**: a task's plan (actions and params) is kept, so the same question again
   runs the action with no model.
5. **Grounding and absence (19, 20)** for the agent's answers.
