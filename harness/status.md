# Harness status

| Site | Actions | Compound | Search top-1 | Search top-3 | Cost | Run |
|---|---|---|---|---|---|---|
| google.com | 0/15 | 0/4 | 2/11 | 2/11 | $7.40 | 2026-11-13 05:28 4ee1a4d |
| openlibrary.org | 0/27 | 1/5 | 2/12 | 2/12 | $0.00 | 2026-11-12 22:24 8d1f67a |
| remoteok.com | 4/9 | 1/5 | 3/10 | 3/10 | $1.28 | 2026-11-13 08:55 ade0658 |
| themoviedb.org | 27/34 | 0/5 | 6/11 | 8/11 | $1.73 | 2026-11-13 08:23 b2a513b |
| ycombinator.com | 2/13 | 0/3 | 2/11 | 2/11 | $0.54 | 2026-11-13 09:06 4131bb8 |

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

- search_books: map: request_map: {'status': 'ERROR', 'error': 'inputs must map snake_case names to the values to use, e.g. {"query": "x"}'}
- search_books_filtered: map: request_map: {'status': 'ERROR', 'error': 'inputs must map snake_case names to the values to use, e.g. {"query": "x"}'}
- search_books_page: map: request_map: {'status': 'ERROR', 'error': 'inputs must map snake_case names to the values to use, e.g. {"query": "x"}'}
- advanced_search_books: map: the agent gave up: After submitting the search (title "the hobbit", author "tolkien"), Open Library opened a "Human Verification" page with a "Verify you are human" button instead of showing results. I didn't click it, because the check is there to stop automated tools, so the results can't be reach
- search_authors: map: request_map: {'status': 'ERROR', 'error': 'inputs must map snake_case names to the values to use, e.g. {"query": "x"}'}
- search_subjects: map: request_map: {'status': 'ERROR', 'error': 'inputs must map snake_case names to the values to use, e.g. {"query": "x"}'}
- search_lists: map: request_map: {'status': 'ERROR', 'error': 'inputs must map snake_case names to the values to use, e.g. {"query": "x"}'}
- search_inside_books: map: request_map: {'status': 'ERROR', 'error': 'inputs must map snake_case names to the values to use, e.g. {"query": "x"}'}
- view_work: map: the agent gave up: Opening /works/OL27448W redirects to a "Human Verification" page that asks the visitor to verify they are human. It's a check against automated visitors, so I didn't click through it. The work page can't be reached until a person completes the check.
- list_work_editions: map: the agent gave up: Open Library is showing a "Verify you are human" check before the work page will load, so I can't reach the editions table. The editions data loaded once (253 editions), but its titles couldn't be recorded as results.
- view_edition: map: internal error (Error)
- lookup_isbn: map: internal error (Error)
- view_author: map: internal error (Error)
- list_author_works: map: internal error (Error)
- browse_subject: map: internal error (Error)
- list_subjects: map: internal error (Error)
- view_trending: map: internal error (Error)
- view_list: map: internal error (Error)
- browse_lists: map: internal error (Error)
- browse_publisher: map: internal error (Error)
- browse_language: map: internal error (Error)
- library_explorer: map: internal error (Error)
- browse_collections: map: internal error (Error)
- recent_changes: map: internal error (Error)
- view_page_history: map: internal error (Error)
- random_book: map: internal error (Error)
- view_book_talks: map: internal error (Error)
- Search authors for 'J.R.R. Tolkien', open the top author, li: answer lacks ['1937']: I couldn't do this. No websites are set up for me to use right now, so I can't search for authors, open J.R.R. Tolkien's page, list his works or look up when *The Hobbit* was first published. A search
- Search books for 'Pride and Prejudice', open the work, and r: answer lacks ['Jane Austen', '1813']: I couldn't do this. The tools have no websites set up at all: the list of available sites came back empty, and searching for a book-search action found nothing. So I couldn't search for "Pride and Pre
- Look up ISBN 9780441013593, follow it to its work, and repor: answer lacks ['Dune', 'Frank Herbert', '1920']: I couldn't do this lookup. No websites are set up for me to use, so I had no way to look up ISBN 9780441013593, follow it to its work, or check the author's page. That means I can't give you the title
- Search subjects for 'whales', open the subject page, pick th: answer lacks ['Melville|Herman']: I couldn't do this. There are no websites set up for me to use, and searching for a "search subjects" action returned nothing. So I couldn't search subjects for "whales", open the subject page or find
- search: find books about the french revolution: got []
- search: who wrote dune and when were they born: got []
- search: look up a book from its ISBN number: got []
- search: what's popular this week: got []
- search: every edition of Moby Dick: got []
- search: find a quote inside the text of books: got []
- search: spanish-language books sorted newest first: got []
- search: all books by Agatha Christie: got []
- search: browse the fantasy subject: got []
- search: reader lists of mystery novels: got []

