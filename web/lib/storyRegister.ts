/**
 * The stories register (CLAUDE.md "Stories register"): what is known about each visual
 * story's sources and standing, kept beside the code and written out to docs/STORIES.md
 * by `npm run stories:register`, which a test holds to this file. A story with no entry
 * here is listed as not yet reviewed.
 */
import { NO_SHARE_CARD } from "./meta";
import { COLLECTIONS, EDITOR_PICKS, FEATURED_STORY, ON_PLACE_PAGES, storySlug } from "./storyLibrary";
import { STORIES } from "./stories";

export type StoryStatus = "live" | "needs review" | "draft";

/** One source a story reads, as it stood when the story was last reviewed. */
type StorySource = {
  /** The id in config/sources.yml. */
  id: string;
  /** What the story takes from it. */
  use: string;
  /** The release the review checked, as an absolute date or period. */
  asOf: string;
  /** How complete it is for this story, against an outside count where one exists. */
  coverage?: string;
};

export type StoryReview = {
  status: StoryStatus;
  reviewed: string;
  sources: StorySource[];
  /** Known problems, open until fixed. */
  issues?: string[];
  /** Possible improvements, not yet decided. */
  ideas?: string[];
};

// Outside counts are third-party store-locator scrapes, not official figures; the trial is
// the Overture comparison of 2026-11-03 (research/story-sources).
export const REVIEWS: Record<string, StoryReview> = {
  "the-wawa-line": {
    status: "live",
    reviewed: "2026-11-03",
    sources: [
      { id: "overture_places", use: "Wawa and QuickChek stores by town (from 2026-11-03)", asOf: "release 2026-10-21.0, fetched 2026-11-03",
        coverage: "Wawa 292 of about 298 (~98%); QuickChek 112 of about 145 (~77%, stores only All the Places lists left out)" },
      { id: "zillow_zhvi", use: "typical home value, each town against its county", asOf: "through September 2026" },
    ],
    issues: ["The price comparison rests on 23 Wawa-only and 26 QuickChek-only towns: a −4.8% gap with a 95% range of −22% to +16%, so the takeaway calls them alike (ARCHITECTURE #472)."],
    ideas: ["Before 2026-11-03 it read OpenStreetMap: 261 Wawas (~88%) and 118 QuickCheks (~81%), a −2% gap across 10 counties."],
  },
  "the-pizza-bagel-line": {
    status: "live",
    reviewed: "2026-11-03",
    sources: [
      { id: "overture_places", use: "pizzerias and bagel shops by town (Milestone 60)", asOf: "release 2026-10-21.0, fetched 2026-11-03",
        coverage: "2,696 pizzerias of about 2,700–2,900 (~95%); 737 bagel shops, in 319 towns" },
    ],
    issues: ["The southernmost band (Cape May) rests on 8 bagel shops, so its own ratio is noisy; the headline compares the three northern and three southern bands."],
    ideas: ["Before Milestone 60 it read OpenStreetMap: 1,086 pizzerias (~40%) and 278 bagel shops in 177 towns, north 3.1 against south 7.5 pizzerias per bagel shop; on Overture, 3.1 against 6.0."],
  },
  "hometown-famous": {
    status: "live",
    reviewed: "2026-11-03",
    sources: [
      { id: "wikidata", use: "people recorded as born in each municipality, and how widely known", asOf: "queried 2026-10-23" },
      { id: "census_acs", use: "today's population, the denominator", asOf: "2018–2022 ACS" },
    ],
    issues: ["Notability follows Wikidata's editors, who record athletes and performers more fully than others; a hospital town gathers births from its area."],
    ideas: ["Pantheon (MIT) is curated but older, smaller and of unclear data licence; Wikidata stays the source, refreshed monthly."],
  },
  "the-starbucks-index": {
    status: "live",
    reviewed: "2026-11-03",
    sources: [
      { id: "overture_places", use: "13 chains and kinds of place by town (Milestone 60; list widened 2026-11-03)", asOf: "release 2026-10-21.0, fetched 2026-11-03",
        coverage: "Starbucks 294 of about 345 (~85%); Dunkin' 810 of about 860 (~94%); Wawa 292 of about 298; QuickChek 112 of about 145 (~77%, stores only All the Places lists left out); Wegmans 11 of 11. Against Census County Business Patterns 2023 by county (checked 2026-11-03): laundromats 924 to 586 coin laundries, counties correlating 0.97; golf courses 316 to 199 golf courses and country clubs, 0.76; yoga studios 655 to 1,495 fitness centres of every kind, 0.91. The Census counts only businesses with paid staff and leaves out public courses, so Overture's higher counts are expected. Tennis courts and pawn shops have no matching Census industry and are unchecked" },
      { id: "zillow_zhvi", use: "typical home value, each town against its county", asOf: "through September 2026" },
    ],
    issues: ["A category is Overture's own: a public park's tennis courts count as tennis courts, and a pawn shop includes gold buyers (sampled 2026-11-03)."],
    ideas: ["Before 2026-11-03 the bubbles were 8 chains with groups as small as 13 towns; the list now holds 13 kinds of place, each in 25 to two in three of the towns (ARCHITECTURE #471).", "Before Milestone 60 it read OpenStreetMap (Starbucks ~69%, Dunkin' ~74%): more Starbucks than Dunkin' +25%, a Starbucks +5%, a Dunkin' −15%; on Overture +34%, +0% and −17%."],
  },
  // Editor's picks, reviewed 2026-11-06 from the build deployed that day.
  "pricier-towns": {
    status: "live",
    reviewed: "2026-11-06",
    sources: [
      { id: "zillow_zhvi", use: "typical home value, each town against towns in its county", asOf: "through September 2026", coverage: "405 of 564 towns have a value (388 when reviewed on 2026-11-06)" },
      { id: "census_acs", use: "work from home, owners, detached, long commutes, old housing, transit, renter strain, big buildings", asOf: "2020–2024 ACS" },
      { id: "census_lodes", use: "share of residents' jobs in New York City", asOf: "2023" },
      { id: "bts_ntm", use: "homes within reach of a rail station", asOf: "current stops" },
      { id: "nj_tax_rates", use: "the Director's Ratio (assessments overdue)", asOf: "2025, published 2026-03-11" },
      { id: "fema_nfhl", use: "share of homes in a flood zone", asOf: "fetched 2026-10-03", coverage: "369 of the 388 towns when reviewed on 2026-11-06" },
      { id: "epa_sdwis", use: "homes on a water system with a health-based violation since 2015", asOf: "fetched 2026-10-03" },
      { id: "njdep_kcsl", use: "open contaminated sites", asOf: "fetched 2026-10-30" },
    ],
    issues: [
      "No uncertainty is shown, and three traits rest on small groups: near a train 24 towns (+16%), transit commuters 30 (−3%), big apartment buildings 38 (−16%) on the live page by 2026-12-11 (+15%, −5%, 37 towns and −17% when reviewed on 2026-11-06). The Wawa line shows a 95% range for the same reason (ARCHITECTURE #472).",
      "\"Contaminated sites\" counts sites, not sites per home, so it partly measures a town's size; its priciest examples are Franklin Lakes, Summit and Colts Neck.",
      "\"Many work from home\" (+43% on the live page by 2026-12-11; +47% when reviewed on 2026-11-06) largely stands in for income and occupation; the note's \"goes with, does not make\" covers it, but it leads the chart.",
    ],
    ideas: ["Show each premium's range, or drop traits under about 50 towns; count contaminated sites per 1,000 homes."],
  },
  "where-you-can-see-the-stars": {
    status: "live",
    reviewed: "2026-11-06",
    sources: [
      { id: "eog_vnl", use: "night-time radiance over each town's homes", asOf: "2024 annual composite, fetched 2026-10-22", coverage: "about 460 m pixels, weighted by each census block's homes" },
      { id: "zillow_zhvi", use: "typical home value, each town against its county", asOf: "through September 2026" },
    ],
    issues: [
      "Radiance seen from orbit stands in for sky darkness, as the note says; the darkest towns are also the most rural, with bigger lots, so \"+5% each time the glow halves\" carries land and quiet with it. (+6% when reviewed on 2026-11-06; +5% on the live page by 2026-12-06, as Zillow's prices moved.)",
      "`eog_vnl` is not tracked for new releases (freshness status not_tracked); the 2025 composite will not be noticed. A TODO calendar row (each April and October, from 2026-12-06) is the check.",
    ],
  },
  "boroughitis": {
    status: "live",
    reviewed: "2026-12-06",
    sources: [
      { id: "nj_civil_boundaries", use: "the year each town became its present kind of municipality; 15 entries the scan's OCR garbled read by hand, and the four changes since the book's 1968 end", asOf: "Bulletin 67 (1969), fetched 2026-11-06; read by hand 2026-12-06", coverage: "556 of 564 towns; 250 of 252 boroughs" },
      { id: "wikidata", use: "inception, for a town the book does not date; none since 2026-12-06", asOf: "queried 2026-10-23" },
    ],
    issues: [
      "Fixed 2026-12-06: 20 towns had fallen back to Wikidata's settlement dates (Princeton 1699, Verona 1701). Fifteen are now read by hand from the scan, Carneys Point takes Upper Penns Neck's 1721, and four took their present form after 1968: Belleville, Verona and West Caldwell became townships in 1981, Princeton consolidated in 2013. The chart now runs to 2020.",
      "Belleville's 1981 is from a secondary listing (The Green Papers) that dates its time as a town to 1910-1981; Verona's and West Caldwell's are stated outright. None is from the state's own records.",
      "Eight towns still have no date and are not drawn.",
    ],
    ideas: [
      "Fixed 2026-11-06 (ARCHITECTURE #476): on Wikidata alone, 9 boroughs were drawn before 1850 (Runnemede 1625, Chatham 1709) and the headline read 48 of 181 boroughs (27%) in the 1890s; with Snyder first it is 76 of 250 (30%), and 34 towns in 1894.",
    ],
  },
  "the-flood-claims-calendar": {
    status: "live",
    reviewed: "2026-11-06",
    sources: [
      { id: "fema_nfip_claims", use: "claims with anything paid, by day of loss, statewide", asOf: "fetched 2026-10-03", coverage: "169,093 claims, 1978 to 2026" },
    ],
    issues: [
      "2026 is a part year (83 claims) and claims arrive months after a loss, so the latest year reads darker than it will be.",
      "Fewer homes were insured before the 1990s, as the note says, so early years understate their floods.",
    ],
  },
  "when-the-town-was-built": {
    status: "live",
    reviewed: "2026-11-06",
    sources: [
      { id: "nj_modiv", use: "one-to-four-family houses (class 2) by year built, counted by decade", asOf: "2024 tax list, published 2025-09-11" },
    ],
    issues: [
      "Class 2 leaves out apartment buildings, so Hudson's and Essex's ridges count only their houses; the note says houses throughout.",
      "An assessor's year for an old house is often an estimate, and only standing houses are counted; the note says both.",
    ],
  },
  "where-new-jersey-lives": {
    status: "live",
    reviewed: "2026-11-27",
    sources: [
      { id: "census_blocks", use: "people and land by 2020 block, summed into 1.6 km squares and into towns", asOf: "2020 Census (April 1, 2020)",
        coverage: "All 137,972 NJ blocks placed; 9,288,994 people, the census total, in 6,733 squares and 564 of 564 towns; land 7,354.8 sq mi, the Census's state figure" },
    ],
    issues: [
      "The counts are 2020's; the Census's estimate for July 2025 is 9,548,215, 2.8% more, but blocks are counted only once a decade.",
      "The takeaway first named the tallest square \"Union City and West New York\"; it is mostly Jersey City (22,919) and Union City (14,739), corrected 2026-11-27.",
      "\"7% of its land\" counts the squares' whole area; on the blocks' own land it is 7.2%, the same once rounded.",
      "A block's people stand at its interior point, so a square on a town line takes them whole; it counts where people sleep, not work.",
    ],
    ideas: ["A version for Pennsylvania: its sources are open since Milestone 69 (ARCHITECTURE #566); noise and night lights wait on hand downloads.", "Population change 2010 to 2020 as rising and falling spikes."],
  },
  // Reviewed 2026-12-03 for the posting order's December slots.
  "diner-capital": {
    status: "live",
    reviewed: "2026-12-04",
    sources: [
      { id: "overture_places", use: "diners and Starbucks by county and town (from 2026-12-04)", asOf: "release 2026-11-18.0, fetched 2026-12-04",
        coverage: "614 diners, against about 500–600 often cited for New Jersey; 296 Starbucks of about 345 (~86%). Cape May the most for its size (30.5 per 100,000); diners ahead of Starbucks in 20 of 21 counties" },
      { id: "census_acs", use: "residents, the denominator", asOf: "2020–2024 ACS" },
    ],
    issues: [
      "A diner is what Overture files as one: about 58% are named a diner, and a sample of 40 held a few that are not (a gas utility, cafés), so the count runs somewhat high.",
    ],
    ideas: [
      "Before 2026-12-04 it read OpenStreetMap, the last story to: 241 diners and 239 Starbucks (~69%), with Salem the most diners for its size (10.7 per 100,000) and diners ahead of Starbucks in 10 of 21 counties. On Overture's 2026-10-21.0 release, Cape May (29.5) and 20 of 21 (reviewed 2026-12-03).",
    ],
  },

  "the-winter-empty-shore": {
    status: "live",
    reviewed: "2026-12-03",
    sources: [
      { id: "census_acs", use: "homes vacant for seasonal, recreational or occasional use, as a share of all homes (seasonal share of vacant homes × vacancy rate)", asOf: "2020–2024 ACS",
        coverage: "563 of 564 towns; 128,577 homes, 91% of them in Cape May (39%), Ocean (31%), Atlantic (13%) and Monmouth (8%); 23 towns at half or more" },
    ],
    issues: [
      "The survey's category includes occasional use, so city towns count pieds-à-terre: Hudson holds about 2,000 of the homes. The lede's \"lived in for weeks a year\" fits the Shore, not those.",
      "The share is a product of two estimates, each with its own margin; the margins on the top 20 towns are within a few points, but the story shows none.",
    ],
    ideas: ["The 2021–2025 ACS is expected around December 2026; the story recomputes on the refresh that loads it."],
  },
  "court-circle-lane": {
    status: "live",
    reviewed: "2026-12-03",
    sources: [
      { id: "census_tiger_roads", use: "each town's distinct local street names (class S1400), the share ending Court, Circle, Lane, Way, Place or Terrace, and Street or Avenue", asOf: "2025 TIGER/Line, fetched 2026-10-22",
        coverage: "559 of 564 towns; towns with fewer than ten names left out" },
      { id: "census_acs", use: "median year homes were built", asOf: "2020–2024 ACS" },
      { id: "zillow_zhvi", use: "typical single-family home value, each town against its county", asOf: "through October 2026", coverage: "403 of the 559 towns" },
    ],
    issues: [
      "The clock has one step more than a slope: the fifths' median years run 1960, 1965, 1968, 1967 and 1979, so the middle three are flat and the takeaway rests mostly on the top fifth. Across towns the two correlate at 0.38.",
      "Small towns with just over ten names reach the top list (Lebanon borough, Mantoloking, Sea Bright).",
    ],
    ideas: [
      "Price: +2.5% per 10 points of Court-style names, correlation 0.09, so the chart's heading reads \"Hardly related\" (checked 2026-12-03).",
      "The two lists named towns without their county until 2026-12-04 (\"Harrison\" is Gloucester's township, not Hudson's town; \"Lebanon\" the borough).",
    ],
  },
  "same-house-different-tax-bill": {
    status: "live",
    reviewed: "2026-12-03",
    sources: [
      { id: "nj_tax_rates", use: "each town's effective tax rate and Director's Ratio", asOf: "2025 rates, fetched 2026-09-20", coverage: "all 564 towns" },
      { id: "census_acs", use: "median owner-reported home value", asOf: "2020–2024 ACS (two towns 2013–2017)", coverage: "560 of 564 towns" },
      { id: "nj_revaluations", use: "the year of the last town-wide revaluation, in the map's tooltips", asOf: "fetched 2026-10-01", coverage: "268 of 564 towns" },
    ],
    issues: [
      "417 of 564 towns (74%) are under 85% and called overdue, so the map is mostly one colour; the worst have no revaluation year to show (Union township 8.9%, Scotch Plains 15.7%, Kearny 16.1%).",
      "A ratio can run high in a town with few sales: Loch Arbour's is 138.7%, which raises its effective rate; it is still the second lowest.",
      "The lede's dearest town is Salem city, where the median home is worth $79,800, so a $500,000 house there is hypothetical.",
    ],
    ideas: [
      "The map's description for screen readers said it was shaded by revaluation year until 2026-12-04; it names the Director's Ratio now.",
      "Checked 2026-12-03: 558 towns on the chart, Winfield (23.4%) and Audubon Park (6.9%) set aside; rate against log home value correlates at −0.69; a $500,000 house owes $1,742 in Avalon and $22,524 in Salem.",
      "The 2026 rates are published around March 2027; the story recomputes on the refresh that loads them.",
    ],
  },
  "whats-in-a-name": {
    status: "live",
    reviewed: "2026-12-04",
    sources: [
      { id: "zillow_zhvi", use: "typical single-family home value, each town against its county; town names from the region spine", asOf: "through October 2026", coverage: "405 of 564 towns priced" },
    ],
    issues: [
      "Most words' 95% ranges reach both sides of their county, so the takeaway names only the few that do not; groups of five to ten towns swing on one or two.",
    ],
    ideas: [
      "Until 2026-12-04 a word matched anywhere in a name (4 of 9 \"Ridge\" towns were Bridges; Interlaken was a \"Lake\") and the takeaway named the dearest and cheapest word whatever its range: \"City\", +17%, range −16% to +63% (reviewed 2026-12-03). Now a word counts at the start or end of a name's words and not inside a longer listed word, each bar shows its range, and the takeaway names only words whose range leaves zero.",
    ],
  },

  "living-higher": {
    status: "live",
    reviewed: "2026-12-03",
    sources: [
      { id: "usgs_3dep", use: "ground height at each 2020 census block holding homes, read at about 100 metres, weighted by its homes; the share of homes under 10 feet", asOf: "current 3DEP, fetched 2026-10-22", coverage: "all 564 towns; 210 have homes under 10 feet" },
      { id: "census_acs", use: "homes per town, to count those under 10 feet", asOf: "2020–2024 ACS" },
      { id: "zillow_zhvi", use: "typical single-family home value, each town against its county", asOf: "through October 2026", coverage: "405 towns priced" },
    ],
    issues: [
      "The list of most homes under 10 feet is 14 towns tied at 100%, then Seaside Heights at 99%, so its order among them says nothing; Teterboro, with a few dozen homes, sits beside Atlantic City.",
      "About 349,000 homes under 10 feet has not been checked against an outside count. Heights read at about 100 metres smooth dunes, fill and bulkheads, and the note says ground height is not flood risk.",
    ],
    ideas: [
      "Checked 2026-12-03: highest homes in Hopatcong (1,024 ft), lowest in West Wildwood (3 ft); price −0.2% per doubling of height (95% range −2.1% to +1.8%), so the chart's \"Barely, if at all\" holds.",
      "Break the 100% ties by the number of homes, or show homes rather than share.",
    ],
  },
  "what-quiet-costs": {
    status: "live",
    reviewed: "2026-12-03",
    sources: [
      { id: "bts_noise", use: "share of each town's homes in modelled transportation noise of 55 and 65 dB(A) or more, weighted by census blocks' homes", asOf: "National Transportation Noise Map 2022/2023 (road 2023, rail and aviation 2022), downloaded 2026-10-22", coverage: "all 564 towns; 11.5% of the state's homes at 55 dB+, 0.7% at 65 dB+; 172 towns at none" },
      { id: "zillow_zhvi", use: "typical single-family home value, each town against its county", asOf: "through October 2026", coverage: "405 towns priced" },
    ],
    issues: [
      "The loudest list starts with Teterboro, 39 homes; Harrison (95%) and Elizabeth (86%) follow.",
      "EPA's 55 dB is a day-night level with a night-time penalty; the map's figure is a plain 24-hour average, so the comparison in the note is approximate.",
    ],
    ideas: ["Until 2026-12-04 the price heading read \"Hardly\" under a fixed 5% cutoff, though the slope was −4.1% per 10 points with a 95% range of −6.7% to −1.4%; it is worded from the range now."],
  },
  "how-big-the-houses-are": {
    status: "live",
    reviewed: "2026-12-03",
    sources: [
      { id: "msft_buildings", use: "footprints of buildings between 400 and 6,000 square feet: each county's spread in 200-square-foot bins, and each town's median", asOf: "US Building Footprints v2, fetched 2026-10-23; imagery dates vary and are not stated per building", coverage: "2,385,780 buildings across 21 counties; all 564 towns" },
    ],
    issues: [
      "A footprint is the roof, so one-storey houses read larger than two-storey ones of the same floor area: Ocean, with its one-storey adult communities, ranks with Morris (about 1,826 and 1,828).",
      "The ridges stop at 5,000 square feet and the lede calls that an estate, while the measure runs to 6,000; 22,946 buildings between 5,000 and 6,000 are left off the ridges. No county's median moves.",
    ],
    ideas: [
      "Until 2026-12-04 a county's median was its 200-square-foot bin's midpoint, tying the top four at 1,900 so the lede named Somerset; read within the bin, Hunterdon is largest (about 1,973), Somerset second (1,961), Hudson smallest (1,362).",
      "Checked 2026-12-03: biggest houses Saddle River (3,551 sq ft), smallest Seaside Heights (1,097).",
    ],
  },
};

