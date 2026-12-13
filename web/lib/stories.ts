/**
 * Visual stories (Director Note "Visualizing the data", 2026-10-22): the figures behind
 * each story, computed from published values when the site is built. Pure, so every
 * number a story states is testable without a network.
 */

/** The visual stories (Director Note "Visualizing the data", 2026-10-22). */
export const STORIES = [
  { href:"/stories/health-in-context",title:"Health in context",blurb:"CDC PLACES health estimates with geography, adult populations and uncertainty. Choose a place; county estimates are not town measurements." },
  { href:"/stories/sites-and-cleanup",title:"Sites and cleanup",blurb:"Open cleanups, sites managed with controls and heating-oil tank records, from NJDEP. Choose a place; a site count is not an address-level exposure or safety finding." },
  { href:"/stories/when-the-power-goes-out",title:"When the power goes out",blurb:"Annual utility-wide minutes without power, with and without major-event days. Explore the reporting basis and matched local suppliers without pretending it is a town's own outage record." },
  { href:"/stories/where-internet-reaches",title:"Where internet reaches",blurb:"FCC fiber and wired offers by mapped location and published area units. Choose a town, county or ZIP and inspect which geography, denominator and reporting dates the figures actually describe." },
  { href:"/stories/where-students-go",title:"Where students go",blurb:"How many K–12 students who live in a town, county or ZIP attend public or private school, by grade band and with survey margins, beside the district whose boundary covers it. Charter, vocational and choice schools count as public." },
  { href: "/stories/who-feels-housing-costs", title: "Who feels housing costs most?", blurb: "Renters and owners spending over 30% of income on housing, grouped by their HUD area family-income band, with survey uncertainty and local place selection." },
  { href: "/stories/pricier-towns", title: "What goes with pricier towns", blurb: "Working from home, owning, detached houses, a train nearby: which traits go with higher home values, against similar towns in the same county." },
  { href: "/stories/price-ladder", title: "The price ladder", blurb: "Every town's starter home, typical home and recent sales on one scale, so the spread and the gaps show." },
  { href: "/stories/priciest-and-cheapest", title: "Priciest and cheapest in each county", blurb: "The most and least expensive town and ZIP code in every county, widest gap first." },
  { href: "/stories/income-and-home-value", title: "Income against home value", blurb: "Every town as a dot, its households' income against its homes' value, with the 3× and 5× lines. Find yours." },
  { href: "/stories/who-moves-in", title: "Who’s moving in", blurb: "Households moving between counties, drawn as arcs, and whether those arriving earn more than those who stayed." },
  { href: "/stories/where-the-workday-goes", title: "Where the workday goes", blurb: "Each town's leading place of work outside itself: New York, Philadelphia, or one of New Jersey's job centres." },
  { href: "/stories/is-new-jersey-building", title: "Is New Jersey building?", blurb: "Homes permitted, finished and torn down, county by county, and the net homes added per 1,000." },
  { href: "/stories/what-the-housing-is", title: "What the housing is", blurb: "How old every town's homes are, and what kind: detached houses through buildings of 20 or more." },
  { href: "/stories/the-true-monthly-cost", title: "The true monthly cost", blurb: "Mortgage, tax, insurance, electricity, gas and water stacked by town, so low prices hiding high running costs show." },
  { href: "/stories/same-house-different-tax-bill", title: "Same house, different tax bill", blurb: "What each town's tax rate does to a home's yearly bill, and the towns whose assessments are overdue." },
  { href: "/stories/the-mortgage-market", title: "The mortgage market", blurb: "Why home-purchase loans are turned down, and which kinds are made, county by county." },
  { href: "/stories/water-you-can-check", title: "Water you can check", blurb: "Water systems with health-based violations, PFAS results against the EPA reference, and lead service lines still in the ground." },
  { href: "/stories/is-today-unusual", title: "Is today unusual here?", blurb: "Each county's home prices against incomes now, set against its own history." },
  { href: "/stories/whats-in-a-name", title: "What’s in a name?", blurb: "Do “Lake” towns cost more than “Park” towns? Every word New Jersey's town names share, priced against its own county." },
  { href: "/stories/the-long-commute-premium", title: "The long commute premium", blurb: "Longer commutes go with pricier towns, not cheaper ones. Who is doing the commuting explains it." },
  { href: "/stories/what-a-house-buys-in-land", title: "What a house buys in land", blurb: "The typical home's value per acre of its lot, from Hoboken's slivers to the Pinelands' acres." },
  { href: "/stories/your-towns-time-machine", title: "Your town's time machine", blurb: "The year each town's typical home first passed $500,000, and $1 million." },
  { href: "/stories/the-winter-empty-shore", title: "The winter-empty Shore", blurb: "Towns where most homes stand empty for much of the year, kept for the summer." },
  { href: "/stories/the-wawa-line", title: "The Wawa line", blurb: "Where Wawa gives way to QuickChek: New Jersey's north–south border, drawn by convenience stores, and what homes cost on each side." },
  { href: "/stories/the-starbucks-index", title: "The Starbucks index", blurb: "Starbucks or Dunkin', Trader Joe's or neither: what the shops in a town say about what its homes cost." },
  { href: "/stories/diner-capital", title: "Diner capital", blurb: "Where New Jersey's diners are, county by county and town by town, per resident." },
  { href: "/stories/the-leafy-premium", title: "The leafy premium", blurb: "How much of the ground under homes is shaded by trees, and whether shade goes with price." },
  { href: "/stories/court-circle-lane", title: "Court, Circle, Lane", blurb: "Towns of Courts and Circles against towns of Streets and Avenues: what street names say about when a town was built, and its prices." },
  { href: "/stories/living-higher", title: "Living higher", blurb: "How high above the sea New Jersey's homes stand, which towns sit lowest, and whether height costs more." },
  { href: "/stories/what-quiet-costs", title: "What quiet costs", blurb: "How many homes sit in the roar of highways, trains and planes, and whether the quiet towns cost more." },
  { href: "/stories/where-you-can-see-the-stars", title: "Where you can see the stars", blurb: "The darkest night skies over New Jersey's homes, from satellite night lights, and what a view of the Milky Way costs." },
  { href: "/stories/how-data-gets-rewritten", title: "How data gets rewritten", blurb: "Every time a source revised figures it had already published, and by how much." },
  { href: "/stories/boroughitis", title: "Boroughitis", blurb: "Why New Jersey has 564 towns: every municipality by the year it was incorporated, and the 1890s rush of new boroughs." },
  { href: "/stories/the-flood-claims-calendar", title: "The flood claims calendar", blurb: "Every day since 1978 that insured homes flooded, as a calendar: the storms are the bright stripes." },
  { href: "/stories/how-long-homes-sit", title: "How long homes sit", blurb: "How many days a listing waits for a buyer, every county, every month since 2016, and the year everything sold at once." },
  { href: "/stories/when-the-town-was-built", title: "When the town was built", blurb: "Each county's standing houses by the decade they went up, from the colonial towns to the Parkway suburbs." },
  { href: "/stories/how-big-the-houses-are", title: "How big the houses really are", blurb: "Houses as seen from above: every county's spread of footprints, and the towns with the biggest and smallest." },
  { href: "/stories/pavement-or-lawn", title: "Pavement or lawn", blurb: "How much of the ground under homes is paved, from Hoboken's concrete to the Pinelands' sand, and what it does to price." },
  { href: "/stories/the-hottest-counties", title: "The hottest counties", blurb: "How many summer days pass 90°F in each county now, against the thirty years from 1951." },
  { href: "/stories/the-pizza-bagel-line", title: "The pizza–bagel line", blurb: "How far from New York the bagel shop reaches: bagel shops against pizzerias, north to south." },
  { href: "/stories/hometown-famous", title: "Hometown famous", blurb: "Which towns have produced the most notable people for their size, and the best-known person born in each." },
  { href: "/stories/where-new-jersey-lives", title: "Where New Jersey lives", blurb: "New Jersey's 9.3 million people as spikes rising from the map, square by square, and the most crowded towns." },
  // Pennsylvania (Milestone 70): a story only it has keeps a plain address; a New Jersey
  // story told for it lives at `/stories/<slug>/pennsylvania`, under its own title.
  { href: "/stories/the-sheetz-wawa-line", title: "The Sheetz–Wawa line", blurb: "Where Sheetz gives way to Wawa: Pennsylvania's east–west divide, drawn by convenience stores, and what homes cost on either side." },
  { href: "/stories/living-higher/pennsylvania", title: "Living higher in Pennsylvania", blurb: "How high above the sea Pennsylvania's homes stand, from the Delaware's tidal edge to the Alleghenies, and whether height costs more." },
  { href: "/stories/where-you-can-see-the-stars/pennsylvania", title: "Where you can see the stars in Pennsylvania", blurb: "The darkest night skies over Pennsylvania's homes, from satellite night lights, and whether darker towns cost less." },
  { href: "/stories/what-quiet-costs/pennsylvania", title: "What quiet costs in Pennsylvania", blurb: "Road, rail and air noise around Pennsylvania's homes, and whether quieter towns cost more." },
  { href: "/stories/the-hottest-counties/pennsylvania", title: "The hottest counties in Pennsylvania", blurb: "How many summer days pass 90°F in each Pennsylvania county now, against the thirty years from 1951." },
];

