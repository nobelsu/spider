# Harness status

| Site | Actions | Compound | Search top-1 | Search top-3 | Cost | Run |
|---|---|---|---|---|---|---|
| google.com | 0/15 | 0/4 | 2/11 | 2/11 | $7.40 | 2026-11-13 05:28 4ee1a4d |
| openlibrary.org | 1/4 | 0/5 | 3/12 | 3/12 | $0.25 | 2026-11-15 08:53 be8cb5b |
| remoteok.com | 7/9 | 4/5 | 7/10 | 7/10 | $1.02 | 2026-11-15 02:29 918fea2 |
| themoviedb.org | 36/36 | 4/5 | 10/11 | 10/11 | $2.23 | 2026-11-15 03:16 918fea2 |
| ycombinator.com | 13/13 | 2/3 | 9/11 | 9/11 | $1.41 | 2026-11-14 20:39 18aee74 |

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

- search_books_filtered: map: the agent gave up: The site shows a "Human Verification" check (verify you are human) instead of search results, so I stopped without trying to get past it.
- search_books_page: map: the agent gave up: The site redirected to a "Human Verification" page (verify you are human) instead of showing search results, so I can't continue.
- advanced_search_books: map: the agent gave up: Search results page fails to load (Open Library shows connection error) after submitting the search.
- search_authors: not run: https://openlibrary.org/ didn't answer for 10 minutes
- search_subjects: not run: the site was down
- search_lists: not run: the site was down
- search_inside_books: not run: the site was down
- view_work: not run: the site was down
- list_work_editions: not run: the site was down
- view_edition: not run: the site was down
- lookup_isbn: not run: the site was down
- view_author: not run: the site was down
- list_author_works: not run: the site was down
- browse_subject: not run: the site was down
- list_subjects: not run: the site was down
- view_trending: not run: the site was down
- browse_lists: not run: the site was down
- browse_publisher: not run: the site was down
- browse_language: not run: the site was down
- library_explorer: not run: the site was down
- browse_collections: not run: the site was down
- recent_changes: not run: the site was down
- view_page_history: not run: the site was down
- random_book: not run: the site was down
- view_book_talks: not run: the site was down
- Search authors for 'J.R.R. Tolkien', open the top author, li: answer lacks ['1937']: I couldn't complete this task. The Open Library connection failed on all three attempts, with the error "could not connect: All connection attempts failed". Those attempts were searches for "J.R.R. To
- Search books for 'Pride and Prejudice', open the work, and r: answer lacks ['Jane Austen', '1813']: I couldn't get the author or first-publication year. The Open Library search failed twice with a connection error ("could not connect: All connection attempts failed"), so I got no results.

The only 
- Look up ISBN 9780441013593, follow it to its work, and repor: answer lacks ['Dune', 'Frank Herbert', '1920']: I couldn't complete this. The only tool available for Open Library is a book search, and it failed twice with a connection error. I tried the ISBN 9780441013593 on its own and as "isbn:9780441013593".
- Search subjects for 'whales', open the subject page, pick th: answer lacks ['Melville|Herman']: I couldn't do this task. The only Open Library tool I have is a book search. It has no subject search and no way to open a subject page. I tried a workaround, a book search for "subject:whales". It fa
- Search books for 'Adventures of Huckleberry Finn', open the : answer lacks ['Mark Twain', 'Samuel (Langhorne )?Clemens']: I couldn't complete this task. The Open Library search failed twice with a connection error ("could not connect"), so I got no search results.

The only tool available for this site is the book search
- search: who wrote dune and when were they born: got []
- search: look up a book from its ISBN number: got ['search_books']
- search: what's popular this week: got []
- search: every edition of Moby Dick: got ['search_books']
- search: find a quote inside the text of books: got []
- search: spanish-language books sorted newest first: got ['search_books']
- search: all books by Agatha Christie: got ['search_books']
- search: browse the fantasy subject: got ['search_books']
- search: reader lists of mystery novels: got []

## remoteok.com

- filter_jobs_by_location: map: too unsure to write a card (confidence 0.25) (the page renders its results on the server: they're read from its HTML; query 'location' changes per run and I can't find where it comes from; dropped header 'accept': it changes per run and I can't find where it comes from)
- sort_jobs: map: a choice never reaches the request (sort: the page may apply it with scripts, so the action couldn't)
- List remote design jobs open to Europe, open one, and say wh: the answer has ['(?i)europe|worldwide|timezone'], but no run_action returned it (known, not looked up)
- search: jobs I can do from Europe: got ['search_jobs', 'browse_jobs_by_category', 'load_more_jobs']
- search: sort by highest paying: got []
- search: full description of this job posting: got []

## themoviedb.org

- Search people for 'Tom Hanks', open his profile, and state h: the answer has ['Concord, California'], but no run_action returned it (known, not looked up)
- search: all films in the Star Wars franchise: got ['search_movies', 'search_all', 'search_collections']

## ycombinator.com

- On Hacker News, list the stories submitted from rust-lang.or: no answer in 12 turns
