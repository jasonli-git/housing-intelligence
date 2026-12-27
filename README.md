# Housing Intelligence Platform

Free, sourced answers about housing costs in New Jersey and Pennsylvania: what homes
cost and rent, what a household can afford, what the tax bill is, how homes sell, and
what comes with a place — flood risk, water, schools, commutes. Live at
**[housingintelligence.app](https://housingintelligence.app)**.

It is built on <!-- fill:sources -->66<!-- /fill --> public sources pulled through one staged pipeline into a warehouse,
resolved to a shared geography, and computed before anything is shown. Every figure
carries its source file, date, licence and margin of error. It is not a listings site
and not a chatbot: pages, maps, tools, reports and an API are the product, and an
optional AI layer only explains figures that were already computed.

> **Status — <!-- fill:version -->v0.50.0 (2026-10-08)<!-- /fill -->, updated
> 2026-12-26.** Versions 1 and 2 are complete and Version 3 is under way. New Jersey is
> published in full: the state, <!-- fill:counties -->21<!-- /fill --> counties,
> <!-- fill:towns -->564<!-- /fill --> towns and <!-- fill:zips -->598<!-- /fill --> ZIP
> codes, plus five tools. Pennsylvania, the second state, has its
> <!-- fill:pa_counties -->67<!-- /fill --> counties,
> <!-- fill:pa_towns -->2,571<!-- /fill --> towns and
> <!-- fill:pa_zips -->1,833<!-- /fill --> ZIP codes, without New Jersey's tax records,
> and five visual stories of its own.
>
> **Latest.** State briefings: New Jersey's and Pennsylvania's pages open on a short
> briefing that sets each state against the median of the 50 states, on home values,
> rent, property taxes, flood claims and the age of its homes. The full page, one switch
> away, lists the same figures.
>
> **Next.** Milestone 73, one national reading on the home page, is the one planned. See [ROADMAP.md](docs/ROADMAP.md) and
> [CHANGELOG.md](CHANGELOG.md).

[SPEC.md](docs/SPEC.md) says what the platform is for, [ARCHITECTURE.md](docs/ARCHITECTURE.md) how
it is built and why, [ROADMAP.md](docs/ROADMAP.md) where it is going and
[TODO.md](docs/TODO.md) what is open now.

## Screenshots

Taken from the build each deploy ships, so they always show the live site (ARCHITECTURE
#175, #393). Each opens the page it shows.

### Places

The way in, both states, and each kind of place page.

| | |
|---|---|
| <a href="https://housingintelligence.app/"><img src="https://data.housingintelligence.app/screenshots/home-desktop.png" alt="Home page" width="420"></a><br>**Home** — search any place, or start from a tool | <a href="https://housingintelligence.app/states/new-jersey"><img src="https://data.housingintelligence.app/screenshots/new-jersey-desktop.png" alt="New Jersey page" width="420"></a><br>**New Jersey** — the state, its 21 counties |
| <a href="https://housingintelligence.app/states/pennsylvania"><img src="https://data.housingintelligence.app/screenshots/pennsylvania-desktop.png" alt="Pennsylvania page" width="420"></a><br>**Pennsylvania** — the state, its 67 counties | <a href="https://housingintelligence.app/nj/mercer-county"><img src="https://data.housingintelligence.app/screenshots/county-desktop.png" alt="Mercer County page" width="420"></a><br>**A county** — costs, the towns, about the place |
| <a href="https://housingintelligence.app/nj/princeton"><img src="https://data.housingintelligence.app/screenshots/buyers-guide-desktop.png" alt="Briefing" width="420"></a><br>**Briefing** — any NJ town or county, in a few slides | <a href="https://housingintelligence.app/nj/princeton/full"><img src="https://data.housingintelligence.app/screenshots/town-desktop.png" alt="Princeton page" width="420"></a><br>**A town** — every figure, one switch from its briefing |
| <a href="https://housingintelligence.app/pa/pittsburgh"><img src="https://data.housingintelligence.app/screenshots/pa-town-desktop.png" alt="Pittsburgh page" width="420"></a><br>**A Pennsylvania town** — its full page | <a href="https://housingintelligence.app/nj/zip-08540"><img src="https://data.housingintelligence.app/screenshots/zip-desktop.png" alt="ZIP 08540 page" width="420"></a><br>**A ZIP code** — the figures published by ZIP |

### Tools

Every tool in the bar and its Menu.

| | |
|---|---|
| <a href="https://housingintelligence.app/afford"><img src="https://data.housingintelligence.app/screenshots/budget-explorer-desktop.png" alt="Budget explorer" width="420"></a><br>**Budget explorer** — where can I afford? | <a href="https://housingintelligence.app/tax"><img src="https://data.housingintelligence.app/screenshots/tax-lookup-desktop.png" alt="Property tax lookup" width="420"></a><br>**Property tax lookup** — any address’s bill |
| <a href="https://housingintelligence.app/atlas"><img src="https://data.housingintelligence.app/screenshots/atlas-desktop.png" alt="Housing map" width="420"></a><br>**Housing map** — every measure on a map | <a href="https://housingintelligence.app/compare?places=224,394,85"><img src="https://data.housingintelligence.app/screenshots/compare-desktop.png" alt="Compare places" width="420"></a><br>**Compare** — up to four places side by side |

### Visual stories

| | |
|---|---|
| <a href="https://housingintelligence.app/stories"><img src="https://data.housingintelligence.app/screenshots/visual-stories-desktop.png" alt="Visual stories" width="420"></a><br>**Visual stories** — New Jersey’s and Pennsylvania’s figures, drawn | <a href="https://housingintelligence.app/stories/the-wawa-line"><img src="https://data.housingintelligence.app/screenshots/story-desktop.png" alt="The Wawa line story" width="420"></a><br>**A story** — one pattern, drawn and explained |

### About the data

How the site is built and how current it is, from the footer.

| | |
|---|---|
| <a href="https://housingintelligence.app/data"><img src="https://data.housingintelligence.app/screenshots/data-desktop.png" alt="How the data is built" width="420"></a><br>**How the data is built** — from source to page | <a href="https://housingintelligence.app/sources"><img src="https://data.housingintelligence.app/screenshots/sources-desktop.png" alt="Every source and its terms" width="420"></a><br>**Sources** — every source and its terms |
| <a href="https://housingintelligence.app/freshness"><img src="https://data.housingintelligence.app/screenshots/freshness-desktop.png" alt="How current each source is" width="420"></a><br>**How current** — each source’s latest edition | <a href="https://housingintelligence.app/changes"><img src="https://data.housingintelligence.app/screenshots/changes-desktop.png" alt="Figures revised after publication" width="420"></a><br>**Revisions** — figures revised after publication |

### On a phone

| | | | |
|---|---|---|---|
| <a href="https://housingintelligence.app/"><img src="https://data.housingintelligence.app/screenshots/home-mobile.png" alt="Home page on a phone" width="180"></a> | <a href="https://housingintelligence.app/nj/mercer-county"><img src="https://data.housingintelligence.app/screenshots/county-mobile.png" alt="Mercer County on a phone" width="180"></a> | <a href="https://housingintelligence.app/nj/princeton"><img src="https://data.housingintelligence.app/screenshots/town-mobile.png" alt="Princeton on a phone" width="180"></a> | <a href="https://housingintelligence.app/afford"><img src="https://data.housingintelligence.app/screenshots/budget-explorer-mobile.png" alt="Budget explorer on a phone" width="180"></a> |

## Dashboard

[**What New Jersey homes actually sell for**](https://public.tableau.com/app/profile/jason.li5679/viz/nj_home_sales/NJhomesales) on Tableau Public: median sale
prices by town from the state's deed records, a town against the state over time, and
tax bills against prices. It updates itself: the weekly refresh writes its data to a
Google Sheet the workbook syncs from (ARCHITECTURE #562).

<a href="https://public.tableau.com/app/profile/jason.li5679/viz/nj_home_sales/NJhomesales"><img src="docs/images/tableau-nj-home-sales.png" alt="Tableau dashboard: map of median sale price by New Jersey town, Princeton against New Jersey over time, and median tax bill against median sale price" width="860"></a>

## Features

**For readers**

- **A page for every place** — the state, each county, town and ZIP code: home prices and
  rents, the full monthly cost of owning, what a household can afford, how homes sell,
  whether the place is adding homes, and how today compares with its own past.
- **What comes with a place** — flood risk, drinking water and lead lines, utilities and
  broadband, schools, commutes and transit, affordable housing, and who is moving in.
- **Cheaper alternatives** — towns and ZIP codes like this one that cost less.
- **Five tools** — a budget explorer, a short briefing on any New Jersey town or any
  county, a property tax lookup for any address in the state, a housing map of every
  measure, and a page comparing up to four places side by side, shareable by its link.
- **Sourced and honest** — every figure names its source, date and kind; survey figures
  carry their margin of error and uncertain ranks a range; revisions are recorded.
- **Plain-language readings** — an AI reading per county that may state only figures the
  data holds, each bound to its source before it is published.

**Under the hood**

- **A staged pipeline** — `acquire → land → stage → geocode → validate → load → analyze →
  pack`, each stage persisting before the next; a validation gate stops a bad load.
- **Provenance on every value** — the exact source release and how its geography was
  matched; raw downloads are immutable and content-addressed.
- **It keeps itself current** — a weekly refresh finds new releases, rebuilds only when
  something moved, deploys, and checks the live site.
- **Static publication** — no database or application server in production: the API's
  own responses are published as files, and the site is a static export.
- **Models chosen by measurement** — candidate models are benchmarked on real packets;
  see [Model evaluation](#model-evaluation).

## Tech Stack

| Layer | Choice | Why |
|-------|--------|-----|
| Language | Python <!-- fill:python -->3.12.13<!-- /fill -->, TypeScript | Python for data work, TypeScript for the site |
| CLI | Typer | One command per pipeline stage; the only write path |
| Raw storage | Parquet | Immutable columnar landings, readable without a database |
| Transform | DuckDB + dbt-core | Out-of-core SQL over Parquet, with lineage and tests |
| Warehouse | PostgreSQL <!-- fill:postgres -->16<!-- /fill --> + PostGIS | Concurrent readers, constraints, spatial queries |
| API | FastAPI + SQLAlchemy | Read-only, typed, OpenAPI for free |
| Site | Next.js <!-- fill:nextjs -->16<!-- /fill --> + React <!-- fill:react -->19<!-- /fill --> | Static export over the published files |
| Hosting | Cloudflare Workers + R2 | A Worker with static assets for the site, R2 for the data files |
| Packaging | `uv`, Docker Compose | Locked Python env; Postgres is the only container |

The reasoning behind each, and what was rejected, is in ARCHITECTURE.md's Decisions Log.

## Model evaluation

Each run grades candidate models' answers on real county packets with a fixed rubric (out
of 4); a model stating a figure the packet does not hold is ineligible.

- **[v1](reports/evaluation/v1.md)** (local models): Gemma 4 E4B, 3.21.
- **[v2](reports/evaluation/v2.md)** (hosted): Gemini 3.7 Flash, 3.56; the local model
  beat three of six hosted ones.
- **[v3](reports/evaluation/v3.md)** (reasoning effort as a variable): Gemini 3.7 Flash at
  low thinking, 3.77.
- **[v4](reports/evaluation/v4.md)** (larger packets, a newer judge, so not on v3's
  scale): GPT-6 Luna, 3.64. It now writes the readings, ahead of Claude Haiku 5.5 and
  Gemini 3.8 Flash (ARCHITECTURE #352).

The readings comparisons (readings-v1 to <!-- fill:readings -->v12<!-- /fill -->) are in
[reports/evaluation/](reports/evaluation/).

## Setup

**Prerequisites:** [`uv`](https://docs.astral.sh/uv/) (installs Python 3.12.13), Node.js
22.18+, Docker Desktop (Postgres + PostGIS), Poppler's `pdftotext`
(`brew install poppler`), GDAL's command-line tools for the hand-downloaded noise map
only (`brew install gdal`), and free API keys in `.env`: `CENSUS_API_KEY` and
`FRED_API_KEY` are required, `BLS_API_KEY` is strongly recommended (20 years of history
instead of 3). `.env.example` links each signup page. `ANTHROPIC_API_KEY`, the one paid
key, is read only by `hip eval judge`.

```bash
git clone https://github.com/jasonli-git/housing-intelligence.git
cd housing-intelligence
make setup         # Python env, site dependencies, data/ directories, .env
make db-up         # Postgres 16 + PostGIS
make migrate       # alembic upgrade head
make pipeline      # all eight stages; the first run downloads about 2 GB
```

```bash
make api           # http://localhost:8000  (OpenAPI docs at /docs)
make web           # http://localhost:3000
make test          # fast suites, about 30 s
make test-all      # everything, about 11 min
make lint          # ruff + format check + mypy --strict
make               # every target, with a one-line description
```

`make setup-eval` adds the evaluation dependencies; `uv run hip eval --help` and
`uv run hip explain --help` describe the evaluation and reading commands.

If `uv run hip` fails with `No module named 'hip'`, run `make venv-fix` (`uv` marks its
`.pth` files hidden on macOS; `make` targets are unaffected).

## Operating it

Week-to-week operation is in [docs/RUNBOOK.md](docs/RUNBOOK.md): the Friday refresh and
what each alert means, hand downloads (Zillow monthly), readings, publishing and
deploying, when `check-live` fails, Daniel's Law removals, backups, and restoring the
project on a new Mac.

```bash
make refresh       # ask every publisher what changed; rebuild only if something did
make publish       # build the site and its data into dist/
make deploy        # checks, then data -> R2, pages -> the Worker
make backup        # copy the warehouse to iCloud Drive
```

**This README.** Its counts and versions are filled by `uv run hip readme`; the tests
fail when one is stale, an evaluation report is unlinked, or the status line is older
than the changelog's last change (ARCHITECTURE #420). "Latest" is written by hand.

## License

The code is licensed under the [GNU Affero General Public License v3.0](LICENSE)
(`AGPL-3.0-only`): anyone may use, change and share it, and anyone who distributes a
modified version, or runs one as a website or service, must offer its source under the
same licence. Versions before 2026-10-06 were MIT licensed. The data and every figure
derived from it are not covered: each source keeps its publisher's terms, and Zillow's
are non-commercial ([NOTICE](NOTICE), ARCHITECTURE #312).
