# Harness status

| Site | Actions | Compound | Search top-1 | Search top-3 | Run |
|---|---|---|---|---|---|
| google.com | 0/16 | 2/4 | 2/12 | 2/12 | 2026-11-12 23:02 6c6fa53 |
| openlibrary.org | 0/27 | 1/5 | 2/12 | 2/12 | 2026-11-12 22:24 8d1f67a |
| remoteok.com | 1/9 | 4/5 | 3/10 | 3/10 | 2026-11-12 23:12 6c6fa53 |
| themoviedb.org | 2/38 | 4/5 | 0/11 | 0/11 | 2026-11-13 00:11 6c6fa53 |
| ycombinator.com | 3/13 | 2/3 | 3/11 | 3/11 | 2026-11-12 22:22 8d1f67a |

## google.com

- search_flights: map: the action's response is json, not JSON (server-rendered pages need regex extraction, which flowmap doesn't do yet)
- search_multi_city: map: request_map: {'status': 'ERROR', 'error': 'inputs must map snake_case names to the values to use, e.g. {"query": "x"}'}
- filter_flight_results: map: request_map: {'status': 'ERROR', 'error': 'inputs must map snake_case names to the values to use, e.g. {"query": "x"}'}
- sort_flight_results: map: the agent gave up: Google's cookie consent page blocks all access to Google Flights. Submitting consent (POST to consent.google.com/save) is held back in this mode, so the flight search and sort can't be reached.
- show_more_flights: map: the action's response is json, not JSON (server-rendered pages need regex extraction, which flowmap doesn't do yet)
- view_flight_details: map: the agent gave up: The itinerary is on screen, but the recording check still fails on result_index "1". The page has no field or dropdown that takes a result number, so the index can't be typed or picked. The only way to use it is to choose which result to open. I opened result 1 counting from 0: BA
- view_return_flights: map: every replay of the recording failed: step 4 (click) failed: TimeoutError: Locator.click: Timeout 10000ms exceeded.
- view_booking_options: map: the agent gave up: The booking options page is open for the first result (result_index "1") of a one-way New York to London search on Fri, Sep 10, 2027: a 1-stop trip on American and British Airways via Toronto, 4:57 PM to 10:15 AM the next day. There are 2 places to book it:
1. American Airlines (a
- view_price_insights: map: the response doesn't hold what the page showed (POST request treated as a read because the flow says read)
- view_date_grid: map: the response doesn't hold what the page showed (POST request treated as a read because the flow says read; the page showed no results in any real run, so the output is a guess)
- view_calendar_prices: map: the agent gave up: The departure calendar for New York to London is open with the ticket type showing "Round trip", but I couldn't show the lowest daily prices for September 2027. Typing "2027-09" into Departure didn't move the calendar, and the page view stops in early February 2027, so September n
- explore_destinations: map: the agent gave up: The flexible-dates picker only lets you choose "Next 6 months" or a month from November to April. October isn't offered, so "1 week in October" can't be selected.
- view_destination_details: map: the agent gave up: Google Flights Explore only offers flexible dates from November through April (the next 6 months). October isn't available, so the "1 week in October" timeframe can't be chosen.
- view_cheap_flights_from_city: map: the action's response is json, not JSON (server-rendered pages need regex extraction, which flowmap doesn't do yet)
- view_route_info: map: the action's response is json, not JSON (server-rendered pages need regex extraction, which flowmap doesn't do yet)
- track_prices: map: the map didn't finish in time
- Find one-way flights from Chicago to Miami on Nov 2, sort by: answer lacks ['(?i)(ORD|MDW)', '\\$\\d+']: I couldn't do this one. There are no flight-search websites set up in my tools, so I couldn't search for one-way flights from Chicago to Miami on Nov 2, sort them by price, or check where the cheapest
- Search New York to London Sep 10–17, check price insights, t: answer lacks ['(?i)(low|typical|high)', '\\$\\d+']: I couldn't do this search. No websites are set up for me to use, and a search for flight search, price insights and date grid actions found nothing. Because of that, I don't have any prices or cheaper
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