/** The state a story is told for: Pennsylvania's carry `/pennsylvania`, or are its alone. */
export const PENNSYLVANIA_ONLY: ReadonlySet<string> = new Set(["/stories/the-sheetz-wawa-line"]);
export function storyState(href: string): "NJ" | "PA" {
  return href.endsWith("/pennsylvania") || PENNSYLVANIA_ONLY.has(href) ? "PA" : "NJ";
}

/** The same story told for the other state, if there is one. */
export function otherVersion(href: string): { href: string; state: "NJ" | "PA" } | null {
  const other = href.endsWith("/pennsylvania") ? href.slice(0, -"/pennsylvania".length) : `${href}/pennsylvania`;
  return STORIES.some((s) => s.href === other) ? { href: other, state: storyState(other) } : null;
}

/** A town with the latest value of each measure the stories read. */
export type StoryTown = {
  id: number;
  name: string;
  county: number;
  countyName: string;
  values: Partial<Record<string, number>>;
};

/** A trait a town has or lacks, read from one measure against a fixed line. */
export type Trait = {
  key: string;
  label: string;
  /** What having it means, in a reader's words. */
  rule: string;
  metric: string;
  has: (value: number) => boolean;
};

export const TRAITS: Trait[] = [
  { key: "wfh", label: "Many work from home", rule: "20% or more of workers work from home", metric: "acs_work_from_home_share", has: (v) => v >= 0.2 },
  { key: "owners", label: "Mostly owner-occupied", rule: "85% or more of homes lived in by their owners", metric: "acs_homeownership_rate", has: (v) => v >= 0.85 },
  { key: "detached", label: "Mostly detached houses", rule: "85% or more of homes are single-family detached", metric: "acs_share_detached", has: (v) => v >= 0.85 },
  { key: "rail", label: "Near a train", rule: "half or more of homes within reach of a rail station", metric: "transit_rail_homes_share", has: (v) => v >= 0.5 },
  { key: "old", label: "Old housing stock", rule: "30% or more of homes built before 1940", metric: "acs_share_built_pre_1940", has: (v) => v >= 0.3 },
  { key: "nyc", label: "New York jobs", rule: "10% or more of residents' jobs are in New York City", metric: "lodes_work_nyc_share", has: (v) => v >= 0.1 },
  { key: "longcommute", label: "Long commutes", rule: "15% or more of workers commute an hour or more", metric: "acs_commute_60plus_share", has: (v) => v >= 0.15 },
  { key: "overdue", label: "Assessments overdue", rule: "assessed values under 85% of sale prices (the Director's Ratio)", metric: "nj_director_ratio", has: (v) => v < 85 },
  { key: "flood", label: "Flood exposure", rule: "10% or more of homes in a flood zone", metric: "fema_flood_homes_share", has: (v) => v >= 0.1 },
  { key: "transit", label: "Transit commuters", rule: "15% or more of workers commute by public transit", metric: "acs_commute_transit_share", has: (v) => v >= 0.15 },
  { key: "water", label: "Water violations", rule: "some homes on a water system with a health-based violation since 2015", metric: "water_homes_share_violation", has: (v) => v > 0 },
  { key: "burden", label: "Strained renters", rule: "55% or more of renters spend over 30% of income on housing", metric: "acs_renter_cost_burden", has: (v) => v >= 0.55 },
  { key: "apartments", label: "Big apartment buildings", rule: "20% or more of homes in buildings of 20+ units", metric: "acs_share_20plus_units", has: (v) => v >= 0.2 },
  { key: "sites", label: "Contaminated sites", rule: "5 or more open contaminated sites", metric: "njdep_sites_open", has: (v) => v >= 5 },
];

