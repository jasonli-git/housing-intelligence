# Housing Intelligence Platform — TODO

Open work only. Shipped detail lives in [CHANGELOG.md](../CHANGELOG.md), decisions and
limitations in [ARCHITECTURE.md](ARCHITECTURE.md), milestone status and sequencing in
[ROADMAP.md](ROADMAP.md).

Completed milestone sections were removed on 2026-09-19 when this file was restructured
into `Now` / `Open` / `Parked`. They are recoverable with
`git show 62bc3c2:TODO.md`, and what they shipped is in `CHANGELOG.md`.

**Last audited against the code on 2026-09-27.** Sixteen entries were closed: ten open
items the code had already resolved or that no longer apply, and six ticked ones whose
record lives in CHANGELOG or ARCHITECTURE — one of which hid an open decision, restated
under Open decisions. The rest were checked and, where they had drifted, rewritten. The
removed entries are in `git show ca49f74:TODO.md`.

**Triaged on 2026-10-09**, with the owner: ten dated chores moved into the Calendar
table under Open, and seven items closed — two the code had already done (ZIP pages'
insurance and utility figures, and the housing-stock tables, both Milestone 34), two
overtaken (the lost `import_gguf.sh`, since generation is hosted only, #345; a batch path
for Haiku, since GPT-6 Luna heads the list on Flex at half price, #352), and three that
were records rather than work, moved to the file that owns each (Zillow's coverage
ceiling and parcel geometry to ARCHITECTURE's limitations, the model-comparison page to
ROADMAP's unscheduled ideas). They are in `git show a26d401:TODO.md`.

**Reviewed on 2026-10-20**, with the owner: seven entries closed — the three map-performance leads (about `GlobeMap`, which the atlas rebuild #171 removed), the kept illustration loops (owner's decision, #393's PR), the standing Zillow download arrangement (README documents it), `check-config`'s correct exit and the courtesy CostQuest reply — and the figure-history entry narrowed to marking revisions. They are in `git show 5ba83cc:TODO.md`.

**Triaged again on 2026-10-19**, with the owner: `Now` rewritten for the interface cleanup,
and the FCC entry, whose town and ZIP counts shipped in #163, cut to the courtesy reply
still outstanding and moved to Housekeeping.

## Now — working practices, then the domain move

Owner, 2026-12-26: tighten how changes reach `main` before the domain move (Open, *Before a
third state*, step 2), whose window closes 2027-01-04. Each is its own small PR.

- [x] The rules in CLAUDE.md and AGENTS.md, and the PR size check (ARCHITECTURE #595).
- [x] mypy passes again (57 errors had built up), and the rank test no longer depends on
      the month's rents; both would have failed CI's first run.
- [x] CI on every pull request (ARCHITECTURE #596).
- [x] CI required on `main`, from 2026-12-26 (#596).
- [x] The glossary and accessibility checks on changed pages before a merge, not only at
      deploy (`make check-pages`, #599): they stopped the 2026-12-20 deploy.
- [x] The Friday refresh stops at once, with an alert, when the warehouse needs a migration
      (#597).

Milestone 73, one national reading on the home page, is planned and not started;
[ROADMAP.md](ROADMAP.md) lists what is still open for it.

## Open

- **Policy findings left from the 2026-12-14 critique** (ARCHITECTURE #586), each needing
  the owner's word since they change the policies' text and date or the whole site: a
  shorter footer on `/terms` and `/privacy`; a button on `/privacy` to clear what this
  browser saved; the FRED notice said twice on `/terms` (T4); "written summaries" against
  the label "Automated data summary" (T5); page titles "— Housing" against the name
  "Housing Intelligence" (C7).
- **Domain move, step 3: still wanted?** (from Milestone 64). Measured 2026-12-04 on a
  full build: 37,766 files (was about 71,700) and 5.6 GB, 62,234 under the 100,000-file
  cap; the capacity check projects 75,080 with a second copy of both states. The cap no
  longer needs Next's segment files deleted; what it would still save is upload time and
  about 3.4 GB of RSC payloads.
- **Tableau Public piece: fixed parts** (owner, 2026-12-05, ARCHITECTURE #561, #562).
  Syncing from the Sheet is confirmed: the viz's page showed "Data refreshed: Dec 10,
  2026 at 10:00 PM" (checked 2026-12-11). Still fixed in the workbook: the tax-bill
  (2024) and tax-rate (2025) years and the Town list; the workbook generator lives on
  `experiment/tableau-prototype`, not `main`.
- **Pennsylvania tax bills from millage rates, later** (owner, 2026-12-03). Milestone 68
  prices Pennsylvania's tax with the Census's self-reported median (B25103), which lags
  and reflects long-held assessments. A bill built from county, municipal and school-
  district millage times assessed value would be exact, but each of the 67 counties
  assesses on its own base and ratio. Not scheduled.
- FCC's June 2026 broadband edition (J26, posted 2026-12-08): both states read D25 as
  revised 2026-12-01. Moving to J26 takes six hand downloads, the national summary and
  each state's two location files, then `hip acquire` for `fcc_bdc` and
  `fcc_bdc_locations` with the new vintage (Calendar, each June and December).
- **Before a third state: fit the site under Cloudflare's 100,000-file cap, move the domain,
  and revisit R2 writes.** (Milestone 63; ARCHITECTURE #454 and Known Limitations, re-measured
  2026-11-22.) The export is 71,687 files at 10 GB with two states, 72% of the Worker's
  100,000-file cap; Pennsylvania's 4,471 places are 53,652 of them, so a third state of
  its size would likely be refused at deploy. 83% of the files (59,656) are Next's RSC
  payloads, five beside every page's HTML, so cutting those is likely the cheapest room;
  measure what dropping or merging them costs page-to-page navigation before choosing.
  The owner decided on 2026-11-21 not to bundle R2 files for Pennsylvania (step 1) and
  to revisit at a third state.
  R2 charges per file written: past 1M Class A operations a month, each started million costs $4.50, rounded up. The Oct 5 – Nov 4 cycle reached 1.03M and was billed $4.50. Each changed file costs about 2 operations: the upload, plus the `--backup-dir` copy (#359). A refresh across many states could reach millions. Options: bundle a state's artifacts into fewer files, back up less, batch refreshes into one deploy. Weigh at the same time, for the file cap, whether to render place pages on demand: a Worker would fill a template from that place's R2 data and cache the page, instead of pre-building every page in the static export. That would shrink build and deploy size at many states, but not the data writes. It costs runtime reads and CPU, a slower first visit and a migration away from `output: export`. A possible middle path: pre-built pages for New Jersey and the stories, on-demand pages for other states. Avoid pages that build themselves in the browser, which would break share previews. (Owner, 2026-11-04.)
  What on-demand pages would cost (Cloudflare's pricing pages, read 2026-11-22): static
  assets are free and unlimited, but a page a Worker builds is a billed request, and so
  is a hit on the Worker's cache, though a hit uses no CPU. Workers Paid, which the
  account already has (#454), includes 10M requests and 30M CPU ms a month for its $5
  minimum, then $0.30 per million requests and $0.02 per million CPU ms; R2 includes 10M
  reads a month, then $0.36 per million. At an unmeasured 5–20 ms and one or two R2 reads
  a page, 1M views a month stays within the $5, and 20M adds about $3–4. The cost then
  follows traffic rather than being fixed, so a viral story or an aggressive crawler
  shows up on the bill; the middle path keeps the busiest pages static and free. Measure
  a page's CPU time before deciding.
  Measured 2026-11-29 on a sample build (every 40th place, Next 16.3.5). Each page is six
  files: the HTML, the full RSC payload `<page>.txt` that a click fetches, and four
  segment files under `<page>/` used only for prefetch, one of them (`__next._full.txt`) a
  byte copy of `<page>.txt`. No setting stops the segment files: `collectSegmentData` runs
  on every prerender. `experimental.prefetchInlining` at its maximum drops one (five a
  page, 16% fewer); `false` makes about ten. Deleting every `__next.*` file after the
  build leaves two a page (about 23,900 files for the site, a third of today's) and the
  sample from 373 MB to 200 MB. Clicks stay soft navigations. Median of three, at 100 ms
  latency and 10 Mbit/s: a prefetched link 113 ms today against 339 ms stripped; an
  unprefetched link 171 ms against 178 ms (most place links already set
  `prefetch={false}`). The HTML alone, with no `.txt`, turns every click into a full
  reload of about 1.8 s. Stripped pages request the missing `__next._tree.txt` of each
  in-view prefetching link and get 404s. Stripping relies on undocumented client
  fallback, so it needs a navigation test that fails if it stops working, and a check on
  every Next upgrade. It buys about four more Pennsylvania-sized states, not the country
  (~290,000 files), so the middle path stays the long-term answer.
  **Plan (owner, 2026-11-29), four separate PRs and deploys, in order:**
  1. ✅ Measured 2026-12-04 with `scripts/traffic_report.py` (Cloudflare's zone analytics,
     not Worker logs: ARCHITECTURE #557), 2026-11-05 to 2026-12-04, sampled estimates:
     - Site: about 306,000 page views from outside, about 70% from known bots (AI
       crawlers 135,000, search and SEO 58,000, link previews 20,000). The other 92,000
       still include crawlers: the ten older stories have about 5,000 each.
     - Data host: no outside use to speak of (about 20 python-requests and 10 curl
       requests). Its readers are crawlers, our own headless Chrome and local preview,
       and GitHub's image proxy (README images point at it).
     - 404s: retired addresses still crawled (`/guide/numbers` about 460,
       `/affordable-housing` about 210), and share images under `/screenshots/` renamed
       since they were posted.
     - `/nj/null`, `/null` and `/stories/null` (about 290 requests) are not a broken link:
       every one is from Meta's crawler (`2a03:2880::/32`), which reads the bare word
       `null` in Next's inline page payload as a relative address beside the page it
       read. Six place pages rendered in a browser on 2026-12-04 hold no such link. Left
       as 404s.
     - Upload, from the 2026-12-04 refresh log: R2 artifacts 48 minutes (55,952 files,
       3.14 GiB), the site to Workers 14 minutes.
     - What it means for step 2: search engines and social posts keep following old
       addresses, so the 301s on both hosts stay for good; nothing outside depends on the
       data host. For step 4: old per-place data addresses can redirect to the place's
       page rather than being kept.
     - Not visitors: 145,820 504s on the site were Cloudflare's Early Hints cache fill,
       which the report leaves out.
  2. Move the domain, on its own, in the holiday window 2026-12-25 to 2027-01-04 (owner,
     2026-12-04: no story posts go out 12-21 to 01-08): `housing.jasonli.app` → `housingintelligence.app`
     (owned) and `housing-data.jasonli.app` → `data.housingintelligence.app`, still
     public. Old addresses 301 to the new ones, kept for good. Touches canonical URLs,
     the sitemap, link previews, `PUBLISHED_ARTIFACTS` in `web/next.config.mjs`,
     `wrangler.jsonc` routes, the Makefile's deploy settings, README and ARCHITECTURE;
     regenerate every share image (they print the address); file Search Console's change
     of address; point the place CSV's "Cite as" line at the site rather than the GitHub
     repository. The Bluesky handle `@housing.jasonli.app` moves too (owner, 2026-12-04),
     to `@housingintelligence.app`. `housing@` and `privacy@jasonli.app` stay as they are
     (owner, 2026-12-26). Schedule (owner, 2026-12-26):
     - [x] The redirect Worker, built and not switched on (#601).
     - [ ] By 12-29, owner: check `jasonli.app`'s rules in Cloudflare; verify both domains
           in Search Console, since no Google record exists on either (checked 2026-12-26)
           and the change of address needs both; give the traffic token the new zone.
     - [ ] 12-30, in this order: attach `data.housingintelligence.app` to the bucket and
           see it answer; merge the address change and pull `main`; `make r2-cors` (only
           then does the file name both sites); `make publish`, `make deploy`,
           `make check-live`; `make old-domain-redirects`. Do not merge before the data
           host answers: a refresh would deploy pages that cannot read their data.
     - [ ] 01-01: the Friday refresh on the new domain.
     - [ ] 01-02 to 01-04: `STATUS` 301 and the data host's route, Search Console's change
           of address, the Bluesky handle, the X and GitHub links.
  3. Delete the segment files after each build, with the navigation test above.
  4. Bundle the R2 data on the new data host, for upload time and reliability rather
     than money (about 200,000 writes a month against 1M free). Keep old per-place data
     addresses working only if step 1 shows outside use; otherwise redirect them to the
     place's page. First check whether pages fetch these files in the browser, where
     bigger bundles would slow them.

  The middle path stays a separate, later decision, after a page's CPU time is measured.
- **Redirect retired addresses that are still crawled.** (Traffic report, 2026-12-04.)
  `/guide/numbers` (the calculator, retired in Milestone 61) and `/affordable-housing`
  (Milestone 61 too) are 404s that search and SEO crawlers keep asking for. Point them at
  their nearest page with a 301; worth doing with the domain move's redirects.
- **Rehearse a restore from scratch** (docs/RUNBOOK.md, *Restoring from scratch*,
  2026-11-29). The warehouse dump restores (`make restore-check`), but steps 6–8 have
  not been run together on an empty machine: how the first refresh and publish behave,
  and how long they take, when Parquet and DuckDB must be rebuilt from the R2 archive.
  A second checkout with its own Postgres volume would do, given about 35 GB free.
  `.env` and `~/.config/rclone/rclone.conf` are saved as notes in the owner's Apple
  Passwords (2026-11-29); update them whenever a key changes.
- The completeness report still says "New Jersey's population" and "the state" where it
  now measures two states (`hip.completeness`, Milestone 63).
- Look into promoting the Census County Business Patterns cross-check from a one-off review to a pipeline step that re-runs on refresh (owner, 2026-11-03). It compared Overture's county counts with NAICS 812310, 713910 and 713940 for 2023, using the `CENSUS_API_KEY` the ACS already uses; results are in docs/STORIES.md.
- Look into giving every visual story the same kind of outside cross-check, not only the Starbucks index (owner, 2026-11-03).
- Point the shop counts on place pages at Overture: `web/app/[state]/[place]/PlacePoster.tsx` still lists the `osm_*` counts the stories have left (#472).
- Add a national rent figure to the home page's rent card; Zillow's Metro & U.S. file needs a hand download.
- Add FEMA's National Risk Index as a source (owner, 2026-11-10): overall hazard risk beyond flooding, by county (FEMA also publishes it by tract). Found by the Data Commons survey (ARCHITECTURE #488); take it from FEMA, not Data Commons, whose copy is dated 2000. Check FEMA's current release and its terms first.
- Add air quality as a source (owner, 2026-11-10): EPA's monitor readings (AQS), newest 2025 in the Data Commons survey (ARCHITECTURE #488). Take it from EPA. Monitors cover only some counties, so check New Jersey's coverage before choosing between monitor readings and a modelled county figure.

Every open item, wherever the work originated. The tag in parentheses is where it was
first raised, not where it must be done.

### Stories waiting on downloads (2026-10-23)

Each is registered only once its file lands (a manual source with no file fails
`hip refresh`):

- Minutes to Manhattan — NJ Transit's rail and bus GTFS zips into
  `data/manual/njt_gtfs/` (developer.njtransit.com, free registration). Adapter,
  landing and model are merged, unregistered; the page waits for the data.
- The liquor licence lottery — the ABC's Retail Licensee Listing (.xlsx) into
  `data/manual/nj_abc/` (njoag.gov refuses scripts).
- Who solar actually reaches — the Clean Energy Program's Installation Data (.xlsx)
  into `data/manual/njcep_solar/` (cleanenergy.nj.gov refuses scripts).

### Place pages and tools after #448–#450

- **Reader testing.** Nobody outside the project has tried finding a place, comparing
  alternatives, adjusting a budget, planning a purchase or looking up a tax bill on the
  reworked pages; do it before further
  structural changes.
- **Duplicate named landmark** in the place pages' ground/water evidence (axe best practice).
- **Print views.** The tax disclosure (#449) and report history series (#450) print open, but no
  print preview was checked.
- **Theme CSS consolidation.** Guide and support-tool modules override cross-page theme rules
  with scoped selectors; folding those rules together is separate work.

### Tools after #492

- **Budget explorer renting still lists only towns with Zillow's asking rent** (238). A
  second basis, the Census survey's median rent, would follow #493's pattern. Not built.
- **Recorded sale prices in the Budget explorer carry no age limit.** The place pages drop
  a sale median older than 18 months (`MAX_SALE_AGE_MONTHS`); #493 reads the ranking as
  published.
- **Buyer's guide briefing after #498:** the bottom line is a rule and can pick a minor
  figure over an important one; headlines are templates; no trend charts; checked on
  Princeton only (not phone width, not towns with thin data); true full screen untested
  outside the app's browser; renting has no briefing. The BTS noise map and FCC
  broadband links (from #494) answered 403 to a script and have not been opened in a
  browser.
- **Affordable housing records after #497:** the building rule has no test of its own;
  "Griggs Farm I, II, III" (town) and "Griggs Farm" (tax credit) stay apart; place pages'
  "Programmes, reported homes" panel is unchanged; `/help` and the lookup are unchecked
  at phone width.
- **Budget filter on the map after #496:** no budget at ZIP level; "up to 15% over" is a
  line chosen here, not a published one; the key's swatches show fade strength in one
  blue, not the layer's colours; the old explorer component
  (`AffordExplorer`, `BudgetMap`) is no longer used by any page and can be removed once
  the filter is accepted; the open card covers part of the map on a narrow desktop window.
- **Visual alignment of the tools** with the place pages (review step 3): the serif titles
  are gone with the title blocks, but each tool keeps its own coloured glow. Owner's call.
- **Inputs off place pages (#499):** remove the "your own numbers" inputs and the cost
  card's household and assumption fields from county, town and ZIP pages, leaving the
  published figures and a link to the Cost calculator. Owner decision 2026-11-11; not
  started. The Cost calculator itself is a mock at `/calculator`; `/guide/numbers`
  retires into it once accepted.
- **One price basis for monthly cost (#500):** the guide and the calculator price from
  the sale median; place pages' cost cards, Compare and `/guide/numbers` still use
  Zillow's estimate first. Decide whether they follow.
- **#492 to #498 were checked in the browser, by type check and by the web tests only.** The full
  static build and `make check-accessibility` have not been run on it.
- **Tax lookup stall, not reproduced.** On 2026-11-10 one search with a town pre-selected
  sat on "Loading the town's property records…" for 14 seconds on the live site; two
  later attempts with the same steps returned at once. No timeout or retry exists if a
  town's file never arrives.

### Place pages after #489 (poster and four acts)

- **Reader testing.** Five task-based conversations on the new town and ZIP pages (find
  the cost of owning, the tax bill, whether a place is pricier than its neighbours)
  before any further restructure. Not done.
- **The accessibility gate does not scan the renting view.** `make check-accessibility`
  passed on 2026-11-10, and a one-off scan of `?for=rent` pages and four more places
  passed after one contrast fix; the gate's own page list has no `?for=rent` address.
- **Share image per place.** Place pages still share the site's generic preview image.
- **Download and citation per chart.** Each act links to the full report instead. Check
  each source's redistribution terms first (Zillow's above all).
- **Story pages link back** to the place page's matching act; not built.
- **The New Jersey page has no Buy / Rent switch and no provenance chips** (#491). No
  statewide rent is held, so a renting view would have one county-range exhibit.
- **County acts are not tinted.** Their panels are neutral cards under an accented head;
  the town page's tinted lead exhibit has no county equivalent yet.
- **#491 passed the full build and `make check-accessibility` on 2026-11-10**, after one
  dark-mode contrast fix (the renters' segment of the owner/renter bar). A one-off scan
  of ten more addresses, six of them `?for=rent`, was also clean.
- **Service figures without a yardstick:** drinking-water violations and the county
  uninsured share still stand alone; no peer figure is held for either.
- **`page.tsx` is still one 1,000-line component.** A panel registry (each exhibit
  declaring its question, the data it needs and its priority) would replace the
  hand-ordered acts.
- **Income by tenure.** The renting view sets rent against every household's median
  income and says renters usually earn less; the ACS publishes median income by tenure
  (B25119), which is not ingested.
- **The Buy / Rent choice does not carry to the next place.** It lives in the address
  only (#490); remembering it would add a third item to the privacy policy's list of
  what is kept in the browser, which is the owner's decision.
- **Held but not shown on place pages:** what owners with a mortgage pay each month
  (`acs_owner_costs_mortgage`), median closing costs (`hmda_median_loan_costs`), sales
  turnover (`sr1a_turnover_per_1000`). HUD fair market rents are defined but absent from
  town packets.
- **Renter and buyer measures not yet sourced** (ideas, not approved work): rent control
  by town, eviction filings, flood insurance cost, the five-year change in the tax
  bill, ANCHOR and Stay NJ relief, condo and association-fee share, crime, travel time
  to New York and Philadelphia.
- **County pages still embed the calculator** the town pages now hand to the buyer's guide.

### Place and state pages after #451–#453

- **Reader testing** of the market-first place page against the earlier cost-first one,
  with the Director Note's tasks; not done.
- **Story card covers.** The local and statewide story cards are text tiles; their chart
  previews were tried as covers and read as empty frames. Each topic needs its own art.
- **Story-card thumbnails exist for Princeton only** (`capture-place-stories.mjs` is run by
  hand and is not part of `make publish`); other places draw the same chart live.
- **Story pages cannot focus on the state.** The New Jersey page's statewide cards open
  each story at its statewide section instead.
- **Publisher notices** in the shared footer keep the old plain styling (a site-wide pass).
- **Keyboard and reflow checks for the current pages.** `check-accessibility-interactions`
  went with the stale scripts on 2026-11-04 (ARCHITECTURE #474): it tested the old
  `/regions/*` layout from its first line. Its checks have no replacement yet: keyboard
  search, definitions kept in the viewport, 320px reflow, unique IDs and the report's
  no-JavaScript definitions. The axe gate still runs on every deploy.
- **Private schools, separated further.** NJDOE enrollment by district of residence would
  split charter and choice students out of "public" (#453).

### Home page leftovers (Milestones 57, #447)

- **The footer is taller than half the home page** (publisher notices, every source, source
  history, notice). A site-wide change: the source list could collapse behind its heading.

### Calendar — dated and recurring chores

Not open work: each comes round on a date. The steps live where the row says. Written
from `config/calendar.yml` by `hip chores`: edit the rows there, not here.

<!-- chores -->
| When | Chore | Steps |
|---|---|---|
| Each January | Re-read the publishers' release calendars (BLS's ends 2026-12-30, Zillow's 2026-12-17; FHFA, PEP and HUD's run to 2027); add the ACS edition's date when announced (#298) | `config/sources.yml` `release_calendar` |
| Each autumn, from 2027 | NJDEP's newest service-line inventory submissions are not online: request them from NJDEP's Office of Record Access under OPRA (as 407131 was, answered in 7 business days), drop the workbook into `data/manual/njdep_lead_lines_opra/`, review its sheets and header, then add the request to `LeadLinesOpraAdapter` (#409) | `config/sources.yml` `njdep_lead_lines_opra` |
| 2027-01-01 | Gemini 3.6–3.8 Flash's introductory price ends: $1.50 / $7.50 per million tokens (Flex half); update `config/evaluation.yml` the same day | — |
| Each quarter | `make restore-check`: restore the newest warehouse backup into a scratch database and compare row counts (docs/RUNBOOK.md, Backups). Also after any change to the Postgres image | — |
| Each quarter | Look at DCA's Construction Reporter, stopped at January 2026 while DCA overhauls it; discovery picks up the yearly summary (usually July) on its own, and a changed layout is refused (#300) | `config/sources.yml` `nj_construction` |
| Each June and December | FCC's broadband files are downloaded by hand, so no refresh notices a new filing (#360, #372). Look for an as-of date or revision newer than the one held | County and place summaries into `data/manual/fcc_bdc/`, then `hip acquire --source fcc_bdc --vintage <as-of>_<revision>`; each state's two location files (served/unserved and fiber) from the National Broadband Map into `data/manual/fcc_bdc_locations/` through a browser, since scripts get a 403 |
| Each April and October | EOG's annual night-lights composite (`eog_vnl`, *Where you can see the stars*) sits behind a sign-in, so no refresh notices a new year; it holds 2024. Sign in and look under annual v2.2 for a newer year | Put the `VNL_*average_masked*.tif` into `data/manual/eog_vnl/`, `hip acquire --source eog_vnl --vintage <year>`, then re-check the story in `web/lib/storyRegister.ts` |
| Each January | DOE's LEAD energy burden (`doe_lead`) is pinned to its 2022 data, and a newer edition would be a new OpenEI submission at a new address (#360). Look for one | If there is one, review its county file against `EnergyBurdenAdapter` before moving the URL |
| Each October | Review the 22 place photos (#368): each Commons page still exists under the same licence, and each scene is still current | `web/lib/photos.json`; a changed file already stops `make publish` |
| About December 2026 | SAIPE's 2025 income estimates extend the long-run comparison past 2024 (#348). Then recheck Hudson's, withheld while FHFA's index over SAIPE income (+16.3%, 2019–2024) and Zillow's value over ACS income (−2.3%) disagree; kept withheld by the owner 2026-10-21 | automatic on refresh; Hudson by hand |
| With each CHAS release (about a year after 2025-12-23) | Download the county and town ZIPs and the dictionary; review Table 8; add to `CHAS_BULK_REVIEWED` (#353) | `config/sources.yml` `hud_chas_bulk` |
| Spring 2027 | LIHTC 2025: download by hand to `data/manual/hud_lihtc/LIHTCPUB_2025.xlsx`, then `hip acquire --source hud_lihtc --vintage 2025` (#307) | `docs/handoffs/affordable-housing-assistance.md` |
| About June 2027 | Request the four utilities' 2026 reliability reports from BPU's Records Custodian; review each table into `REPORTS` (#347) | `config/sources.yml` `nj_bpu_reports` |
| Late summer each year | Add NCES's next district directory to `CCD_LEA`; `DISTRICT_SUCCESSORS` is rechecked on read, and its rows can go once NJOGIS redraws the Henry Hudson merger (#356) | `hip.sources.community` |
| About February 2027 | NJOGIS's next MOD-IV tax year (2025): after the refresh fetches it, check `data/raw/nj_modiv/history.json` lists it beside 2024, so both years are kept (#426) | `hip acquire --source nj_modiv` |
| 2027-10-01 | Re-read the cost rules in `web/lib/costRules.ts` (HUD's FHA premiums, NJ's transfer fees, the CFPB's closing range, Freddie Mac's mortgage-insurance range), or sooner on a HUD mortgagee letter on premiums | `web/lib/costRules.ts` |
| 2027-03-04 | `CLOUDFLARE_ANALYTICS_TOKEN` expires: roll it in Cloudflare (*My Profile → API Tokens*) with the same permissions, Analytics: Read and Zone: Read on the zone (#557), and replace it in `.env` | docs/RUNBOOK.md, Traffic |
| Before it expires | Renew the restricted OpenAI key (List models: Read; Chat completions: Request) and replace `OPENAI_API_KEY` in `.env`; $5 prepaid, auto-recharge off (#351) | OpenAI console |
<!-- /chores -->

### Correctness and data integrity

- [ ] **Crime newer than 2023.** (M47, #320) NJSP's newer reporting route warns a zero
      can be delinquent reporting; audit its missing-report codes and schema before
      replacing the reviewed 2023 workbook. A town's own figures need an evidenced
      agency-to-municipality crosswalk, not names.
- [ ] **Five counties have no DOE energy burden.** (M42) Essex, Hudson, Middlesex,
      Monmouth and Somerset carry signed weights or costs in DOE's file; withheld, not
      zeroed, until DOE explains them.
- [ ] **Most of Morris County has no flood zone share.** (M40, #301) FEMA's digital map
      covers 14.6% of its homes and Atlantic's 53%; the share is withheld below 95%.
      Morris's paper FIRMs are not read. Re-check when FEMA's coverage moves: the page
      fills in on its own once `fema_mapped_homes_share` reaches 0.95.
- [ ] **New Jersey's PFAS violations are not counted.** (M40, #304) EPA's SDWIS carries
      no PFAS code for New Jersey in 2021–2026. Milestone 42 added measured PFAS from
      EPA's UCMR 5, which is not a violation record; NJDEP's own violations are still
      not read, and Drinking Water Watch remains the link.
- [ ] **27 towns show their county's flood claims.** (#354) FEMA's block-group codes
      cannot separate their claims from a neighbour's (the Wildwoods, parts of Warren
      County). A claim-level field that names the census vintage, if FEMA adds one, or
      its rounded coordinates, would settle them; recheck when OpenFEMA's dictionary
      changes.

### Evaluation harness

- [ ] **A causal claim between measures named only in words is unchecked.** (#275;
      narrowed 2026-10-21 by ARCHITECTURE #412, and 2026-10-22 by #422) Ranking words
      are checked against the packet's ranks (#412) and survey words against each
      figure's kind (#422); #337's blind spot remains: a cause asserted between measures
      the reading names but cites no figure for. Four published readings (Gloucester,
      Burlington, Camden, Salem) call a low home value to income ratio high and would be
      refused today; they stay live until the next regeneration, which the owner holds.
      The cause is fixed in the packet's Markdown (#413, `readings-v10`).

### API and scale limits

- [ ] **A ranking over 1,000 regions stops the publish.** (pre-M12 review; narrowed
      2026-10-20, #208, ARCHITECTURE #402) `/rankings` and `/regions/{id}/metrics` now
      return `total` beside their rows, and `hip publish` and `make check-dist` refuse
      any list shorter than its total, so nothing is published clipped. `/rankings` still
      caps a request at 1,000, below the 3,144 counties national coverage would add
      (Milestone 15, unscheduled): such a ranking would now fail the build. Fix then:
      page through a consistent snapshot. The largest per-place series is 1,152 of
      5,000 (Hudson County).
- [ ] **What a second state still needs from code, after the structural pass.** (pre-M12
      review; narrowed 2026-10-20, #205, #401, and 2026-10-21, #406, #407) Sources now
      declare their states, labels and cost rules are per state, and pages read one list of
      covered states. Left, each a design or a source review for the state chosen: a
      state page template (the New Jersey page is `app/states/new-jersey` with its own
      `.nj-page` styles); a home map for several states (one pointer today,
      `PRIMARY_STATE`); the 32 New Jersey-only sources reviewed or replaced per state;
      that state's cost rules in `STATE_RULES`; and the "Region not found" page's
      link to New Jersey. Blocks the Northeast expansion (Milestone 14, unscheduled).
### Frontend and presentation

- [ ] **Accessibility checks the audit script cannot make.** (M43, #309) True 200%
      text and 400% zoom, and axe's remaining needs-review results. (Print in Safari and
      Firefox checked 2026-10-20, #397.) The handoff (`m43-accessibility-audit.md`) lists each.
- [ ] **Bring the remaining one-off colours behind tokens.** (owner, 2026-10-10; #383,
      #384) Kinds are tokens and a test now stops new hard-coded colours. 1,129 remain in
      33 files (2026-10-20), frozen in `web/lib/colourBaseline.json`; the largest are
      `horizon-theme.css` (187), the atlas (86 + 67) and `state-exhibits.css` (83). Take
      them file by file when a file is touched for other work, lowering the baseline.
- [ ] **Delete the Pages project on or after 2026-11-13, two weeks after the cutover.** (Milestone 58, ARCHITECTURE
      #454) `housing-intelligence` on Pages is kept as the rollback for the move to the
      `housing-site` Worker; delete it once the Worker has served two weeks without a
      rollback. Pages' file and rule caps that blocked a second state (#367, #400) no
      longer apply; the Worker's own 100,000-file cap is under *Before a third state*.
- [ ] **A place newly gaining data stops the Friday build.** (#367) Its page has no pinned
      address, so the build refuses rather than publish one that could change; the
      scheduled run then reports a failed build. Fix: `cd web && npm run routes:refresh`,
      review and commit. Rare: every place with any observation already has an address.

- [ ] **The hottest counties' share image is hard to read.** (found 2026-11-03, #465) Its
      slope chart draws county labels at about 6px even on the page at 700px, so neither
      cutting nor shrinking helps; it needs larger labels in the chart itself.
- [ ] **Re-download the stories' two hand-fed rasters when they are republished.**
      (2026-10-22, ARCHITECTURE #436) BTS's noise map (next after 2022/2023) and EOG's
      night lights (2025's annual file) into `data/manual/bts_noise/` and
      `data/manual/eog_vnl/`; `hip acquire` cuts them. Nothing announces either.
- [ ] **A commute finder tool.** (owner, 2026-10-22; same note) Towns by commute to NYC,
      Philadelphia or NJ job centres (`lodes_work_*`, `work_destinations`,
      `acs_mean_commute_minutes`) and nearness to a train (`transit_rail_homes_share`,
      the National Transit Map's stops).

### Publication

### Checks and agent guardrails (owner, 2026-12-01)

CI checks lint, types, the fast tests that need no warehouse, and the migrations on every
PR, and they must pass before a merge (#596). The ideas from the same review that were not
approved as work are in DIRECTOR_NOTES.md, "Tooling worth trying".

- [ ] **`/data` has text too faint in light mode.** axe finds `color-contrast` on 1 element
      as the page opens and 25 with its details open, at both widths (2026-12-26, against
      the 2026-12-25 build). The deploy does not scan that page; every other page passes.
- [ ] **38 glossary words have no definition at first use on 20 pages the deploy does not
      check for it:** `/data` (6), `/afford` once an income is entered (2) and 18 stories
      (`pricier-towns` has 4). Counted on 2026-12-26 against the 2026-12-25 build. The rule
      (#389) says every page; the deploy's list has never named a story. Owner to decide:
      mark them and add the pages, or leave stories out on purpose.
- [ ] **`alembic check` for drift between `models.py` and the migrations.** 41
      migrations and nothing tests that the models still match them. A make target
      that upgrades a scratch database to head and runs `alembic check`, used by CI and
      before any milestone that touches the schema. No new dependency. First decide
      about the tables written in SQL that have no model (`water_systems`,
      `affordable_housing_records` and others): checked on 2026-12-26, it reports them,
      and PostGIS's own tables, as removed.
- [ ] **Claude Code hooks for files that must not be hand-edited**, in a checked-in
      `.claude/settings.json`. Refuse edits to `docs/STORIES.md` (generated from
      `web/lib/storyRegister.ts`) and to migrations already applied to the warehouse
      (0001–0040, and each new one once it runs). Optionally run ruff format on each
      edited Python file, which the pre-commit hook otherwise catches only at commit.
      Codex does not read these hooks; CI and the register test still cover its work.
- [ ] **A read-only warehouse role for agents.** Agents query Postgres through
      `docker exec` as the owner role, which can write and drop. Add a read-only role
      for looking things up and use it by default. Trim the one-off permission rules
      that have collected in `.claude/settings.local.json` (about 17 KB) at the same
      time.

### Documentation upkeep

### Housekeeping

- [ ] **Reply as housing@ and privacy@ from Gmail.** (#357, owner 2026-10-09) Both
      addresses are Cloudflare Email Routing forwards, which only receive, so a reply
      today shows the owner's personal address. Chosen: keep the forwards and add an
      outgoing mail service (e.g. SMTP2GO or Resend, free tiers), then Gmail's *Send mail
      as* for each address with that service's SMTP login. Add the service's SPF and DKIM
      records to jasonli.app (SPF joins Cloudflare's `include` in the one TXT record), and
      a DMARC record, which the domain has none of, starting at `p=none` with reports,
      so mail sent as the domain is harder to spoof. Test a reply from each address to
      an outside account before relying on it.
### Open decisions — not scheduled, not decided

- [ ] **Adopt TIGER 2026 — not yet (owner, 2026-10-09).** (#360) Census published
      TIGER2026; the refresh reports it as waiting and keeps 2025. Compared for New Jersey's
      569 county subdivisions on 2026-10-09: **one code changed** — South Orange Village
      township (3401369274) is now South Orange village (3401369270); Eatontown gained about
      36 acres from Oceanport; 440 land areas moved by land/water reclassification and 11
      shapes were redrawn, none material. Every source joined by town code (ACS 2024, the
      ZIP and HUD crosswalks) still uses South Orange's old code, so adopting now would strip
      its page. **Adopt when ACS moves to the new code** (likely ACS 2026, late 2027), with
      an old-to-new mapping for South Orange as `DISTRICT_SUCCESSORS` does for school
      districts, then move `TigerAdapter.default_vintage` and rebuild.
- [ ] **Revisit the refresh's hour when generation costs scale.** (2026-10-02, #259) The
      Friday 08:00 run is kept for now. Some Gemini Flex calls fall back to the standard
      price (4 of 23 on 2026-10-02), costing cents a run; if more states multiply the
      readings, test whether an overnight slot after Thursday's releases (Friday 01:00
      ET is also DeepSeek off-peak; 02:00 is not) gets Flex more often. Needs the Mac
      awake then, since launchd runs a missed slot at wake.

- [ ] **A lawyer's read of the lookup under Daniel's Law.** (M38, #295) The removal route
      takes the cautious reading; whether an address with no name is covered, and whether
      the lookup needs more, is unsettled and was not reviewed by counsel.

- [ ] **`place` versus `cousub` outside the strong-MCD states.** Not yet a live
      decision — the Northeast states of Milestone 14 are all strong-MCD, Milestone 15
      stops at county level, and both are unscheduled. It becomes blocking the first time municipality-level data is wanted
      in a state where county subdivisions are statistical divisions.
      `config/geography.yml` already warns the identifier system is expensive to change
      once fact rows reference it.

- [ ] **The Markdown report does not carry each figure's kind or licence.** (M31) The
      report page and the CSV do, and the downloadable Markdown closes with the terms and
      notices and leaves display-only figures out (`render_report`). The kind and licence
      per row are left out on purpose: `render_markdown` is also the payload a reading's
      model is given, and a change to it is a change to every reading's input, which
      wants its own side-by-side.

- [ ] **Zillow's other datasets: which to add next.** (owner, 2026-10-19; surveyed
      2026-10-22, ARCHITECTURE #424) The bottom tier is being added and the home value
      relabelled (#424). The owner's view, 2026-10-22: downloading by hand is not much
      upkeep, so no dataset is ruled out for the files it adds. What each would take,
      from Zillow's data page:
      - **Usable for New Jersey's places now:** condo/co-op home value (counties, towns,
        ZIPs; 3 files: what a condo costs, most telling in Hudson); home value by
        bedrooms, 1 to 5+ (counties, towns, ZIPs; 15 files: what a 3-bedroom costs);
        top-tier home value (counties, towns; 2 files); single-family-only home value
        (counties, towns, ZIPs; 3 files: houses apart from condos).
      - **Metro and national only:** for-sale inventory, new listings, newly pending,
        median list price, sales counts and prices, sale-to-list ratios, days to pending
        and to close, price cuts, the market heat index, new construction, Zillow's
        payment and affordability series, and single-family or multifamily rents. Usable
        only if the site gains metro pages (New Jersey's span New York, Philadelphia,
        Allentown, Atlantic City, Trenton and Vineland), or as context beside a county.
      - **Forecasts** (home values by metro and ZIP, rents nationally): conflict with the
        no-forecast rule (#348) unless shown apart, as Zillow's, not this site's.

## Parked / needs user input

- [ ] **The report's cost card, and the report itself — parked by the owner 2026-11-12.**
      Audit items 3 and 6 of Milestone 61. The owner is thinking of overhauling the
      report to be simpler and more standardized, easier to maintain and to scale, and
      will decide then. Undecided: whether the cost card ("What it costs to own and to
      rent", `CostToOwn.tsx`, shown with `control={false}`) and its "Relief and help"
      links (`HousingHelp.tsx`) stay. Noted for that decision: the card's input-box half is
      used by no page, and two lines are worded for a shopper ("add yours if it
      applies", "money a renter could invest instead").
- [ ] **Measure load speed — parked by the owner 2026-10-09.** From the launch
      checklist: the site's load speed has never been measured. When un-parked, run
      Lighthouse on one page of each kind (home, county, town, ZIP, `/afford`, `/guide`)
      and fix only what it flags. No photos to compress; the maps and the region JSON are
      the likely weight.
- [ ] **Daniel's Law removals and the raw bucket — deferred by the owner 2026-10-22**
      (M56). A removal reaches the published lookup, not the MOD-IV files as published,
      which `housing-raw` holds as `data/raw/` always has (ARCHITECTURE Known
      Limitations). Waiting for the owner to take it up.

### Data additions — parked by the owner 2026-10-09

Each deepens the site without answering a new reader question, so none is built until
the owner un-parks it. Tracts (most new insight, about 2,000 more pages) were the
strongest case; Zillow's other datasets moved to Open on 2026-10-19.

- [ ] **Milestone 34's ACS depth stops at ZCTA; tracts have none of it.** (M34) The
      warehouse holds 2,181 tracts and the ACS publishes every M34 table for them, but
      no tract page shows Census figures yet. Left out by decision on 2026-10-01; the
      adapter would take a `tract` level beside `county` and `cousub`.

- [ ] **FRED housing series** — `NJSTHPI` landed in Milestone 21 from FHFA's master file
      rather than FRED (ARCHITECTURE #109); **the three national series remain**: `HOUST`
      (housing starts), `RRVRUSQ156N` (rental vacancy), `MSPUS` (national median sale
      price). Each is a `sources.yml` line plus a `metric_id`.
- [ ] **Jobs located in a place, from LODES** — Milestone 45 read where residents work
      (#313), not how many jobs a place holds. LODES's workplace-area (WAC) file, or the
      origin–destination files already landed summed by workplace, would give a
      jobs-to-homes balance. Not scheduled.

- [ ] **Revisit: donations or grants under the non-commercial decision?** (owner,
      2026-10-07) #323 rules out ads, sponsorship and a paid tier for good, and stays as
      is. To revisit: whether to allow individual donations (nothing shown in return)
      or a public-interest grant, while still excluding corporate sponsorship. Before
      any money is taken, check each restricted source's terms (Zillow, FRED, Freddie
      Mac, and CostQuest if licensed) against that specific arrangement, and keep what
      licence requests have said ("free, non-commercial") true.

- [ ] **Deploy speed-ups, held by the owner 2026-10-07.** Measured that day: a deploy
      took 18–20 minutes, of which `hip publish` was about 10 (now 1m 51s, run eight
      requests at once). Two more, each keeping every check:
      - **Upload only changed pages to Pages** (about 4 minutes to under 1 on most
        deploys). Every build gives each page a new build ID and "Built" date, so all
        ~14,250 files upload each time. Needs a build ID derived from code and data, and
        the owner's choice of what the footer's "Built" date shows (data date, not
        clock), or every page still changes daily.
      - **Run `check-dist` once, not twice** (about 25 seconds): `deploy` and
        `check-live` each run it over the 4.3GB tree.

- [ ] **NJDEP radon tiers: waiting on NJDEP's new map.** (M49, #331) The guide shows
      test-every-home advice and links, not a tier. The owner asked NJDEP on 2026-10-07;
      Charles Renaud, NJDEP Radon Supervisor, replied on 2026-10-08: the 2015 tier map is
      the most recent, NJDEP is building an updated one — interactive, with information
      down to the municipality — and he will find out whether its data table can be
      downloaded and let the owner know. So the advice stays alone: the published tiers
      are 2015's, and a replacement is coming. Next: on his follow-up, or once the new map
      is published, check for a downloadable table and its terms (nj.gov legal statement,
      Section F, answered for the current pages). If there is one, the earlier
      recommendation stands — match its entries to towns by name, type and county and
      show the tier beside the test advice — still the owner's decision.

- [ ] **NJ TRANSIT service frequency.** (M45, decided 2026-10-06) Only NJ TRANSIT's own
      GTFS says how often anything runs. It needs a developer account the owner would
      register, its agreement says the data "is not to be relied on for any commercial
      purposes", and it asks that the data be used "as-is", which counting trips may
      not be. Waiting on the owner: register and accept, or leave frequency out.

- [ ] **Milestone 44, evictions: how to read DCA's dashboard.** (handoff
      `docs/handoffs/m44-evictions.md`) DCA's Joseph Naylor replied 2026-10-07: the
      figures are not available as a download, and showing them publicly is no problem.
      Terms are answered for display; still open: whether the court's (AOC) figures it
      shows carry their own terms, the corrected year labels, and how to acquire them —
      the dashboard's own export if it has one, an owner-run manual export like Zillow's,
      or not at all. Owner's decision.

      **Checked by the owner 2026-10-08:** no export. The right-click menu offers *Show as
      a table* and copies cells one at a time (Cmd-click; neither Shift nor Cmd+A selects
      a range). The Evictions tab's tables are by *postal city name* ("Blackwood",
      "Avenel", "Unknown"), filtered by ZIP and year (2022–2025) — no county or town
      filter — and County Highlights carries rents, sale prices, ownership and the
      homeless count, not evictions. So no geography the platform publishes can be read
      off it without a lossy postal-name match. Statewide totals are readable: filings
      90,093 / 97,907 / 109,313 / 115,063 and warrants of removal 19,413 / 39,546 /
      39,161 / 37,323 for 2022–2025. Recommended: ask DCA for the underlying table by ZIP
      and year as a file; failing that, statewide only or park the milestone.
- [ ] **Advanced Data Protection for the removal list.** (#296) The list holds protected
      addresses in iCloud Drive, which Apple can read unless Advanced Data Protection is
      on (System Settings → Apple Account → iCloud). Tabled by the owner 2026-10-02.

- [ ] **Readings stale only when the figures they cite change?** Zillow's monthly
      release moves every packet's content hash, so every reading is rewritten monthly
      whether or not it quotes Zillow. The stored binding names each figure a reading
      cites, so staleness could be decided on those alone. Risk: a sentence like "rents
      rose sharply" that cites no figure goes out of date unnoticed. Matters at
      municipal scale (about $42 a refresh, Milestone 19's estimate), not at 21
      counties. Owner's decision; it would amend Milestone 13's staleness rule.

      **Measured 2026-10-01:** 34 of the 42 published readings quote a figure that
      changes monthly (Zillow's home value in 32), so the rule would spare at most 8
      readings a Zillow month — less once the risk is covered. Covering it: count as
      cited every measure a reading names in words as well as in figures, and keep a
      reading only if its stored text still binds to the new packet and passes every
      gate. That shrinks the risk to wording no measure name appears in, and shrinks
      the saving further. **Kept parked by the owner (2026-10-01)**: the saving is
      small while nearly every reading quotes a monthly figure.

- [ ] **Rotate the keys that were pasted into chat.** The cache half is finished (see
      below); this is the part that matters and the part only you can do.

      **Rotate (yours; these cannot be done here).** Each in its own provider console:
      (The two removed providers' keys are done: Qwen/DashScope's, pasted 2026-09-11,
      and Mistral's, pasted 2026-09-06, were revoked by the owner on 2026-10-20, and
      `DASHSCOPE_API_KEY` and `MISTRAL_API_KEY` removed from `.env`.) **DeepSeek** and
      **Gemini**, pasted 2026-09-06. **Census**, **FRED**, **BLS** and **Anthropic**, pasted in
      earlier sessions. Update `.env` after each.

      **The cache half is done, as a side effect.** `hip prune-raw --apply` on
      2026-09-20 removed the superseded copies those 22 manifests belonged to — 21
      `bls` and 1 `fred` — so **0 manifests now carry a live key** and the 46 that
      remain all read `key=***`, having been written after ARCHITECTURE #76. Nothing
      further is needed here.

      **Scope, measured 2026-09-19.** `data/` is gitignored, HUD's bearer token is not
      recorded (manifests hold `url` only, and nothing matches bearer/authorization/
      token), and **no published artifact has ever carried a key** — checked against
      `dist/artifacts`. The chat transcripts are the real exposure; the cache is hygiene.