/** One social post on X and Bluesky at 9 AM ET: Fridays until 2026-11-20, then Mondays and
 *  Fridays (Director Notes, "Decision: two stories a week", 2026-11-21). "planned" is the
 *  owner's order, not yet written or scheduled. */
export type Posting = { date: string; slug: string; state: "posted" | "scheduled" | "planned" };

/** The posting order, approved by the owner on 2026-11-12 and moved onto two days a week on
 *  2026-11-21. The weeks of Christmas and New Year's Day (2026-12-28, 2027-01-01,
 *  2027-01-04) are left free; 2026-12-25 is too. */
export const POSTING_ORDER: Posting[] = [
  { date: "2026-11-06", slug: "the-starbucks-index", state: "posted" },
  { date: "2026-11-13", slug: "the-wawa-line", state: "posted" },
  { date: "2026-11-20", slug: "the-flood-claims-calendar", state: "posted" },
  { date: "2026-11-23", slug: "hometown-famous", state: "posted" },
  { date: "2026-11-27", slug: "when-the-town-was-built", state: "posted" },
  { date: "2026-11-30", slug: "where-new-jersey-lives", state: "posted" },
  { date: "2026-12-04", slug: "the-pizza-bagel-line", state: "posted" },
  { date: "2026-12-07", slug: "where-you-can-see-the-stars", state: "posted" },
  { date: "2026-12-11", slug: "boroughitis", state: "planned" },
  { date: "2026-12-14", slug: "pricier-towns", state: "planned" },
  { date: "2026-12-18", slug: "diner-capital", state: "planned" },
  { date: "2026-12-21", slug: "the-winter-empty-shore", state: "planned" },
  { date: "2027-01-08", slug: "court-circle-lane", state: "planned" },
  { date: "2027-01-11", slug: "same-house-different-tax-bill", state: "planned" },
  { date: "2027-01-15", slug: "whats-in-a-name", state: "planned" },
  { date: "2027-01-18", slug: "living-higher", state: "planned" },
  { date: "2027-01-22", slug: "what-quiet-costs", state: "planned" },
  { date: "2027-01-25", slug: "how-big-the-houses-are", state: "planned" },
];

