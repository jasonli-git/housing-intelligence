# Product

<!-- impeccable:product-schema 1 -->

The product brief that design work reads (Impeccable reads it from this path). Written
2026-11-29 from the owner's answers and the repository; the specification itself is
[SPEC.md](SPEC.md), which wins where the two differ.

## Platform

web

## Users

**Primary (owner, 2026-11-29; SPEC v1.7): movers and buyers deciding where to live in
New Jersey and Pennsylvania.** They have a town, a few towns, or a budget in mind, and
want to know what homes there cost and rent, what the tax bill would be, and what comes
with the place: flood risk, water, schools, commutes. Many arrive from a search engine on
one place's page; others arrive on the home page or from a visual story shared on social
media.

**Served by the same pages, not setting priorities:** journalists, advocates, planners,
housing counsellors and researchers, who want sourced, dated figures to cite and compare.
What they get is the data itself: a download button on every state and place page, and
`/data`'s guide to the columns (Milestone 64).

Visitors from the other 48 states can arrive too, through the national figures and
stories; the site does not cover their towns yet. How many visitors come from where is
unknown: the site keeps no analytics.

## Product Purpose

Free, sourced answers about housing in New Jersey and Pennsylvania: what homes cost and
rent, what a household can afford, what the tax bill is, how homes sell, and what comes
with a place. Success is a visitor who finds their town quickly, understands what it
would cost to live there, and trusts the figure enough to act on it.

## Positioning

Town-level public data joined across 66 sources, every figure dated and named by its
source, kind (measured, modelled, survey) and, for survey figures, its margin of error.
Listing sites and search engines show prices for homes; this shows what a place costs to
live in, from the public record, with its sources. It is not a listings site and not a
chatbot; an optional AI layer only explains figures already computed, and may state only
figures the data holds.

## Operating Context

- **Coverage:** New Jersey in full (the state, 21 counties, 564 towns, 598 ZIP codes) and
  Pennsylvania (67 counties, 2,571 towns, 1,833 ZIP codes) without New Jersey's tax
  records; it has five visual stories of its own (Milestone 70). Other states: none yet.
- **Pages:** a page for every place (a New Jersey town's or any county's address opens
  its briefing, with the full page at `/full`), state pages, a housing map of every measure,
  Compare (up to four places), a property tax lookup for any New Jersey address, a budget
  explorer (`/afford`), and visual stories (19 for New Jersey, 5 for Pennsylvania), posted to X and Bluesky twice
  a week.
- **Freshness:** a weekly refresh on Fridays rebuilds only when a source moved; the site
  says when sources were last checked (`/freshness`).
- **Static:** the site is a static export served by Cloudflare; there is no server to
  personalise or remember a visitor.

## Capabilities and Constraints

- **Privacy promise (binding):** no accounts, cookies, analytics, advertising or
  third-party trackers (`/privacy`). Anything stored stays in the visitor's browser.
- **Non-commercial:** Zillow's terms make its figures non-commercial, so the site carries
  "Not for commercial use" (NOTICE).
- **Daniel's Law:** addresses of protected people are withdrawn from the tax lookup on
  request within ten business days.
- **Tools retired 2026-11-12 stay retired** unless decided one by one: Housing help, the
  Cost calculator, the Affordable housing records page and the full decision guide. Tools
  for buyers and renters are otherwise in scope, if generated from the warehouse.
- **Data downloads are bulk files only;** there is no public API (SPEC v1.6).
- **Glossary:** a defined term is underlined at its first use on a page; the deploy fails
  if one is not defined.
- **Undecided:** whether the home page leads with search, stories or a market summary;
  what replaces the national figures in its middle (both being mocked, 2026-11-29).

## Brand Commitments

- Name: **Housing Intelligence**, at housing.jasonli.app (a move to
  housingintelligence.app is planned in TODO.md).
- Free, with no fees or ads.
- Plain English: every figure says what it measures, where it comes from and how sure it
  is; uncertainty and gaps are stated, not hidden ("A coverage map, not prices").
- Measured and modelled values are never interchangeable, and each is labelled
  (SPEC principle 11).

## Evidence on Hand

- Real figures for every covered place, from the warehouse; the national market figures
  on the home page (14, from Freddie Mac, Census, FHFA and others).
- 19 visual stories with share images (`docs/STORIES.md`).
- Place photos from Wikimedia Commons with credit and licence (`web/lib/photos.json`).
- None of these exist and must not be invented: testimonials, user counts, press,
  partner logos, ratings.

## Product Principles

1. **Answer the mover's question first.** What would it cost to live here, and what
   comes with it; the rest of the record is a click away, not in the way.
2. **Every figure shows its source.** Trust is the product's difference from a listing
   site, and it is shown, not claimed.
3. **Say plainly what is and isn't covered.** A visitor outside New Jersey and
   Pennsylvania learns that at once, with somewhere to go, never a false "no place".
4. **One place, many doors.** Stories, search, the map and the tools all lead to a
   place's page, and a place's page leads back to the stories that feature it.
5. **Nothing about the visitor is kept.** Features that would need accounts, tracking or
   a server are out unless the privacy promise is revisited first.

## Accessibility & Inclusion

Every deploy runs an axe scan of the pages that ship and fails on any finding, a missing
skip link or horizontal overflow (ARCHITECTURE #404). Muted text meets 4.5:1 on tinted
panels; colour is never the only cue (arrows and words carry direction too).
