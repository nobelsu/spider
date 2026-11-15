# Batches

## Batch 1 (started 2026-11-12)

First try finished 2026-11-13 00:00, before any spider code changed. Compound scores here were graded before
the rule that facts must come from run_action, so they overcount (TMDB: 4/5 with 2/38 actions working).

| Site | Kind | First try | Now |
|---|---|---|---|
| news.ycombinator.com | server-rendered | 3/13 actions, 2/3 compound, search top-3 3/11 | 8/13, 2/3, 6/11 (fix 1); since 06:50 it serves "Sorry." to us (runs at 06:50 and 09:00 don't count) |
| openlibrary.org | json-app | not run: refusing connections since 2026-11-12 22:23 | 17/26, compound 5/5, search top-3 9/12 (2026-11-14 13:00) |
| remoteok.com | filters-and-paging | 1/9 actions, 4/5 compound, search top-3 3/10 | 4/9, 1/5, 3/10 (fixes 1-14, $1.28) |
| themoviedb.org | list-to-detail | 2/38 actions, 4/5 compound, search top-3 0/11 | 36/36 actions in one full run (07:07), compound 1/5, search top-3 7/11 |
| google.com (Flights) | hard | 0/16 actions, 2/4 compound, search top-3 2/12 | 0/15 (fixes 1-6); Google now answers the headless browser with "Oops, something went wrong"; run at milestones only |

First try total: 6/76 actions.

### Causes, by failures

1. Number inputs rejected (`"2"` for an integer param): ~33 (HN 8, Remote OK 1, TMDB ~24).
2. Results not found ("replay saw no results", "response doesn't hold what the page showed"): ~14.
3. Inputs the agent can't type (a result position, an empty value, sort/scroll controls): ~8.
4. Google's results format (")]}'" JSON-in-JSON) and its consent wall held back as a write: ~9.
5. Cookie-consent requests taken for the action or its cookie (TMDB `_OT_sm`, privacy/consent JSON): 2.
6. Detail pages mapped as a list of links (HN profile): 2.
7. Search: top-3 8/44 across the four sites.

### Fixes

1. `4c8dc0a` params: typed text values converted ("2" for an integer). HN 3/13 to 8/13.
2. flowmap: a result's text read as a screen reader names it (text, aria-label, title, image alt).
   With fix 1: TMDB 2/38 to 25/38.
3. `2390e24` flowmap: a task is a write only when it starts with a change (six TMDB reads were held as writes).
   Also `95b4fb9`: recorder prompt caching; labels and privacy checks on Sonnet 5.5.
4. `fc6e945` flowmap: an option chosen by clicking its name is an input (sort menus, chips, tabs); empty
   inputs are left unset.
5. `80712d2` flowmap: a value from a cookie the page's scripts set is left out, not a reason to give up.
6. `460320c` map jobs: a one-letter input name (q) is accepted (every Open Library search was refused).
7. `7a282e1` flowmap: inputs in an address match whole path segments and query values, short ones by label
   (TMDB /season/1/episode/1).
8. `f012cd8` flowmap: cookie-consent managers' requests are background noise and lose ties.
9. `a8028d5` flowmap: a page about one thing is read as its details, a labelled row with its label.
   Checked: HN get_user_profile passes; TMDB get_movie_cast_crew, get_person_details pass.
10. `d0af37e` flowmap: an opened address templates inputs by segment and label, and done accepts inputs the
    address holds. Checked: TMDB get_tv_episode_details, list_tv_seasons pass.
11. `1e8066e` flowmap: HTML holding the first page of a longer list is checked against the first results shown.
12. `7dad711` css extracts: a fragment of bare table rows is parsed inside a table.
13. `40f78e6` flowmap: of several same-path requests carrying the inputs, the one holding the results is used.
    Checked (12+13): Remote OK search_jobs, filter_jobs_by_salary pass.
14. `a4f885e` flowmap: a read whose request uses none of its typed inputs isn't mapped (TMDB popular lists).
15. `4131bb8` flowmap: options match inputs by their words (icons aside); a choice's second example comes
    from the nearest list. Remote OK sort_jobs and view_related_jobs now record (they fail later, in
    inference).

### Sites turning us away

- Hacker News answered "Sorry." / 403 at 06:50 after several runs close together; Open Library refused
  connections twice; Google shows "Oops, something went wrong". The loop now leaves 2 hours between full runs
  of a site and skips a site that answers 403/429.

### Models

- 2026-11-13 04:20: recorder on Sonnet 5.5 vs Opus 5.5, Hacker News with fixes 1-4: both 8/13. Sonnet passed
  list_newest_stories (Opus failed it) and failed get_user_profile; repeated, get_user_profile failed 2/2 on
  Opus and 3/3 on Sonnet (it's the detail-page gap, not the model). Sonnet whole site: $0.77. Harness runs
  use Sonnet for recording from here; spider's default stays Opus until more sites agree.
- Labels and privacy checks on Sonnet 5.5 (`95b4fb9`), compound agent on Sonnet 5.5 (`16c9add`).

### Cost

- Recorded since 03:00: Google $7.74, Remote OK $2.79, TMDB $2.84 (Opus recorder), Hacker News $0.77 (Sonnet).
  Runs before tracking started (first try) aren't counted.

### Mapping approach changes (2026-11-13 morning)

- `007a681` fewer requests per map: headers dropped in one request when none is needed; no blocking test
  (a browser replay per candidate) when one request clearly holds the results.
- `3897bc8` + `befb832` the front door: a public read is first mapped onto the site's own public API (from
  its start page's API/docs/feed links and Claude's knowledge), kept only if it's on the site's own hosts
  and, run through the executor, gives real results that change when each input changes on its own.
  Otherwise the browser records it as before. First real use: Remote OK filter_jobs_by_location mapped on
  remoteok.com/api without a browser (it then failed the check because the API ignores location, which the
  per-input proof now catches).
- Open Library refuses connections from this machine again (10:25), so its front door (search.json) is
  untested on the real site; Hacker News still serves "Sorry.".

### 2026-11-13 evening to 11-14 night

- Round with the front door: Open Library 13/22 (14 of 18 saved actions on its public API), Hacker News
  8/13 with 3/3 compound, Remote OK 3/9 (search_jobs regressed onto a slow API), TMDB stalled on a hung
  Claude call.
- `eb6348c` a number for a text param is its text; `ac50537` slow APIs fail the front door, public ids are
  public, every Claude call times out (180 s); `8a886d9` 25-minute limit per harness action.
- `ef157af` the recorder gives up on any CAPTCHA or human-verification page (it had reported "verifying"
  Open Library's); `fc25443` a bare run of digits is an id, not a phone number.
- Checked: Remote OK search_jobs passes again; Open Library lookup_isbn and search_books_filtered pass.
- TMDB full run: 29/38 (best). Left: paging (page 2 same as page 1 on two lists; checks asking later pages
  for as many rows as the first), two popular lists whose results come from a page opened before the inputs,
  search_collections, list_genre_movies.
- 2026-11-14 04:00: TMDB's "paging" failures were checks asking for pages the site doesn't have
  (leaderboard, forums and upcoming awards aren't paged; upcoming movies has two pages). Checks fixed with
  the evidence; list_upcoming_movies, list_tv_airing_today, view_leaderboard, browse_support_forums pass:
  TMDB 33/38.
- 2026-11-14 05:00: `b796165` a dropdown input takes any of its options; `fe40358` a choice that never
  reaches the request isn't mapped (Remote OK's sort is applied by the page's scripts), and an enum value
  matches its option by its words; `74da560` a replay reads shown results, not hidden matches first (TMDB's
  search keeps every tab's results): search_collections passes. TMDB 35/38.
- 2026-11-14 07:07: TMDB full run, every action passes (36/36). Left on TMDB: compound 1/5 (detail actions
  return a title and a link, not the page's details: birthplace, director, year) and search 7/11 top-3.
  Next causes: detail pages read in full (every labelled detail, any layout); find_actions ranking.
- 2026-11-14 07:50: `db852b4` the recorder asks once to finish on the address that held every input;
  TMDB's popular lists removed (the site 301s its filtered address to the unfiltered list); `c4d453b` a page
  about one thing is read from its schema.org JSON-LD: TMDB's person, film and TV details now return birth
  date, release date, duration, rating, genres and more (were every link on the page).
- 2026-11-14 10:40: `646872d` card spec: css matches carry `card` (their whole result card's text):
  TMDB's cast gives name and role, collections give title and year. Remote OK 4/9, compound 3/5 (was 1/5).
- 2026-11-14 11:40: TMDB answered 429 partway through its run (about ten runs today): 23/25 tested, compound
  failed on rate limits; the run doesn't count. The loop now runs a site at most 3 times a day.
- 2026-11-14 13:00: Open Library 17/26 with compound 5/5 (first site to pass every compound task) and search
  9/12. Four actions sit behind its "Verify you are human" check (the recorder stops there, as it must);
  book talks moved to archive.org. Hacker News served pages again at 12:52, then "Sorry." mid-run; the
  harness crashed on a dropped gateway stream (`8024d5e` makes a failed call an error result).
- 2026-11-14 evening: `37252db` find_actions re-ranks a query's results with Claude Haiku (word ranking
  picks candidates; any failure keeps it). `1e734a5` requests are paced per site (0.5 s gap, doubled on
  429/503/block pages, held for Retry-After); `236ba0b` a redirect to a bot check (/verify_human) counts as
  push-back. Open Library 20:00: 15/18 actions, search top-1 10/12 and top-3 11/12 (were 8 and 9), compound
  0/5: three maps hit its /verify_human page, then it refused every connection (still refusing at 20:10).
  Hacker News served real pages throughout: 13/13 actions over two runs (the first crashed when the MCP
  stream's read timeout tore down its session; `232e338` reopens the session). HN's /ask has no page 2 and
  /jobs pages by a cursor; those checks were fixed in the site file.
- 2026-11-14 21:20: Hacker News passes everything (13/13 actions in one full run at 20:39; compound 3/3 and
  search 11/11 on reruns of its cards). `48bcd1b` when the re-ranker says nothing fits, find_actions returns
  nothing (the "buy a t-shirt" searches); `d902fb5` the action that returns what was asked comes first.
  Search on kept cards (`--search`, no site traffic): TMDB 9/11, Remote OK 6/10, Open Library 11/12; every
  remaining miss is an action that run never mapped. `20e01ec` on a tie, the page the run ended on wins
  (Remote OK's job page). Next runs after midnight: Remote OK, TMDB (if its 429 has passed), Open Library
  (if it accepts connections again).
- 2026-11-15 00:25-02:20: TMDB full run 35/36, compound 4/5 (was 1/5), search 10/11. Remote OK full run
  4/9, compound 3/5. Fixes: `cb51887` Remote OK's detail actions take a job id like every other
  list-to-detail action (the check was wrong; a job page by id holds a schema.org JobPosting):
  view_job_details passes. `0cc3080` when every capture run had the same inputs, a fixed value the inputs'
  page shows (the job's tags) is read from that page: view_related_jobs passes. `43f34b9` a page showing a
  list is read from its HTML rows before its structured data: TMDB's cast pages pass again (the Movie block
  named every actor and was read as one row). Left on TMDB: the person page's structured data has no
  birthplace (the page shows one); "Star Wars franchise" ranks search_collections over the collection page.
  Left on Remote OK: filter_jobs_by_location, sort_jobs, view_company_jobs.
- 2026-11-15 01:40: `fdb2361` a typed value is found in a request whatever its case (Remote OK's company
  page asks for company=Gitlab when "GitLab" was typed): view_company_jobs passes. Remote OK's sort sends
  the chosen option's value (order_by=salary for "Highest paid"); the card spec's enum has values only, so
  a card can't map the label an agent says to the value the site wants. Needs a spec decision (an optional
  `labels` list on enum params); raised with Nobel, not changed. Remote OK's location box sends nothing on
  Enter; a suggestion has to be picked (not fixed yet).
- 2026-11-15 03:15: full runs confirm the night's fixes. TMDB 36/36 actions, compound 4/5, search 10/11.
  Remote OK 7/9 (was 4/9), compound 4/5. `9564eef` re-rank: a Haiku answer with no list keeps the word ranking
  (one call in five had none, read as "none fits"); Remote OK search 8/10. Left in batch 1: Remote OK's
  sort (spec decision) and location (a suggestion must be picked), TMDB's birthplace (not in its
  structured data), Open Library's three actions behind "verify you are human", Google (blocks headless).
- 2026-11-15 03:38: Open Library full run 7/10 tested: three maps hit /verify_human again, then it refused
  every connection (compound 0/5 on connection errors; it passed 5/5 on 11-14 13:00). Same as 11-14 20:00:
  it blocks this machine after a run's worth of browser visits. Left for several hours.
- 2026-11-15 03:45: TMDB's person page shows "Place of Birth" as a labelled row; its schema.org Person has
  no birthPlace, and a card reads one source per action. Second spec question for Nobel (an action's
  output combining two extracts), not changed.
- 2026-11-15 04:45: Remote OK's location: typing "Europe" shows a suggestion `<div data-location="region_EU">`;
  picking it sends location=region_EU (Enter sends nothing). Same class as the sort (a label people say,
  a value the site sends), and likely Google Flights' airports. Needs (1) the enum-labels spec addition and
  (2) the recorder picking a suggestion and recording each one's label and value. Waiting on Nobel.
- 2026-11-15 06:40: Open Library answers again. Compound and search on the 03:20 run's cards (`--again`,
  mostly its public API): compound 5/5; the search misses are actions that run never mapped (blocked).
- 2026-11-15 08:53: Open Library's second run today: its pages sent the browser to /verify_human from the
  second action on, then it refused connections (1/4 tested, compound 0/5 on connection errors). Plain
  requests get real results at the same time, so it is reacting to the browser, not the request rate;
  pacing doesn't help and the rules don't allow working around it. Not run again today. Its compound tasks
  pass 5/5 on the cards it let us map (06:40).
