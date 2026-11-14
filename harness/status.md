# Harness status

| Site | Actions | Compound | Search top-1 | Search top-3 | Cost | Run |
|---|---|---|---|---|---|---|
| google.com | 0/15 | 0/4 | 2/11 | 2/11 | $7.40 | 2026-11-13 05:28 4ee1a4d |
| openlibrary.org | 13/22 | 0/5 | 4/12 | 6/12 | $0.79 | 2026-11-13 16:04 0229d05 |
| remoteok.com | 3/9 | 1/5 | 3/10 | 3/10 | $1.95 | 2026-11-13 16:40 0229d05 |
| themoviedb.org | 27/34 | 0/5 | 6/11 | 8/11 | $1.73 | 2026-11-13 08:23 b2a513b |
| ycombinator.com | 8/13 | 3/3 | 4/11 | 6/11 | $1.01 | 2026-11-13 16:22 0229d05 |

## google.com

- search_flights: map: the agent gave up: Google Flights set up the search correctly (New York to London, Sep 10 to Sep 17 2027, 1 passenger, Economy). The results area only says "No results returned. Oops, something went wrong," even after I reloaded.
- search_multi_city: map: the task wasn't done in 30 turns
- filter_flight_results: map: the agent gave up: Filters were applied (nonstop, British Airways, 06:00-12:00 departure), but Google Flights returned "No results returned. Oops, something went wrong." even after reload.
- sort_flight_results: map: the agent gave up: The search results loaded, but I couldn't change the sort order. The tool wouldn't let me click the "Sorted by top flights" control because this task is marked read-only and the click was treated as a change. The page is still on the default "Top flights" order.
- show_more_flights: map: the agent gave up: Google Flights search for New York to London (2027-09-10 to 2027-09-17) returns "No results returned. Oops, something went wrong." even after reloading, so there is no results list to expand.
- view_flight_details: map: every replay of the recording failed: step 13 (click) failed: TimeoutError: Locator.click: Timeout 10000ms exceeded.
- view_return_flights: map: the agent gave up: Google Flights returned "Oops, something went wrong" with no results, even after reloading, so I couldn't select a departing flight or see the return options.
- view_booking_options: map: the agent gave up: The booking options page for the selected itinerary loaded, but the task checker keeps rejecting my result because it says the result_index input was never used. I can't fix that, so I'm stopping.
- view_price_insights: map: the agent gave up: Google Flights returned "Oops, something went wrong" with no results after searching and reloading. The price insights (low/typical/high, typical range, price history graph) never appeared.
- view_date_grid: map: the agent gave up: Google Flights returns "Oops, something went wrong" with no results, so the date grid can't be shown.
- view_calendar_prices: map: every replay of the recording failed: step 10 (click) failed: TimeoutError: Locator.click: Timeout 10000ms exceeded.
- explore_destinations: map: the task wasn't done in 30 turns
- view_destination_details: map: the task wasn't done in 30 turns
- view_cheap_flights_from_city: map: no request carries the inputs or what the page showed (is the action's request sent from another site, or does the page render it on the server?)
- view_route_info: map: the action's response is json, not JSON (server-rendered pages need regex extraction, which flowmap doesn't do yet)
- Search round-trip flights from San Francisco to Tokyo for Oc: answer lacks ['(?i)(NRT|HND|Narita|Haneda)']: I can't do this search. No sites are set up in the tools I have, and the action search for round-trip flights returned nothing. So I couldn't search San Francisco to Tokyo flights for Oct 5–15, filter
- Find one-way flights from Chicago to Miami on Nov 2, sort by: answer lacks ['(?i)(ORD|MDW)', '\\$\\d+']: I couldn't do this. The tools I have don't include any flight-search site, and the list of available sites came back empty. I couldn't search Chicago to Miami flights for Nov 2, sort them by price, or
- Explore destinations from London for a weekend in November u: the answer has ['(?i)Amsterdam', '(?i)AMS', '£\\d+'], but no run_action returned it (known, not looked up)
- Search New York to London Sep 10–17, check price insights, t: answer lacks ['(?i)(low|typical|high)', '\\$\\d+']: I can't do this task. No sites are available through my tools, and searching for flight actions returned nothing. I haven't searched New York to London for Sep 10–17, checked price insights, or looked
- search: cheap flights nyc to london next month: got []
- search: only nonstop flights on united: got []
- search: order flights by shortest duration: got []
- search: what plane and legroom is on this flight: got []
- search: which days are cheapest to fly: got []
- search: where can I go from LA for under $300: got []
- search: fly into paris and out of rome: got []
- search: are prices low right now for this route: got []
- search: which sites sell this ticket: got []

