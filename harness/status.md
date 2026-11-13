# Harness status

| Site | Actions | Compound | Search top-1 | Search top-3 | Cost | Run |
|---|---|---|---|---|---|---|
| google.com | 0/16 | 0/4 | 2/12 | 2/12 | $7.74 | 2026-11-13 02:38 2802bf9 |
| openlibrary.org | 0/27 | 1/5 | 2/12 | 2/12 | $0.00 | 2026-11-12 22:24 8d1f67a |
| remoteok.com | 1/9 | 2/5 | 3/10 | 3/10 | $2.79 | 2026-11-13 02:50 2802bf9 |
| themoviedb.org | 15/38 | 0/5 | 0/11 | 1/11 | $2.84 | 2026-11-13 03:53 16c9add |
| ycombinator.com | 8/13 | 1/3 | 4/11 | 6/11 | $0.77 | 2026-11-13 04:04 80712d2 |

## google.com

- search_flights: map: the action's response is json, not JSON (server-rendered pages need regex extraction, which flowmap doesn't do yet)
- search_multi_city: map: request_map: {'status': 'ERROR', 'error': 'inputs must map snake_case names to the values to use, e.g. {"query": "x"}'}
- filter_flight_results: map: request_map: {'status': 'ERROR', 'error': 'inputs must map snake_case names to the values to use, e.g. {"query": "x"}'}
- sort_flight_results: map: the agent gave up: I couldn't apply the "Price" sort. The New York to London round-trip search (Sep 10–17, 2027) loaded, but my clicks on the only sort control, "Sorted by top flights, Change sort order.", were blocked twice because they looked like they would change something. I switched to the "Ch
- show_more_flights: map: the response doesn't hold what the page showed (20261113T013412-20d9-real0: the best match covers 0% of the visible values (needs 60%))
- view_flight_details: map: the agent gave up: result_index "1" can't be typed or chosen anywhere on Google Flights, so I couldn't record a step that uses it. The flight details are open on the results page for New York to London, Sep 10–17, 2027. The first result is United UA 122, a nonstop Boeing 787: Newark (EWR) 9:35 AM to
- view_return_flights: map: the agent gave up: The return flights for departing result index 1 (British Airways nonstop, Newark 9:30 PM → Heathrow 9:30 AM next day) are on screen: 9 nonstop returns on Sep 17, from £603 to £4,759 round trip. But the recorder keeps rejecting the result because the input departing_result_index = 
- view_booking_options: map: the agent gave up: The booking options are on screen but I couldn't finish recording: the checker rejected done three times because return_date and result_index weren't entered. Neither value has a field to fill. I ran the search for New York to London on 2027-09-10 as one way, since return_date was
- view_price_insights: map: the response doesn't hold what the page showed (POST request treated as a read because the flow says read; the page showed no results in any real run, so the output is a guess)
- view_date_grid: map: the response doesn't hold what the page showed (POST request treated as a read because the flow says read; the page showed no results in any real run, so the output is a guess)
- view_calendar_prices: map: the agent gave up: The ticket type box already shows "Round trip", and I picked "Round trip" from its list, but the box is a custom control, so it can't be filled or selected as a field, and the recorder doesn't count the click as using the value. The calendar is open for New York to London with dep
- explore_destinations: map: the agent gave up: The flexible-dates picker only offers "Next 6 months" and November through April. October isn't available (it appears to be in the past), so I can't search "1 week in October".
- view_destination_details: map: the agent gave up: Google Travel Explore's date picker only offers "Next 6 months" or the months November through April. October isn't an option, so "1 week in October" can't be chosen exactly. The explore results also showed "Oops, something went wrong."
- view_cheap_flights_from_city: map: the action's response is json, not JSON (server-rendered pages need regex extraction, which flowmap doesn't do yet)
- view_route_info: map: the action's response is json, not JSON (server-rendered pages need regex extraction, which flowmap doesn't do yet)
- track_prices: map: the map didn't finish in time
- Search round-trip flights from San Francisco to Tokyo for Oc: answer lacks ['(?i)(NRT|HND|Narita|Haneda)']: I couldn't do this search. No flight or travel sites are set up in my tools right now; the list of available sites came back empty. So I couldn't search San Francisco to Tokyo round trips for Oct 5–15
- Find one-way flights from Chicago to Miami on Nov 2, sort by: answer lacks ['(?i)(ORD|MDW)', '\\$\\d+']: I couldn't do this. No flight or travel sites are set up in the tools I can use, so I couldn't search Chicago to Miami flights on Nov 2, sort them by price or see where the cheapest one can be booked.
- Explore destinations from London for a weekend in November u: the answer has ['(?i)Amsterdam', '(?i)AMS', '£\\d+'], but no run_action returned it (known, not looked up)
- Search New York to London Sep 10–17, check price insights, t: answer lacks ['(?i)(low|typical|high)', '\\$\\d+']: I couldn't do this because no websites are connected to my tools right now. My search for flight, price-insight and date-grid actions found nothing, and the list of available sites is empty. That mean
- search: cheap flights nyc to london next month: got []
- search: only nonstop flights on united: got []
- search: order flights by shortest duration: got []
- search: what plane and legroom is on this flight: got []
- search: which days are cheapest to fly: got []
- search: where can I go from LA for under $300: got []
- search: fly into paris and out of rome: got []
- search: are prices low right now for this route: got []
- search: which sites sell this ticket: got []
- search: alert me when the fare drops: got []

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

