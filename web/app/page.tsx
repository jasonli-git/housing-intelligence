import type { Metadata } from "next";
import { COVERED_STATES, coveredNames } from "@/lib/states";
import Link from "next/link";

import home from "./_poster/home.module.css";
import original from "./homepage.module.css";
import "./housing-entry.css";
import "./state-navigation.css";
import { Glossed } from "@/components/Glossed";
import { Masthead } from "@/components/Masthead";
import { FeaturedStory } from "@/components/FeaturedStory";
import { RegionMap } from "@/components/RegionMap";
import { PlaceSearch } from "@/components/PlaceSearch";
import { BlueskyMark, XMark } from "@/components/SocialIcons";
import { HomeStories } from "@/components/HomeStories";
import { HomeBudgetBand } from "@/components/HomeBudgetBand";
import { budgetHref } from "@/lib/homeBudget";
import { affordData } from "@/lib/affordData";
import { api, artifactUrl, censusRegionSeries, nationalMortgageRate, nationalScoreSeries } from "@/lib/api";
import { easternDate, featurable, featuredOn } from "@/lib/featuredStory";
import { resolvePlace } from "@/lib/placeRoutes";
import { regionPanel } from "@/lib/regionFigures";
import { KIND_LABELS, KIND_MEANINGS, kindOf, type RecordType } from "@/lib/kinds";
import { buyerPhrase, latestPrice, marketTakeaways, monthLabel, paymentShareLine, scoreboard, type ScoreTile } from "@/lib/nationalScoreboard";
import { pageMetadata } from "@/lib/meta";
import { BLUESKY_URL, X_URL } from "@/lib/site";
import { LIBRARY_STORIES, storySlug } from "@/lib/storyLibrary";

export const metadata: Metadata = pageMetadata({
  title: "What would it cost to live there? — Housing Intelligence",
  description: `Home prices, rents, property taxes and flood risk for every town in ${coveredNames()}. Free, with the source and date of every figure.`,
  path: "/",
});

// Places to try on the region map's state cards, by state. New Jersey's were Hoboken and
// Princeton, two of its costliest; these are where more of its buyers look (critique
// 2026-11-30).
const EXAMPLE_TOWNS: Record<string, { name: string; slug: string }[]> = {
  NJ: [{ name: "Toms River", slug: "toms-river" }, { name: "Vineland", slug: "vineland" }],
  PA: [{ name: "Philadelphia", slug: "philadelphia" }, { name: "Pittsburgh", slug: "pittsburgh" }],
};

// One word for each reading, in both views (critique 2026-12-03): a figure that did not move
// either way for a buyer, for whatever reason, reads "Neither".
const TONE_WORDS = { harder: "Harder", easier: "Easier", mixed: "Neither", flat: "Neither", context: "Neither" };
const SHORT_KIND: Record<RecordType, string> = { survey: "Survey", administrative: "Records", determination: "Determination", benchmark: "Benchmark", calculated: "Calculated", modelled: "Modelled" };
// Which figures back each takeaway; the takeaway leads, the figures are its evidence.
const EVIDENCE: Record<string, string[]> = { rate: ["rate"], afford: ["afford", "income"], choice: ["listings", "days", "cuts"], prices: ["prices"], rent: ["rent"], vacancy: ["vacancy"], building: ["starts", "supply"], sales: ["sales"], ownership: ["ownership"], delinquency: ["delinquency"] };

// The four groups the table prints its figures under. A figure sits in the group of the
// takeaway it backs, in this order.
const GROUPS = [
  { label: "Buying", ids: ["rate", "afford", "prices", "choice"] },
  { label: "Renting", ids: ["rent", "vacancy"] },
  { label: "Building", ids: ["building", "sales"] },
  { label: "Owners", ids: ["ownership", "delinquency"] },
];

/** A change as both views write it: an arrow for the direction, the amount, and "No change"
    when it rounds to nothing ("0 days", "0.0 points" read as errors). */
function Change({ tile, year }: { tile: ScoreTile; year?: boolean }) {
  const text = (tile.change ?? "").trim();
  if (!text) return <>—</>;
  if (!/^[+\u2212-]/.test(text)) return <>No change</>;
  return <><span aria-hidden="true">{text.startsWith("+") ? "▲" : "▼"}</span>{text.replace(/^[+\u2212-]/, "")}{year && <small> in a year</small>}</>;
}

/** Figures named in a sentence: "a", "a and b", "a, b and c". */
const named = (tiles: ScoreTile[]) => { const names = tiles.map(buyerPhrase); return names.length < 2 ? names.join("") : `${names.slice(0, -1).join(", ")} and ${names.at(-1)}`; };