/** The measure every story prices places by: Zillow's typical home value. */
export const PRICE = "zhvi_sfr";

export type Premium = {
  trait: Trait;
  /** Towns with the trait, and towns measured for it. */
  towns: number;
  measured: number;
  /** How much pricier a town with the trait is than one without, in the same county. */
  premium: number;
  /** Up to three towns with the trait, priciest first. */
  examples: string[];
};

/**
 * Each trait's premium: towns are compared only with towns in their own county, so the
 * trait is not standing in for "Bergen against Cumberland". A town's relative price is its
 * log value against its county's mean log value; a trait's premium is the gap between the
 * mean relative price of towns with it and towns without, as a percentage.
 * Descriptive, not causal: a trait goes with pricier towns, it does not make them so.
 */
/**
 * Each priced town's log typical home value against its county's mean log value: how much
 * dearer or cheaper it is than its own county, so a comparison is not "Bergen against
 * Cumberland" in disguise.
 */
export function relativePrices(towns: StoryTown[]): Map<number, number> {
  const priced = towns.filter((t) => (t.values[PRICE] ?? 0) > 0);
  const byCounty = new Map<number, number[]>();
  for (const t of priced) byCounty.set(t.county, [...(byCounty.get(t.county) ?? []), Math.log(t.values[PRICE]!)]);
  const countyMean = new Map([...byCounty].map(([c, logs]) => [c, logs.reduce((a, b) => a + b, 0) / logs.length]));
  return new Map(priced.map((t) => [t.id, Math.log(t.values[PRICE]!) - countyMean.get(t.county)!]));
}