- search_jobs: map: the response doesn't hold what the page showed (20261112T230249-0e6d-real0: the best match covers 2% of the visible values (needs 60%))
- filter_jobs_by_location: check 1 {'location': 'Worldwide', 'query': 'engineer'}: missing ['Worldwide']
- filter_jobs_by_salary: map: the card isn't valid (filter_jobs_by_salary.examples[0]: min_salary: must be an integer; filter_jobs_by_salary.examples[1]: min_salary: must be an integer)
- sort_jobs: map: the agent gave up: The sort was applied: the page now shows "python" jobs sorted by highest paid (URL https://remoteok.com/?search=python&order_by=salary, dropdown set to "💵 Highest paid"). But the dropdown has no option named exactly "highest paid". Choosing that literal text times out, and the che
- load_more_jobs: map: the agent gave up: RemoteOK uses infinite scroll to load more jobs, and I couldn't get the second batch to show up. Pressing End loaded nothing I could see, because the page view is cut off before the end of the list. I also tried ?page=2 and ?offset=20 on /remote-dev-jobs, and both showed the same 
- view_job_details: map: no request carries the inputs or what the page showed (is the action's request sent from another site, or does the page render it on the server?)
- view_company_jobs: check 1 {'company': 'Automattic'}: missing ['Automattic']
- view_related_jobs: map: the page's HTML doesn't hold what the page showed (20261112T230958-6fd8-real0: 'a.preventLink' finds 39% of the visible results (the page may fill them in with scripts))
- Search for remote Python jobs, pick the first result, and op: answer lacks ['(?i)company|\\$']: I found the first Python job, but I couldn't open its details page or get the salary because the site's tools have no "view job details" action. Browsing the Python category on Remote OK, the first re
- search: remote rust developer jobs: got ['view_company_jobs', 'browse_jobs_by_category', 'filter_jobs_by_location']
- search: only show roles paying over 120k: got []
- search: sort by highest paying: got ['browse_jobs_by_category', 'filter_jobs_by_location']
- search: see more results / next page: got ['browse_jobs_by_category', 'view_company_jobs', 'filter_jobs_by_location']
- search: full description of this job posting: got ['browse_jobs_by_category', 'view_company_jobs', 'filter_jobs_by_location']
- search: all openings at Automattic: got []

## themoviedb.org

- search_movies: map: the card isn't valid (search_movies.examples[0]: page: must be an integer; search_movies.examples[1]: page: must be an integer)
- search_tv_shows: map: the card isn't valid (search_tv_shows.examples[0]: page: must be an integer; search_tv_shows.examples[1]: page: must be an integer)
- search_people: map: the page renders its results on the server, but the replay saw no results on it (the replay may have stopped on a cookie banner or a sign-in page)
- search_collections: map: the page renders its results on the server, but the replay saw no results on it (the replay may have stopped on a cookie banner or a sign-in page)
- search_companies: map: the request needs cookie '_OT_sm', which no request in the flow sets (it's probably a login cookie: set auth_provider in the flow)
- browse_popular_movies: map: the card isn't valid (browse_popular_movies.examples[0]: genre_id: must be an integer; page: must be an integer; browse_popular_movies.examples[1]: genre_id: must be an integer; page: must be an integer)
- list_now_playing_movies: map: the response doesn't hold what the page showed (the page showed no results in any real run, so the output is a guess)
- list_upcoming_movies: map: the card isn't valid (list_upcoming_movies.examples[0]: page: must be an integer; list_upcoming_movies.examples[1]: page: must be an integer)
- list_top_rated_movies: map: the response doesn't hold what the page showed (the page showed no results in any real run, so the output is a guess)
- browse_popular_tv: map: the card isn't valid (browse_popular_tv.examples[0]: genre_id: must be an integer; page: must be an integer; browse_popular_tv.examples[1]: genre_id: must be an integer; page: must be an integer)
- list_tv_airing_today: map: the card isn't valid (list_tv_airing_today.examples[0]: page: must be an integer; list_tv_airing_today.examples[1]: page: must be an integer)
- list_tv_on_the_air: map: the response doesn't hold what the page showed (the page showed no results in any real run, so the output is a guess)
- list_top_rated_tv: map: the response doesn't hold what the page showed (the page showed no results in any real run, so the output is a guess)
- list_popular_people: map: the response doesn't hold what the page showed (the page showed no results in any real run, so the output is a guess)
- get_movie_details: map: the card isn't valid (get_movie_details.examples[0]: movie_id: must be an integer; get_movie_details.examples[1]: movie_id: must be an integer)
- get_movie_cast_crew: map: the card isn't valid (get_movie_cast_crew.examples[0]: movie_id: must be an integer; get_movie_cast_crew.examples[1]: movie_id: must be an integer)
- get_movie_reviews: map: the card isn't valid (get_movie_reviews.examples[0]: movie_id: must be an integer; get_movie_reviews.examples[1]: movie_id: must be an integer)
- get_movie_videos: map: the card isn't valid (get_movie_videos.examples[0]: movie_id: must be an integer; get_movie_videos.examples[1]: movie_id: must be an integer)
- get_movie_release_dates: map: the card isn't valid (get_movie_release_dates.examples[0]: movie_id: must be an integer; get_movie_release_dates.examples[1]: movie_id: must be an integer)
- get_movie_watch_providers: map: the agent gave up: This task only looks up information, so there's nothing on the site to change. The page https://www.themoviedb.org/movie/550-fight-club/watch?locale=US already shows the US options from JustWatch for Fight Club. With ads: Pluto TV. Rent: Apple TV Store, Amazon Video and Fandango A
- get_tv_details: map: the card isn't valid (get_tv_details.examples[0]: tv_id: must be an integer; get_tv_details.examples[1]: tv_id: must be an integer)
- list_tv_seasons: map: the card isn't valid (list_tv_seasons.examples[0]: tv_id: must be an integer; list_tv_seasons.examples[1]: tv_id: must be an integer)
- get_tv_season_episodes: map: the card isn't valid (get_tv_season_episodes.examples[0]: season_number: must be an integer; tv_id: must be an integer; get_tv_season_episodes.examples[1]: season_number: must be an integer; tv_id: must be an integer)
- get_tv_episode_details: map: the agent gave up: The episode page for tv 1396 / season 1 / episode 1 (Breaking Bad "Pilot") is open and has all the requested details. I reached it two ways: by going to /tv/1396/season/1/episode/1 directly, and by choosing "Season 1" and then "Pilot." The checker still says season_number "1" was 
- get_tv_cast_crew: map: the card isn't valid (get_tv_cast_crew.examples[0]: tv_id: must be an integer; get_tv_cast_crew.examples[1]: tv_id: must be an integer)
- get_person_details: map: two requests fit equally well (GET www.themoviedb.org/privacy/ef7c82da/consent/secret_ac73c28e39790bd3/secret_ac73c28e39790bd3.json; GET www.themoviedb.org/privacy/ef7c82da/consent/secret_ac73c28e39790bd3/01a02666-8207-7acb-8017-42e1dbfd6bb3/en.json)
- get_collection_details: map: the card isn't valid (get_collection_details.examples[0]: collection_id: must be an integer; get_collection_details.examples[1]: collection_id: must be an integer)
- list_keyword_movies: map: the response doesn't hold what the page showed (the page showed no results in any real run, so the output is a guess)
- list_genre_movies: map: the card isn't valid (list_genre_movies.examples[0]: genre_id: must be an integer; page: must be an integer; list_genre_movies.examples[1]: genre_id: must be an integer; page: must be an integer)
- get_company_details: map: the card isn't valid (get_company_details.examples[0]: company_id: must be an integer; get_company_details.examples[1]: company_id: must be an integer)
- list_popular_awards: check 2 {'page': '2'}: BAD_PARAMS: {'code': 'BAD_PARAMS', 'message': 'page: unknown param', 'hint': None, 'step': None, 'retry_after_s': None}
- list_upcoming_awards: check 2 {'page': '2'}: BAD_PARAMS: {'code': 'BAD_PARAMS', 'message': 'page: unknown param', 'hint': None, 'step': None, 'retry_after_s': None}
- list_discussions: map: the agent gave up: This task only reads data, but it was labelled as a write, and there's nothing on the page to change. Page 1 of recent movie discussions is open at /discuss/movies?page=1 and shows each thread's subject, movie, status/replies and last reply. Clicking the "1" page link timed out be
- list_movie_discussions: map: the agent gave up: The task describes viewing a list (subject, status, replies, last reply), and that list is already showing on /movie/550-fight-club/discuss. There is no button here that changes anything to match the task. Starting a new discussion would need a sign-in and a subject and message, a
- view_leaderboard: check 2 {'page': '1'}: BAD_PARAMS: {'code': 'BAD_PARAMS', 'message': 'page: unknown param', 'hint': None, 'step': None, 'retry_after_s': None}
- browse_support_forums: map: the map didn't finish in time
- Search people for 'Tom Hanks', open his profile, and state h: answer lacks ['Concord, California', '1956']: I couldn't do this with the tools I have. I searched "Tom Hanks" on themoviedb.org, but the search only returned movies and TV shows, like "World War II with Tom Hanks" and "Tom Hanks: The Nomad". It 
- search: find a film by its title: got ['list_popular_awards', 'list_upcoming_awards', 'search_keywords']
- search: who played in Inception full cast list: got ['list_popular_awards', 'list_upcoming_awards', 'view_leaderboard']
- search: best rated movies of all time: got ['search_all']
- search: what TV shows have new episodes today: got ['search_all', 'list_popular_awards', 'list_upcoming_awards']
- search: episode list for season 2 of a series: got ['list_popular_awards', 'list_upcoming_awards', 'search_all']
- search: actor biography and birthday: got ['list_popular_awards', 'list_upcoming_awards', 'search_all']
- search: movies coming out soon in cinemas: got ['list_popular_awards', 'list_upcoming_awards', 'search_all']
- search: where can I stream this movie: got ['list_popular_awards', 'list_upcoming_awards', 'search_all']
- search: all films in the Star Wars franchise: got ['search_all', 'list_popular_awards', 'list_upcoming_awards']

## ycombinator.com

- list_front_page: map: the card isn't valid (list_front_page.examples[0]: page: must be an integer; list_front_page.examples[1]: page: must be an integer)
- list_newest_stories: map: the card isn't valid (list_newest_stories.examples[0]: page: must be an integer; list_newest_stories.examples[1]: page: must be an integer)
- list_newest_comments: map: the card isn't valid (list_newest_comments.examples[0]: page: must be an integer; list_newest_comments.examples[1]: page: must be an integer)
- list_ask_hn: map: the card isn't valid (list_ask_hn.examples[0]: page: must be an integer; list_ask_hn.examples[1]: page: must be an integer)
- list_show_hn: map: the card isn't valid (list_show_hn.examples[0]: page: must be an integer; list_show_hn.examples[1]: page: must be an integer)
- list_jobs: map: the card isn't valid (list_jobs.examples[0]: page: must be an integer; list_jobs.examples[1]: page: must be an integer)
- list_best_stories: map: the card isn't valid (list_best_stories.examples[0]: page: must be an integer; list_best_stories.examples[1]: page: must be an integer)
- get_item: map: the card isn't valid (get_item.examples[0]: id: must be an integer; get_item.examples[1]: id: must be an integer)
- get_user_profile: check 1 {'id': 'gumby'}: missing ['karma']
- list_user_comments: check 1 {'id': 'gumby'}: missing ['gumby']
- On Hacker News, open the profile of user pg and tell me when: answer lacks ['(?i)2006|oct']: I found pg's Hacker News profile, but I couldn't get the account creation date or karma. The profile lookup only returns the username ("pg") and the profile link (news.ycombinator.com/user?id=pg). The
- search: what's on hacker news right now: got ['list_past_front_page', 'get_user_profile', 'list_stories_from_site']
- search: latest submissions just posted: got ['list_user_submissions', 'list_past_front_page', 'list_user_comments']
- search: show me Ask HN questions: got []
- search: projects people are showing off: got []
- search: startup job openings at YC companies: got []
- search: read the comment thread on a story: got ['list_past_front_page', 'list_user_comments', 'list_stories_from_site']