const points = (tile: ScoreTile) => tile.trend.flatMap((p) => (p.value === null ? [] : [{ date: p.date, value: p.value }]));
/** The reading a year before the latest one, or null when the series is shorter than that. */
function yearAgo(tile: ScoreTile) {
  const rows = points(tile), last = rows.at(-1);
  if (!last) return null;
  const target = `${Number(last.date.slice(0, 4)) - 1}${last.date.slice(4)}`;
  return rows.filter((p) => p.date <= target).at(-1)?.value ?? null;
}

/** An earlier reading of a figure, written the way its latest value is written
    ("$87,460" gives "$83,160", "1.18M" gives "1.10M"). */
function written(tile: ScoreTile, v: number): string {
  const found = tile.value.match(/^([+\u2212-]?)([^\d+\u2212-]*)(\d[\d,]*\.?\d*)(.*)$/);
  if (!found) return String(v);
  const shown = parseFloat(found[3].replace(/,/g, "")), factor = Math.abs(tile.now) / shown || 1, places = (found[3].split(".")[1] ?? "").length;
  const body = (Math.abs(v) / factor).toLocaleString("en-US", { minimumFractionDigits: places, maximumFractionDigits: places });
  return `${v < 0 ? "\u2212" : found[1] ? "+" : ""}${found[2]}${body}${found[4]}`;
}

/** Two years of a figure, small, with last year's level dashed across it. */
function Spark({ tile }: { tile: ScoreTile }) {
  const rows = points(tile), then = yearAgo(tile);
  if (rows.length < 2) return null;
  const values = rows.map((p) => p.value), low = Math.min(...values), span = Math.max(...values) - low || 1;
  const y = (v: number) => 22 - ((v - low) / span) * 20;
  return <svg className={home.spark} viewBox="0 0 100 24" preserveAspectRatio="none" aria-hidden="true">
    {then !== null && <line x1="0" x2="100" y1={y(then)} y2={y(then)} stroke="currentColor" strokeOpacity=".55" strokeDasharray="3 3" vectorEffect="non-scaling-stroke" />}
    <polyline points={values.map((v, i) => `${(i / (values.length - 1)) * 100},${y(v)}`).join(" ")} fill="none" stroke="var(--edge)" strokeWidth="1.75" strokeLinejoin="round" vectorEffect="non-scaling-stroke" />
  </svg>;
}