const where = (slug: string) => [
  slug === FEATURED_STORY && "featured",
  EDITOR_PICKS.includes(slug) && "editor's pick",
  ...COLLECTIONS.filter((c) => (c.stories as readonly string[]).includes(slug)).map((c) => c.title),
  ON_PLACE_PAGES.has(slug) && "place pages",
].filter(Boolean).join(", ") || "stories page only";

/** docs/STORIES.md, written from the stories list and the reviews above. */
export function renderStoryRegister(): string {
  const rows = STORIES.map((story) => {
    const slug = storySlug(story), review = REVIEWS[slug];
    return `| [${story.title}](../web/app/stories/${slug}/page.tsx) | ${where(slug)} | ${NO_SHARE_CARD.has(slug) ? "none (no chart until a place is picked)" : "yes"} | ${review?.status ?? "not yet reviewed"} | ${review?.reviewed ?? "—"} |`;
  });
  const details = STORIES.filter((story) => REVIEWS[storySlug(story)]).map((story) => {
    const review = REVIEWS[storySlug(story)];
    return [
      `### ${story.title}`, "",
      `Reviewed ${review.reviewed} · ${review.status}`, "",
      "| Source | Used for | As of | Coverage |", "|---|---|---|---|",
      ...review.sources.map((s) => `| \`${s.id}\` | ${s.use} | ${s.asOf} | ${s.coverage ?? "—"} |`),
      ...(review.issues?.length ? ["", "**Issues**", "", ...review.issues.map((i) => `- ${i}`)] : []),
      ...(review.ideas?.length ? ["", "**Ideas** (not decided)", "", ...review.ideas.map((i) => `- ${i}`)] : []),
    ].join("\n");
  });
  return [
    "# Stories register", "",
    "<!-- Generated from web/lib/storyRegister.ts by `cd web && npm run stories:register`. Edit that file, not this one. -->", "",
    "Every visual story, where it appears, when it is posted to social media and how its",
    "sources stood when last reviewed.",
    "Decisions about how the stories are built are in [ARCHITECTURE.md](ARCHITECTURE.md);",
    "open work is in [TODO.md](TODO.md), and ideas here are not decided.", "",
    `## All stories (${STORIES.length})`, "",
    "| Story | Where it appears | Share image | Status | Reviewed |", "|---|---|---|---|---|",
    ...rows, "",
    "## Posting order", "",
    "Two stories a week on X and Bluesky, Mondays and Fridays at 9 AM Eastern, from 2026-11-23",
    "(Fridays only before then); the plan is in [DIRECTOR_NOTES.md](DIRECTOR_NOTES.md)",
    "(\"Social media lineup\", \"Decision: two stories a week\"). 2026-12-25, 2026-12-28,",
    "2027-01-01 and 2027-01-04 are left free.", "",
    "| Date | Story | State |", "|---|---|---|",
    ...POSTING_ORDER.map((p) => {
      const story = STORIES.find((s) => storySlug(s) === p.slug);
      return `| ${p.date} | [${story?.title ?? p.slug}](../web/app/stories/${p.slug}/page.tsx) | ${p.state} |`;
    }), "",
    "## Reviews", "",
    details.join("\n\n"), "",
  ].join("\n");
}