## remoteok.com

- filter_jobs_by_location: map: too unsure to write a card (confidence 0.45) (the page renders its results on the server: they're read from its HTML; dropped header 'accept': it changes per run and I can't find where it comes from; query 'tags' is sent in some runs only)
- sort_jobs: map: the agent gave up: The "python" search is sorted by Highest paid (URL has order_by=salary), but the recorder would not accept it. It says the "highest paid" sort value was never used. The dropdown option is labelled "💵 Highest paid", and selecting by the plain text "highest paid" timed out.
- view_job_details: map: no request carries the inputs or what the page showed (is the action's request sent from another site, or does the page render it on the server?)
- view_company_jobs: map: the request that shows the results doesn't use the inputs (company never reach it: the results may come from a page opened before them)
- view_related_jobs: map: input 'job_title' is chosen from a list: give a second real value for it
- Search for remote Python jobs, pick the first result, and op: the answer has ['(?i)company|\\$'], but no run_action returned it (known, not looked up)
- List remote design jobs open to Europe, open one, and say wh: the answer has ['(?i)europe|worldwide|timezone'], but no run_action returned it (known, not looked up)
- Find engineering jobs paying at least $150,000 sorted by hig: the answer has ['\\$\\s?1[5-9]\\d|\\$\\s?[2-9]\\d\\d'], but no run_action returned it (known, not looked up)
- Open GitLab's company page, pick one of its jobs and list it: the answer has ['(?i)gitlab'], but no run_action returned it (known, not looked up)
- search: remote rust developer jobs: got ['browse_jobs_by_category', 'filter_jobs_by_salary', 'load_more_jobs']
- search: jobs I can do from Europe: got ['browse_jobs_by_category', 'filter_jobs_by_salary', 'load_more_jobs']
- search: only show roles paying over 120k: got []
- search: sort by highest paying: got ['browse_jobs_by_category', 'filter_jobs_by_salary', 'search_jobs']
- search: full description of this job posting: got ['search_jobs', 'browse_jobs_by_category', 'filter_jobs_by_salary']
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

- list_newest_stories: map: no request carries the inputs or what the page showed (is the action's request sent from another site, or does the page render it on the server?)
- list_past_front_page: map: the mapped actions don't work yet
- list_newest_comments: map: no request carries the inputs or what the page showed (is the action's request sent from another site, or does the page render it on the server?)
- list_ask_hn: map: the agent gave up: The Ask HN page at news.ycombinator.com/ask only shows "Sorry." and no posts. I tried the plain URL and the version with ?p=1, and both gave the same result.
- list_jobs: map: no request carries the inputs or what the page showed (is the action's request sent from another site, or does the page render it on the server?)
- list_best_stories: map: the agent gave up: Loading the best page with the page=1 parameter (best?p=1) returned a "Sorry." error page. The default /best page already showed page 1, but the parameter couldn't be applied.
- list_stories_from_site: map: replaying example {"site": "Jensen Huang resigns"} gave PAGE_CHANGED (GET /from returned content type 'text/plain; charset=utf-8', expected html; needs SUCCESS with at least 1 items)
- get_item: map: get_item wasn't saved: it would hold personal data (id), with no public stand-in
- get_user_profile: map: the agent gave up: The profile page for id=PaulHoule only shows "Sorry." in place of the user's profile details, so I couldn't read them.
- list_user_submissions: map: the agent gave up: The site returns only "Sorry." for the submitted page for PaulHoule, so I couldn't list the stories.
- list_user_comments: map: the agent gave up: The site returned only "Sorry." for both the threads and comments pages for PaulHoule, so no comments could be listed.
- On Hacker News, open the profile of user pg and tell me when: answer lacks ['(?i)2006|oct']: I couldn't get pg's profile. The only Hacker News actions available to me are `list_front_page` and `list_show_hn`, and neither one looks up a user profile. So I can't tell you when the account was cr
- On Hacker News, list the stories submitted from rust-lang.or: the answer has ['(?i)comment'], but no run_action returned it (known, not looked up)
- On Hacker News, find the newest Ask HN post, open it, and te: the answer has ['(?i)ask hn'], but no run_action returned it (known, not looked up)
- search: latest submissions just posted: got ['list_show_hn']
- search: HN front page from last week on a certain date: got ['list_front_page', 'list_show_hn']
- search: show me Ask HN questions: got ['list_show_hn']
- search: startup job openings at YC companies: got ['list_show_hn']
- search: read the comment thread on a story: got ['list_front_page', 'list_show_hn']
- search: how much karma does this user have: got []
- search: all articles submitted from nature.com: got ['list_front_page', 'list_show_hn']