## openlibrary.org

- search_books_filtered: check 1 {'q': 'harry potter', 'language': 'spa', 'sort': 'old'}: BAD_PARAMS: {'code': 'BAD_PARAMS', 'message': 'has_fulltext: required', 'hint': None, 'step': None, 'retry_after_s': None}
- advanced_search_books: map: the agent gave up: Search redirected to a "Verify you are human" check page. I can't complete that check, so I couldn't get the results.
- list_work_editions: check 2 {'work_id': 'OL893415W'}: ERROR: {'code': 'ERROR', 'message': "HTTP 404 from GET /works/OL893415W/editions.json; the action's example returned SUCCESS, so the input was probably bad", 'hint': N
- lookup_isbn: map: lookup_isbn wasn't saved: it would hold personal data (isbn), with no public stand-in
- browse_subject: check 1 {'subject': 'romance'}: missing ['Romance']
- list_subjects: different inputs gave the same results
- view_list: map: the agent gave up: The page /people/seabelis/lists/OL1L returned "404 - Page Not Found". That list doesn't exist on openlibrary.org, so there's no list name, description, owner or contents to read.
- browse_lists: check 2 {'page': '2'}: BAD_PARAMS: {'code': 'BAD_PARAMS', 'message': 'page: unknown param', 'hint': None, 'step': None, 'retry_after_s': None}
- library_explorer: map: every replay of the recording failed: step 1 (goto) failed: TimeoutError: Page.goto: Timeout 30000ms exceeded.
- browse_collections: not run: https://openlibrary.org/ didn't answer for 10 minutes
- recent_changes: not run: the site was down
- view_page_history: not run: the site was down
- random_book: not run: the site was down
- view_book_talks: not run: the site was down
- Search authors for 'J.R.R. Tolkien', open the top author, li: answer lacks ['1937']: I couldn't complete this task. Every Open Library request failed with a connection error ("could not connect: All connection attempts failed"). That includes the author search, which I tried three tim
- Search books for 'Pride and Prejudice', open the work, and r: answer lacks ['Jane Austen', '1813']: I couldn't complete this. Open Library's search failed every time I tried it. `search_books` failed twice and `search_books_page` failed once, each with the error "could not connect: All connection at
- Look up ISBN 9780441013593, follow it to its work, and repor: answer lacks ['1920']: I couldn't complete this lookup. Every Open Library search I tried failed with a connection error, and none of the tools can look up an ISBN directly. I tried the book search three ways and an author 
- Search subjects for 'whales', open the subject page, pick th: answer lacks ['Melville|Herman']: I couldn't find the author, because Open Library wouldn't load. The subject search for "whales" failed twice, and opening the "whales" subject page directly failed once. Each time the error was "could
- Search books for 'Adventures of Huckleberry Finn', open the : the answer has ['Mark Twain', 'Samuel (Langhorne )?Clemens'], but no run_action returned it (known, not looked up)
- search: who wrote dune and when were they born: got ['browse_language', 'browse_lists', 'browse_publisher']
- search: look up a book from its ISBN number: got ['browse_subject', 'search_subjects', 'browse_language']
- search: what's popular this week: got ['browse_language', 'browse_lists', 'browse_publisher']
- search: all books by Agatha Christie: got ['search_books', 'search_books_filtered', 'search_books_page']

## remoteok.com

- search_jobs: check 1 {'query': 'react'}: ERROR: {'code': 'ERROR', 'message': 'timeout on GET /api: no response within 10.0s (after one retry)', 'hint': None, 'step': 'api', 'retry_after_s': None}
- filter_jobs_by_location: map: too unsure to write a card (confidence 0.25) (the page renders its results on the server: they're read from its HTML; query 'location' changes per run and I can't find where it comes from; dropped header 'accept': it changes per run and I can't find where it comes from)
- sort_jobs: map: too unsure to write a card (confidence 0.45) (the chosen request was sent before the inputs were entered; the page renders its results on the server: they're read from its HTML; dropped header 'accept': it changes per run and I can't find where it comes from)
- view_job_details: map: every replay of the recording failed: step 1 (goto) failed: TimeoutError: Page.goto: Timeout 30000ms exceeded.
- view_company_jobs: map: the request that shows the results doesn't use the inputs (company never reach it: the results may come from a page opened before them)
- view_related_jobs: map: the page's HTML doesn't hold what the page showed (20261113T163810-b130-real0: 'td.company.position a.preventLink' finds 42% of the visible results (the page may fill them in with scripts))
- Search for remote Python jobs, pick the first result, and op: answer lacks ['(?i)company|\\$']: The first result for "python" on RemoteOK is **Research Engineer Privacy and Anonymization** at **Pragmatike**. The listing shows no salary. Both the minimum and maximum come back as 0, so none was pu
- List remote design jobs open to Europe, open one, and say wh: the answer has ['(?i)europe|worldwide|timezone'], but no run_action returned it (known, not looked up)
- Find engineering jobs paying at least $150,000 sorted by hig: the answer has ['\\$\\s?1[5-9]\\d|\\$\\s?[2-9]\\d\\d'], but no run_action returned it (known, not looked up)
- Open GitLab's company page, pick one of its jobs and list it: the answer has ['(?i)gitlab'], but no run_action returned it (known, not looked up)
- search: remote rust developer jobs: got ['browse_jobs_by_category', 'filter_jobs_by_salary', 'load_more_jobs']
- search: jobs I can do from Europe: got ['browse_jobs_by_category', 'filter_jobs_by_salary', 'load_more_jobs']
- search: only show roles paying over 120k: got []
- search: sort by highest paying: got ['browse_jobs_by_category', 'filter_jobs_by_salary', 'search_jobs']
- search: full description of this job posting: got ['filter_jobs_by_salary', 'load_more_jobs', 'search_jobs']
- search: all openings at Automattic: got []

## themoviedb.org

- search_collections: map: the page renders its results on the server, but the replay saw no results on it (the replay may have stopped on a cookie banner or a sign-in page)
- browse_popular_movies: different inputs gave the same results
- list_upcoming_movies: check 1 {'page': '2'}: 9 rows, wanted 10
- browse_popular_tv: different inputs gave the same results
- get_movie_release_dates: map: the page renders its results on the server, but the replay saw no results on it (the replay may have stopped on a cookie banner or a sign-in page)
- list_popular_awards: check 2 {'page': '2'}: BAD_PARAMS: {'code': 'BAD_PARAMS', 'message': 'page: unknown param', 'hint': None, 'step': None, 'retry_after_s': None}
- list_upcoming_awards: check 2 {'page': '2'}: BAD_PARAMS: {'code': 'BAD_PARAMS', 'message': 'page: unknown param', 'hint': None, 'step': None, 'retry_after_s': None}
- list_discussions: not run: the site answers 429
- list_movie_discussions: not run: the site was down
- view_leaderboard: not run: the site was down
- browse_support_forums: not run: the site was down
- Search movies for 'Fight Club', open the 1999 film's details: answer lacks ['David Fincher', '1999']: I couldn't find the director or release year for 'Fight Club'. Both TMDB searches I tried (`search_movies` and `search_all`) came back rate-limited (HTTP 429). The site said to retry in about 26,000 s
- Search TV shows for 'Breaking Bad', open the show, list its : answer lacks ['Felina']: I couldn't get the final episode title of Breaking Bad season 5. themoviedb.org rate-limited every request I made (HTTP 429): the search, the season list and the season 5 episode list. It asked me to 
- Search people for 'Tom Hanks', open his profile, and state h: answer lacks ['Concord, California', '1956']: I couldn't do this. The People search on themoviedb.org returned a rate-limit error (HTTP 429) and asked me to retry in about 7 hours. Because of that I never got Tom Hanks's profile link. The tools I
- Search movies for 'The Matrix', open the 1999 movie, then op: the answer has ['Keanu Reeves', 'Neo'], but no run_action returned it (known, not looked up)
- Search collections for 'Harry Potter', open the collection, : answer lacks ["Philosopher's Stone|Sorcerer's Stone", '2001']: I couldn't finish this. The site rate-limited the collection page request (HTTP 429) and asked for a retry in about 7 hours (25,966 seconds).

There's also no tool for searching collections by name. I
- search: find a film by its title: got ['browse_popular_movies', 'browse_popular_tv', 'get_collection_details']

## ycombinator.com

- list_newest_stories: check 1 {'page': 2}: BAD_PARAMS: {'code': 'BAD_PARAMS', 'message': 'page: must be a string', 'hint': None, 'step': None, 'retry_after_s': None}
- list_ask_hn: check 1 {'page': 2}: 5 rows, wanted 10
- list_jobs: map: the mapped actions don't work yet
- get_item: map: get_item wasn't saved: it would hold personal data (id), with no public stand-in
- list_user_comments: check 1 {'id': 'gumby'}: missing ['gumby']
- search: latest submissions just posted: got ['list_user_submissions', 'get_user_profile', 'list_ask_hn']
- search: startup job openings at YC companies: got ['list_ask_hn', 'list_best_stories']
- search: read the comment thread on a story: got ['list_newest_comments', 'get_user_profile', 'list_front_page']
