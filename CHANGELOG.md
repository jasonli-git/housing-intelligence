# Changelog

All notable changes to the Housing Intelligence Platform. Format loosely follows
[Keep a Changelog](https://keepachangelog.com/).

## [Unreleased]

Publication capacity (#201, ARCHITECTURE #400), state-scoped geometry (#205,
ARCHITECTURE #401), scale safety (#208, ARCHITECTURE #402, #403) and the accessibility
gate (ARCHITECTURE #404), all 2026-10-20, and fixture-based data guards (2026-10-21).
This section holds those changes only; other changes merged since 0.50.0
are not yet recorded here.

### Added

- **State briefings** (Milestone 72, ARCHITECTURE #587–#593): `/states/new-jersey` and
  `/states/pennsylvania` open a nine-slide briefing setting the state against the median
  of the 50 states: Zillow's typical home value, rent and the share of renters spending
  over 30% of income on housing, the property tax paid, flood insurance claims per 1,000
  homes over ten years, the age of its homes and days on the market, with an "Its
  counties" slide. The full page moves to `/states/<state>/full` and gains an "Among the
  50 states" table holding every figure the briefing reads. State-level figures now load
  for all 50 states (Census survey, SAIPE, FHFA, Realtor.com via FRED, OpenFEMA claim
  counts, Zillow's state file); the other 48 are stored as regions marked not covered and
  appear nowhere else. Zillow's monthly hand download is now nine files.
- **County briefings** (Milestone 65, ARCHITECTURE #579): every county in New Jersey and
  Pennsylvania opens a short briefing at its address, set against its state's median
  county, with an "Its towns" slide showing the cheapest and dearest towns (and, in New
  Jersey, the lowest and highest tax bills), each linked. The full page moves to `/full`.
  `/guide` finds counties too. A county's deck opens on its own map, its towns shaded by
  price; each slide shows its towns beneath the county's figure; counties and towns each
  have their own accent colour. Where FEMA's flood map covers under 95% of homes, the
  flood slide now says so.
- **Pennsylvania visual stories** (Milestone 70, ARCHITECTURE #577): an "Only in
  Pennsylvania" section in the stories library. It leads with *The Sheetz–Wawa line*,
  new, which counts both chains' stores by town from Overture and OpenStreetMap
  (Sheetz is now counted in both states, as Wawa is). Four stories are now told for
  Pennsylvania too, at `/stories/<slug>/pennsylvania`: *Living higher*, *Where you can see
  the stars*, *What quiet costs* and *The hottest counties*, whose 67 counties are drawn
  as a dot chart. Each version links to the other; New Jersey's are unchanged.
- **The pages about the data cover both states** (Milestone 70, ARCHITECTURE #578).
  `/freshness` says under each source whose places it covers, filters by state as well as
  status, and calls a map, register or list a snapshot rather than a period "still under
  way". `/changes` gives every place its state, tells a share or rate's revision in
  percentage points, and folds the figures still filling in below each day's corrections.
  Both pages now fit a phone, and both breadcrumbs are no longer New Jersey's.
- **Pennsylvania's broadband** (2026-12-13, ARCHITECTURE #372, #531): every Pennsylvania
  town, county and ZIP code now carries FCC's location counts, the share with a fiber
  offer and the locations with no wired 100/20 Mbps offer: 62% fiber and 5.1% without a
  wired offer statewide, against New Jersey's 77% and 0.5%. Both states read FCC's
  December 2025 edition as revised 2026-12-01; New Jersey's counts are unchanged.
- **Pennsylvania's story measures** (Milestone 69, ARCHITECTURE #566–#572): the story
  sources and OpenStreetMap now read Pennsylvania as well as New Jersey, so its 67
  counties, 2,571 towns and its ZIP codes carry tree canopy, ground height, homes under
  10 feet, impervious cover, days over 90°F, local street-name endings, median house
  footprint, chains and diners (Overture and OpenStreetMap), incorporation years, notable
  births, road, rail and air noise, and night lights.
  New Jersey's figures are unchanged, and the stories themselves stay New Jersey's.
  Large raster images are now asked for in tiles: USGS's elevation service refused
  Pennsylvania's whole image.
- **A Google Sheet for the Tableau Public piece** (ARCHITECTURE #561): `hip
  tableau-sheet` writes the data behind "What New Jersey homes actually sell for" into a
  Google Sheet, and the weekly refresh runs it after the backup, so the Tableau Public
  workbook can sync on its own. Public-record sources only. Setup is in
  docs/RUNBOOK.md, Tableau Public.
- **Town outlines in the Tableau Sheet** (ARCHITECTURE #562): a `boundaries` tab holds
  each town's outline as points, so the workbook reads nothing but the Sheet and
  Tableau Public keeps it in sync.

- **Download the data** (Milestone 64, ARCHITECTURE #558–#559): one button, "Download
  the data (CSV)", at the right end of the section bar on every state and place page (in
  a town briefing's top bar). A place's button downloads every figure for it with its
  source; a state's downloads one file of every place in it (`housing-nj.csv`,
  `housing-pa.csv`), latest release only, with Zillow's figures left out. `/data` lists
  the state files and explains each column.

- **The budget explorer in Pennsylvania** (Milestone 68, ARCHITECTURE #554): the housing
  map's budget card works in Pennsylvania on that state's own places, from a price, a rent
  or an income. Buying is costed with Pennsylvania's own sale fees and a tax bill from the
  Census's survey of what owners pay (table B25103), since the state publishes no tax
  records like New Jersey's. The home page's budget links no longer say New Jersey only,
  and each budget card opens either state.
- **A home page for people deciding where to live** (Milestone 67, ARCHITECTURE
  #539–#541): it opens on "What would it cost to live there?", names the two covered
  states, and shows the newest posted story beside the search. The US map is back as its
  own band: pick a region (Northeast, Midwest, South, West) to see how its home prices,
  new-home prices and new-home sales moved in a year, from the Census Bureau's regional
  series and FHFA's nine divisions, now in the warehouse as region levels of their own.
  The search answers a state it does not cover, the market block leads with a one-line
  verdict, and the Budget explorer is in the Menu.
- **Weekly warehouse backups and a runbook** (2026-11-29, ARCHITECTURE #537): the
  weekly refresh copies the warehouse to iCloud Drive and keeps eight weeks plus one a
  month for a year, all but the newest in the cloud only (`make backup`, 217 MB, 14 seconds), and `make restore-check` proves a copy restores
  without touching the warehouse. `docs/RUNBOOK.md` holds the operating steps that were in
  README, what each refresh alert means, and how to restore the project on a new Mac.
- **Where New Jersey lives, the first 3D story** (2026-11-27, ARCHITECTURE #535): the 2020 Census's 9.3 million New Jerseyans as spikes on a tilted map, one per square of ground about a mile across, with a flat view, the most crowded towns, and the finding that half the state lives on 7% of its land. The 2020 census blocks are now a cited source.
- **Pennsylvania, the second state** (Milestone 63, ARCHITECTURE #524–#534): its 67 counties, 2,571 towns and 1,833 ZIP codes, on every source that covers it, each ranked among Pennsylvania's own places. A state page at `/states/pennsylvania` and place pages at `/pa/<place>` (`/pa/philadelphia`, `/pa/pittsburgh`); the home map and the housing map include it. Water systems are placed by EPA's national service-area map and electric utilities by the counties EIA lists each serving. Not yet: broadband (its FCC files are handed in by hand), health estimates (none in CDC's 2025 release), visual stories, tax and deed records.
- **The housing map zooms with the scroll wheel and a pinch, and drags at every zoom** (Milestone 66, ARCHITECTURE #523): the wheel and a trackpad pinch zoom about the pointer instead of scrolling the page, two fingers pinch on a phone, and the opening view can be dragged (it was held centred). Pans and zooms move the drawn map as a picture and redraw it once at the end, so on a 4× slowed CPU a drag of the towns map does a third to a half of the work it did and a zoom-button glide under half; up close the outlines are drawn from a detailed file, and the whole state from a lighter one (towns 206KB → 153KB). `web/scripts/bench-atlas.mjs` measures it.
- **A New Jersey town's address opens its briefing** (Milestone 62, ARCHITECTURE #520, #521): `/nj/hoboken` is seven slides — where the town stands out, then prices, taxes, flood risk, the homes and the market, and sources — and `/nj/hoboken/full` is the full page, with a switch on both. The slides are in the page's HTML, so search engines and link previews read them. On a phone the briefing is a portrait card with the controls at the foot and a sideways swipe. Older links to a section (`/nj/hoboken#tax`) open the full page there. Counties and ZIP codes are unchanged.
- **Homes with three or more bedrooms, ranked** (ARCHITECTURE #519): a new Census figure, the share of homes with three or more bedrooms, with its margin, ranked among New Jersey's towns, ZIP codes and counties and listed under "The homes".

- **`hip datacommons-discover`** (2026-11-10, ARCHITECTURE #487): asks Google Data
  Commons for each measure in `config/metrics.yml`, by name, and lists for each the
  variable it matched, how closely, its newest figure for the same place and ours. A
  developer's survey to check by hand; nothing it finds reaches the site.
  `hip datacommons-catalogue` goes the other way: everything Data Commons holds for a
  place, grouped by source, with our sources from the same publisher beside each.
- **The home page's US market section is a dashboard of ten turning cards** (2026-11-05,
  ARCHITECTURE #475): each card shows its takeaway and turns over for the chart, sentence
  and source; the cards sit in four groups (Buying, Renting, Building, Owners), and on a
  phone each is a row that opens in place. Five new national measures from FRED: how much
  of a typical income a typical new home's payment takes, rental vacancy, new-home sales,
  homeownership and mortgage delinquencies.
- **Links to the site's X and Bluesky accounts** (2026-11-05): a line under every story
  and under the home page's stories card, and a Follow row in the footer. Plain links with
  inline logos; no embedded widgets, so nothing loads from either platform.
- **The Wawa line counts stores from Overture Places** (2026-11-03, ARCHITECTURE #472):
  292 Wawas where OpenStreetMap had 261, and 112 QuickCheks where it had 118. Its finding
  holds; the takeaway now calls the two sides alike whenever the gap is within chance,
  rather than under a fixed 5%.
- **The Starbucks index compares 13 kinds of place, not 8 chains** (2026-11-03, ARCHITECTURE
  #471): beside Starbucks, Dunkin', Wawa and QuickChek it now shows an upscale grocer,
  Playa Bowls, McDonald's and dollar stores, and places that are not chains: tennis courts
  (+18%), yoga studios, golf courses, pawn shops and laundromats (−22%). Every bubble covers
  at least 25 towns, where some had 13.
- **Two stories count shops from Overture Maps Places** (2026-11-03, Milestone 60,
  ARCHITECTURE #468–#470): The pizza–bagel line now counts 2,696 pizzerias and 737 bagel
  shops where OpenStreetMap had 1,086 and 278, and the Starbucks index about 85–94% of
  each chain's New Jersey stores where it had 69–74%. Both findings hold; the Starbucks
  index's sharpens (more Starbucks than Dunkin' +34%, a Starbucks alone no difference).
  The Wawa line and Diner capital stay on OpenStreetMap.
- **A share image for every visual story** (2026-11-03, ARCHITECTURE #465, #466): each
  story's link preview shows its title, takeaway and chart, and the page offers a 4:5 image
  to save or share, with its sources credited in the publishers' own words. Five stories
  that show nothing until a town is picked have none.

### Removed

- **The visual story *Diner capital*** (owner, 2026-12-20, ARCHITECTURE #594). Its count
  of diners depended on which map provider was read (241 on OpenStreetMap, 614 on
  Overture) and so did its findings. Its address is not redirected. The
  diner counts still load and show on town pages.
- **The visual story *How data gets rewritten*** (Milestone 71, ARCHITECTURE #585). `/changes`
  now leads with the same figures; the story's address redirects there.
- **"What a budget buys" on the home page** (2026-12-13, ARCHITECTURE #576). The Budget
  explorer stays one link from the search, and in the Menu.
- **The report pages** (Milestone 64, ARCHITECTURE #560): `/<state>/<place>/report`, its
  Markdown download, Print button and Cost to own card. Old report addresses redirect to
  the place's page (a New Jersey town's to its full page), and the place page's report
  links download its CSV instead.

- **"Places within my budget" links on place pages** (2026-11-12, ARCHITECTURE #517).
  The budget tool on the map stays, reached from the home page's tool tiles; the
  footer's Tools list leaves it out too (#518).

- **The tax lookup's "What owning it would cost" and "Renting nearby instead"**
  (2026-11-12, ARCHITECTURE #516). The property card keeps the lot and the links to the
  town page, which now open the right section instead of the top of the page.

- **"Use your own numbers" on county pages** (2026-11-12, ARCHITECTURE #515): the
  inputs inside the monthly cost card. The card keeps its typical-home estimate.

- **The Buying / Renting switch on place pages** (2026-11-12, ARCHITECTURE #514): town,
  ZIP and county pages now show owning and renting together. The header keeps one
  opening sentence and gives one row of price, monthly cost to own, rent and tax; the first act is
  "Prices and rents", with the rent exhibits after the owning ones.

- **The shopper tools are retired** (2026-11-12, Milestone 61, ARCHITECTURE #507, #513):
  Housing help (`/help` and `/help/inventory.json`), the Affordable housing records page
  (`/affordable-housing`), the Cost calculator (`/calculator`) and the full decision
  guide (`/guide/numbers`), with every link to them from the menus, footer, sitemap, home
  tool tiles, story tool links, place pages, the tax lookup's property card and the
  briefing. Their addresses now show the "not found" page; there are no redirects (#510).
  The affordable-housing records are still published per region
  (`regions/<id>/affordable-housing.json`, #508), though no page reads them now.

- **The old page layouts' leftover code** (2026-11-04, ARCHITECTURE #474): 36 components
  and their tests, six helpers, nine stylesheets, 114 dead CSS rules and 45 stale one-off browser
  check scripts. Nothing readers see changes.
- **Twin towns, different price tags** (2026-11-06, ARCHITECTURE #478): the story, its
  pairing code and its styles. Each town page's "similar towns cost at least 10% less"
  panel and the Compare page already answer what it asked, with far less to read. Editor's
  picks are now five; its address no longer exists.

### Changed

- **The pages about the data are one set** (Milestone 71, ARCHITECTURE #580–#586).
  `/data`, `/sources`, `/freshness` and `/changes` share one look and a bar naming all
  four, each with one job and one picture:
  - `/freshness` opens on how many sources are on their latest edition, a bar split by
    status whose key filters the table, then a timeline of how recent each source is. A
    source downloaded by hand says so; NJ / PA filters stay in the address.
  - `/changes` opens on a ledger of 52 refresh days; towns that share a name in their
    county are told apart ("Clinton town", "Clinton township").
  - `/sources` opens on its 33 publishers, each source marked by what its terms allow;
    the key filters the page. Each source links to its row on `/freshness`.
  - `/data` opens on a map of all 3,135 towns in both states by the values held, from
    one new API call (`GET /coverage/{level}`); its dates and publishers now live on
    `/freshness` and `/sources`. The site counts 65 public sources everywhere.
  - `/terms` and `/privacy` share the bar's style, with a list of sections beside the
    text; links that open a new tab say so. Their words are unchanged.
- **Links to a visual story from other pages are one card** (Milestone 71, ARCHITECTURE
  #585): a screenshot, the title and a line, on the state, place and tax pages.
- **README screenshots** are grouped as on the site (places, tools, stories, about the
  data, phone), adding Pennsylvania, a ZIP, a story and the four data pages.
- **Two guard hooks** (2026-12-13, ARCHITECTURE #574): the pre-commit hook refuses a staged
  `.env` file, and a Claude Code hook refuses hand edits to `docs/STORIES.md`.
- **DuckDB is capped at 6 GB** (2026-12-13, ARCHITECTURE #573): dbt and every hip
  connection spill to `data/duckdb/hip.duckdb.tmp` past the cap instead of pushing the Mac into
  swap; `HIP_DUCKDB_MEMORY_LIMIT` changes it.
- **Six visual stories corrected after review** (2026-12-04, ARCHITECTURE #556): Diner capital counts from Overture, finding 614 diners instead of OpenStreetMap's 241 (Cape May now leads, and diners outnumber Starbucks in 20 of 21 counties); What's in a name? matches whole words, shows each word's range and names only clear differences; What quiet costs says quieter towns cost more when its range shows it; How big the houses really are names the right largest county; Court, Circle, Lane gives each town's county; and the tax story's map describes its shading correctly to screen readers.

- **Every ranking and "median town" counts within the place's own state** (Milestone 63, #524). New Jersey's ranks are unchanged.
- **A landed file is read again when the code reading it changes** (Milestone 63, #530): `hip land` records a hash of each source's reader beside its Parquet. The first run after this change re-reads every file once.
- **A town's commute no longer reads "most often in Other states"**: "Other states", like "Elsewhere in …", is a remainder, not a destination (New Jersey towns too).
- **Union township, New Jersey, keeps its Zillow rent and bottom-tier figures**: town names are matched within their state (#528), so Pennsylvania's Union County no longer makes it ambiguous.
- **The briefing replaces the Buyer's guide** (Milestone 62, ARCHITECTURE #520): the Menu no longer lists it, since a town's page is its briefing; the footer and home tiles call it Briefing; `/guide` is a search that opens a town's briefing; the monthly-cost slide is gone and flood risk has its own slide.
- **The full page states each section's conclusion** (ARCHITECTURE #522), with the state's median town or ZIP code beneath it; supporting figures fold under More, and the hero's map moved to the briefing's title slide.
- **The Buyer's guide is a briefing** (2026-11-11, ARCHITECTURE #498): pick a town and
  get the same twelve slides every time, bottom line first, each with one figure set
  against the median New Jersey town, its source, and speaker notes with the detail.
  Press F to present. The calculator moved to `/guide/numbers`.
- **Housing help splits in two** (2026-11-11, ARCHITECTURE #497): `/help` is the three
  official routes under "What do you need?", and the new **Affordable housing records**
  lookup (`/affordable-housing`) finds a town's affordable buildings, each shown once
  even when several lists name it. Both are in the Menu and the footer.
- **The Budget explorer is now a filter on the housing map** (2026-11-11, ARCHITECTURE
  #496): "Exclude what's out of reach" fades the towns or counties a budget can't reach
  and keeps the chosen layer's shading on the rest, so a reader can ask which affordable
  towns flood, commute well or sell for less. The list gains a monthly-cost column and
  sort; the budget is kept in the address and in "Share view"; `/afford` opens the map.
- **Budget explorer draws its answer on a map** (2026-11-11, ARCHITECTURE #495): every
  town shaded within budget, just over, or over, from the same rows as the list; point
  at or tap a town for its monthly cost and a link to its page.
- **Buyer's guide leads with what to check** (2026-11-10, ARCHITECTURE #494): pick a place
  and fifteen checks appear with no inputs asked, cost first, then those marked for a
  closer look; four are new (past flood claims, age of the homes, internet service,
  traffic noise). Your own numbers, affordability and rent-or-buy follow.
- **Budget explorer: price homes by Zillow's estimate or by recorded sales** (2026-11-10,
  ARCHITECTURE #493): a switch, never a mix, which lists 540 towns on recorded sales
  against 388 on Zillow's estimate.
- **The tools join the place pages** (2026-11-10, ARCHITECTURE #492): the site bar shows a
  tool's name and one Menu listing every destination; Compare leads with the place
  pages' figures, has a Buying / Renting switch and labels each figure's kind; the map
  opens on recorded sale prices (24 towns without a figure, was 176) and lists every
  tool in its menu; place pages carry the renting view and the town into the tools;
  seventeen stories link to the tool behind their chart; the map and Budget explorer
  link to each other.
- **County and state pages join the act system; eight place-page refinements** (2026-11-10,
  ARCHITECTURE #491): county pages get numbered acts, accents and the Buy / Rent switch;
  the New Jersey page gets the acts and shows the effective tax rate in place of a bill
  on a hypothetical home; places with few figures say what is not published; service
  figures carry a yardstick (statewide fiber share, transit against other towns, outage
  minutes without major storms); the stand-outs strip fills from the outer tenth, money
  first; the sticky bar names the view; growth-chart labels sit outside the drawing; the
  lead exhibit's tint is stronger in dark mode; days on market sits in the price act.
- **Buying or renting on town and ZIP pages** (2026-11-10, ARCHITECTURE #490): a switch in
  the header shows the figures a buyer or a renter needs, and `?for=rent` in the address
  opens the renting view. Renters get asking rent beside what tenants pay, rent by size,
  rent against income and who is cost-burdened. About 260 towns with no Zillow rent now
  show the Census survey's median rent, labelled as such.
- **Town and ZIP pages are a poster and four acts** (2026-11-10, ARCHITECTURE #489): the
  header gives the computed sentence, where the place sits among its peers and the same
  four figures on every place; the body is home prices, monthly cost, homes and people,
  and living here, each ending in a link to the tool for that question. Recorded sale
  prices lead and Zillow's estimate is labelled as modelled; every exhibit says what kind
  of figure it shows. Panels are plain, one colour marks the place in every chart, and on
  phones the supporting exhibits open from one button per act. County pages take the same
  header, labels and plain panels, and gain the same-house tax comparison.

- **The home page's US market section is an indicators table** (2026-11-10, ARCHITECTURE
  #486), replacing the ten turning cards: all 14 national figures in rows under Buying,
  Renting, Building and Owners, each with its latest value, the value a year ago, the
  change, a two-year line, how it reads, its period and its source. A line above names
  what got harder and easier. On a phone the table keeps the name, latest, change and
  line, with the reading, period and source under the name. `FlipCard` is removed.

- **The housing map no longer scrolls to the site footer** (2026-11-10, ARCHITECTURE
  #485): its tools, publisher notices and sources open from the map's menu ("Sources &
  notices") as a panel over the map, with a close button.
- **Definitions and small print are readable** (2026-11-09): a definition opened from an
  underlined word is set at 15px rather than 12px, in a wider box (384px, the screen's
  width less a margin on a phone); notes and source lines everywhere go from 12px to
  13px. On the housing map, the measure's definition and notes are 14px, the legend's
  lines 12.5px (from 10px), and the catalogue defines the measure pointed at or focused
  in a line above its tiles, on screens with a pointer.
- **Survey rankings use one survey, and leave out figures too uncertain to place**
  (2026-11-09, ARCHITECTURE #484): a Census survey measure is ranked, and mapped, on its
  newest five-year survey only; a place that survey publishes nothing for was ranked on
  an older one and labelled with the newest years (58 of 522 towns' two-bedroom rents,
  back to 2015–2019). A figure whose margin of error is over half of it is left out too.
  Both stay on the place's page with their margins, unranked. `/rankings` now gives each
  row's period and lists the places left out and why; the housing map's card names a
  left-out place's figure and survey, and a layer where most places would be left out
  no longer offers that measure (towns lose 13, among them vacancy rates, crowding, the
  transit and car-free shares and four-bedroom rent; ZIP codes lose 11).
- **The housing atlas is a full-screen map** (2026-11-09, ARCHITECTURE #479): no site bar
  and no title block; a slim bar of its own runs across the top, with the map below it. Each card can be put away
  to a chip, and "Map only" clears every panel. On a phone the controls wait behind a chip
  and the ranking is a bottom sheet that peeks with the selected place. The atlas now opens
  on New Jersey's towns and their typical home price instead of the United States and
  population, a selected place shows its rank ("5th highest of 388 towns"), and the ranked
  table's header no longer lets rows show through it. A home-value map switches between
  Zillow (current, 388 towns) and the Census survey (560 towns) in one tap, and a town
  Zillow leaves out shows its Census figure in its card, labelled as the survey's.
- **Suggested measures on the housing atlas** (2026-11-09, ARCHITECTURE #479): one-tap
  buttons for the measures most readers come for — home prices, rent, property taxes,
  affordability, incomes, commute, flood risk, nearness to a train, age of homes and
  moving in — each shown only where the layer has it. They are the controls card's
  measure picker, with the full catalogue one "More" tile further. Each is a layer tile: a
  small map of New Jersey's towns in that measure's own shades, so a reader sees where it
  is high before choosing it (county shades where only counties are published). The shades
  are worked out at build time into one small file, `/atlas/previews.json`. The card is now
  the measure as its title, one row for Zillow or Census and the layer, the tiles, and a
  footer with time, the way out to the United States and sharing. How many places have
  no figure moved to the legend. On a phone a "Layers" tile beside the zoom buttons opens
  the card.
- **The housing atlas's catalogue is a grid of layer tiles, and shorter** (2026-11-09,
  ARCHITECTURE #482): every measure is a tile, grouped as before; search waits behind a
  magnifier, so opening the catalogue on a phone no longer raises the keyboard (typing a
  letter on a keyboard opens it). Near-twin measures are folded together: rent by size of
  home (all, studio, 1 to 4+ beds) and the three flood areas are switches on the card, as
  Zillow or Census already was, and duplicates and technical measures (HUD's cost burdens,
  the Census survey's population where the annual estimate exists, the parcels' year built,
  the split private-school shares, the Director's Ratio and general tax rate, homes without
  plumbing or a kitchen, parcel counts, the rent quartiles) are left out of the atlas only.
  The town catalogue went from 64 measures to 41; a shared link to one left out still opens.
- **The housing atlas sits on a map, and gives a phone more of it** (2026-11-09,
  ARCHITECTURE #483): New Jersey is drawn on water among its neighbours' land, with nine
  of its cities and New York and Philadelphia named, on warmer paper (a deep blue-black in
  dark mode). On a phone the measure's name sits in the bar and opens the controls, the
  chip row under the bar is gone, and the ranking rests as one line — the chosen place,
  its figure and rank, or the ranking's name — with the colour scale beside it in place
  of the floating legend, pulling up for the list. The menu is an icon there.
- **The housing atlas is called the housing map wherever a reader sees it** (2026-11-09):
  the site's menu already said "Map"; the page's heading, its browser title and the home
  page's tool card now agree. The address stays `/atlas`. Clicking a place or the map no
  longer draws the browser's focus box over the map; keyboard focus still shows.
- **The housing atlas pans and zooms without lag** (2026-11-09, ARCHITECTURE #480): the
  map's 564 town outlines and the ranked table are no longer rebuilt on every frame of a
  move, and figures are formatted with formatters built once. Zoom frames in the
  development build went from about 29ms to 13ms, and the stall at the start of a zoom
  from about 225ms to 60ms.
- **Boroughitis dates each town from the state's own history** (2026-11-06,
  ARCHITECTURE #476): John P. Snyder's *The Story of New Jersey's Civil Boundaries,
  1606–1968* replaces Wikidata, which had recorded settlement dates for some boroughs
  (Runnemede 1625, now 1926). 556 of 564 towns are dated, up from 430; the 1890s made 30%
  of the boroughs, and 1894 alone 34 towns.
- **Twin towns pairs towns within a county** (2026-11-06, ARCHITECTURE #477): matched
  statewide, its widest gaps were North Jersey against South Jersey. The widest is now
  1.5×, between neighbours such as Rumson and Fair Haven.
- **What goes with pricier towns draws bars** (2026-11-06): its traits are ranked as bars
  out from zero, with a takeaway, instead of the bubble chart the Starbucks index also
  uses, which made the two stories look alike.
- **Visual stories refined** (2026-11-03, ARCHITECTURE #464, #467): the menu bar's link
  and the place pages' shortcut now read Stories. The stories page has its search on the
  main view, Editor's picks on a full-width coloured band and a quieter glow; story cards
  show each story from its title, uncropped. Every story page shares one layout, 1320px
  wide: a shortcut bar, a Sources footnote, and the share box beside the next story's
  card, with a one-line takeaway beside the intro on the "Only in New Jersey" stories.
- **The home, state, county, town and ZIP pages use the new poster design** (2026-11-02,
  ARCHITECTURE #457): chapters, colour panels and a plain-language snapshot in each hero;
  the state and county maps are tied to their sortable tables; net homes now use the
  published figure, which counts only towns that reported both completions and demolitions.
- **Quieter accents and clearer shortcuts** (2026-11-03): the home page's place cards are
  plain cards with a thin colour edge; the county panel is neutral instead of brown; and the
  "On this page" shortcuts use one name per kind of section on every page (Cost to…,
  How it compares, Living here, Charts), with the report's jump menu to match.
- **One menu bar and one footer on every page** (2026-11-02, ARCHITECTURE #459–#463): the bar
  reads Map · Compare · Charts · Tools, with the non-commercial terms as a pill inside it;
  on pages with an "On this page" bar, that bar sticks to the top and the site bar scrolls
  away. The footer is four labelled bands (Tools, Publisher notices, Sources, Terms) and a
  status pill with the build date and source checks. The home page hero is neutral grey,
  its market cards are shorter, and town and ZIP pages lay more panels side by side.
- **Place page refinements** (2026-11-02, ARCHITECTURE #458): every story's cover picture
  is captured again (most on place pages were blank); state, county, town and ZIP sections
  sit 80px apart; the NJ linework returns to each hero; county photos run as a banner above
  the title; town and ZIP pages use the compact layout, with a smaller commute map.
- **The site is served by a Cloudflare Worker with static assets instead of Pages**
  (Milestone 58, ARCHITECTURE #454). Pages stops this account at 20,000 files; the Worker
  allows 100,000 on Workers Paid, about seven New Jersey-sized states. Old numeric links
  (`/regions/224`) are answered by the Worker's code from a list each build writes, ZIP
  reports included, so `_redirects`, its 2,000-rule cap and the 598 ZIP-report redirect
  pages are gone. `make deploy` runs `wrangler deploy`; `wrangler rollback` rolls the
  pages back.

### Added

- **A Data Explorer at `/data`** (Milestone 59, ARCHITECTURE #456): search every figure and
  table, trace a figure back to its publisher, see coverage and empty shares, and see how
  the tables join. Generated at publish time; it shows totals, never records.
- **A simpler logo and link preview** (ARCHITECTURE #455): a plain house mark, a dark
  shared-link image, and no `JL` link in the bar.
- **Place pages lead with the housing market** (ARCHITECTURE #451): every county, town and
  ZIP page opens on its market, then monthly costs as receipts, the place as a field-guide
  plate with its local stories, and similar cheaper places as destination cards — each
  section with its own colour, and a section bar to match. Counties gain AI highlights and
  a towns row, with a larger photo.
- **A streamlined New Jersey page** (ARCHITECTURE #452): the sale price, the property tax
  rate and homes sold; where working residents commute; statewide story cards; a showcase
  of New Jersey's visual stories; the counties.
- **Where students go** (ARCHITECTURE #453): a story and local card on the share of K–12
  students who live in a place and attend a private school, from the Census.
- **State, county and research pages reworked** (ARCHITECTURE #450): searchable directories of
  counties and towns replace the swipe strips; reports gain section navigation, sticky table
  headings and expandable history; the sources page gains a publisher index.
- **The Buyer's guide, Property tax lookup and Housing help reworked** (ARCHITECTURE #449):
  setup sits beside the results on desktop, caveats beside the figures; the tax lookup leads
  with the annual bill and next steps; Housing help pairs assistance routes with the records.
- **Place pages, Compare and the Budget explorer reworked** (ARCHITECTURE #448): place
  pages open on their costs with a section navigator; Compare starts with five measures,
  topics and differences from the first place; the Budget explorer puts its controls beside
  the matching places; the bar leads with Explore, Compare, Budget and Stories.
- **A redesigned home page** (ARCHITECTURE #447): search first, in ink, beside the
  animated map of the US; all six tools in a grid, each with its own colour, glowing behind
  the page when pointed at; Visual stories and the US market below.
- **A US market scoreboard on the home page** (Milestone 57, ARCHITECTURE #444): eight
  small tiles in one row — the 30-year rate, home prices, homes for sale, days on market,
  the share of listings with a price cut, rent inflation, housing starts and new-home
  supply — each against the same period a year earlier, coloured blue where that is
  easier for buyers and renters and amber where it is harder, with two years of history
  behind a disclosure. Six new national series through FRED, from Realtor.com, BLS and
  the Census Bureau; a region's published observations now reach the API's 20,000-row
  ceiling (#445). Each tile names its kind of figure, and five plain-English takeaways
  above the row open from pills, among them what this year's rate costs a month on a
  typical new home, written by rule rather than by a model (#446).
- **The home page shows the tools themselves** (ARCHITECTURE #442): each of the six tools
  is a picture of its own first screen, light or dark to match the reader, taken by each
  deploy; Visual stories is one card into the library; the two national figures are
  compact cards with faint trend lines, their full histories and definitions one click
  away; and the source-check status moved from the masthead to the foot of every page
  (ARCHITECTURE #443).
- **The visual stories are a library** (ARCHITECTURE #440): `/stories` opens on a
  featured story, Editor's picks and five themed rails, with every story searchable and
  filterable under All stories; the home page shows three picked stories instead of a
  picture of the index.
- **Nine more visual stories** (ARCHITECTURE #438, #439): Boroughitis (every town by the
  year it was incorporated, and the 1894 borough rush), the flood claims calendar (every
  day's flood insurance claims since 1978), how long homes sit (a horizon chart of
  days on market, every county since 2016), when the town was built and how big the
  houses really are (two ridgelines), pavement or lawn, the hottest counties (days over
  90°F, 1951–1980 against 1996–2025), the pizza–bagel line, and hometown famous. Four
  new sources (Wikidata, NOAA nClimGrid, NLCD impervious surface, Microsoft building
  footprints), Realtor.com's days on market through FRED, and a `story_points` table
  with its `/stories/{story_id}/points` route for what a story draws beyond the
  measures.
- **The raw archive lives in R2** (Milestone 56, ARCHITECTURE #437): every download is
  also copied to a private bucket, `housing-raw`, and `data/raw/` is a working copy of
  it. `hip archive trim` removes files the bucket holds that no stage will read again,
  and a stage that reads one fetches it back and checks its hash; `hip archive pull`
  seeds a new Mac with the manifests and indexes. First run, 2026-10-23: 2,872 files,
  5.81GB pushed, and `data/raw/` down from 5.4GB to 261MB with `hip land` still
  complete in 10 seconds. Off unless `HIP_ARCHIVE_REMOTE` is set.
- **Visual stories** (ARCHITECTURE #429-#436): 28 pages under `/stories`, each one
  question about New Jersey answered by a chart that reads without its text, from what
  goes with pricier towns and every county's priciest and cheapest places to the Wawa
  line, the Starbucks index, diners, tree shade, street names, noise and night skies.
  Reached from the home page, which shows a picture of them all, the footer, and the
  page sections they draw from.
- **Eight sources for the stories** (ARCHITECTURE #433-#436): OpenStreetMap's New
  Jersey extract (under the ODbL, which the counts published from it carry), TIGER's
  road files, the Forest Service's tree canopy, USGS elevation, BTS's transportation
  noise map and EOG's VIIRS night lights, the last two downloaded by hand. Their
  measures are read only by the stories.
- **The README's screenshots cover every page in the bar again** (ARCHITECTURE #431):
  Compare, Housing help and Visual stories had stopped being pictured.
- **The housing atlas maps towns and ZIP codes** (ARCHITECTURE #428): every county, town
  and ZIP code in New Jersey, with each measure published for them (61 for towns, 40 for
  ZIP codes); zoom in on the nation to open the state; pick up to four places to send to
  the compare page.
- **A fuller page for every property in the tax lookup** (ARCHITECTURE #427): its lot
  size, what owning it would cost at its likely sale value and its own tax bill, what
  renters in the town pay by size, and links into the town's prices, flood risk, water
  and schools.
- **A starter-home value, and Zillow's home value labelled correctly** (ARCHITECTURE
  #424): Zillow's typical value of the cheapest third of homes, for counties and towns;
  and the typical home value, which counts houses and condos together, is no longer
  called single-family.
- **HUD's notice on every page** (ARCHITECTURE #423): "This product uses the HUD User
  Data API but is not endorsed or certified by HUD User" joins the footer, as HUD's
  terms ask it to be shown prominently.
- **Readings may call a figure a survey estimate only if it is one** (ARCHITECTURE
  #422): a reading that calls Zillow's home value, a sale price or a tax bill a survey
  estimate is refused and rewritten. Owner costs in everyday words are now recognised
  by the ranking check, so its feedback names the right measure.
- **The warehouse runs natively on Apple silicon** (ARCHITECTURE #421): no more crashes
  under emulation, and a rebuild, a publish and the tests run a quarter to a third
  faster. Tied places in a ranking now always come in the same order.
- **The README's figures fill themselves** (ARCHITECTURE #417, #420): `hip readme` rewrites
  each marked count and version from its source, and the tests fail when one is stale,
  an evaluation report is not linked, or "Latest" is older than the changelog.
- **A sale price to income ratio for about 540 towns** (ARCHITECTURE #416, #419): what
  buyers actually paid, from the state's sales records, over typical household income.
  It covers 163 towns Zillow does not, so every town with enough sales can be compared on
  one measure; it ranks only against other sale-price ratios, beside Zillow's home value
  to income. Shown in each place's sold-homes card and on the compare page.
- **Readings' ranking words are checked against the data** (ARCHITECTURE #412): "among
  the highest", "near the bottom" and the like must match the place's rank for the
  measure named, or the reading is refused and rewritten. Four published readings would
  fail it today, each calling a low home price to income ratio high; they are replaced at
  the next regeneration. The data each model reads now states those ranks by value — "3rd
  highest of 21", "among the lowest values" (ARCHITECTURE #413) — which removes the cause;
  the downloadable Markdown report reads the same way.
- **The status link says when sources were last checked** (ARCHITECTURE #411): "Sources
  checked Oct 17", from a small file the weekly check uploads even when nothing changed,
  and "Source check overdue" when the last one is more than nine days old.
- **Changed figures are marked on place pages** (ARCHITECTURE #410): a figure in the
  housing profile that changed after the site first published it says when and what it
  first said, linked to the revised-figures page.
- **Lead service lines from 2026** (ARCHITECTURE #409): each water system's 2025 and
  2026 inventory submissions, from NJDEP's answer to OPRA request 407131 (2026-10-20), so
  a place's water systems show their newest counts — 2026 for 454 systems — instead of
  the public layer's 2024 submission.
- **Compare places** (`/compare`, ARCHITECTURE #408): up to four counties, towns or ZIP
  codes side by side — costs, affordability, sales, commutes and risks, each dated with its
  margin — with the choice in the address so it can be bookmarked or sent, and nothing
  stored. Linked from the tools bar, every place page, and cheaper alternatives.
- **Offline data-guard tests**: every validation-gate rule and all 59 value bounds;
  the real ZHVI/ZORI dbt unpivots over synthetic County/City/Zip manual CSVs; and
  MockTransport-backed FRED/BLS/FHFA request, landing and changed-shape checks.
  BLS empty series are confirmed to fail at landing (#214).
- **Geometry files per state**: `geo/{STATE}/{level}.json` for the state, county,
  municipality and ZIP levels, for every state in `config/geography.yml`'s scope. Today
  that is four additive files, `geo/NJ/*.json`, each byte-identical to the unscoped file
  it mirrors. `scope.legacy_geo_state: NJ` keeps publishing the old `geo/{level}.json`
  from New Jersey even after another state joins the scope; it is configuration, never
  inferred from scope order, and publication refuses an owner outside the scope. The
  files are artifacts in R2, not Pages files. `geo/backdrop.json` is unchanged.
- **Two scripts that audit a state-generalizing change**:
  `scripts/audit_state_assumptions.py` inventories every New Jersey token in `src/hip` and
  `web` (it needs `rg` on the PATH), and `scripts/compare_state_publication.py` diffs two
  built trees byte for byte, with a separate main-text check of the HTML.

- **A build-time check that every legacy numeric address has exactly one path**: each
  published place's `/regions/<id>` and `/regions/<id>/report`, and the four state and
  nation addresses, must have either a `_redirects` rule or a fallback page, never both
  or neither, pointing at an existing canonical page. Among `/regions/` rules, a
  duplicate, a wildcard, rewrite or external target, or a wrong alias target fails the
  build (`web/scripts/lib/publication.mjs`); rules for other addresses pass through and
  count only toward the 2,000-rule limit (#203). `make check-live` asks the live site
  for a legacy place page, county report and ZIP report on every deploy (#203).
- **`npm run build` writes diagnostics to `web/.publication/`** (ignored, outside the
  deployed `out/`): a per-category file and byte inventory, and a manifest of all 2,370
  legacy addresses. `npm run publication:inventory`, `:test`, `:capacity`, `:prepare`
  and `:candidates` regenerate or check them.
- **Three inactive redirect candidates**, generated and tested locally: a Cloudflare
  Bulk Redirects CSV, a route Worker and a Pages Function for `/regions/*`. None is
  wired into deploy and no hosting or account setting changed.
- **A synthetic second-state capacity test** (`:capacity`): a manifest mirroring New
  Jersey's 1,183 places, reports and payloads under reserved `/zz/` paths. It is not a
  rendered state.
- **`make check-accessibility`, a prerequisite of `make deploy`** (ARCHITECTURE #404): 80
  axe scans of the tree about to ship — ten pages, desktop and phone, light and dark,
  collapsed and expanded. Any finding stops the deploy.
- **Completeness on published lists** (#208, ARCHITECTURE #402): `/rankings` and
  `/regions/{id}/metrics` return `total`, counted before `LIMIT` in the same query.
  `hip publish` refuses to write a list shorter than its total, and `make check-dist`
  checks all 1,814 such files. Apart from the new field, the files are byte-identical.
- **Scratch-schema analytics tests** (#208): `tests/test_analytics.py` rebuilds a
  disposable `hip_test_<uuid>` schema, so `make test-all` no longer rebuilds the
  warehouse the API serves; `scripts/verify_analytics_isolation.py` proves it with
  before/after checksums while the API serves.

### Changed

- **The repository is tidier** (ARCHITECTURE #441): the project documents and the Codex
  handoffs moved to `docs/`, two one-file folders into `config/`, and Wrangler's local
  cache is no longer tracked; screenshots now refresh within minutes of a deploy rather
  than up to four hours.
- **New Jersey's assumptions made explicit for a second state** (ARCHITECTURE #406, #407):
  sources declare the states they cover (32 are New Jersey's), and `hip acquire` and
  `hip check-config` name a scoped state one does not cover; municipality labels are
  unique within a state; the site reads one list of covered states for its home map,
  counters, links and budget explorer; and seller fees, the deposit cap and relief
  programs are per state. An all-sources `hip acquire` on a new database skips BLS and
  HUD by name instead of stopping. Nothing New Jersey readers see changes.
- **Rank ranges are counted about 51 times faster** (#208, ARCHITECTURE #403): 4.2 s
  instead of 215 s for the step, with all 178,880 ranking rows identical. The same
  Census significance test, counted in Python over sorted trees that skip a branch only
  when its outcome is certain; the old SQL is kept as the tests' reference.
- **Fallback alias pages are written only where `_redirects` has no rule**, because
  Cloudflare Pages follows a redirect even when a file matches. 1,768 of 2,366 aliases
  were removed: the export is 14,947 files (16,715 by the same build with every alias),
  with 598 ZIP-report aliases and 1,772 rules left. ZIP pages, reports and Next payloads
  are unchanged.
- **BLS and HUD county series come from the loaded county regions** (#205,
  `hip.sources.registry`), not from New Jersey's odd-numbered 001–041 sequence. The PR's
  check against the local warehouse gave the same 21 New Jersey codes. A scoped state
  with no county regions, or a code that is not a five-digit county GEOID under that
  state's prefix, now stops with a `ConfigError`. The adapters read `regions` through a
  short-lived connection, so building them needs a database with the spine loaded.
- **The web layer names its state** (#205): `api.geo(level, state, simplify?)` requires
  a state, and the atlas county route passes New Jersey explicitly (ARCHITECTURE #398).
  `StateBroadband` and `StateContextExhibits` require a `name` instead of defaulting to
  New Jersey, `scopeName` knows all 56 postal codes (50 states, DC, five territories)
  and returns an unknown code as given, and the atlas's state metadata no longer falls
  back to `NJ`. Rendered text for New Jersey is unchanged.
- **Published output, before and after #205**: of 19,225 artifact files, 19,222 are
  byte-identical at the same path; the manifest, `freshness.json` and `revisions.json`
  differ (build metadata, the new entries, and each file's `generated_at`), and four
  are new. Of the site's 14,947 files, the 2,380 HTML pages whose bytes changed all have
  the same main text. Raw HTML and RSC bytes differ between rebuilds (build time, Next
  build ID, serialization order); the owner accepted that on 2026-10-20 as the standard
  for pages, with byte identity required of published artifacts.

### Fixed

- **The privacy page now says everything the site stores, and the policy pages name both
  states** (2026-12-14, from an Impeccable critique of `/terms` and `/privacy`). The housing
  map saved which of its panels were open on a reader's first visit, though the page said
  only two things were kept, and only when set; it now saves them only once the reader puts
  a panel away or brings one back, and the page lists it. "Collects nothing" now says what
  is held: an email, and an address on the removal list. Each page has its own date, and a
  test fails when a page's words change without it (`lib/policies.test.ts`); another fails
  when code writes to the browser's storage and the privacy page does not say so. Both
  pages name New Jersey and Pennsylvania, the tax lookup says it is New Jersey's, and the
  terms link `/sources`.
- **The weekly refresh no longer keeps a Wikidata answer cut short** (2026-11-29). On
  2026-11-27 the people-born-here query ran into Wikidata's 60-second limit; the service
  appended its error after 5,230 bytes of trace, past the 4,096-byte end the check read,
  so the cut-off file was kept and the refresh stopped at landing. The whole answer is
  now searched, and the query reads English names directly instead of through the label
  service: 7 seconds instead of 57, the same 12,352 rows.
- **Four ways a publisher's changed layout could lose data silently now stop the load**
  (ARCHITECTURE #405), found by #214's tests: a Zillow month column renamed or
  reformatted, or missing from the run of months; a FRED observation without its
  `value`; and an FHFA file with a renamed column or an error page sent with HTTP 200.
  Each now fails with the column or field named. The real Zillow files (321 and 141
  months) and FRED and FHFA files pass.
- **Small grey text now meets 4.5:1 contrast on every page, in light and dark**
  (ARCHITECTURE #404). Each page theme's muted grey, the data pages' lime accent and the
  inquiry amber were too faint on tinted panels: 1,600+ findings on 24 of 40 light-mode
  scans. The report's dark muted grey moved too.
- **The skip link works on phones again** (ARCHITECTURE #404, amending #380): it stays
  invisible until a keyboard focuses it, then appears above the masthead.
- **The full report link is a 24px tap target on phones.**
- The old-address browser check (`check-readable-urls.mjs`) looked for a report link
  class the place page no longer has; it now uses `a.eyebrow-report`.

### Not included

- Room for a second state. The synthetic one is 28,551 files with no aliases, over the
  20,000-file Pages Free cap, and no capacity route is chosen (TODO.md, Frontend and
  presentation).
- Another state. #205 ingested nothing, added no state to the scope and changed no pinned
  address or redirect. Sources, pages and tools that assume New Jersey remain; they are
  inventoried by `scripts/audit_state_assumptions.py` and listed in TODO.md (API and
  scale limits; the handoff's table is `git show 87881b9:agent-handoffs/state-agnostic.md`),
  and `config/geography.yml`'s claim that no state code is hard-coded is still
  false.

## [0.50.0] — 2026-10-08

Milestone 52: historical persistence facts; and the changes merged since 0.49.0.

### Added

- **Is this unusual for here?** (ARCHITECTURE #348): on county pages and the New Jersey
  page, home prices against household income each year since 1989 — FHFA's annual county
  house price index (new source `fhfa_hpi_county`, 1975+) over the Census Bureau's yearly
  median household income estimates (new source `census_saipe`, 1989+) — as a distance
  from the place's own usual level, where today ranks among those years with the range
  income's margin allows, and how long earlier spells at today's level lasted before
  coming back. 22 facts; Hudson's is withheld, with the reason, because the index and the
  page's own price-to-income moved opposite ways over 2019–2024.
- **Packet 1.6** carries the fact, and the report a model reads states it; a
  **no-prediction gate** refuses forecast wording ("will fall", "is due for") in a
  sentence that cites it or follows one that does.
- `GET /regions/{id}/persistence`, published as `regions/{id}/persistence.json`.
- A metric option, `shown: false`, for inputs to a computed fact: kept with full
  provenance, never in a packet or a region's list of figures.
- **BPU reliability for all four electric utilities, 2024–2025** (#347), from their
  annual reports, released under OPRA request C263585: a manual source,
  `nj_bpu_reports`.
- Claude Haiku 5.5 is a generation provider (#342), benchmarked at low, medium and high
  effort (#344); `hip eval judge --model` judges added candidates alone.

### Changed

- **The consumer readings come from Claude Haiku 5.5 at medium effort**, then Gemini
  3.8 Flash (low), Flash-Lite and DeepSeek, chosen from benchmark `v4` judged by Claude
  Opus 5.5 (#343, #345). **Generation is hosted only** (SPEC v1.5): the Gemma fallback
  and the rule that a list ends at a local model are retired.
- **The causal gate is looser where it was wrong** (#346): a ratio named by its label or
  in the sentence before counts as cited, and method clauses, denials and restatements
  of a packet caveat pass. `v4` went from 14 causal flags to none.
- The consumer prompt asks for a survey figure's margin every time it appears, and
  describes the long-run comparison without forecasting.
- The 21 county readings were regenerated against packet 1.6.
- The map's standing check left ROADMAP (#349). Mistral and Qwen are no longer
  providers (#340).

### Fixed

- Anthropic thinking is counted from `output_tokens_details.thinking_tokens`; Haiku
  returns its thinking with the text left out (#344).

## [0.49.0] — 2026-10-07

Milestone 51: relationship facts.

### Added

- **Relationship facts** (ARCHITECTURE #336): packet 1.5 carries `relationships`, the
  connections between figures a reading may state, computed by `hip analyze` —
  a ratio split into its two sides (home values and incomes behind price-to-income,
  rents behind rent-to-income, home values and HUD's median behind price-to-AMI); rents
  or home values outpacing incomes, only beyond their margins; and a county's homes
  added beside its net moves. The report a model reads lists them, and binding covers
  their figures. 1,583 on 2026-10-07.
- **Causal wording is checked** (#337): a reading saying one measure moved *because*
  of another is refused unless the measure is a ratio explained by its two sides. The
  evaluation counts such claims in a new "Causal" column.
- An answer that ends on a question — a misspelled next heading written into it — is
  refused.

### Changed

- 20 of the 21 county readings were regenerated against packet 1.5, all by Gemini 3.1
  Flash-Lite: Gemini 3.7 Flash now answers as 3.8 and was skipped, and Salem's was
  refused by every model that ran, so its 2026-10-05 reading stays, marked out of date.
  The causal gate sent one draft back ("driven by" with the vacancy rate). $0.07.
- A survey figure's annualised change is no longer in the packet, which had stated it
  without a margin (#339).

### Fixed

- **HMDA's medians and shares are reproducible** (#338): summed in exact decimals, they no
  longer move when unchanged files are reloaded.

## [0.48.0] — 2026-10-07

Milestone 50: migration-driven demand.

### Added

- **Who is moving here?** (ARCHITECTURE #332–#333): on county pages, and on town and ZIP
  pages as their county's, the households moving in and out each year from the IRS's
  tax-return addresses, 2018–2023, with net moves per 1,000 returns, the average income
  of arrivals, leavers and those who stayed, and the ten counties sending and receiving
  the most households. Described, never shown as a cause of prices.
- Seven county figures: `irs_inflow_returns`, `irs_outflow_returns`,
  `irs_net_migration_per_1000`, `irs_inflow_agi_per_return`,
  `irs_outflow_agi_per_return`, `irs_nonmigrant_agi_per_return` and
  `irs_arrival_income_ratio`; `GET /regions/{id}/migration`.
- **Buyer's guide in the bar**, beside the property-tax lookup (#335).
- Tests that read the IRS's files in their published shape, from a stubbed publisher.

### Fixed

- **`/changes` no longer lists floating-point noise as revisions** (#334): a recomputed
  figure within one part in a billion of its recorded value is not recorded, and the
  6,774 such rows already held are hidden, not deleted.
- The buyer's guide's place search is full width on a phone.

## [0.47.0] — 2026-10-07

Milestone 49: decision guides.

### Added

- **Buyer's guide** (`/guide`, ARCHITECTURE #330), linked from every county, town and ZIP
  page, answering three questions for one place from its published figures:
  - *Can I afford to buy here?* The full cost of owning the typical home as a share of
    the reader's income, against HUD's 30% and 50% cost-burden lines (stated as
    thresholds, not advice), with the FHA limit check, what HMDA borrowers here earned
    and where the income sits against HUD's income limits.
  - *Should I rent or buy?* The first year owning, then selling, costs no more than
    renting, under the assumptions printed with it, and the two totals over the
    reader's planned stay.
  - *What should I check before an offer?* Flood, water and lead, contaminated sites,
    radon, utilities, tax and revaluation, school district, commute and transit, market
    turnover and mortgage context — each with what the figures say, what they cannot
    say about one home, the source and period, and an official next step.
- **Evidence labels** (#329): each answer is *strong*, *partial* or *limited*, set by
  fixed rules — geography, edition, survey margin, sample — with the reasons listed.
- **Market turnover** (#328), `sr1a_turnover_per_1000`: usable home sales a year per
  1,000 residential parcels over each three-year window, ranked by level and shown in
  "How homes sell"; the guide compares the newest window with the place's own since 2020.

### Not included

- **Radon tiers** (#331). NJDEP's municipal tiers carry no date and appear to be its 2015
  assignments; the guide says to test every home, as NJDEP recommends, and links its
  program. The owner has asked NJDEP whether the tiers are current.

## [0.46.1] — 2026-10-07

Housekeeping.

### Changed

- **`NOTICE` lists every source** (44), generated from `config/sources.yml` by the new
  `hip notice`; a test fails when it falls behind. It had listed 12.
- **A failed `check-live` is retried once**, two minutes later, before the weekly
  refresh or `hip regenerate-now` sends its urgent alert; README's Publishing section
  now says what to do when it fails twice.
- Validation bounds for HMDA's median rate, loan and income and FHA's limit.

### Fixed

- Place search treats `%` and `_` as characters, not wildcards.

### Removed

- Three components nothing rendered (`CountyPicker`, `AffordCta`,
  `CountyModeWorkspace`) and their styles; the tax lookup's unreached address search in
  `web/lib/parcels.ts`, which `addressSearch.ts` replaced in Milestone 38.

## [0.46.0] — 2026-10-07

Milestone 48: mortgage lending.

### Added

- **How do people here pay for homes?** (ARCHITECTURE #324): on county, town and ZIP
  pages, the home-purchase mortgages lenders reported under HMDA in 2025 — how many, the
  median rate, loan and down payment, closing costs, borrowers' income, conventional,
  FHA and VA shares, and how often applications were denied and why — with five years
  held. Towns and ZIPs are estimated from their census tracts. Denials are not shown by
  race, ethnicity or sex (#325).
- **FHA's county limits** (#326): the cost-of-owning card says when a 3.5%-down loan is
  over what HUD insures in the county.
- **The month at 5%, 6%, 7% and 8%** (#327), under the cost-of-owning estimate.

## [0.45.1] — 2026-10-07

### Changed

- **`hip publish` renders eight requests at once** instead of one: the data files take
  1m 51s instead of about 10 minutes, and the publish tests 1m 50s instead of about 8.
  The files are byte-identical to a serial run's, in the same manifest order. Each
  step of `make publish`, `deploy` and `check-live` now prints a timestamp.

## [0.45.0] — 2026-10-07

Milestone 47: schools and community context (built by Codex, PR #104).

### Added

- **Schools** (ARCHITECTURE #319): on county, town and ZIP pages, the school districts
  serving the place with NJDOE's 2024–25 English, math and chronic-absence figures,
  suppressions kept. A district is not a school assignment.
- **Internet** (#322): the FCC's county shares of units offered wired and fiber service
  at 100/20 and 1,000/100 Mbps, beside the FCC's address check; towns see their
  county's, labelled.
- **Crime reporting** (#320): NJSP's 2023 agency counts for the county chapter, totals
  only for agencies reporting all twelve months. The site does not say whether a place
  is safe.
- **Health** (#321): three CDC PLACES estimates with 95% intervals; county, tract and
  ZIP inventories for download.

### Fixed

- Assisted-housing labels on town pages now meet contrast; an expanded agency table
  scrolls inside its section on phones.

### Not yet

- FCC figures for towns and ZIP codes, and automatic FCC updates (owner inquiries to the
  FCC and CostQuest pending); crime newer than 2023.

## [0.44.0] — 2026-10-06

Milestone 46: somewhere like here, but cheaper.

### Added

- **Somewhere like here, but cheaper?** (ARCHITECTURE #317): on each town page, up to
  five towns most like it on four named measures — single-family detached homes,
  homeownership, households with children, homes within half a mile of a rail stop —
  whose median recorded sale price is at least 10% lower, from 20 or more sales, and
  whose workers' commute is at most ten minutes longer, side by side with the town on
  those measures, price, Zillow's value, commute, tax rate and New York City work share
  (`GET /regions/{id}/similar-places`). 467 of 526 comparable towns have a match; the
  59 with none, Hoboken among them, say so.

## [0.43.0] — 2026-10-06

Milestone 45: getting around.

### Added

- **Where residents work** (ARCHITECTURE #313): on county, town and ZIP pages, the
  share of residents' jobs in their own town and county, elsewhere in New Jersey, New
  York City, Pennsylvania and other states, and the ten places holding the most, from
  the Census Bureau's LODES 2023 (`GET /regions/{id}/work-destinations`). Statewide,
  10.1% of residents' jobs are in New York City.
- **Homes near transit** (#314): the share of homes within half a mile of a rail, PATH,
  subway or light rail stop and a quarter mile of a bus stop, from the Bureau of
  Transportation Statistics' National Transit Map — 12.8% and 50.0% statewide.
- Both beside Milestone 34's commute time and mode, in a "How do people here get
  around?" section.

### Fixed

- **Commutes of an hour or more were undercounted** (#316): the share counted only
  commutes of 90 minutes or more. It now adds 60 to 89 minutes, and every place's
  figure rises; `/changes` marks it as the site's correction.

### Not used

- HUD's Location Affordability Index (2012–2016 data) and EPA's Smart Location Database
  (2017–2018 inputs) (#315). NJ TRANSIT's own schedules, the only source of how often
  service runs, wait on the owner (TODO.md, Parked).

## [0.42.0] — 2026-10-06

### Changed

- **The code is licensed under the GNU Affero General Public License v3.0** (ARCHITECTURE
  #312), replacing MIT. The footer's notice card names the licence and links the source;
  `NOTICE`, the README and the package metadata say the same. The data's terms are
  unchanged.

## [0.41.2] — 2026-10-06

### Fixed

- **Footnote letters, report-a-problem icons, the freshness and revised-figures tabs, and
  the state page's † marker keep their own colours** (ARCHITECTURE #309). Milestone 43's
  darker link blue, meant for links read as text, had reached them too. Other links keep
  it.

## [0.41.1] — 2026-10-06

### Removed

- **The New Jersey map's code** (ARCHITECTURE #311), retired from view in 0.41.0 and now
  deleted at the owner's decision, with its `map.json` file. The national coverage map
  is unchanged.

## [0.41.0] — 2026-10-06

### Changed

- **New Jersey's page leads with place search and county links** (ARCHITECTURE #311,
  PR #98, a Codex experiment, owner-directed). The state and budget maps are removed
  from view; the county comparison is an optional table, and the budget page says where
  towns lack comparison data. The national coverage map stays.
- ZIP pages share the town and county layout; towns and ZIPs get their own page
  colours; New Jersey headers carry looping garden-and-coast artwork (still under
  reduced motion). Calculations are unchanged.

## [0.40.1] — 2026-10-05

### Changed

- **Town and county pages show a monthly cash bridge and editorial artwork** (PR #97, a
  Codex experiment, owner-directed): how owning and renting differ month to month,
  step by step, and abstract artwork drawn from the place's own housing figures.
  Calculations and AI-written readings are unchanged.

## [0.40.0] — 2026-10-05

Milestone 43: accessibility audit (built by Codex, PR #95).

### Added

- **Accessibility fixes across the site** (ARCHITECTURE #309): a skip link; keyboard
  and button alternatives for dragging the maps and swiping the banners; clearer
  focus, contrast and larger targets; ZIP pages that fit a 320px screen; and a
  repeatable audit (`npm run check:a11y`).
- **Rule-based checks before moving** (#310): property tax, purchase price and
  comparable rent, in place of the AI-written answer.

### Changed

- The AI reading now answers one question, *what stands out here?*, so each
  regeneration writes about half as much. Existing readings are not regenerated for it.

### Known gaps

- Not yet reviewed with a screen reader or on a physical iPhone. The home page's
  looping illustration has no pause control (WCAG 2.2.2), by the owner's choice.

## [0.39.1] — 2026-10-05

### Changed

- **`/afford` is the one budget page** (PR #94, a Codex experiment, owner-directed). The
  New Jersey page links to it instead of embedding the calculator, and old
  `/states/new-jersey?mode=afford` links forward there. It shows what it is searching
  (a county or all New Jersey) and the monthly budget first, with a list/map switch on
  mobile. Calculations are unchanged.
- State navigation on the national and New Jersey pages frames geography by the Census
  hierarchy; New Jersey remains the only state destination. Publisher notices are
  restyled, with their wording and order unchanged.

## [0.39.0] — 2026-10-04

Milestone 42: utilities and what's in the pipes (built by Codex, PR #93).

### Added

- **Utilities on county, town and ZIP pages** (ARCHITECTURE #308): which electric and
  gas companies serve the place, each electric utility's average residential price per
  kWh and how often and how long its customers lose power (EIA-861; JCP&L's own BPU
  figures for 2022–2024), and county energy burden from DOE.
- **What's in the pipes**: each water system's lead, galvanized and unknown service
  lines from NJDEP's inventory, measured PFAS from EPA's UCMR 5 sampling, and whether
  each health-based violation was returned to compliance.
- Six sources, `infrastructure_records` (migrations 0025 and 0026), and
  `utilities.json`. Water-system lists now cover counties and the state too.

### Not done

- BPU reliability figures for ACE, PSE&G and Rockland; property-level answers, which
  stay gated on address-point reuse and Daniel's Law.

## [0.38.0] — 2026-10-04

Milestone 41: affordable housing and assistance (built by Codex, PR #91 and its
replacement after the branch was renamed).

### Added

- **Affordable housing on county, town and state pages** (ARCHITECTURE #307): DCA's
  non-binding fourth-round present and prospective need; the affordable units towns
  report as completed and their trust-fund balances; and a searchable inventory of HUD
  assisted properties and contracts and 1,760 LIHTC projects, filterable by programme,
  name, address, town and reported expiry. The three answers are never added together.
- **Where to apply**: official application routes beside the household income check,
  without claiming a waiting list is open or a household qualifies. ZIP pages show the
  routes but no property allocation.
- Three sources (`nj_affordable`, `hud_assisted`, `hud_lihtc`, the last downloaded by
  hand), four unranked metrics, `GET /regions/{id}/affordable-housing`, and migration
  0024.

## [0.37.1] — 2026-10-04

### Changed

- **A quieter layout for county, town, state, national, source-history and tax pages**
  (PR #89, a Codex experiment, owner-directed). A still housing snapshot replaces the
  moving ticker on county pages; owning and renting totals sit side by side with their
  exclusions visible; household tools, property checks and the local market open as
  expandable sections. Presentation only: no figure, formula or reading changed. ZIP
  pages and reports keep their layout.

## [0.37.0] — 2026-10-03

Two owner-directed redesigns built by Codex and reviewed before merge (PR #86, PR #88).

### Changed

- **`/` is a United States entry** (ARCHITECTURE #305). A coverage map with New Jersey
  the only state available, and the national mortgage benchmark; New Jersey's own page
  moves to `/states/new-jersey`, and `/regions/1` redirects there. Old `/?mode=afford`
  bookmarks now open the national entry.
- **The budget explorer prices homes like the cost cards** (#306): insurance,
  utilities, upkeep and mortgage insurance as well as the mortgage and tax. Fewer places
  fall within the same income than before. A place missing an input is marked
  incomplete rather than priced without it. Income, buying cash and personal quotes are
  shared between the explorer, the cost cards and "For your household".
- **Local pages are reordered** (PR #86): costs, then the household, highlights,
  home checks (flood, water, the property lookup) and the local market, with a
  section-jump menu, a "Find within my budget" link from every town and county, and
  supporting method notes folded into expandable details. AI-written readings carry an
  explicit badge.
- Removed the separate "Money gone" cost view; the figure stays in the monthly card.

## [0.36.0] — 2026-10-02

Milestone 40: flood and environmental exposure.

### Added

- **Is it at risk of flooding?** (ARCHITECTURE #301, #302) On every town, county and ZIP
  page: the share of homes in FEMA's 1% and 0.2% flood zones, the share inside New
  Jersey's tidal planning line with four feet of sea-level rise, and flood insurance
  claims paid (the town page shows its county's). Shares are of homes, estimated from
  the 2020 Census by block. Where FEMA's digital map covers under 95% of homes, most of
  Morris County, no share is given and the page says why. Outside a zone is never
  called safe; one address is checked on New Jersey's disclosure lookup or FEMA's map.
- **What's in the ground and the water?** (#303, #304) NJDEP's open contaminated-site
  cases counted by status, never ranked; the share of homes on public water; and the
  community water systems serving a town or ZIP, each with its health-based violations
  from 2021 to 2025, linked to EPA's record.
- Twelve metrics, and seven sources: `fema_nfhl`, `njdep_cafe`, `fema_nfip_claims`,
  `njdep_kcsl`, `njdep_water_areas`, `epa_sdwis`, `census_blocks`.
- `GET /regions/{id}/water-systems`, and the `water_systems` table (migration 0023).
- A shared reader for ArcGIS layers (`hip.sources.arcgis`), and NDJSON landing in small
  row groups for layers whose rows each cost real work (`row_group_size`).

## [0.35.1] — 2026-10-02

### Changed

- **`make publish` keeps one copy of the built site.** It moves the export into
  `dist/site` instead of copying it, and drops Next's build cache, which the next
  publish rebuilds anyway: about 6.4 GB less on disk.

## [0.35.0] — 2026-10-02

Milestone 39: approved vs built.

### Added

- **Is it adding homes?** (ARCHITECTURE #300) On every town and county page, permits
  beside homes completed and homes demolished, by year, from DCA's Construction
  Reporter (2014–2024, and 2025 preliminary), with two five-year totals and net homes
  added. A year a town did not report says so instead of showing zero, and a county's
  total says how many of its towns it covers.
- **Net homes added per 1,000 homes standing**, ranked among towns and counties.
- **Homes, all housing units** (ACS), the stock the rate is measured against.
- A new source, `nj_construction`, read from DCA's `.xls` workbooks with `xlrd`.

### Fixed

- The county and ZIP pages' property-lookup links still said a town was needed; since
  0.34.0 an address alone is enough.

## [0.34.6] — 2026-10-02

### Changed

- **`make test` runs in about 30 seconds** (ARCHITECTURE #299). Tests that rebuild the
  analytics or the whole site are marked slow and run by the new `make test-all`, which
  observes the analytics rebuild once instead of six times: about 11 minutes, from 24.

## [0.34.5] — 2026-10-02

### Changed

- **The property-tax lookup's example address is a public building**, Montgomery's
  township building, in the search box and throughout the documentation and tests.

## [0.34.4] — 2026-10-02

### Changed

- **"Next release" on `/freshness` is filled from each publisher's own calendar**
  (ARCHITECTURE #298), linked: BLS, FHFA, Zillow, the Census Bureau's population
  estimates, HUD's Fair Market Rents and Freddie Mac's weekly rate. A source with no
  announced date says so. The status once worded "No release schedule" reads "Latest
  file, re-read".

## [0.34.3] — 2026-10-02

### Added

- **A monthly reminder to download Zillow** (ARCHITECTURE #297). The Friday refresh
  notifies you when Zillow has published a month (its third Thursday) that this Mac's
  files do not hold yet, naming the month held and the six files to fetch. It never
  contacts Zillow.

## [0.34.2] — 2026-10-02

### Changed

- **The Daniel's Law removal list lives in iCloud Drive** (ARCHITECTURE #296), as
  `HousingPipeline/address-removals.json` beside the refresh toggle: synced to any Mac
  signed in, and outside the repository. `make publish` and `hip remove-address` stop if
  the list's folder is missing or the list has not downloaded, instead of publishing
  withdrawn addresses again.

## [0.34.1] — 2026-10-02

### Changed

- **Affordability mode starts at the budget tool.** On the New Jersey page and county
  pages, switching to affordability now hides the profile, its verdicts, the explore and
  report shortcuts and the statewide notes, so "Start with your budget" follows the
  page's name directly. Switching back brings them back.

## [0.34.0] — 2026-10-02

Milestone 38: find any property in New Jersey.

### Added

- **One search for the whole state** (ARCHITECTURE #294). `/tax` takes an address
  anywhere in New Jersey with no town chosen: "100 Community Dr, Skillman NJ 08558" finds
  Montgomery's township building, though the mail says Skillman. A street index — 972 small files beside the town files — says
  which towns have the street and the number; a ZIP ranks its towns first.
- **Abbreviations and units match.** "Ct" finds "COURT", "St James Pl" finds "SAINT
  JAMES PLACE", and a condominium's "#3" or "APT 1A" no longer hides it from its
  building's address.
- **Each county's own record**, linked from every property (ARCHITECTURE #293), opened on
  the town in 19 counties.
- **Removal under Daniel's Law** (ARCHITECTURE #295). The page says how a covered person
  asks for their address to be taken off; `hip remove-address` records it on a list that
  is never committed, and the next publish drops the parcel.

### Changed

- Planned milestones 38–53 are now 39–54; records written before 2026-10-02 keep the old
  numbers.

## [0.33.3] — 2026-10-02

### Fixed

- **The theme icon draws at full size.** It had been squeezed into 9 of its button's 38
  pixels by the site's general button padding, and drawn solid where it is a line
  drawing; it is now 20px and outlined.

## [0.33.2] — 2026-10-02

### Changed

- **One theme button** (ARCHITECTURE #292): it switches between light and dark, and the
  site follows your system until you press it. Pressing back to your system's theme
  returns to following it.
- **Property tax in the top bar**, on every page ("Tax" on a phone), and a link from
  every county and ZIP page as well as every town's.

## [0.33.1] — 2026-10-02

### Fixed

- **The property-tax lookup loads on the live site** (ARCHITECTURE #291). The artifact
  bucket sent no CORS header, so a browser refused every town's parcel file. The bucket
  now allows GET from the site's own origin, set by `make r2-cors` from
  `deploy/r2-cors.json`, and `make check-live` reads a parcel file the way the page does.

## [0.33.0] — 2026-10-02

Milestone 37, property tax: what you'd actually pay.

### Added

- **Property tax lookup** at `/tax` (ARCHITECTURE #289): any New Jersey property, by
  address or by block and lot within its town, with its assessed value (land and
  improvements), last year's tax, the market value the state's ratio implies, how its
  assessment compares with the town's parcels of the same class, and the town's
  revaluation context — when it last revalued, and whether its Director's Ratio is at or
  below the 85% the state's rules generally read as calling for one. Appeals are linked,
  not judged. Owner names and mailing addresses are never collected or shown. Every town
  page links to it.
- **Effective tax rates for counties and the state** (#290), the towns' rates weighted
  by equalized valuation from the state's Table of Equalized Valuations, 2019 to 2025.
  2025: New Jersey 1.869 per $100 of market value.
- A new source, `nj_equalized`: the Table of Equalized Valuations, 2018-2026.

### Changed

- PDFs are read with Poppler's `pdftotext` rather than pypdf, which misread two of the
  tables; Poppler is now a setup requirement.

### Fixed

- Widening the parcel request was answered from the cached download; the request now
  names its fields, so a wider one is fetched afresh.

## [0.32.0] — 2026-10-01

Milestone 36, how homes change hands.

### Added

- **How homes sell here**, on every town and county page (ARCHITECTURE #288): how many
  usable one- to four-family sales there were over three years, the median and the
  middle half of prices, the last twelve months' median where there were 50 or more
  sales, price per square foot, the median age of the homes that sold, and assessed
  value as a share of sale price beside the state's Director's Ratio.
- **When a town last revalued** (#287), from the state's approval lists, 2017 to 2026:
  "for tax year 2024", or "none since at least 2017". 268 towns revalued or reassessed
  in that time. A new source, `nj_revaluations`, read from the lists' PDFs.
- Eight figures behind them, in a "How homes sell" table section; only price per square
  foot is ranked.

### Changed

- Every sale-price figure says a rising median may mean pricier homes sold, and county
  figures say they come from the deeds, never from town medians.

## [0.31.0] — 2026-10-01

Milestone 35, household-sized answers.

### Added

- **Your income against HUD's lines** on every county, town and ZIP page (ARCHITECTURE
  #285). Enter a household size and income and the page says where the income sits
  against HUD's 30%, 50% and 80% lines for the county — plainly, then in HUD's words —
  with the three lines for that household size. It never says who qualifies; it links to
  HUD and the NJ Housing and Mortgage Finance Agency. A town reads its county's lines and
  a ZIP the county where most of its homes are, each saying so.
- **Rents here, by size** (#286): for a studio to four bedrooms, what tenants pay (the
  Census), HUD's Fair Market Rent — ZIP by ZIP in the nine counties HUD prices that way,
  307 ZIP codes — and Zillow's asking rent, each labelled for what it measures, beside
  the rent the reader pays now.
- Household size, income and rent are remembered in the reader's browser only.
- HUD's income limits in full, every band and household size, as `GET
  /regions/{id}/income-limits`; Fair Market Rents for every size, and HUD's Small Area
  Fair Market Rents by ZIP. FY2027 Fair Market Rents, in force from 2026-10-01.

### Changed

- The readings' checks count every rent figure as one measure, and keep Milestone 34's
  household and commuting figures out of *What stands out here?*.

## [0.30.0] — 2026-10-01

Milestone 34, ACS depth and direct ZIP coverage.

### Added

- **Census figures for every ZIP code** (ARCHITECTURE #282). The ACS is fetched for New
  Jersey's 598 ZCTAs, named by the 2020 Census and asked for by code, from the 2016–2020
  edition on. Every ZIP page now carries income, rent, home value, population, cost
  burden, vacancy, homeownership, insurance and utility bills, and everything below;
  before, 549 of 598 had Zillow figures and nothing from the Census. The figures are
  labelled as the ZCTA's.
- **50 more Census figures** at county, municipality and ZCTA, each with its margin
  (#283):
  - **Rents:** by bedrooms, studio to four, and the lower and upper quarters of rent
    paid to the landlord.
  - **What owners pay:** monthly costs with and without a mortgage; renters and owners
    paying half their income or more.
  - **The homes:** building type, year built and its median, bedrooms, crowding,
    missing plumbing or kitchens, rental and homeowner vacancy rates, why empty homes
    are empty, and heating fuel.
  - **Households and getting around:** household size, living alone, married couples,
    children, disability, households without a car, how workers commute and for how
    long.
  - 26 are ranked. The other 24 are bands of a distribution, such as the share built
    before 1940, and are shown but never ranked.
- Two new sections on region pages, "The homes" and "Households and getting around".

### Fixed

- **A median in an open-ended bracket is no longer printed as a median.** 109 town
  figures had shown the bracket's bound as if it were the median: $250,001 of household
  income, $2,000,001 of home value, rents of $3,501 and of $99. They are now blank, and
  `/changes` lists each one as withdrawn by this site.
- **A figure a release no longer gives is removed from the warehouse** (#284). The load
  had only ever added and updated, so a figure the site stopped computing stayed
  published.
- **A survey's change is never measured over less than its label says.** Sixteen
  "five-year" changes in Census figures and the ratios built on Census income had been
  measured over four years; they are gone, and a ZIP code shows no five-year Census
  change until the 2025 edition.

## [0.29.1] — 2026-10-01

### Changed

- **"What's changing?" is retired from the county pages' reading** (ARCHITECTURE #281).
  The page's own computed sentences already say what changed, and the model's answer
  had become the thinnest of the three and the one most often refused.
- **"What stands out here?" leads**, in the card "What's changing?" had: the green
  accent, the tinted ground and the headline type. It may now lead with a change where
  that is what sets a place apart, given by its two ends. Tested on five counties in
  `reports/evaluation/readings-v7.md`.

## [0.29.0] — 2026-10-01

Milestone 33, the full cost of owning.

### Added

- **Four views of the cost of owning** on every region page with a price (ARCHITECTURE
  #280).
  - **Each month:** the loan, property tax, homeowners insurance, mortgage insurance,
    utilities and upkeep, plus HOA fees and flood insurance where the reader adds them.
  - **Up front:** the down payment and closing costs, as a range.
  - **Money gone:** everything but principal.
  - **Over the years:** owning for a holding period and then selling, against renting
    for as long.
  - Every figure says where it came from: a published figure, a published rule, a
    typical range, a rule of thumb, or the reader. A total missing a part every home has
    says *partial estimate*.
- **Your numbers.** Any input can be replaced: a listing's price, a tax bill, an
  insurance quote, a rate, a rent, HOA fees, flood insurance, moving costs.
  - Down payment, rate, quotes and the long view's assumptions follow the reader to
    every page in their browser.
  - A home's figures stay on its page.
  - Nothing typed changes a published figure or a ranking.
- **3.5% down is an FHA loan**, with HUD's upfront and yearly premiums and a link to
  HUD's county loan limits.
- **New Jersey's seller fees** in the long view: the realty transfer fee and, above
  $1 million, the seller's graduated percent fee in force since 2025-07-10.
- **Renting's own costs** beside owning's: utilities a quoted rent leaves out, and the
  deposit cap of a month and a half's rent.
- **Tax relief and help buying** as official links with a review date, never subtracted.
- **Six running-cost figures** from the Census survey, by county and town, in a new
  "Running costs" group: homeowners insurance (owners with a mortgage), electricity,
  gas, water and sewer, other fuels, and renters paying utilities on top of rent.
  - Each is interpolated from the Census's brackets with no margin.
  - Never ranked, and no change over time is computed (#279).

### Changed

- The cost section is "What it costs to own and to rent". Its comparison with renting
  leaves utilities out of both sides.

## [0.28.0] — 2026-10-01

Milestone 32, the commercial viability study.

### Decided

- **No-go on both commercial uses, for now: no ads or sponsorship, and no paid tier.**
  The owner's decision, from `reports/commercial/viability.md` (ARCHITECTURE #278).
  `SPEC.md` is unchanged. The report lists what would reopen each.

### Added

- **Every source states what its terms allow for ads and for a paid tier**, with the
  words that decide it, in `config/sources.yml`. `hip check-config` requires it, and a
  calculated figure takes the least permissive right of its inputs (#277). 31 of the 38
  metrics are cleared for both; Zillow's indexes, Freddie Mac's rate and the ratios
  built on Zillow are not.
- **`scripts/rentcast_probe.py`**, to compare RentCast's ZIP figures with Zillow's under
  a hard budget of 20 free requests, if its price ever comes within reach. Not run.

## [0.27.0] — 2026-10-01

### Changed

- **One reading per county, in three plain-language answers.** The consumer reading
  gains *What stands out here?*: three sentences on the housing pattern that most sets a
  place apart by where its figures rank now, what it means for someone renting or
  buying, and the limitation that most affects it. It sits on the county page just
  above the computed rankings. The prompt is round 4 of the grounded-synthesis pilot
  (`reports/evaluation/synthesis-pilot.md`), checked on five counties with the live
  gates in `reports/evaluation/readings-v3.md` (ARCHITECTURE #275).
- ***What should I check before moving?* names what the figures cannot show about one
  address** — the tax bill, the rent, the homes — taken from the packet's caveats, and
  no longer advises ("you should…"). Rewritten over three test runs,
  `reports/evaluation/readings-v4.md` to `-v6.md`.
- **New gates on the consumer reading**: never two measures of the same thing (two home
  values, two rents, two incomes, two population counts) anywhere in one reading, and
  under *What stands out here?* housing measures only and no opening on a date.

### Removed

- **The analyst reading is retired** (#275): the "Automated data summary" disclosure and
  its jump button leave the county page, `hip explain` no longer writes it, and a run
  removes the stored ones after keeping a copy in `data/retired/analyst-readings.jsonl`.
  Its preference list stays in `config/evaluation.yml` under `generation.retired`, so
  reviving it is a one-line change; Milestone 32 reconsiders it. The API's singular
  `/explanation` path stays and answers 404, as for any region without the reading.

## [0.26.1] — 2026-10-01

### Fixed

- **A margin rounded to a whole number from the way the packet prints it is accepted.**
  The packet prints 7.47 as "± 7.5%", and the prompt lets a reading round that to "give
  or take 8%"; the margin check rounded 7.47 to 7 and refused it. It also rounds half
  up, as people do, so "± 2.5" may be "give or take 3" (ARCHITECTURE #273). Stored
  readings are unaffected: they had all passed.

### Added

- **Prompt-cache hits are counted.** Each generation records the prompt tokens Gemini
  or DeepSeek served from its cache, and `hip explain`'s cost summary shows them; they
  are not yet priced (#274). A probe on 2026-10-01 saw none, even for the same prompt
  sent twice seconds apart; the regeneration the same day then saw 28,498, on the calls
  that revise a refused reading, which resend the same prompt (#276).
- **Two evaluation reports.** `reports/evaluation/readings-v2.md` sets the consumer
  reading from Gemini 3.7 Flash, Flash-Lite and DeepSeek side by side on five
  counties; `reports/evaluation/synthesis-pilot.md` is the grounded-synthesis pilot the
  Director Note of 2026-09-29 asked for: four prompt rounds on five counties, scored.
  Neither changes what is published.

## [0.26.0] — 2026-09-30

Milestone 31, the licence and provenance pass.

### Added

- **Every figure says what kind it is** (SPEC principle 11): survey estimate,
  administrative records, official determination, published benchmark, calculated
  here, or modelled estimate. A tag under each metric in a region's full tables and its
  report, a line in every definition card, and `record_type` in the API and the packet
  (ARCHITECTURE #269). HUD's area median income, income limits and Fair Market Rents
  read as official determinations (SPEC v1.4).
- **Download this page's data.** Every figure in a region's tables as a CSV — each row
  with its kind, margin, source, release and licence, under header lines carrying the
  citation, any non-commercial restriction and the notices the sources require —
  linked from the top of the data section and beside the report's Markdown (#270). The
  downloadable Markdown report now closes with the same terms and notices, and both
  files leave out a figure whose owner allows display only. A page with nothing to
  download — the United States, whose figures are Freddie Mac's — shows no link.
- **Every printed page carries the terms and its own address**, in the page margin, so
  one sheet cut from a PDF still has them (Chromium; #270).
- **The notices the sources' terms require**, shown on every page: the Census, HUD
  User and FRED APIs each require one, and BLS asks for its disclaimer. The site had
  not shown them.
- **A licence class for every source**, with the page its terms were read on and the
  date, or why they could not be read; a calculated figure inherits the most
  restrictive class of its inputs. In `config/sources.yml`, the `sources` table,
  `GET /sources` and the packet's sources.
- **A written acquisition policy**: bulk downloads, then documented APIs, then services
  meant for reuse, then permission; never a listing portal, never a bypassed control
  (#271).

### Changed

- **Packets are version 1.4**, adding `record_type`, `licence_class` and `originator` to
  every metric and level, and `licence_class` and `notices` to every source. Outside the
  content hash, so no reading went stale.
- **Zillow's data is downloaded by hand.** Its Terms of Use forbid automated fetching, so
  the refresh no longer requests its files: the six CSVs are downloaded from Zillow's
  data page into `data/manual/`, and the next refresh ingests whichever changed. A
  standing arrangement: Zillow offers no channel for the question (#272).
- **"Data Provided by Zillow Group"** is shown on every page and in every CSV, the
  attribution Zillow's Terms of Use require wherever its data appears (#272).
- **The mortgage rate is credited to Freddie Mac** as well as FRED, and is left out of
  the CSV downloads: FRED lists it as Freddie Mac's copyrighted series, and Freddie
  Mac's terms forbid redistributing its data without an agreement. Its series stays in
  the site's JSON files, which the pages and map are built from — part of showing it.

## [0.25.6] — 2026-09-30

### Fixed

- **A phone-width county page no longer scrolls sideways with its data open.** A value's
  margin line could not wrap, which pushed the current-values tables 15px past a 375px
  screen on every one of the 21 county pages; none does now.
- **The consumer reading's three-figure limit counts figures as written.** A figure
  stated twice counts twice, as a reader sees it; a range's two ends still count once
  (ARCHITECTURE #267). None of the 21 published readings changes.
- **`hip explain`'s cost line includes the probes it makes before a run.** Each hosted
  model is called once to check it answers as itself; those calls are billed, and the
  line now counts them apart from the readings.
- **`python-dotenv` is declared** rather than arriving through `pydantic-settings`.
- **`web/scripts/check-nj-redesign.mjs` runs to the end again.** It stopped at a
  population card the header redesign removed; it now checks the eyebrow badge that
  replaced it, and allows the profile ticker the 2px survey margins added.

### Removed

- Nine Codex handoffs in `agent-handoffs/` whose work, decisions and open items are in
  CHANGELOG, ARCHITECTURE and TODO. The data-completeness research and the screenshot
  investigation stay, since the canonical documents cite them.

## [0.25.5] — 2026-09-30

From Codex (PR #55). Presentation only: no figure, reading or calculation changed.

### Changed

- **The build date moved from the page header to the source-history footer**; the
  header keeps a compact link to the Friday source checks.
- **The ranked-measures disclosure previews what it holds:** "See where [place] stands
  out", with up to two of the county's computed stand-outs — one change, one current
  value — and the number of measures inside.
- **"Explore the evidence" is a deep-green card**, set apart from the model-written
  answers around it.
- **"Not included" is joined to the cost card as its footer**, and the moving
  checklist's disclaimer sits directly beneath its list.
- **Region-page shortcuts sit in two columns on phones**, and no longer overlap the
  paycheck details when those are expanded.

## [0.25.4] — 2026-09-30

### Changed

- **The plain-language reading asks only the two questions a county page shows.**
  *What's changing?* and *What should I check before moving?*; the bottom line, *is it
  getting harder to afford here?* and *how does renting compare with buying?* restated
  the cost panels, cost a share of every run, and could get a whole reading refused. A
  reading written to the old five is rewritten on the next run (ARCHITECTURE #266).
- **A refused reading goes back to the model that wrote it before the next model is
  asked.** The model sees its answer and the refusal, which quotes the words that broke
  the rule, and writes it once more (`generation.revisions: 1`). Gemini 3.7 Flash, first
  on both lists, was refused 9 times in 42 on 2026-09-28, and each refusal handed a
  county to a lower-ranked model. `hip explain` reports readings written after a
  revision, and counts what each attempt cost.

### Fixed

- **A rank range written as a range is accepted as one.** "3rd–7th of 21" and "between
  1st and 2nd of 21" were refused as one end quoted alone whenever binding credited the
  two ends to different measures that shared those values — three of Gemini's four
  analyst refusals on 2026-09-28.
- **The prompts name the slips Gemini made.** The packet's own labels use words the
  consumer reading may not ("home value index", "parcels"), so the prompt says how to
  put them plainly; a margin is copied from beside the figure it qualifies and rounded
  only to the nearest whole number.

### Evidence

- On the eight counties where Gemini 3.7 Flash was refused on 2026-09-28, it wrote all
  16 readings fit to publish, each on the first answer, for $0.096
  ([`reports/evaluation/gemini-first-v1.md`](reports/evaluation/gemini-first-v1.md)).

## [0.25.3] — 2026-09-29

From Codex (PR #53).

### Changed

- **A county page shows two of the plain-language reading's answers, each where it
  belongs.** *What's changing?* leads into the rankings, now behind an "Explore ranked
  measures" disclosure; *what should I check before moving?* sits with the monthly costs,
  as a list of its sentences. The bottom line and the affordability and rent-or-buy
  answers are no longer shown, since the cost panels above already compute them; they
  are still generated and stored (ARCHITECTURE #265). Each answer lists only its own
  figures.
- **The analyst reading is labelled "Automated data summary"** and has its own
  disclosure, with a shortcut beside the report link, instead of sitting at the foot of
  the data expander.
- **The monthly-cost comparison is one headline above the cost cards**, and New Jersey's
  county comparison shows all 21 counties without an inner scroll on desktop.

### Added

- **Housing costs against income on one indexed chart** in Trends, shown only when all
  three series share a base year.
- **Rank plots** in the data expander: each measure's rank among peers, with its exact
  rank and sampling range on inspection. The tables remain.

## [0.25.2] — 2026-09-28

From Codex (PR #52).

### Fixed

- **A one-audience `hip explain` run no longer deletes the other audience's reading.**
  The automatic cleanup after a run now touches only the audiences that run wrote, so
  `--audience consumer` leaves every analyst reading alone, and the reverse (ARCHITECTURE
  #264).
- **The county count in "21st of 21 counties" is cited as the number of peers.** When a
  rank, change or margin in the packet had the same value, the denominator could be
  listed under that measure instead. The binder revision is now 2, so stored readings
  are re-cited without a model call.

## [0.25.1] — 2026-09-28

From Codex (PR #51).

### Fixed

- **A reading's figure list names the measure the sentence attaches to the figure.** In
  "incomes rose 24% while rents rose 28%", the 28% is cited to rent, not to rent-to-income:
  binding now weighs the measure words beside a figure over those elsewhere in its
  sentence. Stored bindings carry a binder revision, so existing readings are re-cited
  without a model call — and only if they still pass every publication rule (ARCHITECTURE
  #263).

## [0.25.0] — 2026-09-28

Milestone 30, Readings for every reader.

### Added

- **A plain-language reading on every county page.** A bottom line and four fixed
  questions — *Is it getting harder to afford here? How does renting compare with
  buying? What's changing? What should I check before moving?* — each answered in a
  few sentences with at most three figures, no source names and no jargon, after the
  stand-outs and before the tables. Written first by Gemini 3.7 Flash, chosen by the
  owner from a side-by-side of four models on three counties
  ([`reports/evaluation/readings-v1.md`](reports/evaluation/readings-v1.md),
  ARCHITECTURE #260–#262).
- **`hip eval readings`**, which sets both readings from several models side by side,
  judged exactly as publication would judge them, without storing anything (#261).
- **What a regeneration cost.** `hip explain` ends with a line per model: calls, tokens,
  price, and how it was billed (#259).

### Changed

- **One analyst reading per region, in place of four models' side by side.** Each of a
  region's two readings comes from the first model on its own list that writes one fit
  to publish; a model whose reading is refused passes the region to the next, and a
  reading a fallback wrote stands until its figures change (#258). The panel's model
  switcher is gone. `hip explain` writes both by default; `--all` and `--prune` are
  gone, and every run retires readings from a model that has left its list.
- **Readings give every survey figure its margin and every uncertain rank its range.**
  Packets (1.3) carry each figure's margin, both ends of a change and the change itself,
  and the range of ranks the margins allow; the Markdown report shows them; and prose is
  refused that states a survey figure without its margin or quotes an uncertain rank as
  a single place — SPEC principle 12, now in the readings too (#256, #257).
- **Gemini writes at half price.** Readings are requested at Gemini's Flex tier, billed
  at the Batch API's discount on the ordinary call; DeepSeek, with no discounted tier,
  is priced by the hour it ran (#259).
- **The report's shares and multiples read as on the page** — "62.2%" and "4.26×" rather
  than "0.62" and "4.26" — and a rank reads "12th of 21".
- `/regions/{id}/explanation` serves the analyst reading; `/regions/{id}/explanations`
  serves both, each with its `audience` and the consumer reading's `sections`.

### Fixed

- Binding read the "30%" of "renters paying over 30% of income" as a claim about a
  figure that rounds to 30%; a label's own numbers, a caveat's, and a label's income
  threshold however it is worded are now read as the packet's text (#257).

## [0.24.5] — 2026-09-28

From Codex (PR #49).

### Fixed

- **Every loaded figure cites its own release.** The loader no longer falls back to
  another year's, layer's or source's file when a figure's exact release is missing: it
  uses the exact `(source, layer, vintage)` release, an older one the warehouse already
  holds where the current fetch no longer lists it, and otherwise stops the load before
  writing anything. The first load under the rule corrected 689 figures that had been
  citing the wrong file — a 2015 permit count, for one, had cited the 2025 release
  (ARCHITECTURE #255).

## [0.24.4] — 2026-09-27

The atlas redesign, from Codex (PR #48).

### Changed

- **The New Jersey page reads as an atlas:** a larger state heading with a link down to
  the explorer, the statewide profile on a deep-blue strip, and the measure, controls,
  map and county comparison as one connected workspace. On a wide screen the comparison
  scrolls within its panel; phones and print keep the full table.
- **The same language on the other public pages:** county, municipality and ZIP pages
  get editorial headings, a deep-green profile strip and connected cost cards;
  `/afford` keeps its orange and joins its map and county list; `/freshness` and
  `/changes` get ledger headings and grouped cards. Print reports are unchanged, and no
  figure, calculation or source status moved (ARCHITECTURE #254).

## [0.24.3] — 2026-09-27

From Codex (PR #46).

### Fixed

- **A paused profile banner could not be swiped on a phone.** Paused, the statewide and
  local banners now scroll natively under a finger in either direction, keep the card
  that was showing in place, and resume from wherever the reader left them; a mouse
  still drags them. Checked in headless Chromium's touch emulation, not yet on an iPhone.

### Changed

- The site's status link is a plain line of metadata rather than a blue badge, so it no
  longer resembles the population badge.

## [0.24.2] — 2026-09-27

Profile and source-history polish, from Codex (PR #45).

### Changed

- **Population is a slim badge beside the page-type label,** with its five-year change.
  The estimate's definition gives its sampling margin, the change's, or says a county's
  figure has no sampling error (ARCHITECTURE #252).
- **Profile banners:** each rank in a band beneath its metric, a survey figure's margin
  beside its value, narrower cells, a conveyor 5% faster that a pointer can drag.
- **Source history:** `/freshness` groups sources by how often their publishers release
  (#253), opens each status's definition from its label, and marks the New Jersey
  agencies; both source-history pages have shorter introductions, and the footer links
  them from one card.
- **The New Jersey map explains each measure in a sentence of its own,** with the chosen
  window beneath the measure's name (#253).
- **A site-wide status link** beside the non-commercial notice says source checks are
  scheduled for Fridays and when this snapshot was built, and leads to `/freshness`
  (#251).

### Fixed

- The unemployment rate is the share of the labor force — people working or looking for
  work — without a job; two definitions called it a share of the people looking for
  work, which is nearly all of them by construction.

## [0.24.1] — 2026-09-26

### Fixed

- **A county's population read "± 0".** The Census fixes county and state population
  totals to its population estimates and publishes no sampling error for them; the
  page now says "no sampling error", for the figure and for a change between two such
  figures, and the note under the tables says what that means (ARCHITECTURE #250).

## [0.24.0] — 2026-09-26

**Milestone 28 — figures that read right at a glance.** Survey figures show how sure
they are, and ranks say only what the survey can back.

### Added

- **Margins of error on the Census's survey figures.** Beside each ACS value and change:
  "$100,645 ± $2,565", "50.1% ± 2.3 points", "+24.2% ± 4.0%", or, for a share whose
  margin would pass 0% or 100%, its range ("0.0% to 40.0%"). The three affordability
  ratios that divide by survey income carry its margin too. One note under the tables
  says what ± means (ARCHITECTURE #235, #238).
- **Ranks the margins can back.** Where the margins cannot tell a place from its
  neighbours, its rank reads as a word over a range: "Near the middle of 21 NJ counties",
  "between 10th and 12th", with the range shaded on the rank strip. The verdict sentence,
  the housing profile, the stand-out cards, the print report and the New Jersey page's
  county table all follow (#239, #241).
- **Every rank names its cohort**: "12th of 21 NJ counties", "561 NJ municipalities with
  data" (#242).
- **`/changes` labels this site's own recomputations** apart from a publisher's revisions
  (#243).
- The completeness check's second run, now measuring margins
  (`reports/completeness/2026-09-26-2.md`, #245).
- **SPEC v1.3, principle 12: a survey figure carries its margin of error**, decided by the
  owner on 2026-09-26. Every survey figure the site shows now gives its margin, or reads
  "no margin available" where it has none, rather than looking exact: the housing
  profile's tiles, the region head's population, the report's start column, the
  stand-out cards, the value history and chart readouts, the since-a-year lines, and the
  New Jersey page's county table, readout and municipal list (#246).
- The New Jersey page's municipal list gives survey ranks as ranges, like the county
  table (#248). The API gives the margins of both ends of a change, of each ranked value,
  and of each observation and `/compare` point (migration 0018, #247).

### Changed

- **Renter cost burden** no longer counts renters whose burden the Census could not
  compute (no or negative income, or no cash rent), the way HUD's CHAS tables count them:
  3,084 figures rose, typically by 6.4% (#236).
- The New Jersey page's house price indexes lead with their five-year change, with the
  level beneath as a multiple of its base: "442.7, about 4.4× its 1991 Q1 level" (#244).
- The region page head no longer carries "every figure ranked against …"; each rank says
  it (#242).
- ACS fetches six editions instead of five, so both ends of a five-year change are
  fetched (#237).

### Fixed

- **The 2015–2019 ACS edition cited the 2020–2024 file** on every reload since 0.19
  (Milestone 24): with no release fetched for it, the loader fell back to another. Its
  figures now cite their own release (#237).
- The region page's rank note and tradeoff line quoted and decided from a survey's point
  rank; they now use its range (#246).
- `/changes` labels a recomputation on the first day its metric was revised after the
  change shipped, not only on the change's own date (#249).
- The page's note no longer says HUD publishes no margins for CHAS: its bulk files do;
  the API this site reads does not.

### Not in this release

- Margins in the analysis packets and the AI readings, which Milestone 30 takes in when it
  rewrites them (#240).
- Margins for HUD's CHAS figures, which HUD's API does not publish; each reads "no
  margin available" meanwhile.
- Margins on `/changes`, whose revision records keep values only.

### Regenerated

- All 84 county readings, 21 each from `gemini-3.7-flash-low`, `deepseek-flash-nothink`,
  `gemini-3.1-flash-lite` and the local `gemma-4-e4b-q4`, after the merge on 2026-09-26:
  the burden fix had changed a figure every county packet carries. The first full run of
  Milestone 27's approval path — `hip regenerate-now` started Ollama for the local model
  and stopped it after (#230), then published, deployed and passed `check-live`. No model
  or region was skipped.

## [0.23.1] — 2026-09-26

### Fixed

- **`make check-live` failed a correct deploy.** It read the local page before its client
  code had drawn anything and the live page as soon as its heading appeared, so the
  first deploy of 0.23.0 compared a drawn map with the "needs JavaScript" placeholder.
  Both sides are now read once the page has loaded and its network has gone quiet, and
  every sample of that deploy passes (ARCHITECTURE #234).

## [0.23.0] — 2026-09-26

**Milestone 27 — refresh reaches the reader.** A weekly refresh now carries through to
the published site, and a reader can see how current each source is and which figures
changed after they were published.

### Added

- **A weekly refresh that publishes itself.** `scripts/scheduled_refresh.py` runs every
  Friday at 08:00 on this Mac, under `launchd` and inside `caffeinate`: `hip refresh`,
  then — only if something moved — `hip pack`, the readings check, `make publish`,
  `make deploy` and `make check-live` (ARCHITECTURE #216, #217). A publisher it cannot
  reach is reported even in a week when nothing else moved, and readings that fail to
  regenerate are reported without holding back the data (ARCHITECTURE #227). It runs
  only from a clean `main`: this checkout is shared with development, so on any other
  branch, or with uncommitted work, it says so on the phone and stops
  (ARCHITECTURE #226).
- **Regenerating readings is the one step that asks first**, because it is billed. An
  `ask`/`auto` setting decides it, starting at `ask`, held in one iCloud file that
  `hip refresh-mode` on the Mac and an iPhone Shortcut both write. `hip regenerate-now`,
  or a second Shortcut, starts a regeneration on demand through a second `launchd`
  agent, and `hip explain --dry-run` reports what would be regenerated without calling
  any model (ARCHITECTURE #219, #229, #231). A failed or inconclusive check never goes
  on to the paid run. A regeneration starts Ollama for the local model and stops it
  after, unless it was already running (ARCHITECTURE #230).
- **Notifications on the owner's phone** through Pushover, `hip notify`: a failed step as
  urgent; an unreachable source or readings awaiting a go-ahead as normal
  (ARCHITECTURE #218).
- **`/freshness`**, for every downloaded source: its status, the newest period its
  figures describe, the publisher's release date, when the site last asked for anything
  newer, when it was downloaded, and any release waiting to take effect — HUD's FY2027
  Fair Market Rents, from 2026-10-01. A publisher the last refresh could not reach is
  shown as such (ARCHITECTURE #228), and a week in which no figure moved still
  republishes the page when a source's status changes (ARCHITECTURE #232). Every status
  is worded as of the page's build, with its age beside the build date
  (ARCHITECTURE #233). Served by `GET /freshness` from a new
  `source_discoveries` table (migration 0015) that `hip load` fills (ARCHITECTURE #222).
- **`/changes`**: figures the site had already published that a later refresh revised,
  per refresh and metric — how many, where, which way, typically by how much, and the
  places that moved most. Served by `GET /revisions` (ARCHITECTURE #224). The first
  refresh that recorded revisions changed 313,536 figures, 294,469 of them Zillow
  restating home values back to 2000; Margate City's rent index for January 2026 went
  from $2,606 to $1,408 a month.
- **Report a problem with this figure**, on every row of a region's two full metric
  tables: a GitHub issue pre-filled with the region, metric, value, period, source and
  release (ARCHITECTURE #221).
- **`hip completeness`**, the completeness standing check. Its first run is recorded in
  ROADMAP and kept at `reports/completeness/2026-09-26.md` (ARCHITECTURE #225).
- Links to both new pages from every page's footer.

### Changed

- `check-live` pins one region per cost-card shape — Absecon, Frankford and Walpack —
  instead of the first in the search index, which had drifted to a town with no Zillow
  coverage. It also checks `/freshness` and `/changes` (ARCHITECTURE #220).

### Fixed

- **A refresh that found nothing newer erased a discovery's publication date.** The
  2026-09-26 refresh lost Building Permits' (2026-02-20) and IRS migration's
  (2026-03-19); each returns when its source next publishes (ARCHITECTURE #223).
- The regenerate-now trigger is `regenerate-now-trigger.txt`, because iOS Shortcuts
  cannot save a file ending in `.trigger`.

### Not in this release

- Automated README screenshots, which need a runner off this Mac (ARCHITECTURE #175);
  Milestone 27 chose this Mac.
- A last-checked date for Zillow, FRED and FHFA on the freshness page: revalidation does
  not record one anywhere the page reads, and the page says so.

### Regenerated

- One county report, `reports/regions/5y/34013.md`, which cites an extra HUD vintage
  after the 2026-09-25 refresh. No reading needed regenerating: 56 were re-bound to the
  new packets for free, and none was written.

## [0.22.0] — 2026-09-23

**Milestone 26 — current releases.** Each dated source finds its own newest release,
instead of waiting for someone to bump a constant.

### Added

- **Release discovery.** Acquisition asks each dated publisher for anything newer than
  the release on record (`SourceAdapter.discover`) and writes the answer to
  `data/raw/<source>/releases.json`, which later stages read without probing. The first
  run found BLS data through July 2026, the 2025 Building Permits file, IRS migration for
  2022–23, and HUD income limits for FY2025 and FY2026. None had been requested, because
  each newest year was a hard-coded constant (ARCHITECTURE #206). If a publisher can't be
  reached, the release on record stands and the refresh is marked partial.
- **Pending releases.** A release published before it takes effect is recorded as
  pending, with its start date: HUD's FY2027 Fair Market Rents are held until 2026-10-01.
- **Freddie Mac's weekly 30-year benchmark**, `mortgage_rate_30y_weekly`, fetched from
  FRED at its native frequency. The cost card now uses it: 6.95% for the week of
  2026-09-17, replacing the monthly figure of 6.67% (ARCHITECTURE #207).
- **A fallback for every source** in `config/sources.yml`, required by
  `hip check-config`. README also gains a procedure for the day a source stops answering
  (ARCHITECTURE #211). Internal only.
- A packet caveat on IRS migration's 2022–23 matching change, which counts about 5% more
  returns than the method before it.

### Changed

- **MOD-IV figures are dated by their tax year**, 2024, which is read from NJOGIS's
  metadata. They were dated by the day a county last republished its parcel shapes.
  Migration 0014 removes the 4,067 figures with the old dates, and they reload with the
  corrected ones (ARCHITECTURE #208).
- **A month in progress ends on its last observed week.** September 2026's monthly
  mortgage rate now covers 1–17 September, not the whole month.
- **Qwen 3.7 Plus leaves the preference list** because its free quota is spent. It
  stays a benchmarked candidate.
- `hip explain --all` now retires readings from any model no longer on the list, so
  Qwen's readings go at the next regeneration. `--model` runs still need `--prune`
  (ARCHITECTURE #213).

### Fixed

- **A cached release answered a request it had not been fetched with.** Discovery moved
  BLS's request to end at 2026, but the cache is keyed by release, not by request. It
  served the copy fetched three days earlier, and the refresh loaded no 2026 figures. A
  cached copy now answers only its own request (ARCHITECTURE #214).
- **FHFA's caveat and glossary said no county index was reachable.** One is: all 21
  counties from 1975 to 2025 (ARCHITECTURE #210). The figures shown are still the state
  series.
- The tax-bill definition and caveat now name the tax year.
- Two ARCHITECTURE records corrected: SR1A's archive year runs July to June (#209), and
  the old MOD-IV layer was retired, not put behind a token (#212).

### Not in this release

- Any change to Gemma 4 E4B, the local model. The milestone's models section measured it
  instead (ARCHITECTURE #215). LM Studio and the project already share one copy of it;
  every MLX build is larger than the file in use; and a run of the 15 standard scenarios
  swapped out 184MB. Capping Docker Desktop's memory at 4GB brought swap down about
  0.9GB, so the planned memory trims were dropped and the project stays on Ollama.

### Regenerated

- All 84 county explanations, 21 each from `gemini-3.7-flash-low`,
  `deepseek-flash-nothink`, `gemini-3.1-flash-lite` and the local `gemma-4-e4b-q4`,
  after the merge on 2026-09-23. Every packet had changed with the new releases.
  `hip explain --all` retired `qwen3.7-plus`'s 21 readings, so each county page now
  carries four. No model was skipped.

## [0.21.4] — 2026-09-22

### Fixed

- **The masthead's tools collided on a phone.** All four controls — search, the
  affordability switch, the theme toggle, and the GitHub link — wrapped as one group
  under the wordmark, and the theme toggle overlapped the search box. Theme and the
  GitHub link now stay on the wordmark's row at every width; search and the
  affordability switch are the pair that wraps to its own row below.

## [0.21.3] — 2026-09-22

**New Jersey splash page and map explorer**, merged from an experiment branch at the
owner's direction.

### Added

- The homepage is reorganized around a compact statewide introduction, a shared profile
  banner, a population card, map exploration, and an in-place affordability workspace —
  reachable from a masthead switch or the durable `/afford` route.
- County pages gain the same affordability switch, scoped to that county and its
  municipalities.
- A crisp "atlas" map appearance for the homepage and county explorer, with a Natural
  Earth world backdrop, in place of the shared map's prior blurred-layer treatment
  there. `/afford` and region pages keep the classic presentation.
- Two accessible rank plots — five-year change and current value — on the region page's
  details expansion.

### Changed

- `HousingBand.tsx` is retired. One `ProfileTicker` is now the shared, continuous-scroll
  profile carousel across the homepage, county pages, and municipality/ZIP region pages
  (ARCHITECTURE #205).
- `GlobeMap`'s repaint work is bounded to geometry/style changes, and a measure change no
  longer resets the focused region's height to zero (ARCHITECTURE #205).
- Affordability eligibility and mode state are a typed, URL-backed capability
  (ARCHITECTURE #204) rather than DOM-attribute sniffing.

### Fixed before release

A review of the branch found five regressions, all fixed before merge: the cost card's
"not a lender quote" disclosure was dropped with no replacement; the masthead's
Affordability control lost standard link behavior (modifier/middle-click, pre-hydration
activation) on every page but the homepage and county pages; a measure change replayed
the map's rise animation on an already-focused county; keyboard-focusing a profile
ticker item could leave it clipped; and a `?mode=afford` deep link flashed the wrong
workspace before correcting.

## [0.21.2] — 2026-09-21

### Fixed

- **Housing profile definitions were clipped by the band.** The banner uses `overflow:
  hidden` for its rounded frame, so its tooltips — absolutely positioned descendants —
  were cut off at the edge whatever their z-index. They now render in the document layer
  through the same floating path the stand-out cards already use. Verified on the
  deployed site: portaled to `<body>`, 92px tall, fully on screen.
- **`check-live` read its two sides at different moments.** The live read waited for a
  heading and the local read did not, so one page had hydrated and the other had not —
  which failed a correct deploy twice with identical hashes. Both now wait for `load` and
  for the housing band to have rendered, and the check runs under
  `prefers-reduced-motion` so a twelve-second carousel cannot make the result depend on
  how long a fetch took (ARCHITECTURE #203).

## [0.21.1] — 2026-09-21

**Region page card redesign**, merged from an experiment branch at the owner's direction.

### Added

- Three auto-advancing card shelves for leading, lagging and current-value extremes, with
  manual arrows, scroll snapping, touch scrolling and a quiet progress hairline. They
  pause on hover, on focus, when off screen, when the tab is hidden, and are disabled
  entirely under `prefers-reduced-motion`.
- A paged housing profile band, moved above the monthly cost cards.
- Population promoted to a header card, removed from the metadata sentence and the
  housing band so it appears once.
- The cost explanation recast as labelled evidence — **Not included** first, then monthly
  cash, the comparison caveat and five-year context.

### Changed

- Report pages keep the static grid and the original cost prose, through separate
  components rather than a mode flag (ARCHITECTURE #201).
- **`check-live` now serves the publish tree over HTTP** rather than opening it as a
  file. A static export cannot load its scripts from `file://`, so the local side was
  comparing server HTML against a hydrated deployed page — which this redesign exposed by
  making page content depend on a measured container: 3 housing facts locally against 6
  deployed, and a failed check on a correct deploy (#202).

## [0.21.0] — 2026-09-20

**Milestone 29 — scheduled refresh.** The platform asks publishers whether anything has
moved, instead of assuming it has not.

### Fixed before release

A review of the milestone branch found that acquisition was tested while several
end-to-end guarantees around it were not. All seven findings were real. All were
reproduced independently before being changed (ARCHITECTURE #195–#200).

- **A failed pipeline reported success on the next run.** `fetch` records a download the
  moment the bytes land, so a run whose later stages failed left everything looking
  cached and the retry exited 0 saying the warehouse already reflected every source.
  A refresh now skips only when what is on disk matches what was last *processed*,
  recorded after every stage succeeds.
- **An unreachable publisher was reported as confirmed unchanged**, recorded no failure
  and exited 0. It is now a distinct outcome and makes the run partial.
- **Downstream stages re-fetched their own inputs**, so the one unreachable source
  acquisition had carried on past aborted the very next stage — and a publisher
  republishing mid-run could stage values from one release and cite another. Stages
  after acquisition now read the pinned cache and never fetch.
- **HUD's 571 municipal CHAS refs stopped being acquired.** Their expansion lived in an
  overridden `fetch_all` that the resilient path bypasses; the first full run acquired
  22 `hud_chas` refs where there should have been 588. Declared by `child_refs`, which
  both paths call.
- **Revision provenance was being deleted.** 2,936 revision rows already pointed at
  derived releases the analytics cleanup had removed, and `prune-raw` was offering six
  Zillow releases totalling 245MB that revisions still referenced. Both now retain a
  release referenced by either side of a revision.
- **Re-downloading identical bytes counted as an upstream change**, triggering a full
  rebuild for a source that had not moved.
- **`make refresh` cannot carry the exit codes** a scheduler needs — `make` collapses
  any failure to 2. README now schedules `uv run hip refresh` directly.

### Added

- **Conditional revalidation.** A ref whose vintage names one release is answered from
  disk; a `current` or `<year>ytd` ref is checked with `If-Modified-Since` /
  `If-None-Match`, and a 304 is a cache hit. Measured on Zillow: three conditional GETs,
  three 304s, 1.6 seconds against re-downloading 231MB.
- `revalidate_after`, a bounded age for mutable refs whose publisher sends no validator
  at all — FHFA, and the JSON APIs behind Census, FRED, BLS and HUD. A week by default,
  a month on MOD-IV and HUD CHAS where a re-fetch is 1,741 and 571 requests.
- `hip refresh`, exiting 0 current, 3 completed with a source unreachable, 1 pipeline
  failed — and stopping before the pipeline when nothing moved.
- `hip prune-raw`, which keeps whatever each index points at and **every release a fact
  cites**, and needs `--apply`. One refresh took `data/raw/` from 264MB of superseded
  copies to 511MB.
- `fact_revision` and a trigger: a published figure that changes now leaves a record,
  naming the release on both sides. The first refresh under it recorded **313,536**
  revisions, 294,469 of them Zillow restating its own published history at a median
  1.06%, all of which the loader had previously overwritten in silence.
- `make refresh` and `make prune-raw`, and a README section on scheduling them — with a
  cron line and a pointer to launchd, not a timer installed on anyone's machine.

### Changed

- **MOD-IV is acquired from `Parcels_Composite_NJ_WM`.** The layer Milestone 7 used went
  behind a token and every request answered `Token Required`; nothing could have noticed,
  because a cached ref was never re-fetched. The composite is reachable without a token
  and is the same data — 45 fields against 45, 3,481,240 rows, OBJECTID dense from 1.
- One failed ref no longer ends the run. Resilience and reporting moved to
  `hip/refresh.py`, above the adapters, which is where retry already lived.
- 410,587 observations, and 28 refs refreshed that had been frozen behind the cache —
  among them `MORTGAGE30US`, which prices the cost-to-own card.

## [0.20.1] — 2026-09-20

**A cost card where there was none.** 163 municipalities gain a monthly cost, priced from
recorded sales rather than from an index that does not cover them.

### Added

- The cost-to-own card falls back to `sr1a_median_sale_price` where Zillow publishes no
  home value, restated as **"Estimated monthly cost at a $630,000 purchase price"** with
  the sales window named under it. The owner's decision of 2026-09-20 (ARCHITECTURE
  #187). 176 of 564 municipalities have no Zillow figure; 163 now have a cost card and
  13 still say why they do not.
- `MAX_SALE_AGE_MONTHS`, an 18-month freshness limit on that fallback, so a transaction
  median that stops being republished drops out rather than pricing a mortgage on a
  market that has moved. Evaluated at publication, not while a page is read: a card
  already deployed does not withdraw itself when its window ages past the limit, and
  only the next publish drops it.
- `monthLabel` in `lib/periods`, which says both ends of a window the same way —
  `periodLabel` shortens a 31 December date to its year, and "Jan 2023 to 2025" reads as
  though the two ends were measured differently.
- `lib/costInputs.test.ts`, and a test that reads the derived-ratio table in
  `hip.analytics.compute` to keep the transaction median out of cross-region
  affordability comparisons.

### Changed

- The missing-cost explanation now names both sources, because Zillow's absence is no
  longer sufficient reason for an empty card.
- The property tax line says the bill is the area's median rather than this price's tax.
  It is read from MOD-IV and never derived from the sale price.

## [0.20.0] — 2026-09-20

**Milestone 25 — transactions and market value.** What buyers actually paid, and the
one property tax rate that can be compared between towns. Both from New Jersey, both
keyless, and neither from the source the roadmap expected.

### Added

- `nj_sr1a`, the **SR1A Sales File**, as a source: every recorded NJ deed with the
  Division of Taxation's own usable/non-usable determination. Seven archives, 2020
  through a year-to-date 2026 file, 1,398,840 deeds, no duplicates across files.
- `sr1a_median_sale_price` — the median verified price of usable class-2 sales over the
  three years ending in the period shown, per municipality, county and state. The
  platform's first **transaction** price, beside Zillow's modelled index and the ACS's
  self-reported value. Statewide it runs $385,000 for the window ending 2022 to
  $520,000 for the one ending June 2026.
- `nj_tax_rates` as a source, and three metrics from it: `nj_effective_tax_rate`,
  `nj_general_tax_rate` and `nj_director_ratio`, 1997–2025 and 2002–2025, per
  municipality. The effective rate is the figure ARCHITECTURE #141 wanted and rejected
  for lack of inputs the warehouse did not hold.
- Two landing formats, `fixed_width` and `xlsx`, and the `fixed_width_fields` and
  `landing_sheet` hooks that let an adapter declare a layout without landing learning
  anything about the source.
- `tests/test_nj_sr1a.py`, `tests/test_nj_tax_rates.py` and
  `tests/test_nj_municipal_codes.py` — 21 tests, including a cross-source check that
  the effective rate applied to the typical sale price reproduces the typical tax bill
  within a measured and one-sided band.
- Reader-facing definitions and page placement for all four metrics.

### Changed

- **The CD-code crosswalk is complete: 564 of 564.** Ten municipalities whose names
  MOD-IV truncates are resolved by an explicit list verified against TIGER, rather than
  by a rule that guesses (#184).
- `stg_nj_modiv` reads that crosswalk instead of re-deriving the same name match, which
  deletes 40 lines and closes a gap where `modiv_median_tax_bill` covered 554
  municipalities while a tax rate on the same page covered 564. Each MOD-IV municipal
  metric gains ten municipalities, among them Parsippany-Troy Hills.
- 405,906 observations, against 356,861 before the milestone.

### Fixed

- A published tax rate of `0.000` was loaded as a rate rather than treated as a missing
  year. All 16 belong to CD 1114 before it was constituted.
- Hand-keyed deed dates put sales as far ahead as 2028 and opened a rolling window
  ending there. A deed cannot be signed after the archive that reports it.
- Rolling windows reaching back before the oldest archive were published from the
  late-recorded deeds alone, a biased sample reported as fact.

## [0.19.0] — 2026-09-19

**Milestone 24 — fresher figures.** Every ACS window moves forward a year, and headline
population gains a second source that is never mixed with the first.

### Added

- `census_pep`, the Census Population Estimates Program, as a source: two keyless CSV
  files giving a July-1 population estimate at state, county and municipal level.
  3,516 observations across 1 state, 21 counties and 564 municipalities, resolved by
  exact GEOID with no name matching — 564 of 564 and 21 of 21 matched, none left over.
- `pep_population` as a metric, with validation bounds on arrival.
- `vintages(end_year)` in `hip.sources.census_acs`, and `ACS_END_YEAR` in
  `hip.sources.registry` beside `BLS_END_YEAR`.

### Changed

- ACS moves from the 2019–2023 vintage window to 2020–2024. Mercer County's population
  reads 385,864 against the previous 383,286; PEP Vintage 2025 reads 399,289 for the
  same county, which is the size of the staleness the milestone was scheduled to close.
- `AcsAdapter` takes `end_year` explicitly rather than reading a module-level list, so
  a re-run fetches the vintages the first run recorded.

### Fixed

- Four `ruff` E501 violations, one of which had reached `main` in 0.18.x.

### Regenerated

- All 105 county explanations, 21 each from `gemini-3.7-flash-low`,
  `deepseek-flash-nothink`, `qwen3.7-plus`, `gemini-3.1-flash-lite` and the local
  `gemma-4-e4b-q4`. Every packet had changed, so every reading was rewritten against
  the new ACS window and the new population figure. No model was skipped.

## [0.18.0] — 2026-09-18

**Milestone 16 — the three-dimensional map, rescoped on the day it started into a
navigable globe of the United States.** New Jersey is drawn on a sphere seen from far
off: the ground in the middle of the frame is square to the viewer and the earth's curve
falls away evenly around it, strong across the country and invisible over one town.

### Added

- **A globe you can pan and zoom across the whole country**, hand-written as SVG with no
  map library (ARCHITECTURE #163). Detail follows the zoom — 52 state outlines, New
  Jersey's 21 counties, its 564 municipalities.
- **Every state's outline**, in `map_backdrop` and served at `GET /geo/backdrop` (#164).
  Nothing was downloaded for it: TIGER publishes its `state` layer nationally, so
  Milestone 1 already had all 56. They carry no observations and join to nothing.
- **A sequential ramp per measure group** — blue for prices, orange for affordability,
  green for incomes, violet for the housing stock. Eight ramps generated in OKLCH and
  validated in both themes (#166).
- **The probe**: the region under the crosshair rises with its own figure, eased in, with
  a focus that closes around it like a lens (#166, #167).
- **"Jump into ___ County"**, which frames what the crosshair holds and opens the level
  beneath it, and a crosshair the reader can show or hide.
- **`map.json`**, every outline and every measure in one file fetched on use rather than
  carried in the page (#163, #167).
- `/afford` on the same globe, held at municipal level and painted within reach, beyond
  reach or no figure — the carry #144 deferred to this milestone (#168).

### Changed

- **The window control now moves the map**, not only the ranking beside it. It did not
  before: the map coloured by each measure's latest level while the table ranked change,
  so 5 years and 10 years drew identical maps (#167).
- The ranking beside the map follows the level the map is drawing, reading the same
  figures from the same file (#165).
- `name_lsad` added to `GET /geo/{level}`, so a list of 564 towns can tell six
  Washingtons apart.
- The shared bar's trailing icons are inset, and its search box gives up width first.
- "Colour" is "color" throughout `web/`.

### Removed

- `web/components/Choropleth.tsx`, replaced by the globe.
- The height channel across the map, and the camera tilt with it (#166).

## [0.17.0] — 2026-09-17

"Quiet utility", the owner's redesign of the site's surface (#162), reviewed and merged
between Milestones 23 and 16. No figure, packet or page structure changed.

### Changed
- **A quieter look**: neutral surfaces, larger type, a wider page, and the map as the
  biggest object on the New Jersey page. The bar stays at the top of the window as you
  scroll and carries an "Affordability" link.
- **A new palette**, validated in both themes. The map's ramps gained dark-mode steps, so
  the deepest counties no longer sink into the dark card, and the colours that mark each
  page type pass the colour-blind check.
- **The licence notice** is a line of text with an amber label rather than a box.
- **The affordability tool** keeps a faint wash of its own orange on its page, so it feels
  a little apart from the pages that report figures.

### Fixed
- **The ranking and the affordability list** fit beside the map again (#162): each had
  scrolled sideways inside a column narrower than the table, with no scrollbar on a Mac,
  so "Latest" and "Within reach" were never seen.
- **Counties with no figure** are visible on both maps; they had been filled with the same
  white as the card they sit on.
- **Dark mode's "See where" button** reads at 4.9:1, where white on its blue was 2.5:1.
- **Small grey labels** read at 4.7:1 on the page and 5.1:1 on a card, over the 4.5:1 they
  need; they were 3.9:1.
- **The report's title** keeps its dash with the name before it.

## [0.16.1] — 2026-09-16

### Fixed
- **Pages no longer store each definition four times** (#161): a metric's definition is
  kept in the page's markup only, not again in the three copies of the page's data that
  Next keeps for moving between pages. The site went from 742 MB to 652 MB, and Mercer
  County's page with those copies from 1,056 KB to 933 KB. Every definition still opens on
  hover, focus or tap, with no script.

## [0.16.0] — 2026-09-16

Milestone 23, the presentation pass: the owner's three-part review of 0.15.x, built in
three slices, each reviewed before the next. The site is prettier and answers sooner;
every answer is still computed from published figures by fixed rules, and no packet
changed.

### Added
- **A plain definition for every metric** (#149), each ending with why it matters, on the
  metric's name wherever a table, the report or the New Jersey page shows it.
- **Footnote marks that jump to their notes** (#149); the note reached is lit, and Back
  returns to the row.
- **Search in the bar on every page** (#150), in place of the county picker, worded so iOS
  AutoFill no longer takes it over, with a GitHub link beside it.
- **"Can I afford a specific place?"** on `/afford` (#153): a town or county and an income,
  answered owned and rented. The New Jersey page's "What can I afford?" is a card with its
  own income box that opens `/afford` filled in.
- **"Where … stands out"** on region pages and reports (#158): cards for what leads and what
  lags by change, and what is highest or lowest by current value.
- **The housing here** as cards (#159), each placing its figure among the region's peers —
  "older than most · 13th of 21" — with the vacancy rate and the population added.
- **Money gone and money kept** in the cost to own (#157): the payment split into interest
  and tax, which are spent, and principal, which the buyer keeps; rent set against money
  gone; and the past five years' gain in value beside the rate buyers faced when it began.
- **Short answers to "Did paychecks keep up?"** (#159) — Homes and Rent, each Yes, No or
  About even — with the sentences behind them a click away.
- **A note on why the trends' years begin where they do** (#160).

### Changed
- **Region pages lead with the answers** (#156) — layout B, the owner's choice of two
  mockups: the verdict, the cost cards, the stand-outs and the housing cards, then one
  expander holding every table, the trends and the interpretation, shown whole. The
  expander remembers, in the reader's own browser, whether it was left open.
- **What it costs per month is two cards**, to own and to rent, with the comparison
  beneath them (#157). Mercer now reads about the same — $2,654 gone against $2,606 rent —
  where 0.15.2 said owning cost $364 more.
- **The computed-not-AI note is a label** at the top of the verdict, its full sentence on
  hover or tap (#159).
- **The New Jersey page explains its measure** in a card that holds its definition, its
  controls and the "Since 2019" note (#152); the ranking has a card of its own with names
  in text colour, and the map and table are a size larger at the same page width.
- **Each page type is a little distinct** (#151): a kind label, an accent rule and a
  breadcrumb of pills, and the report set as a sheet of paper on screen (#160). A short
  page keeps its footer at the bottom of the window.
- **The report prints the cost cards** at 20% down, and the same stand-out cards (#160).
- **"Beyond reach" is grey** on the affordability map (#154).

### Removed
- The county picker, the "Hover or tap a heading…" note under the costs, and the two lines
  on the New Jersey page that described the page.

### Fixed
- **"Since 2019" read "2018 → Jul 2026"** for Zillow's measures (#155): a monthly series'
  December reading is now named by its month, "Dec 2018".
- **A region without a Zillow value** says why it has no monthly cost (#160), where the
  section used to vanish.

## [0.15.3] — 2026-09-13

### Fixed
- **Region pages are about 15 KB lighter** (#148): the trends carried two dates for every
  reading and used only one. Mercer's page went from 323 KB to 308 KB and the site from
  634 MB to 600 MB, with nothing on the page changed.

## [0.15.2] — 2026-09-13

### Changed
- **Owning against renting is a table** in "What it costs per month": a month's cost and
  the income it takes at 30% of pay, to own and to rent, side by side, with the difference
  on its own line. Where Zillow publishes no rent, the table keeps its shape with dashes
  and says why.
- **The table's headings say how their figures are worked out** — the home value, loan,
  rate, down payment, tax bill and rent index behind them, with this page's own figures
  and dates — on hover or tap.

## [0.15.1] — 2026-09-13

The owner's review of 0.15.0: less to read at once, and the trends answer the year you
pick.

### Changed
- **Region pages open with the answer and let you choose the depth** (#147): whether
  paychecks kept up opens on request, and an interpretation shows its model picker and
  first paragraph with the rest a click away. The line saying the verdict is computed, and
  the note saying a reading is a language model's, always stay visible.
- **The housing profile defines its terms** (#147): each label explains what was counted,
  and "Apartment parcels" now reads "Apartment buildings".
- **Trends mark the year you pick** (#148): a slider beside the dropdown, a marker on each
  chart at that year, and a chart hidden while the year is outside its series. They open
  at a year every chart covers.

### Fixed
- **Census-survey charts were dated five years early** (#148): an ACS estimate plotted at
  the start of its five-year span, so the income chart's axis began at 2015 while every
  table called the same estimates 2019 to 2023.
- **The interpretation's note said "every option below"** while sitting below the options.

## [0.15.0] — 2026-09-13

Milestone 17, the consumer entry point: the site starts answering the questions people
bring to it. Every answer is computed from published figures by fixed rules; none is
written by a model.

### Added
- **A verdict at the top of every region page and report** (#139): where its homes stand
  on price and how fast they rose, quoting both ranks — "Mercer County is the 8th least
  expensive of New Jersey's 21 counties … but its value rose faster than most" — with
  whether paychecks kept up, a housing profile, and a line saying these sentences are
  computed by fixed rules, not written by AI.
- **What it costs per month to own** on region pages (#142): the typical home at the
  national 30-year rate with the reader's down payment (20% by default) and the typical
  property tax bill, the income at which that is 30% of pay, the typical rent beside it,
  and what the figure leaves out.
- **The typical property tax bill** (#141), a new metric from New Jersey's assessment
  records for 553 municipalities and all 21 counties; counties also gain the other
  housing-stock figures. The 105 county explanations were regenerated against the new
  packets, every figure bound.
- **The tradeoff named** where a place's home prices and tax bill pull apart (#142).
- **"What can I afford?"** at `/afford` (#144): an income, owning or renting, and every
  county and municipality marked within reach at 30% of it, on a map and in tables.
- **Search** on the New Jersey page (#143): counties, municipalities and ZIP codes, each
  result naming its legal type and county, so Boonton town and Boonton township are two
  answers.
- **"Since the year you moved here"** on region pages (#145): then against now for home
  value, rent and income, for any year the series reach.
- **"Since 2019" explained** on the New Jersey page when it is chosen (#140).

### Changed
- **Every rank says what it ranks** (#138): "Rank by change" and "Rank by value" over
  every table, and each rank in words on hover and to screen readers.
- **FHFA's state-only note** on the New Jersey page is the definition on "House price
  index" rather than a paragraph, now saying what the index's number means (#146).

### Fixed
- **The New Jersey page was wider than a phone**: its measure list could not shrink below
  its longest option, carrying the page 69px past a 375px screen.

## [0.14.4] — 2026-09-12

### Changed
- **The non-commercial box opens from its label** (#136): "Not for commercial use", with
  the terms naming the restricted sources one click away, in amber rather than a red that
  read as an error. Printing opens it.
- **The sources footer closes to one line** (#137) naming every institution, Zillow with
  its Non-commercial tag; all 13 datasets, with their links, update cadences and terms,
  open beneath it, and print open.

## [0.14.3] — 2026-09-12

### Changed
- **The non-commercial box spans the page** (#135), its "Not for commercial use" label
  in mono capitals and a text-weight red, the terms beside it on a wide screen and
  beneath it on a phone — at the top of every page and in the report.

## [0.14.2] — 2026-09-12

The owner's review of Milestone 18: column headers where the columns are, the
non-commercial terms in a box, and a theme control.

### Added
- **A theme control in the bar** (#134): follow the system, light or dark, as three
  icon buttons. The choice is remembered in the browser and applied before the page
  first paints, so it never flashes the other theme.

### Changed
- **Region-page tables name their columns where the columns are.** Each section opens
  with its own header row — the section's name over the measures, then Latest, 5-yr
  change, Rank and Period — in place of a caption line above the table that no column
  sat under. The current-values tables head their measures column the same way.
- **The non-commercial terms are a box** bordered in the footer tag's red, at the top of
  every page and in the report (#133), so a phone's first screen is not a wall of text.

## [0.14.1] — 2026-09-12

The first Milestone 18 deploy shipped sixteen pages built without their data. This
republishes them and makes that failure impossible to ship silently.

### Fixed
- **Eleven county reports, two municipal reports and three region pages** read "No
  report" or "Region not found" after the 0.14.0 deploy. The static build's fan-out
  exhausted the API's 40 database connections, and the dashboard's fetch layer treated
  a failed request as a missing one, so the build reported success (#131).
- **The fetch layer returns null only for a 404.** Any other failure is retried with
  backoff and then fails the build (#131).
- **The build holds itself under the API's capacity**: at most five requests in flight
  per build worker (#132). Measured with 600 build-shaped requests: 116 to 122 pool
  timeouts at 150 concurrent, none at 30 — and the capped build generated its 2,271
  pages in 16.7 seconds.
- **`make check-dist` refuses a page built without its data**, so a tree containing an
  error page cannot be uploaded.

## [0.14.0] — 2026-09-12

Milestone 18 — Design system and identity. Every page rebuilt in the design trialled on
Mercer County and approved the same day. No packet changed, so no explanation went stale
and nothing was regenerated.

### Added
- **A bar shared with jasonli.app** on every page (#122): `Jason Li` leads back to the
  gateway, then the `Housing` wordmark, then a county picker.
- **The New Jersey page answers the reader's question** (#126): a measure picker over
  every published county ranking, sectioned into prices, affordability, incomes and
  jobs, and homes and people, and a five-year, ten-year or since-2019 window — a window a
  measure lacks is disabled and says why. Map and ranking table are one view.
- **An inline glossary** (#130): ACS, CHAS, Fair Market Rent, area median income, the two
  Zillow indexes and MOD-IV, defined where they appear, on hover and keyboard focus.
- **`caveat_scopes` on `GET /regions/{id}/summary`** (#123), from
  `hip.packets.scoped_caveats`: each caveat with the metrics it qualifies. Additive; the
  packet is unchanged.
- **`web/public/_redirects`**: `/regions/1` and its report now go to `/` (#127).

### Changed
- **Type** (#121): Public Sans and JetBrains Mono, self-hosted at build, replace the
  system font stack. No page asks Google for anything.
- **The region page**, one template for 21 counties, 564 municipalities and 548 ZIPs: a
  sectioned ledger of changes, each with a rank strip and its own period, the
  interpretation beside it with its treatment unchanged, the three trends as small
  multiples, and current values in sectioned tables. The population says what year it
  is from.
- **Caveats sit beside the figures they qualify** (#123): under the one row they concern,
  or lettered on several and set out under the table, on the region page and the report.
- **Shares read as percentages, multiples with ×, monthly money per month** (#124) —
  61.9%, 4.13×, $1,950/mo where the page said 0.62, 4.13 and $1,950.
- **The report** sections its tables like the region page, folds each source's releases
  into one row with its vintages, and states the non-commercial terms quietly.
- **The footer** groups sources by institution, and the non-commercial terms move to a
  plain line at the top right of every page (#128). NOTICE leads the MIT line.
- **Interaction states** on every link, button and select — hover, `:focus-visible`,
  `:active` — with 120ms colour transitions only under `prefers-reduced-motion:
  no-preference`.

### Notes
- The export is 456MB at 13,649 files, from 329MB: richer markup on every page. A rank
  strip drawn as one element per peer had tripled it before it became a background.
- The Markdown export still prints shares as ratios, because it is also the models'
  prompt (#124).

## [0.13.1] — 2026-09-11

Run `v3`, the re-benchmark, and the model order it set. Not a milestone.

### Added
- **`reports/evaluation/v3.md`**: eleven configurations of seven models over the packets
  Milestones 21 and 13 produced — 165 answers, all judged at effort `high`. Gemini 3.7
  Flash at low thinking is selected at 3.77/4.00; the binding found one unsupported
  figure in the run, a heading. About $6 in all: $5.63 of judging, under half the $11.70
  quote, and about $0.35 of generation.
- **`hip explain --prune`** (#119): deletes the covered regions' stored explanations
  from models neither on the preference list nor named in the run, and lists what it
  removed. Until now nothing deleted an explanation, so a model that left the list kept
  its readings on the site.
- **Refusal messages quote the words around each unbound figure**, because generation is
  not exactly repeatable and a second call may not reproduce the sentence.

### Changed
- **The preference list, from `v3`** (#118): Gemini 3.7 Flash at low thinking, DeepSeek
  V4.1 Flash with thinking off, Qwen 3.7 Plus, Gemini 3.1 Flash-Lite, then Gemma 4 E4B.
  Mistral Small 4 leaves — it scored below the local model — and with it the EU tier;
  DeepSeek V4 Pro leaves as DeepSeek retires it.
- **Two binding rules relax** (#120): a share written as a whole percentage ("47% of
  renters" for 0.4750) is a quotation, and the size of a negative value binds without a
  direction word. The first regeneration against the new order refused 10 of Gemini 3.7
  Flash's first 18 county explanations over them; `v3`'s results are unchanged.
- **Every county's explanations regenerated under the new order**: 105 readings from five
  models, every figure bound — 3,169 citations — and none refused. `hip explain --prune`
  removed the 63 readings of the three models that left, exported first. The live site
  changes at the next deploy.

### Fixed
- **`region_explanations.binding` stores SQL `NULL` for "no binding"**, not the JSON value
  `null`, which `IS NULL` does not match. The test fixture that restores explanations was
  writing JSON nulls, so each restored row counted as bound in SQL.

## [0.13.0] — 2026-09-11

Milestone 13, citation binding. Every figure in a model's explanation is bound to the
packet field, source release, period and match method that licensed it inside
`hip explain`, and prose stating a figure the packet does not carry is refused rather
than stored. The evaluation counts fabrication with the same code, so the rate a benchmark
reports and the rate at which the site would refuse a model's prose are one number.

### Added
- **`hip.packets.citations`** (#112): an index of every figure a packet licenses, and
  `bind()`, which resolves each number in a text to one field — with its character span,
  period, releases and match method — or reports it unbound. Measured on run `v2`'s
  answers against the packets their models were shown: 976 of 977 figures bound, 879 of
  them to exactly one field.
- **A publication gate in `hip explain`** (#113): prose with an unbound figure is refused
  and not stored; the closing summary counts refusals apart from failures, and the run
  exits 3. The first real run bound all 14 figures in Gemma 4 E4B's reading of Mercer
  County.
- **`binding` on `/regions/{id}/explanation` and `/regions/{id}/explanations`**, null for
  prose written before this release. Migration 0011 adds `region_explanations.binding`
  and `content_sha256`.
- **The dashboard marks every cited figure** and lists where each came from — metric,
  quantity, period, source and edition, match method — and says so when a reading's
  figures were never checked.
- **Packet 1.2** (#117): `start_release_id` and `start_match_method`, and `sources[]`
  listing the release behind the start of every change window. Mercer County's packet
  names 15 releases where it named 10; 1.1 packets still parse.
- **Scenarios keep their packet** (#115), and `hip eval run` and `hip eval check` grade
  against it rather than against today's warehouse. Neither needs Postgres any more.
- **A `Bound` column in the evaluation report**: how many of a model's answers
  `hip explain` would have published, for runs checked by binding.

### Changed
- **Staleness is decided on what a packet says, not on where it says it from** (#114). A
  re-download that mints a new release and moves no figure no longer marks prose stale:
  `hip explain` re-binds the stored prose instead of paying a model to rewrite it, and
  binds prose written before this release when its packet has not changed at all.
- **Five checking rules** (#116): decimals, percentages and amounts under 20 are checked;
  a quotation from the payload counts only as a whole token; a dropped sign is accepted
  beside a word that says which way the value moved; years match exactly; durations and
  hyphenated descriptors ("5-year", "4-person") are skipped. `v3`'s fabrication rate is
  therefore not comparable with `v1`'s and `v2`'s, which keep their stored checks and
  render unchanged.
- A county packet grew from about 25KB to 28KB and its Markdown rendering to about 2,200
  tokens; the 21 region reports each gained the five older releases their figures start
  from.

### Fixed
- `hip eval check --run v1` would have re-graded `v1` against today's warehouse and
  overwritten its checks; a run with no packet to check against is now refused (#115).
- **The checker read "pre-2018" as minus 2018** — the one unsupported figure `v2` charged
  to Mistral Small 4. A hyphen after a letter now joins a word, the typographic minus is
  read as a sign, and a comma after a figure is no longer part of it.
- The `[0.12.5]` heading below, lost when the 0.12.6 entry was written over it.

## [0.12.6] — 2026-09-11

Milestone 21. The five New Jersey sources the warehouse was missing: HUD Fair Market Rents
and CHAS, ACS tenure and vacancy, FHFA's all-transactions index, and building permits by
municipality. Eight metrics and 13,638 observations, to 351,295 across 31 metrics from 12
sources. No new key — both new HUD sources use the token the crosswalk already needed.

### Added
- **`hud_fmr`**, HUD's Fair Market Rents: the two-bedroom rent standard for all 21
  counties, fiscal years 2017-2026, from one statewide call per year, and each year dated
  as the fiscal year it is — FY2026 runs from 2025-10-01 (#106).
- **`fmr_to_income`**: rent burden against that published standard, for every county and
  ACS year — 105 values where the Zillow-based `rent_to_income` reached 19 counties. County
  level only, because HUD sets FMRs per area.
- **`hud_chas`**, HUD's CHAS tables, 2018-2022: renters paying over 30% and over 50% of
  income, and owners over 30% — the warehouse's first severe-burden and owner-burden
  measures — for 21 counties and 563 of 564 municipalities (#107).
- **`acs_homeownership_rate` and `acs_vacancy_rate`** from B25003 and B25002, for every
  county and municipality, 2019-2023 vintages. The warehouse held no ownership measure
  before (#108).
- **`fhfa_hpi_all_transactions`**: FHFA's all-transactions index for the state, 1975
  onward, read from the master file `fhfa_hpi` already fetches — the series FRED
  republishes as `NJSTHPI` (#109).
- **Municipal building permits**: `permits_total_units` for all 564 municipalities,
  2015-2024, resolved from the Census place file by its FIPS MCD code; 2024's municipal
  figures sum to the county total exactly, 36,596 units (#110).
- Packet caveats for Fair Market Rents (area-wide standards, a percentile change at FY2020,
  Small Area FMRs not shown) and for CHAS (one vintage, a year behind ACS).
- `HUD_API_TOKEN` in `.env.example`, which the `hud` source has needed since Milestone 9.

### Changed
- **Downloads can be paced, and a 429 waits before retrying** (#111). HUD allows 60
  requests a minute; the first municipal CHAS run stopped at release 101 because three
  instant retries all landed in the same window. The HUD adapters now pace at 1.1 seconds.
- **Reports say "top" and "bottom" for a metric with no good direction**, where they said
  "best" and "worst" by rank alone: a slow rise in home value is not the worst end. Both
  the Markdown report and the dashboard's print page.
- A county packet grew from about 14KB to 25KB — Mercer's carries 19 metrics, 22 current
  values, 10 sources and 7 caveats — and its Markdown rendering by a third, to about
  2,000 tokens. Every stored explanation is now stale, as planned: nothing new ships until
  the regeneration after run `v3`.

### Fixed
- The permits adapter's docstring claimed a missing year's file would not stop the run;
  it does, which is why the start year is explicit.

## [0.12.5] — 2026-09-11

Qwen joins run `v3`'s slate. Not a milestone; Milestone 21 has not started.

### Added
- **Qwen, a fourth hosted provider** (#105), through Alibaba Cloud Model Studio's
  International endpoint, as a contender for the China slot DeepSeek holds. What it
  brings is pinning: dated snapshots, where DeepSeek serves aliases it repoints. Not a
  fourth regime — Alibaba is Chinese too.
- **Four `v3` candidates**: `qwen3.7-flash` and `qwen3.7-plus` on the snapshots
  `qwen3.7-flash-2026-07-15` and `qwen3.7-plus-2026-05-26`, each at its default,
  thinking on, and with `enable_thinking: false`. Measured live on one county packet
  before the controls were recorded: thinking off took Flash from 2,497 output tokens to
  161 and Plus from 2,796 to 224, and every response named the snapshot requested.
- `DASHSCOPE_API_KEY` in `.env.example`, with a note on Alibaba's region-bound keys and
  the "Free Quota Only" switch.
- **The evaluation report names Qwen candidates sampled below Qwen's guidance**, as it
  names Gemini 3's (#104, #105): temperature 1.0 when thinking and 0.7 when not, from
  the model cards for Qwen 3.6 and 3.8 — Qwen publishes none for 3.7. `v1` and `v2`
  render unchanged.

### Changed
- `v3` grows from seven candidates to eleven — 165 generations and 165 judgments — and
  its judging quote from about $8 to about $12.

## [0.12.4] — 2026-09-11

Preparation for run `v3`, an audit of ARCHITECTURE.md against the code, and three guards
found while deciding `v3`'s payload format (Markdown) and sampling (temperature 0.0). Not
a milestone; Milestone 21 has not started.

### Changed
- **`hip explain --all` and `--model` publish only from a model that passed the latest
  judged run** (#102), as the preference list always has; until now either would
  publish from a model no run had measured. A model that cannot be used — unmeasured,
  routed, reconfigured, or its runtime missing — is skipped rather than fatal, and the
  run ends with one line per requested model. Exit status is 0 when every requested
  model's prose is current, 3 when some is, and 1 when none is; it used to be 0 even when
  generations failed. `--unbenchmarked` still overrides, now on every path.
- **"The latest run" means the latest judged one**, so a run still generating or waiting
  on its batch no longer makes every model ineligible for `hip explain`.
- **Every `hip eval` command names its run** (#103) — each defaulted to `v1`, the oldest
  frozen run — and `make eval` needs `RUN=`. **`hip eval scenarios` defaults to
  Markdown**, the payload `hip explain` sends. `v2` was built on the old JSON default
  with no `--format`, so it measured prose from packets the site never sends.
- **The judge grades at effort `high`, with `max_tokens` raised from 3,000 to 16,000**
  (#101). `v1` and `v2` were graded at `medium`; `v3` is the run boundary to change it
  at, since new packets already make it incomparable with `v2`. The ceiling rose because
  thinking and the verdict share it — at `high`, 3,000 would cut verdicts off mid-JSON —
  and headroom costs nothing unless it is used.
- **`hip eval cost` quotes output per verdict by effort** — 5,000 tokens at `high`, a
  planning figure — and prints the effort and the assumption beside the quote. It used
  to assume `medium`'s 2,000 whatever the effort.
- The evaluation report names the judge from its verdicts, model and effort, rather than
  from today's config. `v1` and `v2` render exactly as before.

### Added
- **Every verdict records `judge_effort`, `input_tokens` and `output_tokens`** — including
  one cut off after it arrived, because it was paid for — and `hip eval judge` prints what
  the batch was billed. `v2`'s $4.15 was only ever the quote.
- **`hip eval scenarios` refuses to rewrite a run's scenario set** once anything has been
  generated against it, and rebuilds a draft only with `--replace` (#103). Before, a bare
  `hip eval scenarios` rewrote `v1`'s without asking.
- **The evaluation report states what temperature 0.0 does not control** (#104): DeepSeek
  ignores it while its models reason, and Google recommends 1.0 for Gemini 3. Derived
  from the run, so `v1` renders unchanged; `reports/evaluation/v2.md` gains that
  paragraph and no figure changes.

### Fixed
- **A runtime missing partway through `hip explain` ended the command** for every model
  after it. It now skips that model and the rest run.
- **ARCHITECTURE.md described behaviour the code does not have**, in eight places:
  `acquire` isolating sources (one failure stops the rest), `load` rolling back one
  source (it commits all or none), a failed `analyze` emptying the derived tables (it
  keeps the previous ones), a read-only database role (the API connects as the
  pipeline's own), "nothing imports `api`" (`hip/publish.py` does, by design), "no AI
  layer", area-weighted ZIP allocation (HUD weights since Milestone 9), and provenance on
  every response (`/rankings` and `/compare` carry none). The API table gains the three
  endpoints it omitted, the schema sketch was regenerated from the live tables, and the
  status block, system shape, module layout and figures now describe 2026-09-10.

## [0.12.3] — 2026-09-10

Milestone 20. How hard a model thinks becomes part of its configuration instead of a
default nobody chose. Run `v2` compared seven models each at its vendor's default, and
the defaults differ enough to decide a cost column on their own — DeepSeek thinks at high
effort unless told otherwise and spent 93% of its output there, Mistral none. A
lower-effort setting is now its own candidate with its own id, sent in each provider's
shape and recorded on every answer, so `v3` can measure it rather than a report merely
describe it. No benchmark was run.

### Added
- **`reasoning_effort` on every candidate** (#98) — `default`, `disabled` or `low`.
  `default` sends no control, so every existing candidate's request is byte-identical to
  what `v2` sent; `disabled` reaches DeepSeek as `thinking: {"type": "disabled"}`, and
  `low` reaches Gemini as `thinkingConfig.thinkingLevel`. Config refuses a setting a
  local runner cannot send or a provider does not offer (#99).
- **`Generation.reasoning_effort`**, recorded on every answer, failures included, rather
  than read back from config. `v1` and `v2` records parse as `default`, which is what
  they were.
- **Two candidates for run `v3`**: `deepseek-flash-nothink` and `gemini-3.7-flash-low`,
  unbenchmarked and off the preference list.
- **An Effort column in all four tables of the evaluation report**, and on the
  selected-model line. A `disabled` answer that still reported reasoning tokens is
  flagged, and a model sent two efforts under one id is excluded from selection.

### Changed
- **Eligibility to write follows the configuration, not the name** (#100). `hip explain`
  skips a model configured at an effort its benchmark did not measure — through
  `resolve`, and through `--all` and `--model`, which bypass it. Flipping the effort on a
  listed model can no longer publish prose from a setting nobody measured.
- **`hip eval run` refuses to resume a candidate under a changed effort** rather than
  appending answers made one way to answers made the other under one id. A new setting
  is a new id, or `--restart`.
- **`hip check-config` rejects two ids for one configuration** — the same ref at the same
  effort in one cohort, which is what a variant copied from its base and left unchanged
  looks like.
- **`reports/evaluation/v2.md` re-rendered.** No figure moved; every table gains an
  Effort column reading `default`, and the paragraph above the cost table is computed
  from the run.
- `hip eval models` prints each candidate's effort, and `--probe` sends it.

### Fixed
- **The evaluation report printed `v2`'s facts into every run.** The paragraph above the
  quality-per-dollar table was written into the renderer — `v2`'s reasoning shares and a
  2026-09-06 measurement that no artifact in the run directory holds — so it broke the
  report's own promise to recompute from its files, and `v3`'s report would have carried
  `v2`'s numbers.
- **The winner and eligibility to write were two copies of one rule.**
  `passed_benchmark` restated `select_winner`'s predicate while its docstring called the
  two shared; both now call `meets_the_bar`.

### Measured
- **Live, 2026-09-10, on Mercer County's packet, one call each.** DeepSeek V4.1 Flash
  with thinking off: 512 output tokens against 5,693, reasoning 0 against 5,068, for an
  answer of the same length — 5.8x cheaper. Gemini 3.7 Flash at `low`: 565 against
  2,655, thinking 0 against 2,083 — 2.9x cheaper. One call per configuration; quality is
  `v3`'s question.
- **Gemini 3.7 Flash refuses `thinkingLevel: minimal`** —
  `400 Thinking level MINIMAL is not supported for this model` — though its documentation
  offers `minimal` for Flash, and it documents no off switch. `--probe` caught it before
  any run, so the variant is `low`.

## [0.12.2] — 2026-09-10

Milestone 22. DeepSeek began retiring models by routing their names to a successor rather
than withdrawing them, and the platform could not tell: a routed request returns HTTP 200
and a good answer from a different model, so nothing failed, and a regeneration would have
stored the retired model's name above another model's prose. Every hosted response is now
checked against the model that was asked for. No benchmark was run — that waits until
Milestones 20, 21 and 13 have landed.

### Added
- **Substitution detection** (#95). The served model each provider reports (`model`, or
  Gemini's `modelVersion`) is compared with the requested ref; a mismatch is recorded as an
  error naming both, with the billed tokens kept and the text never used.
  `Telemetry.served_model` and `system_fingerprint` record which model answered and, where
  DeepSeek sends one, which backend — the only trace an unversioned alias leaves when it is
  repointed without its name changing.
- **`resolve(probe=True)`**, which `hip explain` always uses (#96), and a one-probe-per-model
  check for explicit `--model` and `--all` runs.
- **`deepseek-flash`** (V4.1 Flash) as a candidate at peak rates of $0.30/$1.20 —
  unbenchmarked, so not on the preference list.

### Fixed
- **A withdrawn pin never actually fell through the preference list** (#96). Availability
  was a check that a key was set, which a withdrawn model passes, so it resolved as
  available and then failed every region; a routed model never failed at all. Documented
  as working since 0.12.0.
- **`truncated_reasoning` missed every DeepSeek cutoff** (#97), because DeepSeek reasons in a
  separate field the tag-based check never read. Three empty `v2` answers that spent all
  6,000 tokens reasoning were recorded as not truncated.
- `hip eval models --probe` checked that text came back, which is exactly the test a routed
  model passes. It now checks which model answered first.

### Measured
- **Live probe of every hosted candidate, 2026-09-10**: `deepseek-v4-flash` flagged as a
  substitution (answered by `deepseek-flash`); the other six passed, with no false
  positives — Gemini and Mistral both report exactly the pinned ref.

## [0.12.1] — 2026-09-06

Milestone 19. Every county page now carries five models' readings of the same packet,
switchable by the reader. The numbers underneath each one are identical bytes — the
packet hash every row is pinned to guarantees that — so every difference a reader sees is
the model's own. SPEC requires that a reader can tell interpretation from measurement;
a disclaimer asserts that, and five models disagreeing about one packet shows it.

### Added
- **`region_explanations` keyed on the model** (migration 0010), with a `rank` column
  carrying preference-list position. `rank` exists because `API_MAY_IMPORT` is
  `{warehouse, packets}`, so the API cannot read config to order five explanations and
  the ordering has to travel with the rows (#91). Staleness stays per row, so one
  model's reading can be current while another's is stale.
- **`GET /regions/{id}/explanations`**, returning every model's reading in rank order,
  published as `regions/{id}/explanations/{window}.json` beside the existing singular
  artifact (#92).
- **`hip explain --all`**, generating one explanation per candidate on the preference
  list; `--model` now repeats. Staleness is tracked per region *and* model, so a partial
  run resumes rather than restarting.
- **A switcher on the interpretation panel**, a radiogroup rather than a tablist — five
  answers to one question, so arrow-key semantics come free. It states the claim the
  design depends on: every option describes the same figures from the same packet.
- **Per-cohort generation limits**, separate from the evaluation's and never applied to
  it (#93). A common evaluation budget is what makes the benchmark comparable; a
  generation budget only has to let the selected model finish a paragraph, and that is a
  property of the runtime — 12,288 context tokens is Gemma's window on this machine and
  describes nothing about a hosted model's.

### Changed
- `GET /regions/{id}/explanation` answers `ORDER BY rank LIMIT 1` instead of
  `scalar_one_or_none`. Response shape is deliberately unchanged: it is a published
  contract with an artifact tree behind it whose purpose is being consumable.

### Measured
- **105 explanations**, five models over 21 counties, $0.86.
- **DeepSeek V4 Pro failed silently at the evaluation's output budget** — an empty answer
  for 12 of 21 counties, each returned as HTTP 200 with a well-formed body. At 12,000
  tokens it still failed 2; Bergen County then completed the identical packet in 7,871
  under a 24,000 ceiling, making this variance in reasoning length rather than a
  threshold. The ceiling is now 24,000 and costs nothing, because billing is per token
  emitted and a ceiling is not a reservation.

## [0.12.0] — 2026-09-06

Milestone 12. The explanation layer runs on hosted inference by default, chooses its
model from an ordered preference list resolved at generation time, and falls through to
the local runtime when no vendor can be reached. Six hosted candidates across three
regulatory regimes were benchmarked against the local baseline on the Milestone 8
scenarios and rubric; **Gemini 3.7 Flash** was selected on measurement at 3.56/4.00 with
no fabricated figures.

The milestone also found three defects that had nothing to do with inference and
everything to do with whether a refresh works at all. Two of them meant `make pipeline`
could not ingest new data for any source whose vintage is the string `current`, silently,
and had been unable to since the sources were first loaded.

### Added
- **`HostedRunner`** — DeepSeek, Gemini and Mistral behind one `ModelRunner`, dispatched
  by a per-provider dialect over raw `httpx` (#78). Retry with jittered exponential
  backoff on 429 and 5xx, honouring `Retry-After`; 4xx is not retried.
- **An ordered preference list** (`generation.preference`), resolved at generation time
  to the first benchmarked candidate that is currently reachable and ending at the local
  model, so no vendor decision can stop `hip explain` from running. Only models that
  passed the benchmark are eligible, checked where the run results are.
- **Bounded concurrency for hosted cohorts** (#82). Local cohorts stay sequential for the
  memory reason that put them that way; concurrency is a property of the cohort, not of
  the run loop. Generations are written in plan order however requests interleave.
- **A quality-per-dollar column** in the evaluation report (#83), priced from each
  provider's own token counters and per-candidate rates in config, so the column and the
  invoice are computed from the same numbers.
- **A staleness gate on `hip explain`** — regions whose stored prose was written from
  these exact numbers are skipped, with `--force` to override. Verified: a second run
  immediately after a full regeneration writes 0 and reports 21 already current.
- **`hip eval models --probe`** — calls each hosted candidate once rather than trusting
  the provider's own model listing (#86).

### Fixed
- **`hip land` silently dropped a month of Zillow data** (#89). `parquet_path` keys on
  vintage, which for Zillow is the literal string `current`, so every release resolved to
  one path and the lander skipped because the file existed. Zillow's August release
  carried a `2026-07-31` column that the raw tier stored correctly and the warehouse
  never saw. Landing now compares the producing release's sha256, recorded in a sidecar.
  After re-landing: 335,927 → 337,552 observations, and real figures moved — Mercer
  County's home value index at $450,985 against $453,317, a month-over-month decline.
- **Floating-point non-associativity moved the derived release digest on every run**
  (#88). `_affordability` averaged the Zillow numerator over `double precision`, and the
  sum depends on the order the executor aggregates rows — which changes when `load`
  rewrites the heap. Four consecutive runs over an identical warehouse produced four
  digests; 19,027 of 24,956 groups differ between `avg(value)` and `avg(value::numeric)`.
  #73 fixed the half of this in `analyze`; this was the half in the arithmetic. Without
  it the staleness gate above would have answered "stale" for all 21 regions forever.
- **`Telemetry.generation_tokens` meant three different things** (#90). Gemini reports
  thinking separately from the answer and bills both; the OpenAI-shaped providers fold it
  in; Ollama's `eval_count` covers both. Surfaced as a 237% reasoning share, and it
  understated the selected model's cost by 58% — $8.11 against $12.83 per thousand
  generations.
- **`hip eval cost` under-reported by 15–60%**, then again by 25% on a larger packet. It
  assumed a fixed prompt size; a constant was wrong twice, because the judge prompt is
  dominated by the packet and packet size is a property of the run. It now builds the
  real prompts for the run being priced.
- **Evaluation runs were ordered lexically** (#85), so `v10` sorted before `v2` and
  `hip explain` would have picked an older run's winner. Ordered by modification time.
- **The winner gate was an absolute error count** (#81). Right for a local runtime, where
  an error means the model could not run; one 429 that outlived four retries would have
  disqualified a winning hosted candidate. Now a rate, at one generation in fifteen.
- **Cohort names were hardcoded inside the runners** (#79), which three providers behind
  one class cannot survive.

### Changed
- The evaluation report, the API disclaimer, and the judge's system prompt no longer
  describe the explanation layer as local. Changing the judge prompt changes scores, so
  Gemma 4 E4B was re-judged in the same batch as the hosted candidates rather than
  compared against the stored `v1` verdicts.
- `quantization: hosted` records what is actually known about a hosted model's precision,
  and the four-bit invariant applies only to local cohorts (#87).

### Measured
- **Run `v2`**: 105 generations from 7 models, 0 failures, 105 judgments, $4.15.
  Gemini 3.7 Flash 3.56, DeepSeek V4 Pro 3.47, Gemini 3.1 Flash-Lite 2.98, **Gemma 4 E4B
  2.90**, Mistral Small 4 2.87, DeepSeek V4 Flash 2.76, Mistral Large 3 2.68. The local
  fallback beat three of six hosted candidates, and the cheap Mistral tier beat the mid
  one — Milestone 8's finding that capability does not predict quality here, replicated.
- **A New Jersey regeneration** costs $0.26 for the 21 counties and $10.56 for all 1,133
  regions at the selected model, against $0.80 at Gemini 3.1 Flash-Lite. Thinking
  dominates the winner's output and barely scales with region size, so full NJ is 40x the
  county bill rather than the 4x packet sizes suggest.

## [0.11.2] — 2026-09-06

A review of the whole codebase before Milestone 12 opens. Five defects, four of them in
provenance and one in the analytics itself, and between them they explain something the
platform had been reporting for weeks without anyone reading it as a fault: every one of
the 21 stored explanations was flagged stale, all of the time.

None of it was Zillow revising its indexes, which is the cause the roadmap had assumed
and planned a fix for. `hip analyze` was stamping a new release with the wall clock on
every run, and `hip.analytics.compute` was picking window endpoints in an order that was
not total. So the packet hash moved on every run, whether or not a number did — which
made the staleness signal Milestone 12 is built on unable to carry information.

### Fixed
- **`hip analyze` minted a `hip_derived` release per run, moving every packet hash**
  (ARCHITECTURE #73). The release is now content-addressed over the derived rows, so an
  unchanged rebuild reuses it and a real change makes a new one. Measured: a second
  `analyze` plus `pack --report` over an unchanged warehouse now produces a
  byte-identical set of 21 reports and 21 packets, where before every report showed a
  provenance diff with no figure behind it. `analyze` also prunes derived releases no
  fact cites — there were 15, one per run since August, all listed by `GET /sources`.
- **Window selection was nondeterministic, so published figures could differ between two
  runs over identical data** (#77). `DISTINCT ON` ordered candidate observations by
  distance to the window target alone, and a target sitting between two observations is
  equidistant from both — 5,606 groups in New Jersey. `window_start`, `start_value`,
  `pct_change` and `cagr` were whichever row the scan reached first. Three consecutive
  runs produced 19,527, 19,530 and 19,529 change rows; they now produce 19,531 every
  time. Found while verifying the fix above, and the reason that fix alone was not
  enough.
- **Every BLS observation cited Atlantic County's file** (#75). A keyed staging model
  wrote its region level into `layer`, so the loader's exact `(source, layer, vintage)`
  lookup never matched and fell through to the first release of that vintage. The
  models now carry `release_layer`, the layer of the file the row arrived in.

  | Source | Releases | Cited before | Cited after |
  |---|---:|---:|---:|
  | bls | 21 | 1 | 21 |
  | hud | 107 | 5 | 105 |
  | census_acs | 10 | 5 | 10 |

  HUD's two uncited releases are the crosswalk files, which feed `region_crosswalk`
  rather than facts. ACS municipal rows now cite `cousub` instead of the county file.
- **`GET /sources` published file sizes under the name `row_count`** (#74) — the
  national ZCTA file as 529,118,424 rows, NJ MOD-IV as 1,156,147,940. Both callers
  passed `release.size_bytes`. Counted from the landed Parquet instead, which DuckDB
  answers from the footer: 33,791 ZCTAs, 3,481,240 parcels, 240 monthly observations per
  BLS county series. Re-recording a release now corrects `row_count` and deliberately
  never touches `fetched_at`, which packets quote.
- **API keys were written into raw filenames and manifests** (#76). Census and FRED
  accept a key only as a query parameter, and the filename was the URL's last segment
  while the manifest serialised the whole ref — so `data/raw/` held 32 manifests quoting
  live keys and files named `...?registrationkey=<key>`. Filenames now drop the query
  string, manifests record a redacted URL, and a failed download is raised `from None`
  with a redacted message, because httpx renders the failing URL into its traceback.
  Nothing published ever contained a key. Cached releases are unaffected and nothing
  re-downloads.

### Added
- `tests/test_analytics.py` — the rebuild is asserted to be idempotent in the sense that
  actually matters: same releases, same packet hash, no run timestamp in a packet, no
  unreferenced derived releases. 289 Python tests pass, up from 272.
- A structural test that every model in `KEYED_MODELS` declares `release_layer`, because
  the failure mode it guards is silent rather than loud.

### Documented
- Known Limitations gains the two provenance imprecisions that remain and are not worth
  a schema change: a net migration figure cites one of the two files it is computed
  from, and `census_tiger` records its `layer` as a ref key.
- **The published build figures were a release out of date.** README and ARCHITECTURE
  still quoted the 0.11.0 export at 11,375 files and 261MB; the footer added in 0.11.1
  put a fifth RSC payload on every route and had only been recorded in TODO. Re-measured
  from a real `make publish`:

  | Tree | Files | Size |
  |---|---:|---:|
  | `dist/artifacts` | 5,846 | 96 MB |
  | `dist/site` | 13,647 | 316 MB |

  That is 68% of Cloudflare Pages' 20,000-file free tier, and it moves the nine-state
  projection from roughly 102,000 export files to roughly 123,000 — past the
  100,000-file paid ceiling rather than just under it, which is the number Milestone 14
  has to plan against.

## [0.11.1] — 2026-09-05

Everything the first public deployment surfaced. Publishing the site was what turned
three latent problems into visible ones: a licence condition nothing was satisfying, a
set of links nobody had followed, and a build cache that could ship a stale page.

### Added
- **`GET /sources`** (ARCHITECTURE #71) — the source registry with the releases actually
  ingested, and the last endpoint in the API table that had no implementation.
- **A site-wide attribution footer**, rendered from that endpoint. Attribution is a
  condition of Zillow's licence rather than a courtesy, and before this only report pages
  carried it, because a packet ships its own sources table. The landing page displayed a
  `zhvi_sfr` choropleth and ranking while naming no source at all. Coverage went from
  1,671 pages to all 2,273. Not `print-hide`: a report saved as a PDF carries the same
  restriction as the page it came from, and that copy is the one most likely to be
  forwarded to somebody who never saw the site.
- **`NOTICE`** separating the two sets of terms this repository ships under. MIT covers
  the code; data and everything derived from it — the committed county reports, the
  packets, the published artifacts — stay under each publisher's terms. Generated from
  `config/sources.yml`, which is the registry the pipeline, the API, the packets, and the
  footer all read.
- **`regions.name_lsad`** (migration `0008`, #70) — TIGER's `NAMELSAD` beside `NAME`.
  New Jersey reuses 30 municipality names; `parent_id` resolves most, but four pairs
  share a name *and* a county — Andover borough/township in Sussex, Boonton
  town/township in Morris, Bordentown city/township in Burlington, Washington
  borough/township in Warren — and were separable only by GEOID. Loaded ahead of
  Milestone 17 because it is a pipeline and schema change, not a frontend one. `name`
  is unchanged, so no
  published label moved.
- **`sources.homepage`** (migration `0009`, #72) — the page a reader should visit, where
  that differs from the canonical root the packet records.

### Fixed
- **Five of twelve source links led somewhere broken or machine-facing.**
  `api.census.gov/data` returned JSON, `api.bls.gov/publicAPI/v2` and
  `api.stlouisfed.org/fred` returned 404 in a browser, HUD's API root asked for a
  sign-in, and the MOD-IV link had rotted — New Jersey retired that page and the tax
  list now lives on NJGIN. That last one went unnoticed because the adapter fetches
  from an
  ArcGIS service and never used the configured URL. `url` is deliberately unchanged:
  it is part of the published packet contract, and repointing it would silently rewrite
  the provenance every packet carries.
- **`make publish` could ship a stale page from a warm cache.** Next's incremental cache
  is keyed on source rather than on data fetched during the build, so a component whose
  markup barely changed but whose API response had gained a field was served from
  cache — which is how the corrected footer first built with no `href` on any link,
  while
  `dist/artifacts/sources.json` beside it held the right values. `make publish` now
  removes `web/.next` first. Publishing is not a dev loop.
- **The README attributed `GET /regions/11/report` to Bergen County.** Region 11 is
  Mercer; Bergen is region 8.

### Documented
- **Published URLs key on `region_id`, a surrogate key**, and the manifest now records
  `region_id → geoid` so a publish refuses to overwrite a tree whose ids have been
  reassigned — which a database rebuilt from empty would do.

## [0.11.0] — 2026-09-05

The platform leaves `localhost`. New Jersey is served from `housing.jasonli.app` with
no database and no application server in production — the warehouse ran once, on a
laptop, and its answers were saved.

That is the whole idea: every endpoint is a pure function of a warehouse that changes
only when the pipeline runs, so the API does not need to be *running*, it needs to have
*run*. What is deployed is 5,844 recorded answers and 11,375 pre-rendered pages.

### Added
- **`hip publish`** (ARCHITECTURE #67) — renders the enumerable API surface to files
  whose paths mirror the endpoints. Artifacts are produced by replaying the API's own
  ASGI app rather than re-querying the warehouse, so a published file cannot drift from
  the endpoint it claims to mirror. `tests/test_publish.py` asserts byte-identity.
- **Window as a path segment** — `/regions/8/summary?window=5y` becomes
  `regions/8/summary/5y.json`, because a static file cannot vary on a query string.
  Chosen so a second window later adds files instead of moving every existing URL.
- **A manifest** carrying a sha256 per artifact, the endpoints that cannot be published
  and why, and a `region_id → geoid` map.
- **`has_data` on `/regions`** — partitions the spine exactly: 1,135 regions carry an
  observation, 2,231 do not, and every one of the 2,181 tracts is empty. It exists so
  the static build can ask over HTTP which pages to generate rather than reading the
  publisher's output or rendering blank tract pages.
- **Static export of the dashboard** (#68) — `output: "export"`, `generateStaticParams`
  over the same 1,135 regions, 2,273 pages in 16 seconds.
- **`make publish`** builds both halves into `dist/`; **`make deploy`** syncs artifacts
  to R2 and the site to Pages; **`make check-dist`** refuses to deploy a tree that is
  incomplete or that has `localhost` baked into its links.
- **A region-identity guard** — `hip publish` compares `region_id → geoid` against the
  previous manifest and refuses to overwrite a tree whose ids have been reassigned.

### Changed
- **The API's connection pool is sized explicitly** at 20 with 20 overflow (#69).
- **HTML and data artifacts deploy to two origins** (#68), addressed by
  `NEXT_PUBLIC_ARTIFACT_URL`. Measured: the export is 11,375 files and 254MB against
  5,844 artifact files and 84MB, and static hosts cap files per deployment where object
  stores do not.

### Fixed
- **The API could be taken down by six concurrent clients** (#69). SQLAlchemy's default
  pool of 5 plus 10 overflow was never chosen, only never reached: until the export
  existed the only client was a dashboard serving one reader at a time. Six parallel
  workers exhausted it, requests queued the full 30-second pool timeout, renders passed
  their own 60-second deadline, Next retried, and the retries kept the pool empty. The
  API stopped answering `/health` and the build failed at 1,641 of 2,273 pages. The
  export found it; a public deployment would have been the alternative discoverer.
- **`/rankings` returned 422 for every value ranking during publish.**
  `region_rankings` stores those under the sentinel window `latest`, which is storage
  vocabulary the endpoint's `Window` literal does not accept. Caught by the publish
  gate rather than shipped as 47 missing files.
- **The README attributed region 11 to Bergen County.** Region 11 is Mercer; Bergen is
  region 8. `region_id` is a surrogate key with no relationship to a GEOID.

### Documented
- **Published URLs key on a surrogate key.** `warehouse.load` upserts on
  `(level, geoid)` and never reassigns, so ids survive reloads and new states — but not
  a database rebuilt from empty, which is what `HIP_PGDATA` pointed at a fresh directory
  produces. The manifest guard turns that from a silent wrong answer into a refused
  publish. Keying published URLs on GEOID is the durable fix and is not in this release.
- **Pre-rendering breaks on file count before storage or bandwidth** (#68). At Northeast
  scale the export is roughly 100,000 files; beyond that, region pages have to render in
  the browser from the artifacts instead of being pre-rendered.

## [0.10.0] — 2026-09-02

First milestone of Version 2, and the smallest one on the plan. It answers a question
nobody could answer before: what does one state cost? Not in throughput — `mac-sitrep`
has profiled `make pipeline` since 2026-08-28 — but in bytes left on disk afterwards,
split by storage tier and by state. That is the figure Milestone 14 multiplies by nine,
and New Jersey's is now published rather than guessed at.

The milestone was re-scoped mid-flight. It was planned as per-stage timing plus disk
relocation, on the premise that disk pressure was the constraint. Reading the repository
showed both halves of that were wrong: sitrep already measures time, CPU, RAM, and I/O,
so a second harness would have produced rival numbers in the same README; and the disk
argument did not survive the measurement, since the two largest items under `data/` —
1.1 GB of NJ MOD-IV and the 529 MB national ZCTA layer — do not grow when states are
added. What survived was a latent path defect and a genuine measurement gap.

### Added
- **`hip footprint`** (ARCHITECTURE #66) — bytes per storage tier, per warehouse table,
  and per state, with `--json` for capturing into a document. Postgres is included
  because it lives inside Docker's disk image, invisible both to sitrep's process
  accounting and to `du` against `data/`. Degrades to the filesystem half when Postgres
  is unreachable, matching `warehouse.db.probe` — a capacity question should not require
  `docker compose up`.
- **`HIP_REPORTS_DIR`** — reports are now located by their own setting.
- **`HIP_PGDATA`** — relocates the Postgres data directory, read by
  `docker-compose.yml`. Defaults to the existing `pgdata` named volume, so a warehouse
  that is already loaded stays untouched until someone opts in.
- **Seven per-stage scenarios** in `.sitrep/project.json`, so the existing profiler
  reports which stage dominates instead of only the eight together. `acquire` is
  deliberately excluded: it returns cached releases without touching the network, so
  profiling it measures a hash check rather than a download.
- **Storage Footprint section in the README**, measured for New Jersey: 3.1 GB across
  the filesystem tiers plus 339.3 MB in Postgres, 3.4 GB in total. `regions` is 40 kB
  per row because it carries PostGIS geometry, which is why a state's cost tracks how
  finely it is subdivided rather than how much history it holds.
- **`make data-dirs`**, which creates the storage tiers wherever the config points them.

### Changed
- **Storage locations are settings, never derivations** (ARCHITECTURE #65).
  `Settings.reports_dir` was a property returning `data_dir.parent / "reports"`; it is
  now a field defaulting to the repo root. The default is byte-identical to what the old
  expression returned, so nothing moves for anyone who does not set the variable.
- **`make setup` no longer hardcodes `data/`** — it asks the config where the tiers are,
  so a setup run with `HIP_DATA_DIR` set does not leave an unused `data/` in the repo.
- **`~` is expanded** in `HIP_DATA_DIR`, `HIP_CONFIG_DIR`, and `HIP_REPORTS_DIR`, which
  would otherwise have created a directory literally named `~`.

### Fixed
- **Relocating the data root silently relocated `reports/` with it.** Because
  `reports_dir` derived from `data_dir.parent`, pointing `HIP_DATA_DIR` at an external
  volume would have taken the 21 git-tracked county reports and the evaluation report
  off the repo, breaking every README link to them. Dormant until someone moved the data
  root, which is exactly what this milestone was going to make easy.

### Documented
- **The published pipeline timing is a warm run.** `hip acquire` returns cached releases
  unless `--force`, so the 22-second figure re-processes data already on disk and
  downloads nothing. Cold-run cost — what adding a state actually incurs — has never
  been measured. Recorded in the README and in Known Limitations.
- **`make pipeline` always dirties 21 tracked files**, because `analyze` writes a new
  `hip_derived` release stamped with the run time. The reports are correct; the diff is
  noise.

## [0.9.0] — 2026-08-14

The last milestone of Version 1, and the first time a model touches the platform. Eight
local candidates answered the same five questions about the same real analysis packets;
every figure they stated was checked against the packet deterministically, and Claude
graded only what counting cannot reach. **Gemma 4 E4B (Q4_K_M, Ollama) was selected** —
3.21/4.00 weighted, 0.0% unsupported figures, 3/3 correct refusals, 28.6 tok/s — and it
now writes the explanation shown on every county page, labeled as interpretation.

Three of the four harness bugs found along the way would have published a wrong result.
They are listed under Fixed because that is what they were, and because the anchor pair
that caught the largest one is the reason the report can be trusted at all.

### Added
- **Evaluation harness** — `hip eval scenarios | run | check | judge | report | models |
  show | cost`. Five standardized scenarios are built from real analysis packets and put
  through eight local candidates across two runtimes, with sampling pinned identically
  on both sides so the comparison is not a stochastic sampler against a greedy one.
- **One `ModelRunner` protocol** over Ollama and MLX-LM (ARCHITECTURE #57). Each
  implementation normalizes its runtime's telemetry and declares what it cannot report:
  MLX exposes a true allocator peak, Ollama only process RSS, and `memory_basis` says
  which a figure is rather than letting a reader assume they are comparable.
- **Deterministic numeric verification** (#58) — every figure a model states is matched
  against the packet it was given, so hallucination rate is counted rather than graded.
  Claude scores only what a reader can judge: grounding, caveat handling, usability.
- **Reasoning normalization** — Ollama splits reasoning into a `thinking` field while
  MLX leaves `<think>` inline, for the same model and prompt. Both are reduced to one
  answer before grading, including the unterminated case where the budget ran out
  mid-thought. Reasoning tokens are measured as cost and never graded as quality.
- **`region_explanations` and `GET /regions/{id}/explanation`** (migration `0007`, #60)
  — `hip explain` generates a short narrative per region with the selected model and
  stores it with the model, the runtime, and `packet_sha256`. The response carries
  `kind: "interpretation"`, names the model, and reports `stale` when the numbers have
  moved since the text was written.
- **Explanation panel** on the region page, styled as commentary rather than as another
  data card, with attribution in the heading. Renders nothing when no explanation
  exists — the dashboard is fully usable with no AI layer at all.
- **`config/evaluation.yml`** — candidates, scenarios, rubric and weights, and judge
  settings as product configuration, cross-checked by `hip check-config`.
- **`make setup-eval` and `make eval`**, plus the optional `eval` dependency group.

### Fixed
- **Neither runtime was applying the models' instruct formatting.** MLX-LM's
  `stream_generate` takes a raw string and does not template it; Ollama models imported
  with a bare `FROM` carry `TEMPLATE {{ .Prompt }}`. Untemplated, a model never emits
  its end-of-turn token: the same Qwen3-8B at the same precision reported 89 stated
  figures on one runtime and 1,461 on the other, with 3/3 correct refusals against 0/3.
  Prompts now go through `apply_chat_template` on MLX and `/api/chat` on Ollama. Caught
  by the matched anchor pair, which is what the anchors are for.
- **A thinking model returned nothing at all through `/api/generate`.** gemma-4-12B
  produced an empty string for every prompt — including "Reply with exactly: OK" — while
  consuming the whole token budget, because its output goes to a reasoning channel the
  raw endpoint never populates. The same call on `/api/chat` returns its reasoning.
- **`.env` was never loaded into the process environment.** pydantic-settings reads it
  only for `HIP_`-prefixed settings, so every source credential and the judge key —
  all resolved with `os.environ.get()` — ignored the file that `.env.example`, the
  README, and the judge's own error message all told you to put them in.
- **The judge's rubric schema was rejected by the API.** Structured outputs do not
  support `minimum`/`maximum` on numbers, and the rejection lands per request at
  submission: the first batch returned 105 errors for 105 requests. Scores are an enum
  now, and `collect_batch` carries the API's message through instead of recording only
  the result type.
- **The explanation API tests deleted real data.** They pick the top-ranked county and
  delete its row to exercise the 404 path, against the developer's own warehouse, so
  running the suite after `hip explain` silently destroyed one county's explanation.
  An autouse fixture now snapshots and restores it.
- **The numeric checker counted correctly-cited dates as fabrications.** `2019-12-31`
  was decomposed by the number pattern into 2019, -12, and -31, so every citation of a
  window produced three phantom "unsupported" figures. Measured on a real run: 33 of 148
  figures reported unsupported for gemma-4-E4B, against 0 of 74 after the fix. Two
  related false positives went with it — a number inside a metric *name*, and a year
  echoed from the question while correctly declining to answer.
- **The output budget truncated reasoning models specifically.** At 1,600 tokens
  Qwen3-8B wrote 5,747 characters of reasoning, hit the cap, and returned an empty
  answer. Grading that as a zero would have biased the entire comparison against
  reasoning models, which is the confound the milestone exists to avoid.

### Known gaps
- **The deterministic fabrication gate never bound.** Every judged model came in under
  the 5% bar, so the winner was decided on rubric score alone. The gate makes the
  ordering safe to state; it did not have to fire this time.
- **`completeness` and `caveat_handling` are the weakest criteria for every model** —
  2.1 and 2.5 even for the winner, against 3.8 for factual accuracy. Local models quote
  the packet accurately and then leave out much of what it supports.
- **The evaluation covers three counties and one payload format.** Markdown only; the
  JSON-vs-Markdown comparison the 3x token gap motivates has not been run.
- **`gemma-4-e4b-mlx` cannot be loaded** by mlx-lm 0.31.3 (`Received 126 parameters not
  in model` — the E4B MatFormer architecture). All 15 of its generations are recorded
  as errors, and it costs one of the two anchor pairs.
- **Three candidates do not converge at a 6,000-token budget** — `phi-4-mini-mlx` on
  15 of 15, `qwen35-9b-mlx` on 13 of 15, `gemma-4-12b-q4` on 6 of 15 at 8.6 minutes per
  attempt. Doubling the budget from 3,000 changed the first two not at all.
- **The evaluation samples three counties**, not all 21. Widening it is a flag, at one
  generation per model per question.
- **Refusal detection is a heuristic** — a phrase list plus a length ceiling, tuned to
  under-report rather than credit a decline that was never made.
- **The numeric checker verifies existence, not correct use.** A packet figure attached
  to the wrong metric passes the count and is the judge's to catch.
- **`uv sync` removes unlisted groups**, so `make setup` uninstalls `mlx-lm` and
  `anthropic`; `make setup-eval` is the one that installs them.

## [0.8.0] — 2026-08-13

The parcel tier arrives, and with it the housing *stock* — how much of it there is, how
old, on what lots — which nothing else in the warehouse measured. It also forced two
things the platform had been deferring: ranking by value rather than only by change, and
a provenance defect that had been shipping a caveat in every packet.

### Added
- **Milestone 7 — 3.48M NJ parcels.** `hip.sources.nj_modiv` acquires the statewide
  parcel/MOD-IV composite from NJGIN's ArcGIS Feature Service in 1,741 `OBJECTID`-window
  requests (~32 minutes, 1.16GB NDJSON, 67MB Parquet). The parcels stay in Parquet and
  DuckDB; only aggregates reach Postgres.
- **Six municipality assessment metrics** — median assessed value, residential parcel
  count, median year built, median lot size, vacant land share, and apartment share,
  computed in DuckDB for 554 of 564 municipalities.
- **`region_identifiers` is populated at last.** 554 NJ municipal codes under scheme
  `nj_cd_code`, the column Milestone 1 created and left empty pending exactly this
  source. A future NJ source keyed on `CD_CODE` now joins without name matching.
- **Value-based rankings** — `region_rankings.basis` distinguishes `change` over a
  window from `value` at the latest observation (migration `0006`). 8,302 value
  rankings. `/rankings?basis=value` answers "which municipality is most expensive",
  which the warehouse could not answer before.
- **Packet `1.1`** adds `levels`: every metric's most recent reading with its value
  rank. Additive and backward-compatible, and the first migration the published schema
  has had to perform. A packet with levels and no changes is now valid, because that is
  what a snapshot-only municipality genuinely is.
- **Current-values tables** on the region page and the report page, and a `Current
  values` section in the Markdown report.
- **`land_ndjson`** streams newline-delimited JSON straight to Parquet through DuckDB,
  so 3.48M rows never pass through Python.
- **`SourceAdapter.filename()`** lets an adapter that assembles a release from many API
  calls name the result, instead of inheriting the last path segment of a query URL.

### Fixed
- **Release provenance now names the right vintage** (ARCHITECTURE #47 → #53). The
  loader keyed releases on `(source_id, layer)`, which is not unique for a source
  publishing several vintages, so every ACS observation in the warehouse cited the 2019
  release. Every staging model now carries `release_vintage`, read off the Parquet path
  by a new `release_vintage()` macro, and the loader resolves most-precise-first. Each
  ACS year cites its own release; all five vintages are in use.
- The packet caveat that reported that defect now asks the fact table whether provenance
  is actually collapsed, rather than inferring it from a source's vintage count — so it
  disappeared on its own once the data no longer warranted it.
- Tables inside `.scroll-x` no longer compress on a narrow screen (carried from 0.7.0).

### Changed
- `/rankings` takes `basis` and returns `unit` plus an always-present `value`; the
  change-only fields are null under `basis=value`.
- `/regions/{id}/summary` returns `levels` alongside `headlines`.
- `hip analyze` reports change rankings and value rankings separately.
- `hip` configures logging at INFO so a 32-minute parcel fetch reports progress, with
  httpx's per-request logging silenced.
- `year` and `acres` units format correctly in both the Markdown report and the
  dashboard — a year renders as `1958`, not `1,958`.
- `njgin_parcels` moved from a Milestone 7 source to Milestone 8: the MOD-IV composite
  already carries the geometry, so a separate geometry source would fetch the same
  shapes twice.

### Known gaps
- **The bulk 943MB geodatabase is unreachable to an automated client.** `geoapps.nj.gov`
  sits behind Imperva bot protection — `HEAD` returns 200, `GET` returns a 403
  JavaScript challenge. Working around bot detection is out of scope, so acquisition
  uses the public REST API instead.
- **No parcel geometry**, so no parcel map layer. Attributes only.
- **10 municipalities unmatched**, all names MOD-IV truncated to fit a fixed-width field
  (Upper Saddle River, Parsippany-Troy Hills, South Orange Village, and seven others).
  Resolving them means a rule per place, which is guessing.
- **Assessed values are not market values**, and equalization ratios are not loaded.
- **Layer-level provenance is still approximate** for keyed sources: vintage is exact,
  but which file within a vintage carried a row can still be wrong.

## [0.7.0] — 2026-08-12

The pipeline reaches its last stage. Analytics now emit a versioned, schema-validated
packet, and the same packet becomes a Markdown report and a printable page — two
independent readers for a contract whose eventual consumer is a model that has not been
chosen yet.

### Added
- **Milestone 6 — analysis packet `1.0`.** `hip.packets.schema` holds the Pydantic
  models that define the contract; `schemas/packet-v1.json` is generated from them,
  committed, and printed by `hip schema`. A test fails when the file and the models
  drift, and another validates real packets against the published file with
  `jsonschema`, as an external consumer would.
- **`hip.packets.assemble`** — `build_packet(session, region_id, window)` reading every
  number from `fact_metric_change`, `region_rankings`, and `fact_metric_observation`. A
  county packet is ~13KB: 15 metrics with rank, percentile, CAGR and provenance, the
  peer cohort, highlights, caveats, and the source releases behind the values.
- **`hip pack`** — the eighth and last pipeline stage. Writes
  `data/packets/<window>/<region_id>.json` for every region at a level, and with
  `--report` also `reports/regions/<window>/<geoid>.md`. 21 county packets and reports
  on this warehouse. Each packet is re-parsed from the bytes about to be written before
  the file is created.
- **`GET /regions/{id}/packet` and `GET /regions/{id}/report`** — the packet as JSON and
  as `text/markdown`, both assembled from Postgres per request rather than served from
  the files `hip pack` writes, so neither can go stale.
- **Print-ready report page** at `/regions/[id]/report` — the same packet laid out for a
  screen and a sheet of paper, with a print stylesheet, a print button, and a link to
  the Markdown export. Reached from the region detail page.
- **Vitest in `web/`**, closing the gap Milestone 5 left open. 24 tests over
  `lib/format.ts` and the newly extracted `lib/scale.ts`, including a regression for the
  one-colour map: 21 same-signed values must land in five classes.
- **`hip schema`** prints the published packet contract, or writes it with `--write`.

### Changed
- `/regions/{id}/summary` now derives its caveats from `hip.packets.caveats`, the same
  function packets use. It returns more caveats than before; the dashboard and a packet
  reader can no longer be told different things about the same figure.
- `make test` runs both suites. `make test-py` and `make test-web` run one each.
- `make pipeline` ends with `hip pack --report`.
- Chart and map arithmetic moved out of the components into `web/lib/scale.ts`, and
  `RegionLevel`/`Window` out of three routers into `hip/api/params.py`. `nation` is now
  an accepted `level` on `/metrics` and `/regions`, which it always was in the warehouse.
- Tables inside a `.scroll-x` container now scroll on a narrow screen instead of
  compressing every cell to three wrapped lines.

### Fixed
- `hip validate` and `hip pack` resolve `reports/` through `Settings.reports_dir`
  instead of rebuilding the path from `data_dir.parent` inline.
- Documentation drift: the API table left `/rankings`, `/compare`, and
  `/regions/{id}/summary` unmarked though Milestone 4 shipped them, described `/compare`
  as taking several metrics when it takes one, claimed the derived tables were unbuilt,
  and promised a 503 from ranking endpoints that nothing implements.

### Known gaps
- **A fact's `release_id` names the right source but not always the right vintage.**
  Found by reading a packet's sources: the loader keys releases by `(source, layer)`,
  which is not unique for a source with several vintages, so all of ACS's five vintages
  cite one release. Every affected packet now carries a caveat naming the sources. The
  fix means carrying each row's source file through staging — five dbt models, the
  matcher, and the loader — and is scheduled rather than accepted.
- No cross-region packet: comparing two counties means two packets.
- The dashboard's tests cover arithmetic only; no test renders a page.

## [0.6.0] — 2026-08-12

The warehouse gets a face. Two pages, no map library, no charting library, no tile
server — the dashboard renders from our own GeoJSON and works offline.

### Added
- **Milestone 5 — overview page.** County choropleth of five-year change drawn as inline
  SVG, beside a ranking table. Clicking a county opens its detail page.
- **Region detail page.** Metric tiles with change and rank, trend charts for home
  values, rents, and income, the ancestor breadcrumb, and the caveats that qualify the
  numbers.
- **Table view under every chart**, listing each observation with its source and match
  method. It is the accessible fallback and it satisfies the relief rule for the one
  palette step below 3:1 on the light surface.
- **Validated palette** as CSS custom properties, light and dark both selected rather
  than one flipped into the other. The three categorical slots clear all-pairs CVD and
  normal-vision floors in both modes; checked with a validator before any chart was
  drawn, not by eye.

### Fixed
- The choropleth rendered every county the same colour. A diverging ramp centred on zero
  is wrong when no value crosses zero — NJ home values rose in all 21 counties — so the
  component now selects a sequential ramp in that case and uses quintile breaks instead
  of fixed thresholds.
- `next/link` inside `<svg>` renders an HTML anchor, which is invalid there; the browser
  relocated it and React reported a hydration mismatch. Replaced with SVG's own anchor.
- Passing `formatValue` as a prop into a client chart failed: functions cannot cross the
  React server/client boundary. Pure formatters moved to `web/lib/format.ts`.

### Known gaps
- Only the county level has a choropleth; municipalities and ZIPs do not.
- No side-by-side comparison UI, though `/compare` exists to serve one.
- No pan, zoom, or basemap — the deliberate cost of shipping without a map library.

## [0.5.0] — 2026-08-12

Allocation stops guessing. ZIP data is now weighted by where people actually live, and
affordability can cite a published policy benchmark.

### Added
- **Milestone 9 — HUD USPS crosswalk.** `type=2` (zip-county) and `type=11`
  (zip-countysub) residential-address ratios. 2,456 of 2,491 NJ crosswalk rows now use
  HUD weights; 35 keep area weighting where HUD has no coverage.
- **HUD income limits.** `hud_area_median_income` and `hud_income_limit_80` (4-person
  household) per county per year, 2020–2024.
- **`price_to_ami`** — typical home value against HUD's published area median income,
  the benchmark housing agencies use, alongside the ACS-survey-based
  `price_to_income`.

### Changed
- ZIP allocation is residential-address weighted where HUD covers the pair. Area
  weighting assumed a metric spreads evenly across a ZIP's surface, which counts a golf
  course like a subdivision. Every ZIP-derived figure changes as a result.
- `SourceAdapter.headers` is no longer a `ClassVar`, so an adapter needing per-instance
  credentials can override it without mutating state shared by every other source.

### Known gaps
- AMI affordability is county-only; HUD publishes no municipal income limits.
- Fair Market Rents and CHAS are approved in SPEC but not fetched.

## [0.4.0] — 2026-08-12

The warehouse starts answering questions instead of only storing answers. Change over
time, affordability, and rankings are computed and served.

### Added
- **Milestone 4 — change metrics.** Percentage change and CAGR over 1y, 3y, 5y, 10y, and
  since-2019, for every region and metric where both ends exist: 19,338 rows in
  `fact_metric_change`.
- **Affordability as computed metrics.** `price_to_income` (2,026 observations) and
  `rent_to_income` (293) are written to `fact_metric_observation` like any measured
  metric, under a synthetic `hip_derived` source with one release per `analyze` run — so
  a computed figure names the run that produced it, exactly as a measured one names its
  file.
- **Rankings.** 19,328 rows of rank, percentile, and cohort size per metric, level, and
  window. Rank 1 is the better end as the metric's own `direction` defines it.
- **`GET /rankings`, `GET /compare`, `GET /regions/{id}/summary`.** The summary attaches
  caveats to the numbers they qualify — ACS vintage overlap, area-allocated ZIP values,
  name-matched municipal values — rather than leaving them in the docs.
- `hip analyze`, the seventh of eight pipeline stages.
- HUD added to `SPEC.md`'s Version 1 source list (USPS crosswalk, income limits, Fair
  Market Rents, CHAS) — proposed and approved, the first SPEC change of the project.

### Fixed
- Change windows were anchored on `period_start`. An ACS 5-year estimate begins four
  years before it ends, so a comparison of the 2019 and 2023 vintages was labelled
  "2015 to 2019" — an eight-year span reported as four. Anchoring on `period_end` makes
  the window match its label and recovered 3,333 change rows that frequency mismatches
  had been dropping.

### Known gaps
- HUD is approved in SPEC and reachable, but not wired: ZIP allocation is still
  area-weighted and affordability uses plain ratios rather than AMI bands.
- `rent_to_income` is thin because ZORI is thin.
- Rankings cover `pct_change` only, not levels.

## [0.3.0] — 2026-08-12

Context arrives. Six more sources join Zillow, taking the warehouse to 12 metrics from 8
publishers and 1971–2026 of history. Municipal coverage reaches every New Jersey
municipality.

### Added
- **Milestone 3 — six sources.** Census ACS (median household income, gross rent,
  population, home value, and renter cost burden), Census Building Permits, FHFA HPI,
  FRED, BLS Local Area Unemployment, and IRS migration. 20,625 new observations.
- **Exact municipal data.** ACS publishes county-subdivision GEOIDs, so its municipal
  rows join on the same key TIGER uses. Municipal coverage went from **403/564 (71%) to
  564/564 (100%)** — the gap Zillow's name matching could not close.
- **A `nation` region level** and a synthetic US region, so national series such as the
  30-year mortgage rate live in the same fact table as everything else instead of a
  parallel one (migration `0004`).
- **JSON API landing.** `land_json` plus a `to_records` hook per adapter, so Census,
  FRED, and BLS each own their own response shape while sharing one lander.
- Per-adapter `csv_read_options` and a default User-Agent, for publishers whose files
  are not plain CSV or who reject unidentified clients.

### Changed
- Range checks now tolerate a small share of out-of-range values rather than failing on
  the first. ACS really does publish a $99 median gross rent for Alexandria Township;
  blocking a 330,000-row load over two such rows made the gate an obstacle.
- `hip geocode` matches whatever has been staged instead of requiring a staging model
  for every metric source, so a source whose adapter lands before its model no longer
  silently stops the sources that are ready.

### Fixed
- BLS series ids were one character short — the LAUS area code is 13 characters, so a
  county is its FIPS plus eight zeros. A wrong pad returns HTTP 200,
  `REQUEST_SUCCEEDED`, an empty array, and the real reason in a `message` field.
- IRS SOI files are latin-1; a UTF-8 read aborted at line 2333 of `countyinflow2122.csv`.
- Census Building Permits has two header rows *and* a blank line; skipping only the
  headers left DuckDB sniffing one unusable column.
- ACS municipal facts were dropped at load: they stage as `municipality` but arrive in
  the `cousub` release, so an exact `(source, layer)` provenance match found nothing.

### Known gaps
- FHFA is state-level only; no county HPI is published at a reachable URL.
- BLS falls back to 3 years of history without `BLS_API_KEY`.
- IRS migration is stored as net returns per county, not as flows.
- ACS ZIP-level data is not fetched: since 2020 ACS no longer nests ZCTAs in states.

## [0.2.0] — 2026-08-11

Housing metrics arrive. 309,350 Zillow home-value and rent observations spanning
2000–2026 are loaded, matched to regions, and served — with the source file and the
geography-matching method recorded on every single value.

### Added
- **Milestone 2 — Zillow ZHVI and ZORI.** Two adapters over three geography levels each
  (county, city, ZIP), 245MB of CSVs, cached by content hash. `hip.sources.registry`
  now resolves any source to its adapter, so the CLI is no longer wired to one source
  and `--source` names an unimplemented source with the milestone that delivers it.
- **dbt earns its place.** `stg_zillow_zhvi` and `stg_zillow_zori` unpivot ~318 wide
  monthly columns into long observations, with 15 dbt tests. Columns are selected by the
  `YYYY-MM-DD` pattern rather than by excluding known identifiers, so a new month is
  picked up automatically and a new identifier column cannot break the model.
- **Geographic matching with recorded method.** County by FIPS, ZIP by code,
  municipality by normalized name plus county. Every fact stores `match_method`, so a
  county figure matched on FIPS is distinguishable from a municipal one matched by name.
  Coverage: 21/21 counties, 548/598 ZIPs, 403/564 municipalities.
- **`hip validate`, a gate that actually blocks.** Duplicate observations, orphaned
  regions, out-of-range values, and coverage collapse each stop the load before it
  reaches the warehouse. Every run writes a JSON report to `reports/validation/`,
  passing or failing, so a metric quietly losing coverage is visible.
- **`source_match_reject` and `GET /sources/unresolved`.** Every source geography that
  could not be matched, with the reason — a census-designated place inside a township,
  an unresolvable name collision, or a geography outside scope. A user who notices a
  missing municipality gets an answer instead of silence.
- **Migration `0003`** — `metrics`, `fact_metric_observation` (keyed
  `(region_id, metric_id, period_start)` with a `release_id` and `match_method`), and
  `source_match_reject`.
- **`GET /metrics`** with per-metric coverage and date range, optionally narrowed to one
  region level, and **`GET /regions/{id}/metrics`** with date filtering and provenance
  on every observation.
- `make pipeline` now runs all six implemented stages in order and stops on a failing
  gate.

### Fixed
- The validation gate blocked its first load: 318 duplicate `(region, metric, period)`
  rows. Normalizing away `Township` and `City` suffixes had merged Boonton with Boonton
  Township, and Egg Harbor City with Egg Harbor Township — genuinely different
  municipalities with different home values. Ambiguity is now rejected on both sides of
  the join, and both directions are tested.
- The reject-reason query compared each of 333,000 observations against a correlated
  subquery and exhausted 12.8GB of DuckDB temp space. Resolution is a property of the
  geography, not the observation, so it now runs over ~2,500 distinct geographies.
- `hip acquire` was invoked for real by a CLI stub test, downloading 635MB on every
  `make test`. Stub tests now derive from the unimplemented-stage map, so implementing a
  stage removes it from that test automatically.
- dbt failures printed several kilobytes of `RunResult` node metadata, burying the
  actual error. Only the failing node and its message are surfaced now.
- `/metrics?level=` put its filter in a `LEFT JOIN` condition, which nulled the region
  but kept the fact row, so every count still included every level.

### Known gaps
- Municipal coverage is capped at 71% by name matching; raising it needs a real
  Zillow-to-MCD crosswalk, likely via NJ municipal codes when MOD-IV lands at M7.
- ZORI is sparse: 15,836 observations against ZHVI's 293,514, starting only in 2015.
- No derived metrics yet — change, affordability, and rankings arrive at Milestone 4.
- The dashboard still renders `/health`.

## [0.1.0] — 2026-08-11

First release with a populated warehouse. New Jersey's geography is loaded end to end
from public data and queryable over HTTP; no housing metrics yet.

### Added
- **Milestone 0 — Scaffolding.** `uv`-managed Python package under `src/hip` with one
  module per pipeline stage, Docker Compose Postgres 16 + PostGIS, Alembic, a dbt
  project with DuckDB and Postgres targets, a Next.js 16 dashboard shell, and a
  `Makefile` covering setup, database, API, web, test, and lint.
- **Milestone 0 — Config layer.** `config/sources.yml` (11 public sources),
  `config/geography.yml`, and `config/metrics.yml` (12 metrics), with
  `${VAR:-default}` environment resolution and validation errors naming file and key
  path. `hip check-config` cross-checks the files against each other, catching a metric
  that names an undefined source, or a source whose API key is unset, before any fetch.
- **Milestone 0 — `GET /health`.** Distinguishes unreachable, reachable-but-unmigrated,
  and migrated-but-empty — three states with three different fixes — and returns 200
  with `status: degraded` rather than 5xx when the warehouse is down, because the API
  being up and its data source being down are different failures.
- **Milestone 0 — Enforced module boundaries.** `tests/test_module_boundaries.py`
  parses every module's imports and fails on a backward pipeline import, on `api`
  reaching past `warehouse` and `packets`, or on anything importing `api`. A companion
  test asserts the checker catches known violations, so it cannot rot into a
  decorative pass.
- **Milestone 1 — NJ geography spine.** 3,365 regions loaded from Census TIGER/Line
  2025: 1 state, 21 counties, 564 municipalities, 2,181 tracts, and 598 ZCTAs, each
  with PostGIS `MULTIPOLYGON` geometry. County and municipality counts match New
  Jersey's real ones. Parent chains run `state → county → {municipality, tract}`, with
  a check constraint rejecting an orphan at insert time.
- **Milestone 1 — Source acquisition.** `SourceAdapter` with content-addressed
  immutable storage under `data/raw/<source>/<sha256>/`, an on-disk cache index so a
  re-run touches no network, retries around the one overridable I/O primitive, and a
  manifest per release. `hip acquire` fetches 635MB of TIGER data; `hip land`
  transcodes it to Parquet by reading shapefiles in place inside their zips.
- **Milestone 1 — ZIP allocation crosswalk.** 1,902 area-weighted ZIP → municipality
  and ZIP → county weights computed in EPSG:5070, validated to sum to 1.0 per source
  region and target level. Every ZIP in the warehouse is reachable by at least one
  weight.
- **Milestone 1 — Region endpoints.** `GET /regions` (paged, filtered by level, state,
  parent, and name search), `GET /regions/{region_id}` (with the full ancestor chain),
  and `GET /geo/{level}` (GeoJSON, simplified by default — 239KB instead of 3.1MB for
  NJ counties).
- **Milestone 1 — Provenance tables.** `sources` and `source_releases` record the
  exact file behind every load, keyed on content hash so unchanged bytes cannot create
  a second release.

### Fixed
- Editable installs broke after every `uv sync` with a bare
  `ModuleNotFoundError: No module named 'hip'`. `uv` sets macOS's `UF_HIDDEN` flag on
  the `.pth` files it writes, and CPython's `site.py` silently skips hidden `.pth`
  files. Make targets now export `PYTHONPATH`, which does not depend on `.pth` at all.
- Retry logic lived inside `SourceAdapter._download`, so any adapter overriding that
  method would have silently lost retries. Split into an overridable `_fetch_bytes`
  primitive and a `_download` wrapper that every adapter inherits.
- `ARCHITECTURE.md` claimed `parent_id` rolls up tract → municipality → county. Census
  tracts nest within counties; municipality and tract are siblings. The consequence is
  real — municipality-level figures derived from tract data need a crosswalk.
- 57 ZCTAs that merely touch New Jersey's border across the Delaware and Hudson were
  being recorded as NJ ZIPs. Overlap now requires positive area, so ZIP membership and
  crosswalk coverage agree at 598.

### Known gaps
- No housing metrics. `metrics` and the fact tables arrive at Milestone 2.
- ZIP allocation is area-weighted, not population-weighted; HUD's USPS crosswalk is the
  intended upgrade and needs an API key.
- `region_identifiers` exists but is empty until MOD-IV lands at Milestone 7.
- The dashboard still renders `/health`; it moves to real data at Milestone 5.