- search_jobs: map: the response doesn't hold what the page showed (20261113T023904-855e-real0: the best match covers 2% of the visible values (needs 60%))
- filter_jobs_by_location: check 1 {'location': 'Worldwide', 'query': 'engineer'}: missing ['Worldwide']
- filter_jobs_by_salary: check 1 {'min_salary': '150000', 'query': 'developer'}: EMPTY: 
- sort_jobs: map: the agent gave up: I sorted the Python search by highest paid, and the page shows the sorted list (https://remoteok.com/?search=python&order_by=salary). Recording keeps failing because the input "highest paid" has to match an option exactly. The dropdown only has "💵 Highest paid" (value "salary"), a
- load_more_jobs: map: the agent gave up: Remote OK loads more jobs through infinite scroll, and I couldn't get page 2 of the dev jobs list to show up in the page snapshot. Pressing End didn't show any new jobs, because the snapshot is cut off after the first ~14 rows. Adding ?offset=20 or ?page=2 to the URL had no effect
- view_job_details: map: the page's HTML doesn't hold what the page showed (20261113T024453-76d3-real0: 'a.preventLink' finds 19% of the visible results (the page may fill them in with scripts))
- view_company_jobs: map: too unsure to write a card (confidence 0.45) (the chosen request was sent before the inputs were entered; the selector was rebuilt from the page's HTML ('a.preventLink'); the page renders its results on the server: they're read from its HTML)
- view_related_jobs: map: the page's HTML doesn't hold what the page showed (20261113T024826-4bc9-real0: 'a.preventLink' finds 41% of the visible results (the page may fill them in with scripts))
- Search for remote Python jobs, pick the first result, and op: answer lacks ['(?i)company|\\$']: I found the first remote Python job, but I couldn't open its details, so I don't have the salary. The first real listing in the Python category on RemoteOK (after a sponsored SafetyWing ad) is **Resea
- Find engineering jobs paying at least $150,000 sorted by hig: the answer has ['\\$\\s?1[5-9]\\d|\\$\\s?[2-9]\\d\\d'], but no run_action returned it (known, not looked up)
- Open GitLab's company page, pick one of its jobs and list it: the answer has ['(?i)gitlab'], but no run_action returned it (known, not looked up)
- search: remote rust developer jobs: got ['filter_jobs_by_salary', 'browse_jobs_by_category', 'filter_jobs_by_location']
- search: only show roles paying over 120k: got ['browse_jobs_by_category']
- search: sort by highest paying: got ['browse_jobs_by_category', 'filter_jobs_by_location', 'filter_jobs_by_salary']
- search: see more results / next page: got ['browse_jobs_by_category', 'filter_jobs_by_location', 'filter_jobs_by_salary']
- search: full description of this job posting: got ['filter_jobs_by_location', 'browse_jobs_by_category', 'filter_jobs_by_salary']
- search: all openings at Automattic: got []

## themoviedb.org

- search_collections: map: the page renders its results on the server, but the replay saw no results on it (the replay may have stopped on a cookie banner or a sign-in page)
- search_companies: map: the request needs cookie '_OT_sm', which no request in the flow sets (it's probably a login cookie: set auth_provider in the flow)
- list_upcoming_movies: check 1 {'page': '2'}: 9 rows, wanted 10
- list_top_rated_movies: map: the mapped actions don't work yet
- browse_popular_tv: map: internal error (Error)
- list_tv_airing_today: map: internal error (Error)
- list_tv_on_the_air: map: internal error (Error)
- list_top_rated_tv: map: internal error (Error)
- list_popular_people: map: internal error (Error)
- get_movie_details: map: internal error (Error)
- get_movie_cast_crew: map: internal error (Error)
- get_movie_reviews: map: internal error (TimeoutError)
- get_movie_videos: map: internal error (Error)
- get_movie_release_dates: map: internal error (Error)
- get_movie_watch_providers: map: internal error (Error)
- get_tv_details: map: internal error (Error)
- list_tv_seasons: map: internal error (Error)
- get_tv_season_episodes: map: internal error (Error)
- get_tv_episode_details: map: the agent gave up: The episode page is open at /tv/1396-breaking-bad/season/1/episode/1, with season_number 1 and episode_number 1 both in the URL. It shows Breaking Bad S1E1 "Pilot": aired January 20, 2008, directed and written by Vince Gilligan, with 17 guest stars. The checker keeps saying season
- list_popular_awards: check 2 {'page': '2'}: BAD_PARAMS: {'code': 'BAD_PARAMS', 'message': 'page: unknown param', 'hint': None, 'step': None, 'retry_after_s': None}
- list_upcoming_awards: check 2 {'page': '2'}: BAD_PARAMS: {'code': 'BAD_PARAMS', 'message': 'page: unknown param', 'hint': None, 'step': None, 'retry_after_s': None}
- view_leaderboard: check 2 {'page': '1'}: BAD_PARAMS: {'code': 'BAD_PARAMS', 'message': 'page: unknown param', 'hint': None, 'step': None, 'retry_after_s': None}
- browse_support_forums: different inputs gave the same results
- Search movies for 'Fight Club', open the 1999 film's details: answer lacks ['David Fincher']: I couldn't get the director or release year, because the tools don't include a way to open a movie's details page. Searching themoviedb.org for "Fight Club" turned up two movies with that exact title:
- Search TV shows for 'Breaking Bad', open the show, list its : answer lacks ['Felina']: I found Breaking Bad on TMDB (themoviedb.org) as the first search result, show ID 1396 (/tv/1396-breaking-bad). I couldn't do the rest. The site's tools have no way to open the show's details page, li
- Search people for 'Tom Hanks', open his profile, and state h: answer lacks ['Concord, California', '1956']: I couldn't get Tom Hanks's birthplace or birth year from the site. Searching people for "Tom Hanks" on TMDB found his profile (person ID 31, /person/31-tom-hanks). But the profile tool only returns th
- Search movies for 'The Matrix', open the 1999 movie, then op: the answer has ['Keanu Reeves', 'Neo'], but no run_action returned it (known, not looked up)
- Search collections for 'Harry Potter', open the collection, : answer lacks ['2001']: The first film in the Harry Potter Collection is **Harry Potter and the Philosopher's Stone** (/movie/671). TMDB doesn't have a search just for collections, so I ran a general search for "Harry Potter
- search: find a film by its title: got ['browse_popular_movies', 'get_collection_details', 'get_company_details']
- search: who played in Inception full cast list: got ['get_tv_cast_crew', 'list_discussions', 'list_genre_movies']
- search: best rated movies of all time: got ['list_keyword_movies', 'search_all', 'browse_popular_movies']
- search: what TV shows have new episodes today: got ['search_tv_shows', 'get_tv_cast_crew', 'list_popular_awards']
- search: episode list for season 2 of a series: got ['list_keyword_movies', 'get_tv_cast_crew', 'list_discussions']
- search: actor biography and birthday: got ['get_tv_cast_crew', 'browse_popular_movies', 'browse_support_forums']
- search: movies coming out soon in cinemas: got ['list_genre_movies', 'list_keyword_movies', 'list_now_playing_movies']
- search: where can I stream this movie: got ['list_movie_discussions', 'list_discussions', 'list_genre_movies']

## ycombinator.com

- list_ask_hn: check 1 {'page': 2}: 2 rows, wanted 10
- list_jobs: different inputs gave the same results
- get_item: map: get_item wasn't saved: it would hold personal data (id), with no public stand-in
- get_user_profile: check 1 {'id': 'gumby'}: missing ['karma']
- list_user_comments: check 1 {'id': 'gumby'}: missing ['gumby']
- On Hacker News, open the profile of user pg and tell me when: the answer has ['(?i)karma'], but no run_action returned it (known, not looked up)
- On Hacker News, list the stories submitted from rust-lang.or: the answer has ['(?i)comment'], but no run_action returned it (known, not looked up)
- search: what's on hacker news right now: got ['list_newest_comments', 'list_user_comments', 'get_user_profile']
- search: latest submissions just posted: got ['list_user_submissions', 'list_ask_hn', 'list_newest_comments']
- search: read the comment thread on a story: got ['list_newest_comments', 'list_user_comments', 'list_front_page']
