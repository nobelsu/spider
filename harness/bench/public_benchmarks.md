# Public benchmarks for spider: WebArena and WebVoyager

Written 11 December 2026. This is research only: nothing here was run, and no benchmark site was visited by
automation. The WebArena arm was built on 22 December ([webarena/](webarena/README.md)); the setup details below
were corrected where building it showed otherwise. Task counts marked **[counted]** are our own counts from WebArena's official task file
([`config_files/test.raw.json`](https://raw.githubusercontent.com/web-arena-x/webarena/main/config_files/test.raw.json),
main branch). Every other figure has a source link. A score is the publisher's own claim unless it says otherwise.

## Recommendation

**Start with WebArena, on its 230 signed-in read tasks.** These are the single-site tasks on Shopping, Shopping
Admin, GitLab and Reddit whose only check is the answer text (`eval_types == ["string_match"]`): 88 + 88 + 43 + 11
[counted]. Report the 30 of them whose correct answer is "N/A" (unachievable tasks, 11 of which are worded as
writes) as their own row. Add the 89 map read tasks later as a second phase, because the map needs its own
server.

Why this subset:
- **It is spider's best case.** The sites are real web apps (Magento, GitLab, Postmill) behind a login, and the
  tasks need reading the user's own orders, the store's reports and repositories' contributors.
- **The sites stay still.** Each is a self-hosted snapshot in Docker, so answers don't drift, nothing blocks
  automation, and the same environment serves every arm.
- **The grading is fixed.** An answer check needs no browser state, so spider's answers are graded by exactly
  the grader the browser agents get.
- **It's recognised.** WebArena is the standard benchmark for signed-in, app-like sites. There is also published
  evidence that calling a site's own API beats browsing on it: an API-calling GPT-4o agent scored 29.2%
  against browsing's 14.8%, and a hybrid of the two scored 38.9%
  ([Song et al., *Beyond Browsing*](https://arxiv.org/html/2410.16464v3)).

The 230 tasks are a subset, so spider's score **can't be put on the WebArena leaderboard as a WebArena score**.
The comparison that counts is spider against our own Claude + Playwright MCP baseline, with the same model, the
same tasks, the same reset environment and the same grader (see "Keeping it fair").

**WebVoyager is not recommended as the main suite.** Its sites are live and public, mostly need no sign-in, and
change over time. Every team cleans the task set in its own way, and published scores range from 56% to 99% on
task sets of 30 to 643 tasks with different judges, so a spider number there would mean little. It suits a
small "spider works on big live sites too" check, not a headline result.

## Comparison

| | WebArena | WebVoyager | Online-Mind2Web | AssistantBench |
|---|---|---|---|---|
| Tasks | 812 (Lite: 165; Verified Hard: 258) | 643 (cleaned sets: 535–615) | 300 | 214 (33 dev) |
| Sites | 5 self-hosted apps plus an offline Wikipedia copy | 15 live public sites | 136 live sites | 258 live sites, open web |
| Signed in | Yes: shop customer, shop admin, GitLab maintainer, Reddit poster | No | Mostly no | No |
| Reads vs writes | [counted] 335 answer-graded (41%), 411 state or page checks (51%), 66 URL checks (8%) | Almost all reads | Mixed, mostly "find" tasks | Reads only: closed-form answers |
| Grading | Exact or substring match, an LLM judge for `fuzzy_match`, URL checks, page or database checks | GPT-4V judge on screenshots (85% agreement with humans); the paper used human evaluation | WebJudge, an LLM judge (about 84–87% agreement with humans) | F1 / numeric partial credit, no judge |
| Drift and blocking | None (snapshots) | Heavy: expired dates, CAPTCHAs, region | Heavy, tasks replaced over time | Moderate |
| Setup | Heavy: about 400 GB of images originally (about 57 GB optimized) plus map data, needs resets | Light: Selenium, Chrome, an OpenAI key | Light | Light |
| Best public scores | 86.1% (Narada, self-reported); Claude Opus 4.6 68.0% (Anthropic's own run, not on the leaderboard); human 78.2% | 97–99% claims (self-reported, cleaned sets) | 90–97% self-reported; 61% best under independent human evaluation (Operator) | About 39% (HAL, 33 dev tasks) |
| Fit for spider | **Strong** for its read tasks | Fair: public reads, but bot walls and dynamic pages | Fair | Fair: a research-style, multi-site agent task |

## WebArena

### What it is

- **Paper and site:** Zhou et al., "WebArena: A Realistic Web Environment for Building Autonomous Agents",
  [arXiv 2307.13854](https://arxiv.org/abs/2307.13854) (v4, April 2024; NeurIPS 2024),
  [webarena.dev](https://webarena.dev/), [GitHub](https://github.com/web-arena-x/webarena). The current
  dataset was re-annotated in October 2023 (v0.2.0).
- **Size:** 812 test tasks. The paper says they come from 241 templates; the current task file has 190 distinct
  `intent_template_id`s [counted], and we could not explain the difference.
- **Sites and task counts [counted]**, which match Table 1 of
  [Beyond Browsing](https://arxiv.org/html/2410.16464v3):

| Site | What it is | Tasks | Answer-only tasks |
|---|---|---|---|
| Shopping ("OneStopShop") | Magento store, about 90k products | 187 | 88 |
| Shopping Admin | Magento admin panel for the same store | 182 | 88 |
| GitLab | 300 repositories, 1,000+ accounts | 180 | 43 (+10 also checking the URL) |
| Map | OpenStreetMap, north-east US | 109 | 89 |
| Reddit | Postmill forum, 95 forums, 127k posts | 106 | 11 |
| Multi-site | Mostly GitLab + Reddit and Map + Wikipedia | 48 | 6 |

- **Signed in:** every site except the map and Wikipedia uses a pre-logged-in persona: a shopper with 35+
  orders, the store owner, a GitLab maintainer and an active forum poster
  ([paper](https://arxiv.org/html/2307.13854v4)). Their credentials are public in
  [`browser_env/env_config.py`](https://github.com/web-arena-x/webarena/blob/main/browser_env/env_config.py),
  and `auto_login.py` saves cookies for each.
- **Task kinds:** information seeking, site navigation, and content and configuration changes (the writes).
  36 tasks are unachievable, with "N/A" as the right answer [counted].
- **Grading** ([paper](https://arxiv.org/html/2307.13854v4),
  [evaluator code](https://github.com/web-arena-x/webarena/blob/main/evaluation_harness/evaluators.py)):
  - The answer is checked with `exact_match`, `must_include` (substring) or `fuzzy_match`. `fuzzy_match` is an
    LLM judge: `gpt-4-0613` in the paper, `gpt-4-1106-preview` in the
    [current code](https://raw.githubusercontent.com/web-arena-x/webarena/main/evaluation_harness/helper_functions.py).
    It needs an OpenAI key.
  - `url_match` compares the final page address.
  - `program_html` checks the page or the database (rendered elements, a site API, SQL) after the run.
  - Anthropic swaps the judge for Claude Sonnet 4.5 with a rewritten prompt in its own runs
    ([Opus 4.5 system card](https://assets.anthropic.com/m/64823ba7485345a7/Claude-Opus-4-5-System-Card.pdf)).
- **Human baseline:** 78.24% ([paper](https://arxiv.org/html/2307.13854v4)).

### How to run it

- **Environment:** this subsection comes from the
  [`environment_docker` README](https://github.com/web-arena-x/webarena/blob/main/environment_docker/README.md)
  unless another link is given.
  - The official AWS image is `ami-08a862bf98e3bd7aa` (us-east-2), on a t3a.xlarge with a 1000 GB volume.
  - Ports: 7770 shopping, 7780 admin, 8023 GitLab, 9999 forum, 8888 Wikipedia (Kiwix), 3000 map, 4399 homepage.
  - Each site's own base address must be set to your host: Magento's `base_url` in its database, GitLab's
    `external_url`. GitLab sometimes needs a `pg_resetwal` fix when it returns 502.
  - The map needs a second machine of the same size, 60–90 minutes of setup and about 180 GB of downloads.
  - The original images are 117 GB (shopping), 20 GB (admin), 107 GB (forum) and 155 GB (GitLab). On
    2 February 2026, the [WebArena-Verified project](https://servicenow.github.io/webarena-verified/latest/environments/)
    published optimized images of 13.3, 2.9, 8.4 and 31.6 GB, with login by request header, and a single-container
    map (beta) ([README](https://raw.githubusercontent.com/ServiceNow/webarena-verified/main/README.md)).
- **Resets:** tasks change the shared state, so the containers must be reset between full runs and **task order
  matters**.
  - AgentLab gives the example that "an agent on task 323 could alter the instance state, making task 201
    impossible". It resets before each evaluation (about 5 minutes) and runs one agent per instance
    ([AgentLab](https://github.com/ServiceNow/AgentLab)).
  - The BrowserGym paper puts practical parallelism at 2–4 tasks
    ([BrowserGym](https://arxiv.org/html/2412.05467v4)).
- **Harnesses:**
  - The original `run.py`: set `SHOPPING`, `SHOPPING_ADMIN`, `REDDIT`, `GITLAB`, `MAP`, `WIKIPEDIA` and
    `HOMEPAGE`, then run `generate_test_data.py` and `auto_login.py`, then
    `run.py --test_start_idx --test_end_idx --model ...`.
  - [BrowserGym](https://github.com/ServiceNow/BrowserGym/blob/main/browsergym/webarena/README.md)
    (`browsergym-webarena`) with `WA_*` variables.
  - [AgentLab](https://github.com/ServiceNow/AgentLab), which the official README recommends.
- **What the agent sees and does:**
  - Observations are an accessibility tree with element ids, a screenshot, or HTML, at 1280×720.
  - Actions: `click [id]`, `type [id] [text] [enter]`, `hover`, `press`, `scroll`, tab actions, `go_back`,
    `goto [url]`, and `stop [answer]`, which ends the task and gives the answer.
  - The step limit is **30**.
  - [WebArena-Verified](https://servicenow.github.io/webarena-verified/latest/) also wants a structured final
    answer (`task_type` RETRIEVE / MUTATE / NAVIGATE, plus a status) and a network trace (HAR).
- **Time and cost:**
  - A full 812-task run takes more than 6 hours, against about 40 minutes for Lite
    ([VAB-WebArena-Lite](https://github.com/THUDM/VisualAgentBench/tree/main/VAB-WebArena-Lite)).
  - BrowserGym's Claude 3.5 Sonnet run of all 812 tasks cost $138.76, about 6.8 steps per task
    ([BrowserGym](https://arxiv.org/html/2412.05467v4)).
- **Common subsets:**
  - **WebArena-Lite** (165 human-checked tasks, from VisualAgentBench / WebRL;
    [repo](https://github.com/THUDM/VisualAgentBench/tree/main/VAB-WebArena-Lite),
    [WebRL](https://arxiv.org/html/2411.02337)). We could not confirm its per-site counts.
  - **WebArena-Verified Hard** (258 tasks: admin 55, GitLab 57, Reddit 42, shopping 56, multi-site 48). It leaves
    out single-site map tasks because of contamination
    ([docs](https://servicenow.github.io/webarena-verified/latest/getting_started/hard_subset)).

### Latest results

From the [official leaderboard sheet](https://docs.google.com/spreadsheets/d/1M801lEpBbKSNwP-vDBkC_pF7LdyGU1f_ufZb_NWNBZQ),
read on 11 December 2026. Since September 2024 a submission must include its trajectories. All rows are full
812-task runs.

| Date | System | Score | Note |
|---|---|---|---|
| 09/2026 | Narada AI Code | 86.1% | Builds and tests workflows on the apps first, then runs them; model not named ([blog](https://narada.ai/blog/introducing-narada-code-operatormini)) |
| 02/2026 | WebTactix (DeepSeek v3.2) | 74.3% | Open, paper |
| 01/2026 | OpAgent | 71.6% | Open, paper |
| 12/2025 | ColorBrowserAgent | 71.2% | Open, paper |
| 10/2025 | **Claude Code + GBOX MCP** (Sonnet 4.5) | 68.0% | Closest to "Claude driving a browser over MCP"; site-specific prompt rules ([report](https://github.com/babelcloud/webarena/blob/main/gbox/report.md)) |
| 09/2025 | DeepSky Agent | 66.9% | Marked self-reported on the sheet |
| 10/2025 | Narada AI | 64.2% | Marked self-reported on the sheet |
| 02/2025 | IBM CUGA | 61.7% | |
| 01/2025 | OpenAI Operator / CUA | 58.1% | Per-site prompts ([post](https://openai.com/index/computer-using-agent/), [details](https://cdn.openai.com/cua/CUA_eval_extra_information.pdf)) |
| 10/2024 | GUI-API Hybrid (Beyond Browsing, GPT-4o) | 35.8% | 38.9% in the paper's later version |
| 06/2023 | GPT-4 baseline | 14.9% | |
| | Human | 78.24% | |

Anthropic's own WebArena runs are not on the sheet. They used general prompts and one policy model, averaged
over 5 runs, with the official grader but a Claude judge:

| Model | Score | Source |
|---|---|---|
| Opus 4.5 | 65.3% | Nov 2025 system card |
| Sonnet 4.5 | 58.5% | Nov 2025 system card |
| Sonnet 4.6 | 65.6% | [Feb 2026 card](https://www-cdn.anthropic.com/bbd8ef16d70b7a1665f14f306ee88b53f686aa75.pdf) |
| Opus 4.6 | 68.0% | [Feb 2026 card](https://www-cdn.anthropic.com/0dd865075ad3132672ee0ab40b05a53f14cf5288.pdf) |

We found no WebArena figure in later Claude system cards. The older, same-harness BrowserGym comparison (text
only) has Claude 3.5 Sonnet at 36.2% ([BrowserGym](https://arxiv.org/html/2412.05467v4)).

**Beyond Browsing ([arXiv 2410.16464v3](https://arxiv.org/html/2410.16464v3), ACL Findings 2025)** is the closest
published idea to spider. It ran GPT-4o on all 812 tasks:

| Agent | GitLab | Map | Shopping | Admin | Reddit | Multi | All |
|---|---|---|---|---|---|---|---|
| Browsing | 12.8 | 20.2 | 10.2 | 22.0 | 10.4 | 10.4 | 14.8 |
| API only | 43.9 | 45.4 | 25.1 | 20.3 | 18.9 | 8.3 | 29.2 |
| Hybrid | 44.4 | 45.9 | 25.7 | 41.2 | 51.9 | 16.7 | 38.9 |

- Its API agent relies on documented APIs: GitLab REST (988 endpoints), Magento REST (556, needing an admin
  token), and Nominatim/OSRM for the map.
- Postmill has no API, so the authors wrote 18–31 endpoints themselves.
- In its error analysis, half of 100 sampled tasks could not be done with APIs alone.
- spider's difference is that it needs no documented API: it maps the requests the pages themselves make, which
  includes Magento admin's grid requests and Postmill's server-rendered pages.

### Known problems

- **Grader errors:**
  - The [ABC checklist paper](https://arxiv.org/html/2507.02825v5) (NeurIPS 2025) finds WebArena overstates
    success by 1.4–5.2 points. Substring matching accepts padded answers, and the judge accepts empty replies on
    N/A tasks.
  - An [October 2026 audit of Lite](https://arxiv.org/html/2610.01491v1) found that human review adds 5–8 points:
    the evaluator missed 15–25% of real successes.
  - Agent authors report formatting misses such as "7 min" against "7 minutes"
    ([GBOX](https://github.com/babelcloud/webarena/blob/main/gbox/report.md)).
  - [WebArena-Verified](https://neurips.cc/virtual/2025/124576) re-audited all 812 tasks, removed the LLM judge
    and substring matching, and checks backend state and network events instead. We could not find a published
    error rate for the original tasks.
- **State and order:** writes change shared state, and resets are slow (see "Resets" above).
- **Contamination and prompt tuning:**
  - WebArena-Verified's Hard set drops single-site map tasks for contamination.
  - Many top entries use site-specific prompts (CUA, GBOX, SteP), which makes them hard to compare with general
    agents.
- **No drift or bot blocking:** the sites are 2023 snapshots running locally. This is good for us.
- **Setup weight:** the map is the hardest part, and the original images are large.

### Fit for spider

**What suits spider [counted]:**

| Group | Tasks | spider fit |
|---|---|---|
| Answer-only, single site, signed in (shopping 88, admin 88, GitLab 43, Reddit 11) | 230 | **Good.** Reads behind a login; this is what spider is for |
| ...of which the answer is N/A (11 of them worded as writes, such as "Change the delivery address for my most recent order") | 30 | Good, if the agent is told to answer "N/A". spider never confirms a write, and here none is needed |
| Answer-only on the map | 89 | Good: public reads (search, directions). Needs the map server |
| Answer plus URL check (GitLab 10) | 10 | Poor: spider has no browser URL to end on |
| URL-only navigation | 66 | Poor: "go to the page" with no answer to give |
| Page or database checks (`program_html`) | 411 | Mostly writes. spider holds writes back while mapping and stops before confirming, so these need a policy change first |
| Multi-site | 48 | Later: 42 of 48 are page checks |

**Where spider may struggle inside the 230:**
- **Shopping Admin reports:** Magento admin grids and reports load through JSON requests (`mui/index/render`)
  that carry a `form_key`. A card can extract it in one step and send it in the next, but this needs checking
  with the mapper.
- **Pages written by their own scripts after a click:** card spec v0.4 can't say "open, click, wait, read". We
  expect few of these in Magento, GitLab or Postmill, which mostly render on the server or call JSON endpoints.
- **Fuzzy-judged answers:** 65 of the 230 are graded by the LLM judge (shopping 34, admin 26, GitLab 3, Reddit 2)
  [counted]. Every arm faces the same judge, but small format differences matter in the other 165.

**What a spider arm needs** (all of it in `harness/`; nothing under `src/` has to change for a first run, though
two items below need checking):

1. **Separate hostnames for each site.** spider keys a site by its host name, without the port
   (`src/spider/jobs/map.py` uses `urlsplit(url).hostname`). On the official image all sites share one host on
   different ports, so they would collide as one site.
   - Put a reverse proxy in front of the containers: `wa-shop.test`, `wa-admin.test`, `wa-gitlab.test` and
     `wa-forum.test` on port 80. Not `shop.wa.test` and `admin.wa.test`: spider keeps one card and one sign-in
     per registrable domain, and those are both `wa.test`.
   - Set Magento's `base_url` and GitLab's `external_url` to those names, as the setup already requires.
   - Run the browser baseline on the same names, so both arms see the same sites.
2. **Mapping local sites:** set `MAP_ALLOW_LOCAL=1`, or map jobs refuse private addresses.
3. **Sign-in without typing a password:**
   - Run WebArena's `auto_login.py` (or use WebArena-Verified's header login) to get each persona's cookies.
   - Pass them to the gateway through `DEV_SESSION_COOKIES` (`src/spider/store/sessions.py`,
     `DevEnvSessionStore`). This is the same sign-in the browser baseline starts with.
   - These are sandbox test accounts, but the cookie files still fall under the repo rule: never commit them.
   - A map job on a site with no card yet does pick up those cookies, when they are stored under the site's
     registrable domain and the provider name `provider_for` gives it (checked on the bookshop test site).
   - Signed in, spider maps a page whose content is in its HTML from one request (`serve/signedin.py`, added on
     22 December), and anything else with its recording agent, at most 4 recordings per explore. The front door
     (a site's public API) stays off behind a sign-in.
4. **An adapter, `harness/bench/webarena_bench.py`:**
   - Load the 230 task configs and give the agent the task's `intent` and its start site.
   - Use the same agent loop as `spider_bench.py`: `find_actions`, `request_map`, `run_action`, `finish` and
     `abstain`. Add one rule from WebArena's own prompt: if the task can't be done, finish with "N/A".
   - Write each answer in the shape WebArena's evaluator reads. For the original harness that is a trajectory
     ending in `stop [answer]`; `StringEvaluator` only reads the last action's answer.
5. **Grading:**
   - Call WebArena's own `evaluation_harness` (its `StringEvaluator`) on every arm's answers, with one fixed judge
     model for `fuzzy_match` across all arms. This keeps spider comparable with published numbers.
   - Also grade with WebArena-Verified's RETRIEVE checks, which use no LLM judge. **To check:** whether
     Verified's RETRIEVE grading needs the network trace or only the answer. spider's requests go out from the
     gateway, not a browser, so we can't give it a browser HAR.
6. **Mapping, kept apart from the graded run:** Magento records every storefront search in its search-terms
   report, and some admin tasks ask for the top search terms. Exploring the shop before the run would change those
   answers. So map on one copy, reset, then run on a fresh copy with the saved cards (warm). For the cold run,
   map during the run, as `spider_bench.py` does, and note which tasks map while they run.

**Keeping it fair:**
- **Same model:** Sonnet 5.5 for spider's agent and for the browser baseline. spider's mapper calls (Sonnet for
  recording, Haiku for re-ranking) are counted separately, as `map_usd` already is.
- **Same limits:** WebArena's 30 steps for both. One spider tool call counts as one step, and so does one browser
  action. WebArena sets no time limit; report time, but don't fail on it. Both arms' tool results are cut at
  40k characters: `run_action` sends parts of up to 30k, so the 16k cut of our earlier Playwright MCP runs would
  remove its note on how to get the rest.
- **Same environment:** both arms run on a freshly reset copy of the same images, on the same hostnames, with the
  same pre-logged-in personas.
- **Same grader:** WebArena's evaluator with one judge model fixed for every arm, plus Verified's checks as a
  second opinion.
- **Our own baseline:** Claude Sonnet 5.5 driving Playwright MCP on the same 230 tasks, using the same
  agent loop as the spider arm (`webarena/bench.py`). Published numbers are full-benchmark runs with older models and other harnesses, so they are context
  only.
- **Published agents on the same subset, where we can:** the leaderboard requires trajectories, so where a top
  entry (GBOX's Claude Code run, CUGA) published per-task results, we can score it on the same 230 tasks.
- **Separate reporting:** report N/A tasks apart from the rest, and report warm (cards mapped beforehand) apart
  from cold (mapping in the task).

**Full benchmark or subset:** a subset. Running all 812 would score spider zero on most of the 487 tasks whose
checks need a URL, a page or a change, by design, and that would measure the policy, not the approach. State the subset
and its exact task ids, and add groups as spider grows: map reads next, then writes in the sandbox once there is
a confirmation policy for benchmark runs.

## WebVoyager

### What it is

- **Paper:** He et al., "WebVoyager: Building an End-to-End Web Agent with Large Multimodal Models",
  [arXiv 2401.13919](https://arxiv.org/abs/2401.13919) (ACL 2024),
  [GitHub](https://github.com/MinorJerry/WebVoyager).
- **Tasks:** 643 tasks on 15 live sites: Allrecipes, Amazon, Apple, ArXiv, BBC News, Booking, Cambridge
  Dictionary, Coursera, ESPN, GitHub, Google Flights, Google Map, Google Search, Huggingface and Wolfram Alpha.
  - They were generated with GPT-4 Turbo (seeded from Mind2Web for 5 sites) and then checked by people.
  - Almost all are information seeking on public pages, with no sign-in. "Book a hotel" style tasks stop at
    finding the option.
- **Reference answers:** 22.3% are "golden" (fixed) and 77.7% are "possible" (open-ended or real-time, such as
  prices and flights).
- **Grading:**
  - The paper's main metric is human evaluation of each whole trajectory.
  - The auto-evaluator is GPT-4V, shown the task, the answer and the last screenshots. It agreed with humans
    85.3% of the time with the full trajectory and 75.3% with one screenshot
    ([paper](https://arxiv.org/html/2401.13919v4)).

### How to run it

- **Setup:** Chrome, Selenium, Python 3.10 and an OpenAI key. Run with `run.py` (through `run.sh`), then grade
  with `evaluation/run_eval.sh` (`auto_eval.py`) ([repo](https://github.com/MinorJerry/WebVoyager)).
- **Defaults:** `--max_iter 15` (hitting it is a failure), a 1024×768 window and 3 screenshots in context.
- **Observation:** screenshots with numbered Set-of-Mark boxes, or an accessibility tree in `--text_only` mode.
- **Actions:** `Click [N]`, `Type [N]; text`, `Scroll`, `Wait`, `GoBack`, `Google`, `ANSWER; text`.
- **Dates:** the README says to update the Booking and Google Flights dates by hand before each run.
- **Cost:** about $250 for a full GPT-4o run in Browser Use's fork
  ([browser-use-eval](https://github.com/gregpr07/browser-use-eval)). No official wall-clock time.
- **Cleaned subsets:** each team makes its own:
  - Browser Use removed 55 tasks
    ([report](https://browser-use.com/posts/sota-technical-report)).
  - Magnitude keeps 590 tasks, with patches in
    [`patches.json`](https://github.com/magnitudedev/webvoyager/blob/main/data/patches.json).
  - Alumnium keeps 610 ([blog](https://alumnium.ai/blog/webvoyager-benchmark/)).
  - Om Labs publishes 643 → 619 → 615 layers with id lists ([repo](https://github.com/omxyz/webvoyager)).
  - Skyvern keeps 635.
  - Notte's "WebVoyager30" has 30 tasks, run 8 times each
    ([repo](https://github.com/nottelabs/open-operator-evals)).
  - Emergence WebVoyager is the most careful: 535 tasks with dates filled in at run time and the site enforced
    ([paper](https://arxiv.org/abs/2603.29020), [repo](https://github.com/EmergenceAI/EmergenceWebVoyager)).

### Latest results

All of these are self-reported, on different task sets with different judges, so they don't compare with each
other.

| Agent | Score | Date | Task set and judge |
|---|---|---|---|
| browser-control + Claude "fable-5" (Claude Code) | 99.2% | Jun 2026 | 615 tasks, GPT-5.5 judge without reference answers ([repo](https://github.com/omxyz/webvoyager)) |
| Alumnium: Claude Code + **Sonnet 4.6**, with a browser subagent over Selenium MCP | 98.5% | Mar 2026 | 610 tasks, GPT-5 judge, undetected-chromedriver for anti-bot sites ([blog](https://alumnium.ai/blog/webvoyager-benchmark/)) |
| Surfer 2 (H Company) | 97.1% | Oct 2025 | ([page](https://hcompany.ai/surfer-2)) |
| Magnitude (Claude Sonnet 4, Playwright-based) | 93.9% | 2025 | 590 tasks, LLM judge plus some manual review ([repo](https://github.com/magnitudedev/webvoyager)) |
| Surfer-H + Holo1-7B | 92.2% | Jun 2025 | Up to 10 attempts ([paper](https://arxiv.org/html/2506.02865v2)) |
| browser-control + Claude Opus 4.8 | 90.4% | Jun 2026 | 615 tasks ([repo](https://github.com/omxyz/webvoyager)) |
| Browser Use (GPT-4o) | 89.1% | Dec 2024 | 586 tasks; only failures were reviewed by hand ([report](https://browser-use.com/posts/sota-technical-report)) |
| OpenAI Operator / CUA | 87.0% | Jan 2025 | The same post lists Claude 3.5 Sonnet Computer Use at 56.0% ([post](https://openai.com/index/computer-using-agent/)) |
| Skyvern 2.0 | 85.9% | Jan 2025 | 635 tasks ([blog](https://www.skyvern.com/blog/skyvern-2-0-state-of-the-art-web-navigation-with-85-8-on-webvoyager-eval)) |
| Claude Sonnet 4 on Browserbase's harness | 69.4% | Oct 2025 | One harness for every model ([Browserbase](https://www.browserbase.com/blog/evaluating-browser-agents)) |

Independent checks come out much lower:
- [Emergence](https://arxiv.org/abs/2603.29020) had humans grade Operator on its cleaned set: 68.6%, against the
  claimed 87%.
- [Notte](https://github.com/nottelabs/open-operator-evals) measured Browser Use at 60–77%, against the claimed
  89%.
- [Steel's leaderboard](https://leaderboard.steel.dev/leaderboards/webvoyager.md) marks no WebVoyager row as
  independently verified.

### Known problems

- **Drift:** more than 75 tasks have hard-coded dates that have passed. Prices, flights and "open now" answers
  change ([Emergence](https://arxiv.org/html/2603.29020v1)).
- **Impossible tasks:** this is why every team removes tasks, and they each remove different ones.
- **Bot blocking:** CAPTCHAs and bot checks on Amazon, Google and Cambridge Dictionary, and Cloudflare. Some
  teams use stealth browsers ([Alumnium](https://alumnium.ai/blog/webvoyager-benchmark/),
  [Om Labs](https://github.com/omxyz/webvoyager)).
- **Region:** cookie banners, language and layout vary with location.
- **Lenient judging and shortcuts:**
  - Automatic judges disagree with humans 20–40% of the time ([Emergence](https://arxiv.org/html/2603.29020v1)).
  - A search-only agent solves 51% of sampled WebVoyager tasks
    ([An Illusion of Progress?](https://arxiv.org/html/2504.01382v4)).
  - About 15% can be answered from the model's own knowledge.
- **Not comparable across reports:** task counts from 30 to 643, judges from humans to GPT-5.5, and from 1 to 10
  attempts.

### Fit for spider

- **Good fit:** ArXiv, GitHub, Huggingface, Cambridge Dictionary, BBC News, ESPN, Allrecipes and Coursera are
  public reads, mostly through JSON or server-rendered pages. That is the same kind of work as our varied suite.
- **Hard:** Google Flights, Google Maps, Google Search and Booking build their pages in scripts with signed
  requests and bot checks. Card spec v0.4 has no "open, click, wait, read" step for pages written by their own
  scripts. Amazon's bot checks are already a known cost.
- **Arm, if we ever run it:**
  - Use the Emergence 535 set, which fills dates at run time and enforces the site, on the good-fit sites only.
  - Run our own Playwright MCP baseline on the same day from the same IP, and grade both with the same judge
    (WebVoyager's own `auto_eval.py`, or WebJudge).
  - spider produces no screenshots, so a screenshot-based judge would need the answer plus the data spider
    returned. That is a different input from the browser arm's, which weakens the comparison.
  - Live sites mean both arms must run interleaved, as in our existing suites.
- **Verdict:** a useful second check of public reads at scale, but it doesn't test signed-in, app-like sites, and
  its numbers don't compare with anyone else's.

## Online-Mind2Web (possible later suite)

Online-Mind2Web comes from Xue et al., "An Illusion of Progress? Assessing the Current State of Web Agents"
([arXiv 2504.01382](https://arxiv.org/abs/2504.01382), COLM 2025;
[repo](https://github.com/OSU-NLP-Group/Online-Mind2Web),
[leaderboard](https://huggingface.co/spaces/osunlp/Online_Mind2Web_Leaderboard)).

- **Tasks:** 300 tasks on 136 live sites, graded easy, medium or hard by how many steps a person needs. Invalid
  and CAPTCHA tasks have been replaced rather than dropped since November 2025.
- **Judge:** WebJudge, an LLM that extracts key points, picks key screenshots and then judges. It agrees with
  humans 84–87% of the time.
- **Why it matters:** under human grading, agents that claimed 73–89% on WebVoyager scored about 30%.
  - Operator reached 61.3% and Claude 3.7 Computer Use 56.3%.
  - [HAL](https://hal.cs.princeton.edu/online_mind2web) (now paused) reproduced Browser-Use + Claude Sonnet 4 at
    40.0%.
  - Self-reported numbers on [Steel](https://leaderboard.steel.dev/leaderboards/online-mind2web.md) reach 90–97%.
- **Fit for spider:** many of the tasks are "find and filter" across varied sites, which suits a map-then-call
  agent. But the sites are live, and WebJudge reads screenshots that spider doesn't produce.
- **Verdict:** a good later test of "maps any site on demand", once judging from returned data is settled.

## AssistantBench (possible later suite)

AssistantBench comes from Yoran et al. ([arXiv 2407.15711](https://arxiv.org/abs/2407.15711),
[site](https://assistantbench.github.io),
[leaderboard](https://huggingface.co/spaces/AssistantBench/leaderboard)).

- **Tasks:** 214 realistic, time-consuming web tasks with closed-form answers, drawn from 258 sites. 33 are dev
  tasks and the rest are test.
- **Scoring:** answers get partial credit (word F1 for text, an order-of-magnitude score for numbers, alignment
  for lists), with no LLM judge.
- **Results:**
  - The original best was 25–26%, from an ensemble of the SeePlanAct agent and closed-book answers.
  - [HAL](https://hal.cs.princeton.edu/assistantbench) (paused) ran Browser-Use with o3 at 38.8%, on what looks
    like the 33 dev tasks.
- **Fit for spider:** answers are pure text and grading needs no screenshots, so spider fits mechanically. But
  each task spans several unfamiliar sites found by search, so it tests mapping speed on new sites more than
  signed-in reads.
- **Verdict:** a cheap, judge-free later suite, best run on the dev set first.

## Plan: a spider arm on WebArena (230 signed-in read tasks)

Prices are as in `harness/run.py`: Sonnet 5.5 at $2 / $10 per million input / output tokens. The estimates scale
our Bench-60 figures by 5–10×, because WebArena pages and answers are larger. They are estimates, not
measurements.

| # | Step | Detail | Time | Cost |
|---|---|---|---|---|
| 1 | Environment | One machine with 8 vCPU, 32 GB RAM and 150 GB disk, using WebArena-Verified's optimized images for shopping, admin, forum and GitLab (about 57 GB). No map yet. Add a reverse proxy for `wa-shop` / `wa-admin` / `wa-forum` / `wa-gitlab` `.test`, and set Magento `base_url` and GitLab `external_url` to match. Script the reset (delete and re-create the four containers). | 1 day | AWS m6i.2xlarge about $0.38/h, or a spare machine; about $15–25 for the project |
| 2 | Task list | `harness/bench/suites/webarena_reads.json`: the 230 task ids, intents, start sites and reference answers, generated from `test.raw.json` by a small script, with the 30 N/A tasks marked. Commit the id list and the script, not the containers' data. | 2 h | none |
| 3 | Sign-in | Run `auto_login.py` for the four personas and turn its saved cookies into `DEV_SESSION_COOKIES` at run time, kept in git-ignored `harness/work/`. Check that `run_action` on a signed-in action sees the persona (for example "my orders"). | 0.5 day | none |
| 4 | Adapter | `harness/bench/webarena_bench.py`, built from `spider_bench.py`: 30 steps, the N/A rule, a fixed answer format, rows written in both our shape and WebArena's trajectory shape. | 1–2 days | about $2 of test runs |
| 5 | Grader | `harness/bench/webarena_grade.py`: calls WebArena's `StringEvaluator` with one fixed judge model for every arm, and optionally WebArena-Verified's RETRIEVE check. Check it on 10 hand-written right and wrong answers per answer type. | 0.5 day | about $1 of judge calls |
| 6 | Baseline | Sonnet 5.5 driving Playwright MCP through the spider arm's agent loop, on the same hostnames and logins, 30 steps, run once on a fresh reset. | 4–6 h unattended | $35–90 (an estimate: 10–20 steps on heavy pages at $0.15–0.40 per task) |
| 7 | Map | Explore the four sites (`request_map` per site, plus named actions for gaps the first tasks show) on a separate copy, then reset. | 2–4 h | $10–40 |
| 8 | spider runs | Warm (cards from step 7) and cold (mapping in the task) on fresh resets, graded by step 5. | 2–4 h unattended | warm $12–35, cold $20–60 |
| 9 | Write-up | `harness/bench/results/webarena_reads_<date>.md`: pass rate per site, N/A row, warm and cold, median time and cost against the baseline. Also each miss with its cause: mapper, card spec, or grader format. | 0.5 day | none |
| | **Total** | | **about 5–6 working days** | **about $80–250**, most of it the browser baseline |

Then, in order of value:
1. **Map reads (89 tasks):** add the single-container map from WebArena-Verified, or the map server, and run the
   same three arms.
2. **Published agents on our 230:** score leaderboard entries that published per-task results on the same task
   ids, so the number sits next to known systems rather than only our own baseline.
3. **Writes in the sandbox:** decide whether benchmark runs may confirm writes in a disposable WebArena copy.
   That is a policy decision for the user, not a code change in `src/`. If yes, the `program_html` tasks on
   single sites (369) become a write suite, graded by WebArena's own state checks.

## Things we could not verify

- Why the task file has 190 templates when the paper says 241.
- WebArena-Lite's per-site counts.
- Whether WebArena-Verified's RETRIEVE grading needs a network trace.
- Anthropic's WebArena-Verified numbers, which are only in figures.
- The subset and judge behind OpenAI's 87% on WebVoyager.
- Several WebVoyager rows that appear only on Steel's leaderboard.