/**
 * How much dearer one group of towns is than another, from their relative log prices, with a
 * 95% range. A story calls the groups alike when the range crosses zero, rather than at a fixed
 * cutoff a data refresh could tip either way.
 */
export function priceGap(group: number[], against: number[]): { gap: number; low: number; high: number; clear: boolean } {
  const mean = (xs: number[]) => xs.reduce((a, b) => a + b, 0) / xs.length;
  const variance = (xs: number[]) => xs.reduce((a, x) => a + (x - mean(xs)) ** 2, 0) / (xs.length - 1);
  const d = mean(group) - mean(against);
  const se = Math.sqrt(variance(group) / group.length + variance(against) / against.length);
  const low = Math.exp(d - 1.96 * se) - 1, high = Math.exp(d + 1.96 * se) - 1;
  return { gap: Math.exp(d) - 1, low, high, clear: low > 0 || high < 0 };
}

/**
 * How much dearer towns with each trait are than the other towns in their county. A trait is
 * left out unless at least `minTowns` have it and at least `minTowns` do not, and unless no more
 * than `maxShare` of the measured towns have it: a trait nearly every town has mostly says a
 * town is big.
 */
export function traitPremiums(towns: StoryTown[], traits: Trait[] = TRAITS, { minTowns = 5, maxShare = 1 } = {}): Premium[] {
  const priced = towns.filter((t) => (t.values[PRICE] ?? 0) > 0);
  const rel = relativePrices(towns);
  const relative = (t: StoryTown) => rel.get(t.id)!;
  const mean = (xs: number[]) => xs.reduce((a, b) => a + b, 0) / xs.length;
  return traits
    .map((trait) => {
      const measured = priced.filter((t) => t.values[trait.metric] !== undefined);
      const yes = measured.filter((t) => trait.has(t.values[trait.metric]!));
      const no = measured.filter((t) => !trait.has(t.values[trait.metric]!));
      if (yes.length < minTowns || no.length < minTowns || yes.length > maxShare * measured.length) return null;
      return {
        trait,
        towns: yes.length,
        measured: measured.length,
        premium: Math.exp(mean(yes.map(relative)) - mean(no.map(relative))) - 1,
        examples: [...yes].sort((a, b) => b.values[PRICE]! - a.values[PRICE]!).slice(0, 3).map((t) => t.name),
      };
    })
    .filter((p): p is Premium => p !== null)
    .sort((a, b) => b.premium - a.premium);
}

export type LadderRow = { id: number; name: string; countyName: string; starter: number | null; typical: number; sale: number | null };

/** Every priced town's three prices, priciest typical home first. */
export function ladder(towns: StoryTown[]): LadderRow[] {
  return towns
    .filter((t) => (t.values[PRICE] ?? 0) > 0)
    .map((t) => ({
      id: t.id,
      name: t.name,
      countyName: t.countyName,
      starter: t.values.zhvi_bottom_tier ?? null,
      typical: t.values[PRICE]!,
      sale: t.values.sr1a_median_sale_price ?? null,
    }))
    .sort((a, b) => b.typical - a.typical);
}