/** The home page in the place pages' voice: the coverage map, real posters. */
export default async function HousingLandingPage() {
  const rate = await nationalMortgageRate();
  const series = await nationalScoreSeries(rate?.metric_id);
  const sources = (await api.sources())?.length ?? 0;
  // The newest posted story as of the build; the browser moves on to a newer one (#541).
  const posts = featurable();
  const fallback = LIBRARY_STORIES.at(-1)!;
  const story = featuredOn(posts, easternDate(new Date())) ?? { date: "", slug: storySlug(fallback), title: fallback.title, href: fallback.href };
  // The region map's figures and the covered states' cards, read at build time.
  const [regionSeries, townCounts, afford] = await Promise.all([
    censusRegionSeries(),
    Promise.all(COVERED_STATES.map(async (c) => (await api.regions(`level=municipality&state=${c.code}&limit=1`))?.total ?? 0)),
    affordData(),
  ]);
  const panels = regionSeries.map((r) => regionPanel(r, series.newHomeSales ?? []));
  const covered = COVERED_STATES.map((c, i) => ({
    code: c.code, name: c.name, path: c.path, towns: townCounts[i],
    // Two well-known places to try; one whose page does not exist is left out.
    examples: (EXAMPLE_TOWNS[c.code] ?? []).filter((e) => resolvePlace(c.code.toLowerCase(), e.slug) !== null).map((e) => ({ name: e.name, href: `/${c.code.toLowerCase()}/${e.slug}` })),
  }));

  const tiles = scoreboard(series);
  // Every figure, under the group of the takeaway it backs; one no takeaway names joins the last.
  const groupOf = (id: string) => GROUPS.findIndex((g) => g.ids.some((story) => EVIDENCE[story]?.includes(id)));
  const order = GROUPS.flatMap((g) => g.ids.flatMap((story) => EVIDENCE[story] ?? []));
  const grouped = GROUPS.map((g, i) => ({ label: g.label, tiles: tiles.filter((t) => { const at = groupOf(t.id); return (at < 0 ? GROUPS.length - 1 : at) === i; }).sort((x, y) => order.indexOf(x.id) - order.indexOf(y.id)) })).filter((g) => g.tiles.length > 0);
  // A figure reads by its own direction, with the takeaways' two rules: prices still rising
  // is mixed, and a figure that is neither easier nor harder for a buyer is context.
  // A glossary word in a figure's name is defined once, at its first row.
  const defined = new Set<string>();
  const reading = (t: ScoreTile) => (t.id === "prices" ? "mixed" : t.tone === "neutral" ? "context" : t.tone);
  // The verdict above the figures names the same figures as the panels under it, so the two
  // never disagree (critique 2026-12-03; it used to be built from the takeaways).
  const harder = tiles.filter((t) => reading(t) === "harder"), easier = tiles.filter((t) => reading(t) === "easier");
  // What the rate's move costs a month leads the verdict, in dollars (critique 2026-12-03):
  // the one figure a buyer feels directly.
  const rateLine = marketTakeaways(tiles, latestPrice(series.newHomePrice)).find((t) => t.id === "rate")?.detail;
  const shareLine = paymentShareLine(tiles);
  // MOCK (2026-11-11): where the compact view's mixed panel goes. A moved figure is a tile about
  // twice a mixed row's height; each panel's heading counts as one more. The mixed panel goes
  // under the shorter side; if that still leaves the sides more than two tiles apart, and
  // setting it full width below both would leave them closer, it goes there instead.
  const count = (tone: string) => tiles.filter((t) => reading(t) === tone).length;
  const hard = count("harder") * 2 + 1, easy = count("easier") * 2 + 1, mixedRows = tiles.length - count("harder") - count("easier");
  const under = hard <= easy ? "harder" : "easier";
  const gapUnder = Math.abs(Math.min(hard, easy) + mixedRows + 1 - Math.max(hard, easy));
  const mixedAt = mixedRows === 0 ? "none" : gapUnder > 4 && Math.abs(hard - easy) < gapUnder ? "wide" : under;
  // The compact view and the full table show one at a time, so each marks its own first uses.
  const compactDefined = new Set<string>();
  const newest = tiles.map((t) => t.trend.at(-1)?.date ?? "").sort().at(-1);

  return <div className={`search-first-home ${original.home}`}>
    <Masthead search={{ after: ".home-search" }} />
    <main id="main-content" tabIndex={-1} className={`shell ${home.home}`}>
      {/* The first screen (Milestone 67): what it answers and where, the search, why to
          trust it, and the newest story as the proof it is worth a look. */}
      <section className={home.entry} aria-labelledby="home-find-heading">
        <div>
          <h1 id="home-find-heading">What would it cost to live there?</h1>
          <p className={home.sub}>Home prices, rents, property taxes and flood risk for every town in {coveredNames()}. Free, and every figure shows its source.</p>
          <div className="home-search"><PlaceSearch variant="hero" /></div>
          <p className={home.budget}>Not sure where? <Link href={budgetHref()}>Start from a budget in New Jersey →</Link></p>
          <ul className={home.trust}>
            <li><Link href="/sources"><b>{sources}</b> public sources</Link></li>
            <li>Every figure <b>dated</b> and sourced</li>
            <li>No ads, accounts or tracking</li>
            <li className={home.social}><a href={X_URL} rel="noreferrer noopener" target="_blank" aria-label="New stories on X"><XMark /></a><a href={BLUESKY_URL} rel="noreferrer noopener" target="_blank" aria-label="New stories on Bluesky"><BlueskyMark /></a></li>
          </ul>
        </div>
        <FeaturedStory entries={posts} initial={story} artifactUrl={artifactUrl} />
      </section>

      {/* Under the search, what living in the covered states costs (owner, 2026-12-03); the US
          market follows as its verdict line, then the region map. */}
      {afford && <HomeBudgetBand data={afford} />}


      {tiles.length > 0 && <section id="us-market" className={home.section}>
        <div className={home.head}><h2>The US housing market</h2>{newest && <span>Latest through {monthLabel(newest)}, against a year earlier</span>}</div>
        {/* Short lines, not one paragraph (critique 2026-12-03, N7): the rate's cost, what it
            means against an income, then harder in the "Getting harder" panel's red and easier
            in its green (owner, 2026-12-03). */}
        {(harder.length > 0 || easier.length > 0) && <p className={home.verdict}>
          {rateLine && <span>{rateLine}</span>}
          {shareLine && <span>{shareLine}</span>}
          {harder.length > 0 && <span className={home.verdictHarder}><b>Harder this year:</b> {named(harder)}.</span>}
          {easier.length > 0 && <span className={home.verdictEasier}><b>Easier:</b> {named(easier)}.</span>}
        </p>}
        {/* The figures fold under the verdict (2026-12-03): the home page leads with the covered
            states, and the national figures are a click away. */}
        <details className={home.marketMore}><summary><span className={home.show}>Show the {tiles.length} figures</span><span className={home.hide}>Hide the figures</span></summary>
        {/* MOCK (2026-11-11): the compact view by default — only the figures that moved for a
            buyer, harder beside easier, each with its latest and its change. The full table
            opens below as the expanded view. */}
        {/* A switch between the two views, as radios so it needs no script: what moved by
            default, every figure in the full table on demand. */}
        <div className={home.viewSwitch} role="radiogroup" aria-label="Figures shown">
          <label><input type="radio" name="market-view" value="moved" defaultChecked /><span>By direction</span></label>
          <label><input type="radio" name="market-view" value="all" /><span>Table</span></label>
        </div>
        <div className={home.compact} data-mixed={mixedAt}>
          {(["harder", "easier"] as const).map((tone) => { const rows = tiles.filter((t) => reading(t) === tone); return <section key={tone} className={`${home.compactCol} ${home[tone]}`} data-tone={tone} aria-labelledby={`market-${tone}`}>
            <h3 id={`market-${tone}`}>Getting {tone} <span>{rows.length} of {tiles.length}</span></h3>
            {rows.length ? <ul>{rows.map((t) => <li key={t.id}>
              <span className={home.compactName}><Glossed text={t.label} defined={compactDefined} /></span>
              <b>{t.value}</b>
              <em><Change tile={t} year /></em>
              <span className={home.compactSpark}><Spark tile={t} /></span>
            </li>)}</ul> : <p>Nothing this year.</p>}
          </section>; })}
          {/* The figures that did not move, as a muted third panel placed by `mixedAt`. */}
          {(() => { const rest = tiles.filter((t) => !["harder", "easier"].includes(reading(t))); return rest.length ? <section className={`${home.compactCol} ${home.compactMixed} ${home.mixed}`} aria-labelledby="market-mixed">
            <h3 id="market-mixed">Neither harder nor easier <span>{rest.length} of {tiles.length}</span></h3>
            <ul>{rest.map((t) => <li key={t.id}><span className={home.compactName}><Glossed text={t.label} defined={compactDefined} /></span><b>{t.value}</b><em><Change tile={t} /></em></li>)}</ul>
          </section> : null; })()}
        </div>
        <div className={home.full}>
        {/* Every figure in one table, as an indicators page prints them: the latest, a year
            earlier, the change, two years of it, how it reads, and where it comes from.
            A phone keeps the name, the latest, the change and the line, and moves the
            reading, period and source under the name. */}
        <table className={home.table}>
          <caption className="visually-hidden">US housing market figures, the latest against a year earlier</caption>
          <thead><tr><th scope="col">Indicator</th><th scope="col" className={home.num}>Latest</th><th scope="col" className={`${home.num} ${home.wide}`}>A year ago</th><th scope="col" className={home.num}>Change</th><th scope="col">Two years</th><th scope="col" className={home.wide}>Reading</th><th scope="col" className={home.wide}>Period</th><th scope="col" className={home.wide}>Source</th></tr></thead>
          {grouped.map((group) => <tbody key={group.label}>
            <tr className={home.groupRow}><th colSpan={8} scope="rowgroup">{group.label}</th></tr>
            {group.tiles.map((t) => { const tone = reading(t), then = t.then ?? yearAgo(t), kind = t.kind ?? kindOf(t.metricId); return <tr key={t.id} className={home[tone]}>
              <th scope="row"><Glossed text={t.label} defined={defined} /><small className={home.under}><b>{TONE_WORDS[tone]}</b> · {t.period} · <a href={t.source.href} target="_blank" rel="noreferrer noopener">{t.source.name}</a></small></th>
              <td className={home.num}><b>{t.value}</b></td>
              <td className={`${home.num} ${home.wide}`}>{then === null ? "—" : written(t, then)}</td>
              <td className={`${home.num} ${home.change}`}><Change tile={t} /></td>
              <td className={home.sparkCell}><Spark tile={t} /></td>
              <td className={`${home.wide} ${home.reading}`}>{TONE_WORDS[tone]}</td>
              <td className={home.wide}>{t.period}</td>
              <td className={home.wide}>{kind && <span title={`${KIND_LABELS[kind]}: ${KIND_MEANINGS[kind]}`}>{SHORT_KIND[kind]} · </span>}<a href={t.source.href} target="_blank" rel="noreferrer noopener">{t.source.name}</a></td>
            </tr>; })}
          </tbody>)}
        </table>
        <p className={home.key}>Change is against a year earlier. Each line is two years; the dashed rule is the level a year ago.</p>
        </div>
        </details>
      </section>}

      <section className={home.mapBand} aria-labelledby="home-map-heading">
        <h2 id="home-map-heading" className={home.mapHeading}>Around the country</h2>
        <div className={home.map}><RegionMap panels={panels} covered={covered} /></div>
      </section>

      <div className={home.storiesCard}><HomeStories /></div>
    </main>
  </div>;
}
