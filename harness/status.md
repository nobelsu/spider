# Harness status

| Site | Actions | Compound | Search top-1 | Search top-3 | Cost | Run |
|---|---|---|---|---|---|---|
| google.com | 0/15 | 0/4 | 2/11 | 2/11 | $7.40 | 2026-11-13 05:28 4ee1a4d |
| openlibrary.org | 14/20 | 0/5 | 9/12 | 9/12 | $0.61 | 2026-11-14 09:22 4a3a7ab |
| remoteok.com | 4/9 | 3/5 | 4/10 | 4/10 | $1.33 | 2026-11-14 11:20 646872d |
| themoviedb.org | 23/25 | 0/5 | 5/11 | 5/11 | $1.44 | 2026-11-14 11:40 646872d |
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

- advanced_search_books: map: the agent gave up: The search led to a "Human Verification" page asking me to verify I am human. I did not attempt it.
- list_work_editions: check 2 {'work_id': 'OL893415W'}: ERROR: {'code': 'ERROR', 'message': "HTTP 404 from GET /works/OL893415W/editions.json; the action's example returned SUCCESS, so the input was probably bad", 'hint': N
- browse_subject: check 2 {'subject': 'place:london'}: missing ['London']
- list_subjects: different inputs gave the same results
- browse_lists: map: the agent gave up: Loading page 1 of the lists (/lists?page=1) redirected to a "Verify you are human" check. I did not click or try to get past it.
- browse_language: check 1 {'lang': 'spa'}: 1 rows, wanted 5
- library_explorer: not run: https://openlibrary.org/ didn't answer for 10 minutes
- browse_collections: not run: the site was down
- recent_changes: not run: the site was down
- view_page_history: not run: the site was down
- random_book: not run: the site was down
- view_book_talks: not run: the site was down
- Search authors for 'J.R.R. Tolkien', open the top author, li: answer lacks ['1937']: I couldn't complete this task. Every Open Library request failed with "could not connect: All connection attempts failed". That includes the author search for "J.R.R. Tolkien", which I tried twice. It
- Search books for 'Pride and Prejudice', open the work, and r: the answer has ['Jane Austen', '1813'], but no run_action returned it (known, not looked up)
- Look up ISBN 9780441013593, follow it to its work, and repor: answer lacks ['1920']: I couldn't complete this lookup. Open Library didn't respond to any of my requests.

I tried the ISBN lookup twice and then a search on the ISBN. Each attempt failed with the same error: "could not co
- Search subjects for 'whales', open the subject page, pick th: answer lacks ['Melville|Herman']: I couldn't complete this task. Open Library didn't respond to any of my requests. The subject search for "whales" failed twice, and so did opening the "whales" subject page directly. Each time the err
- Search books for 'Adventures of Huckleberry Finn', open the : the answer has ['Mark Twain', 'Samuel (Langhorne )?Clemens'], but no run_action returned it (known, not looked up)
- search: who wrote dune and when were they born: got []
- search: all books by Agatha Christie: got ['search_books', 'search_books_filtered', 'search_books_page']

## remoteok.com

- filter_jobs_by_location: map: too unsure to write a card (confidence 0.25) (the page renders its results on the server: they're read from its HTML; query 'location' changes per run and I can't find where it comes from; dropped header 'accept': it changes per run and I can't find where it comes from)
- sort_jobs: map: a choice never reaches the request (sort: the page may apply it with scripts, so the action couldn't)
- view_job_details: map: two requests fit equally well (GET remoteok.com/; GET remoteok.com/remote-jobs/remote-senior-software-engineer-klardaten-1137571)
- view_company_jobs: map: the request that shows the results doesn't use the inputs (company never reach it: the results may come from a page opened before them)
- view_related_jobs: map: the page's HTML doesn't hold what the page showed (20261114T111855-e765-real0: 'td.company.position a.preventLink' finds 44% of the visible results (the page may fill them in with scripts))
- Search for remote Python jobs, pick the first result, and op: answer lacks ['(?i)company|\\$']: The first result for "python" on RemoteOK is **Research Engineer Privacy and Anonymization** at **Pragmatike**. The listing shows no salary. Both the minimum and maximum come back as 0, which usually 
- Open GitLab's company page, pick one of its jobs and list it: the answer has ['(?i)gitlab'], but no run_action returned it (known, not looked up)
- search: remote rust developer jobs: got ['browse_jobs_by_category', 'filter_jobs_by_salary', 'load_more_jobs']
- search: jobs I can do from Europe: got ['browse_jobs_by_category', 'filter_jobs_by_salary', 'load_more_jobs']
- search: only show roles paying over 120k: got []
- search: sort by highest paying: got []
- search: full description of this job posting: got ['load_more_jobs', 'filter_jobs_by_salary', 'search_jobs']
- search: all openings at Automattic: got []

## themoviedb.org

- get_tv_episode_details: map: the agent gave up: The episode page keeps returning "Too Many Requests (429)". TMDB is throttling the requests, so the episode details never loaded.
- get_tv_cast_crew: map: the agent gave up: TMDb keeps returning 429 Too Many Requests for the cast page after two tries, so the cast and crew list never loaded.
- get_person_details: not run: the site answers 429
- get_collection_details: not run: the site was down
- list_keyword_movies: not run: the site was down
- list_genre_movies: not run: the site was down
- get_company_details: not run: the site was down
- list_popular_awards: not run: the site was down
- list_upcoming_awards: not run: the site was down
- list_discussions: not run: the site was down
- list_movie_discussions: not run: the site was down
- view_leaderboard: not run: the site was down
- browse_support_forums: not run: the site was down
- Search movies for 'Fight Club', open the 1999 film's details: answer lacks ['David Fincher', '1999']: I couldn't get the director or release year. TMDB rate-limited every request I made, and the site said to retry in about 10,300 seconds (nearly 3 hours). That covered both movie searches and the detai
- Search TV shows for 'Breaking Bad', open the show, list its : answer lacks ['Felina']: I couldn't get the final episode title for season 5. TMDB rate-limited every request I made with HTTP 429. That covered the search for "Breaking Bad", the season list for the show (ID 1396), and the s
- Search people for 'Tom Hanks', open his profile, and state h: answer lacks ['Concord, California', '1956']: I couldn't get Tom Hanks's birthplace or birth year. The People search on themoviedb.org returned a rate-limit error (HTTP 429) both times I tried. The site says to retry in about 10,270 seconds, whic
- Search movies for 'The Matrix', open the 1999 movie, then op: the answer has ['Keanu Reeves', 'Neo'], but no run_action returned it (known, not looked up)
- Search collections for 'Harry Potter', open the collection, : answer lacks ["Philosopher's Stone|Sorcerer's Stone", '2001']: I couldn't do this. TMDB's collection search returned a rate-limit error (HTTP 429) on both attempts. It says to retry in about 10,250 seconds, or roughly 2.8 hours. Because the search failed, I could
- search: find a film by its title: got ['list_popular_people', 'get_movie_details', 'get_movie_reviews']
- search: actor biography and birthday: got ['get_movie_cast_crew', 'list_popular_people', 'search_people']
- search: movies coming out soon in cinemas: got ['get_movie_cast_crew', 'get_movie_details', 'get_movie_release_dates']
- search: all films in the Star Wars franchise: got ['list_popular_people', 'list_now_playing_movies', 'list_top_rated_movies']

## ycombinator.com

- list_newest_stories: check 1 {'page': 2}: BAD_PARAMS: {'code': 'BAD_PARAMS', 'message': 'page: must be a string', 'hint': None, 'step': None, 'retry_after_s': None}
- list_ask_hn: check 1 {'page': 2}: 5 rows, wanted 10
- list_jobs: map: the mapped actions don't work yet
- get_item: map: get_item wasn't saved: it would hold personal data (id), with no public stand-in
- list_user_comments: check 1 {'id': 'gumby'}: missing ['gumby']
- search: latest submissions just posted: got ['list_user_submissions', 'get_user_profile', 'list_ask_hn']
- search: startup job openings at YC companies: got ['list_ask_hn', 'list_best_stories']
- search: read the comment thread on a story: got ['list_newest_comments', 'get_user_profile', 'list_front_page']