export type Place = { id: number; name: string; value: number };
export type CountyExtremes = { county: number; countyName: string; priciest: Place; cheapest: Place; zipPriciest: Place | null; zipCheapest: Place | null; spread: number };

/** Each county's priciest and cheapest town and ZIP code by typical home value, widest gap first. */
export function extremes(towns: StoryTown[], zips: (Place & { county: number | null })[], counties: Map<number, string>): CountyExtremes[] {
  const out: CountyExtremes[] = [];
  for (const [county, countyName] of counties) {
    const here = towns.filter((t) => t.county === county && (t.values[PRICE] ?? 0) > 0).map((t) => ({ id: t.id, name: t.name, value: t.values[PRICE]! }));
    if (here.length < 2) continue;
    here.sort((a, b) => b.value - a.value);
    const z = zips.filter((p) => p.county === county).sort((a, b) => b.value - a.value);
    out.push({
      county,
      countyName,
      priciest: here[0],
      cheapest: here[here.length - 1],
      zipPriciest: z[0] ?? null,
      zipCheapest: z.length > 1 ? z[z.length - 1] : null,
      spread: here[0].value / here[here.length - 1].value,
    });
  }
  return out.sort((a, b) => b.spread - a.spread);
}

/** The centre of an outline's rings, as the mean of its points: enough to place a ZIP code. */
export function centre(rings: number[][]): [number, number] {
  let x = 0, y = 0, n = 0;
  for (const ring of rings) for (let i = 0; i + 1 < ring.length; i += 2) { x += ring[i]; y += ring[i + 1]; n++; }
  return n ? [x / n, y / n] : [NaN, NaN];
}

/** Whether a point is inside any of an outline's rings (even-odd). */
export function inside([px, py]: [number, number], rings: number[][]): boolean {
  let hit = false;
  for (const ring of rings) {
    for (let i = 0, j = ring.length - 2; i + 1 < ring.length; j = i, i += 2) {
      const [xi, yi, xj, yj] = [ring[i], ring[i + 1], ring[j], ring[j + 1]];
      if (yi > py !== yj > py && px < ((xj - xi) * (py - yi)) / (yj - yi) + xi) hit = !hit;
    }
  }
  return hit;
}

/** Where a town's home values sit against its incomes: under 3×, 3× to 5×, or over 5×. */
export function ratioBand(income: number, value: number): "under3" | "3to5" | "over5" {
  const r = value / income;
  return r < 3 ? "under3" : r <= 5 ? "3to5" : "over5";
}

export type MonthlyCost = { mortgage: number; tax: number; insurance: number; electricity: number; gas: number; water: number };

/**
 * A typical home's month, every part a typical figure for the town: principal and interest
 * on the typical home value at 20% down and the national 30-year rate, a twelfth of the
 * typical tax bill, insurance and water bills, and the monthly electricity and gas bills.
 * Null where the town lacks the home value or tax bill the month mostly rests on.
 */
export function monthlyCost(values: Partial<Record<string, number>>, ratePct: number, payment: (principal: number, ratePct: number) => number): MonthlyCost | null {
  const home = values[PRICE], tax = values.modiv_median_tax_bill;
  if (!home || !tax) return null;
  return {
    mortgage: payment(home * 0.8, ratePct),
    tax: tax / 12,
    insurance: (values.acs_median_home_insurance ?? 0) / 12,
    electricity: values.acs_median_electricity ?? 0,
    gas: values.acs_median_gas ?? 0,
    water: (values.acs_median_water_sewer ?? 0) / 12,
  };
}

export type Destination = { name: string; region_id: number | null; share: number };

/** A town's leading place of work other than itself and the catch-alls ("Elsewhere in ..."). */
export function leadingDestination(destinations: Destination[], self: number): Destination | null {
  // "Elsewhere in …" and "Other states" are remainders, not a place one works "in".
  return destinations.find((d) => d.region_id !== self && !d.name.startsWith("Elsewhere") && d.name !== "Other states") ?? null;
}

