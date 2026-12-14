import Link from "next/link";
import type { ReactNode } from "react";

import { api, type PacketLevel } from "@/lib/api";
import { formatValue } from "@/lib/format";
import { checklist, type CheckItem, type GuideData } from "@/lib/guide";
import { fullPath, regionPath } from "@/lib/placeRoutes";
import { highest, ordinal, share, sizePct, standing, standsOut, TAKEAWAYS, takeawayLevel, type Standing, type Takeaway } from "@/lib/takeaways";

const WORDS: Record<number, string> = { 1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six" };

/**
 * A place's briefing, as slides (#498, made general and short by #511, Milestone 62): a New
 * Jersey town's, and since Milestone 65 any county's, in either state.
 *
 * The same seven slides, in the same order, for every New Jersey town, so two briefings
 * can be read side by side (ARCHITECTURE #520): title; at a glance, the three topics where
 * the town sits furthest from the state's median town (`standsOut`, #512); what homes
 * cost; property taxes; flood risk; the homes and the market; sources. The commute is one
 * of the topics At a glance can pick, but has no slide of its own: the owner wants a
 * distance-to-the-train figure before a commute slide.
 *
 * Built on the server at export time, so the slides are in the page's HTML; the browser
 * only moves between them (`Briefing.tsx`). Every slide follows one layout: a running
 * section header; an action title stating the slide's conclusion, so the titles alone tell
 * the story; one key figure beside New Jersey's median town; one picture; one line of
 * context; and a footer with the source and date.
 *
 * A county's briefing (Milestone 65) is the same deck set against its state's median county,
 * with one slide of its own, "Its towns": the spread between its cheapest and dearest towns.
 * Where a state publishes no figure (Pennsylvania has no county tax bills or deed records
 * here), the slide says so rather than dropping out, so every briefing keeps the same order.
 */

export type Slide = {
  key: string; section: string; kicker: string; headline: string; why?: string; source?: string;
  figure?: { value: string; label: string; versus?: string }; standing?: Standing | null;
  body?: ReactNode; flagged?: boolean; plain?: boolean;
  /** Speaker notes: the full findings, limits and caveats the slide leaves out. */
  notes?: ReactNode;
};

const usd = (v: number) => formatValue(v, "usd");
const pct = (v: number) => `${Math.round(v * 100)}%`;
const year = (d: string) => d.slice(0, 4);

/** The measures whose state median place the slides set beside the place's figure. */
const MEDIAN_OF = ["sr1a_median_sale_price", "zhvi_sfr", "modiv_median_tax_bill", "sr1a_turnover_per_1000", "fema_flood_homes_share", "modiv_median_year_built", "acs_median_year_built"] as const;
export type Medians = Partial<Record<(typeof MEDIAN_OF)[number], number>>;

/** Who a briefing is about: its state, and the kind of place it is set against. */
export type Scope = { state: "NJ" | "PA"; stateName: string; noun: "town" | "county"; nouns: "towns" | "counties" };
export const TOWN_SCOPE: Scope = { state: "NJ", stateName: "New Jersey", noun: "town", nouns: "towns" };

const medians = new Map<string, Promise<Medians>>();

/** The middle of each measure's published ranking among a state's places of one kind: one
 *  answer for every place, so asked once per build worker rather than once a page. */
export function stateMedians(level: "municipality" | "county", state: "NJ" | "PA"): Promise<Medians> {
  const key = `${level}/${state}`;
  if (!medians.has(key)) medians.set(key, Promise.all(MEDIAN_OF.map(async (id) => {
    const v = ((await api.values(id, level, 5000, state))?.items ?? []).map((x) => x.value).filter(Number.isFinite).sort((a, b) => a - b);
    return v.length ? [id, v[Math.floor(v.length / 2)]] as const : null;
  })).then((pairs) => Object.fromEntries(pairs.filter((p) => p !== null))));
  return medians.get(key)!;
}

/** New Jersey's median towns, which a town's briefing is set against. */
export const njMedians = () => stateMedians("municipality", "NJ");

/** One end of a county's towns on a measure. */
export type TownEnd = { id: number; name: string; value: number };
/** A county's towns on one measure: the lowest and highest, and how many have a figure. */
export type TownRange = { low: TownEnd; high: TownEnd; with: number; values: number[] };
/** A county's towns on one measure: each town's value, and where each sits among the
 *  state's `of` towns, by size (0 the smallest, 100 the largest). */
export type TownSpread = { metric: string; of: number; values: Map<number, number>; pcts: number[] };
/** A county's towns: "Its towns" (price and tax), the title map, and every figure slide's
 *  line of towns, keyed by the slide's metric (`price` is the price measure's). */
export type CountyTowns = { count: number; ids: Set<number>; price: TownRange | null; priceLabel: string; tax: TownRange | null; spread: Record<string, TownSpread> };

/** The state's places as a line, this place as a dot, the median place as a tick. A
 *  county's adds a second line beneath (Milestone 65): its own towns, each a small dot where
 *  it sits among the state's towns, so a reader sees both where the county stands and how
 *  far apart its towns are. */
function Strip({ level, low, high, middle, towns, state }: { level?: PacketLevel; low: string; high: string; middle: string; towns?: TownSpread; state?: string }) {
  if (!level || level.percentile == null) return null;
  const mine = towns && towns.metric === level.metric_id ? towns : undefined;
  return <div className="bf-strip" aria-hidden="true">
    <span className="bf-strip-track"><b style={{ left: "50%" }} /><i style={{ left: `${sizePct(level)}%` }} /></span>
    <span className="bf-strip-ends"><small>{low}</small><small>{middle}</small><small>{high}</small></span>
    {mine && <>
      <span className="bf-strip-track bf-strip-towns">{mine.pcts.map((p, n) => <i key={n} style={{ left: `${p}%` }} />)}</span>
      <span className="bf-strip-caption"><small>Its {mine.values.size} towns with a figure, among {state}’s {mine.of.toLocaleString("en-US")}</small></span>
    </>}
  </div>;
}

/** A check in full, for the notes: what the figures say, and what they cannot. */
const noteOf = (c?: CheckItem) => c ? <div key={c.key}><b>{c.title}.</b> {c.finding}{c.flag ? ` ${c.flag}.` : ""} <i>{c.limitation}</i></div> : null;

/** How each At a glance topic reads as a tile. */
const TILE: Record<Takeaway["key"], { value: (l: PacketLevel) => string; label: string }> = {
  tax: { value: (l) => usd(l.value), label: "typical tax bill a year" },
  price: { value: (l) => usd(l.value), label: "typical home price" },
  commute: { value: (l) => `${Math.round(l.value)} min`, label: "average commute" },
  flood: { value: (l) => pct(l.value), label: "of homes in FEMA’s high-risk flood zone" },
  built: { value: (l) => String(Math.round(l.value)), label: "year the typical home was built" },
  turnover: { value: (l) => `${Math.round(l.value)} per 1,000`, label: "homes sold each year" },
};

export const SECTIONS = ["Overview", "Cost", "Risk", "Homes", "Sources"];

/** "Union Township" for a town end, linked to its own page. */
const townLink = (t: TownEnd) => <Link href={regionPath(t.id)}>{t.name}</Link>;

/** The slides, from the guide's own data and checks and the state's median places.
 *  `art` is the title slide's picture; `builtAt` dates the briefing; `scope` says which
 *  state and kind of place it is set against; `towns` gives a county its own slide. */
export function slidesFor(data: GuideData, nj: Medians, { art, builtAt, scope = TOWN_SCOPE, towns }: { art?: ReactNode; builtAt: Date; scope?: Scope; towns?: CountyTowns }): Slide[] {
  const lv = (id: string) => data.levels.find((l) => l.metric_id === id);
  // "Bergen County", not "Bergen": a county's name alone reads as a town.
  const name = data.region.level === "county" ? `${data.region.name} County` : data.region.name;
  const id = data.region.region_id;
  const county = data.region.parent?.name ?? "";
  const sourceOf = (l?: PacketLevel) => {
    if (!l) return undefined;
    const s = data.sources.find((x) => x.source_id === l.source_id);
    // A rate this site works out (turnover) names the records it is worked out from.
    if (l.metric_id === "sr1a_turnover_per_1000") return `Worked out from NJ deed records (SR-1A), ${year(l.period_end)}`;
    return `Source: ${s?.publisher ?? s?.name ?? l.source_id}, ${year(l.period_end)}`;
  };
  const checks = checklist(data, { place: fullPath(id), tax: `/tax?town=${data.region.geoid}` });
  const check = (k: string) => checks.find((c) => c.key === k);
  const sale = lv("sr1a_median_sale_price"), zhvi = lv("zhvi_sfr");
  const price = sale ?? zhvi;
  const tax = lv("modiv_median_tax_bill"), turnover = lv("sr1a_turnover_per_1000"), sales = lv("sr1a_sales_count");
  // FEMA's zones are published only where its digital map covers 95% of homes (#301).
  const mapped = lv("fema_mapped_homes_share"), unmapped = mapped && mapped.value < 0.95 ? mapped : undefined;
  const flood = lv("fema_flood_homes_share"), built = lv("modiv_median_year_built") ?? lv("acs_median_year_built");
  const income = lv("acs_median_hh_income");
  const { state, stateName, noun, nouns } = scope;
  const middle = `${state} median ${noun}`;
  const versus = (v: number | undefined, fmt: (n: number) => string) => (v == null ? undefined : `${middle}: ${fmt(v)}`);
  const top = standsOut(data.levels);
  const say = (l: PacketLevel, more: string, less: string) => share(l, more, less, state, nouns);
  const stand = (l?: PacketLevel) => standing(l, state);
  const tileSay = (t: Takeaway, l: PacketLevel) => say(l, `${t.more} than`, `${t.less} than`);
  const county_ = noun === "county";
  // How many of the six topics this place has a figure for: Pennsylvania's lack the tax
  // bill and turnover, which come from New Jersey's own records.
  const published = TAKEAWAYS.filter((t) => takeawayLevel(data.levels, t)).length;
  const asOf = [price, tax].filter(Boolean).map((l) => l!.period_end).sort().at(-1);
  const prepared = builtAt.toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric", timeZone: "America/New_York" });

  const theTowns = towns ? countyTownsSlide(towns, name) : null;
  const slides: Slide[] = [
    { key: "title", notes: <p>Use the arrow keys or swipe to move, F for full screen, N to show or hide these notes. The same slides appear for every {noun}, in the same order, so briefings can be compared.</p>, section: "Overview", kicker: "Briefing", plain: true,
      headline: name,
      body: <div className="bf-title">{art}<p>{county_ ? stateName : `${county}${county ? ", " : ""}${stateName}`}</p><p>{SECTIONS.slice(1).join(" · ")}</p><p className="bf-title-date">Prepared {prepared}{asOf ? ` · latest figures from ${year(asOf)}` : ""}</p></div> },
    { key: "bottom", notes: <p>The figures shown are the ones furthest from {stateName}’s median {noun}, among home price, tax bill, commute, flood risk, home age and how often homes sell, where each is published. Furthest from the middle is not the same as most important; the full page has every figure.</p>, section: "Overview", kicker: "At a glance",
      headline: `${name} stands out on ${top.map((x) => x.t.topic).join(", ").replace(/, ([^,]*)$/, " and $1")}`,
      why: top.length === published
        ? `Only ${WORDS[published] ?? published} of the six figures this slide compares are published here; each is set against ${stateName}’s median ${noun}.`
        : `These are the ${WORDS[top.length] ?? top.length} of the ${WORDS[published] ?? published} published here where it sits furthest from ${stateName}’s median ${noun}.`,
      body: <div className="bf-tiles">{top.map(({ t, l }) => <div key={t.key} className="bf-tile" data-mark={stand(l)?.mark}><b>{TILE[t.key].value(l)}</b><span>{TILE[t.key].label}</span><small>{tileSay(t, l)}</small></div>)}</div> },
    { key: "price", notes: <>{sale ? <p>The recorded sale price is the median of homes that actually sold here in the last twelve months to the date shown, from New Jersey’s deed records (SR-1A); sales between relatives and other non-market transfers are set aside. Zillow’s estimate models every home, sold or not, so the two differ.</p> : <p>Zillow’s home value index estimates the typical home’s value, sold or not; {stateName} publishes no deed-record sale prices here.</p>}{lv("sr1a_price_lower_quartile") && lv("sr1a_price_upper_quartile") && <p>Half of recorded sales fell between {usd(lv("sr1a_price_lower_quartile")!.value)} and {usd(lv("sr1a_price_upper_quartile")!.value)}.</p>}</>, section: "Cost", kicker: "What homes cost", standing: stand(price), source: sourceOf(price),
      headline: price ? `Homes here cost ${say(price, "more than", "less than")}` : "No home price is published here",
      figure: price ? { value: usd(price.value), label: sale ? "median recorded sale price" : "Zillow’s typical home value", versus: versus(nj[price.metric_id as keyof Medians], usd) } : undefined,
      why: "Price is the plainest measure of demand for a place and of who can live there.",
      body: <><Strip level={price} low="Least expensive" high="Most expensive" middle={middle} towns={towns?.spread.price} state={state} />{sale && zhvi && <p className="bf-note">Zillow’s estimate for the typical home is {usd(zhvi.value)}. Sales count only homes that changed hands.</p>}</> },
    ...(theTowns ? [theTowns] : []),
    { key: "tax", notes: noteOf(check("tax")), section: "Cost", kicker: "Property taxes", standing: stand(tax), source: sourceOf(tax), flagged: Boolean(check("tax")?.flag),
      headline: tax ? (highest(tax) <= 50 && highest(tax) <= (tax.of ?? 0) / 4 ? `Taxes here are the ${ordinal(highest(tax))} highest of ${tax.of} ${state} ${nouns}` : `Taxes here are ${say(tax, "higher than", "lower than")}`) : state === "PA" ? "Pennsylvania’s tax bills are not published here" : "No tax bill is published here",
      figure: tax ? { value: usd(tax.value), label: "typical tax bill a year", versus: versus(nj.modiv_median_tax_bill, usd) } : undefined,
      why: state === "PA" ? "Pennsylvania has no statewide file of tax bills like New Jersey’s; this site reads New Jersey’s alone." : "New Jersey’s tax bills are set by each town’s and school district’s budget, so they differ widely between neighbours.",
      body: <><Strip level={tax} low="Lowest bills" high="Highest bills" middle={middle} towns={towns?.spread.modiv_median_tax_bill} state={state} />{check("tax")?.flag && <p className="bf-flag">{check("tax")!.flag}</p>}</> },
    { key: "flood", notes: noteOf(check("flood")), section: "Risk", kicker: "Flood risk", standing: stand(flood), source: sourceOf(flood), flagged: Boolean(check("flood")?.flag),
      headline: flood ? `The share of homes in a flood zone is ${say(flood, "higher than", "lower than")}` : unmapped ? `FEMA’s flood map covers only ${pct(unmapped.value)} of homes here` : "Flood zones are not published here",
      figure: flood ? { value: pct(flood.value), label: "of homes in FEMA’s high-risk flood zone", versus: versus(nj.fema_flood_homes_share, pct) } : undefined,
      why: !flood && unmapped
        ? "The share of homes in a flood zone is published only where FEMA’s digital map covers at least 95% of them; below that it would undercount. Check the flood map for a particular address."
        : "Homes in FEMA’s high-risk zone usually need flood insurance to get a mortgage, and the cost follows the home.",
      body: <Strip level={flood} low="Fewest in a zone" high="Most in a zone" middle={middle} towns={towns?.spread.fema_flood_homes_share} state={state} /> },
    { key: "homes", notes: <>{noteOf(check("age"))}{noteOf(check("turnover"))}</>, section: "Homes", kicker: "The homes and the market", standing: stand(built), source: sourceOf(built),
      headline: built ? `Homes here are ${say(built, "newer than", "older than")}` : "Home ages are not published here",
      figure: built ? { value: String(Math.round(built.value)), label: "year the typical home was built", versus: versus(nj[built.metric_id as keyof Medians], (n) => String(Math.round(n))) } : undefined,
      why: turnover ? "The age of the homes records when a place grew; how often they sell shows how much comes onto the market." : "The age of the homes records when a place grew.",
      body: <><Strip level={built} low="Oldest" high="Newest" middle={middle} towns={built ? towns?.spread[built.metric_id] : undefined} state={state} />{turnover && <p className="bf-note">{Math.round(turnover.value)} of every 1,000 homes sell each year: {say(turnover, "more often than", "less often than")}.{sales ? ` ${Math.round(sales.value)} sold in the latest year.` : ""}</p>}</> },
    { key: "sources", notes: <ul>{data.sources.map((x) => <li key={x.source_id}>{x.name} — {x.publisher}. {x.license}.</li>)}</ul>, section: "Sources", kicker: "Sources", plain: true,
      headline: "Where every figure came from",
      body: <><p className="bf-note">{income ? `For scale: the median household here earns ${usd(income.value)} a year. ` : ""}All figures and dates are on <Link href={fullPath(id)}>{name}’s full page</Link>. Computed by fixed rules from public data; not written by AI.</p>
        <ul className="bf-sources">{[...new Set(data.sources.map((s) => s.publisher ?? s.name))].slice(0, 18).map((n) => <li key={n}>{n}</li>)}</ul></> },
  ];
  return slides;
}

/**
 * A county's own slide (Milestone 65): how far apart its towns are, on the price slide's
 * measure and on the tax bill, each end linked to its town. Towns with no published figure
 * are left out and counted, never guessed: Zillow covers about a quarter of Pennsylvania's.
 */
function countyTownsSlide(t: CountyTowns, name: string): Slide | null {
  if (!t.price && !t.tax) return null;
  const times = (r: TownRange) => r.low.value > 0 ? r.high.value / r.low.value : null;
  const spread = t.price ? times(t.price) : null;
  const row = (label: string, r: TownRange) => <p className="bf-note"><b>{label}:</b> from {usd(r.low.value)} in {townLink(r.low)} to {usd(r.high.value)} in {townLink(r.high)}{r.with < t.count ? ` (${r.with} of ${t.count} towns have a figure)` : ""}.</p>;
  // Every town a dot, on a log scale so a tenfold spread does not crush the cheap end.
  const dots = (r: TownRange) => {
    const lo = Math.log(r.low.value), span = Math.log(r.high.value) - lo || 1;
    return <div className="bf-strip bf-towns" aria-hidden="true">
      <span className="bf-strip-track">{r.values.map((v, n) => <i key={n} style={{ left: `${((Math.log(v) - lo) / span) * 100}%` }} />)}</span>
      <span className="bf-strip-ends"><small>{r.low.name}</small><small>each dot a town</small><small>{r.high.name}</small></span>
    </div>;
  };
  return { key: "towns", section: "Cost", kicker: "Its towns",
    figure: t.price && spread ? { value: `${spread.toFixed(1)}×`, label: "dearest town’s price against its cheapest" } : undefined,
    notes: <p>The ends of {name}’s {t.count} towns on each measure, from the same published figures as each town’s own page. A town with no figure is left out, never estimated.</p>,
    headline: t.price && spread && spread >= 1.5
      ? `Its dearest town costs ${spread >= 2 ? `${spread.toFixed(1)} times` : `${Math.round((spread - 1) * 100)}% more than`} its cheapest`
      : `Its ${t.count} towns ${t.price ? "sit close together on price" : "differ on tax bills"}`,
    why: "A county is an average of very different places; where a home is within it can matter as much as the county.",
    body: <>{t.price && dots(t.price)}{t.price && row(t.priceLabel, t.price)}{t.tax && row("Typical tax bill", t.tax)}</> };
}