/** Round values for a ratio-scale axis between `lo` and `hi`: 1, 2 and 5 times powers of ten, at most `most` of them. */
export function logTicks(lo: number, hi: number, most = 6): number[] {
  const out: number[] = [];
  for (let k = Math.floor(Math.log10(lo)); k <= Math.ceil(Math.log10(hi)); k++) {
    for (const m of [1, 2, 5]) {
      const v = m * 10 ** k;
      if (v >= lo && v <= hi) out.push(v);
    }
  }
  // Too many: keep every other one, so the labels never crowd.
  return out.length > most ? out.filter((_, i) => i % 2 === out.length % 2) : out;
}

/** A price axis tick in short form: on a ratio scale $500,000, $1,000,000 and $2,000,000 sit
 *  close together, and written in full they ran into each other below desktop width. */
export const priceTick = (v: number) => v >= 1e6 ? `$${v / 1e6}M` : `$${Math.round(v / 1e3)}K`;

/** `logTicks` for a price axis between `lo` and `hi`, leaving out any within 4% of either
 *  end, where its label would hang past the track or into the column beside it. */
export function priceTicks(lo: number, hi: number, most = 6): number[] {
  const at = (v: number) => (Math.log(v) - Math.log(lo)) / (Math.log(hi) - Math.log(lo));
  return logTicks(lo, hi, most).filter((v) => at(v) > .04 && at(v) < .96);
}

/** A least-squares line through points, for a trend drawn on a scatter. */
export function trend(points: [number, number][]): { slope: number; intercept: number } {
  const n = points.length || 1;
  const mx = points.reduce((s, p) => s + p[0], 0) / n, my = points.reduce((s, p) => s + p[1], 0) / n;
  const sxx = points.reduce((s, p) => s + (p[0] - mx) ** 2, 0), sxy = points.reduce((s, p) => s + (p[0] - mx) * (p[1] - my), 0);
  const slope = sxx ? sxy / sxx : 0;
  return { slope, intercept: my - slope * mx };
}

/** A town's name without its legal type ("Trenton city" → "Trenton"), so "City" means a name, not a form of government. */
export function baseName(name: string): string {
  return name.replace(/ (city|borough|township|town|village)$/, "");
}

export type WordPremium = { word: string; towns: StoryTown[]; premium: number; low: number; high: number; clear: boolean };

/**
 * Whether a town's name holds `word` (2026-12-03 review, docs/STORIES.md): at the start or
 * the end of one of the name's words, so "Wood" takes Ridgewood and Wood-Ridge and "Field"
 * Bloomfield, but not inside a word, as "Lake" was in Interlaken; and not where a longer word
 * on the list holds it, as "Ridge" was in Woodbridge and Bridgeton.
 */
export function nameHas(name: string, word: string, words: readonly string[] = []): boolean {
  const lower = baseName(name).toLowerCase(), w = word.toLowerCase();
  const longer = words.map((x) => x.toLowerCase()).filter((x) => x !== w && x.includes(w));
  for (let at = lower.indexOf(w); at !== -1; at = lower.indexOf(w, at + 1)) {
    const end = at + w.length;
    const edge = !/[a-z]/.test(lower[at - 1] ?? " ") || !/[a-z]/.test(lower[end] ?? " ");
    const inside = longer.some((x) => {
      const off = x.indexOf(w);
      return off !== -1 && lower.startsWith(x, at - off);
    });
    if (edge && !inside) return true;
  }
  return false;
}

/**
 * What a word in a town's name goes with: the mean county-relative price of towns whose
 * name holds it, against all priced towns, with a 95% range (`priceGap`), for words at
 * least `min` towns share. `clear` when the range leaves zero.
 */
export function wordPremiums(towns: StoryTown[], words: string[], min = 5): WordPremium[] {
  const rel = relativePrices(towns);
  const all = [...rel.values()];
  return words
    .map((word) => {
      const having = towns.filter((t) => rel.has(t.id) && nameHas(t.name, word, words));
      const gap = having.length > 1 ? priceGap(having.map((t) => rel.get(t.id)!), all) : { gap: 0, low: 0, high: 0, clear: false };
      return { word, towns: having.sort((a, b) => b.values[PRICE]! - a.values[PRICE]!), premium: gap.gap, low: gap.low, high: gap.high, clear: gap.clear };
    })
    .filter((w) => w.towns.length >= min)
    .sort((a, b) => b.premium - a.premium);
}

/** The first year a series reached a threshold, or null if it never has. */
export function crossingYear(series: { year: number; value: number }[], threshold: number): number | null {
  return series.find((p) => p.value >= threshold)?.year ?? null;
}

