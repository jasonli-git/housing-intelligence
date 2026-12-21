import type { Metadata } from "next";
import type React from "react";
import Link from "next/link";

import type { AtlasTown } from "./CountyAtlas";
import { PosterNav } from "./PosterNav";
import { glossTree } from "./glossTree";
import { StateDashboard } from "./StateDashboard";
import { StoryBars } from "./StoryBars";
import state from "./state.module.css";
import styles from "./poster.module.css";
import acts from "./acts.module.css";
import "../place-photo.css";
import "../housing-entry.css";
import "../stories/story-cards.css";
import "../stories/library.css";
import { ComputedBadge } from "@/components/ComputedBadge";
import { Crumbs } from "@/components/Crumbs";
import { Masthead } from "@/components/Masthead";
import { StateDownload } from "@/components/DownloadData";
import { StateFigureNotes } from "@/components/StateFigureNotes";
import { pageMetadata } from "@/lib/meta";
import { GardenStateArtwork } from "@/components/GardenStateArtwork";
import { PlacePhoto } from "@/components/PlacePhoto";
import { StoryCover } from "@/components/StoryCard";
import { StoryHandoffs } from "@/components/StoryHandoff";
import { StoryScroller } from "@/components/StoryScroller";
import { api } from "@/lib/api";
import { amongTheStates } from "@/lib/stateFigures";
import { stateFigureRows } from "@/components/briefingSlides";
import { displayName } from "@/lib/names";
import { regionPath } from "@/lib/placeRoutes";
import { makePlaceStoryRecord, PLACE_STORIES, placeStoryHref, summarizePlaceStory, type PlaceStoryTopic } from "@/lib/placeStories";
import { stampPlaceStory } from "@/lib/placeStoryData";
import type { CoveredState } from "@/lib/states";
import { STORIES } from "@/lib/stories";
import { COLLECTIONS, storyPreview } from "@/lib/storyLibrary";
import { projector, ringsOf, shapes } from "@/lib/storyMap";

/** A state page's metadata. */
export const stateMetadata = (covered: CoveredState): Metadata =>
  pageMetadata({ title: `${covered.name}, every figure — Housing`, description: `Statewide housing figures and places to explore in ${covered.name}.`, path: `${covered.path}/full` });

/** A state's briefing's metadata (Milestone 72): the state's own address. */
export const stateBriefingMetadata = (covered: CoveredState): Metadata =>
  pageMetadata({ title: `${covered.name} — Housing`, description: `${covered.name} among the 50 states: home values, property taxes, flood claims, the age of its homes, and its counties.`, path: covered.path });

/**
 * What a state's page holds of its own (Milestone 63): its nickname and artwork, the
 * collection of visual stories about it, how its commute splits, and the sources its
 * footer names. Everything else is read from the state's figures and shows only where
 * the state has them: New Jersey's SR-1A sales and tax rate have no Pennsylvania
 * counterpart, so Pennsylvania's page has no such panel.
 */
type StatePage = {
  nickname: string;
  artwork?: React.ReactNode;
  collection?: string;
  commute: ReadonlyArray<readonly [string, string, string]>;
  sources: string;
};
const STATE_PAGES: Record<string, StatePage> = {
  NJ: {
    nickname: "The Garden State",
    artwork: <GardenStateArtwork header />,
    collection: "jersey",
    commute: [["lodes_work_home_county_share", "Home county", "var(--series-1)"], ["lodes_work_other_nj_share", "Elsewhere in NJ", "var(--series-3)"], ["lodes_work_nyc_share", "New York City", "var(--series-2)"], ["lodes_work_pennsylvania_share", "Pennsylvania", "var(--text-secondary)"], ["lodes_work_other_state_share", "Other states", "var(--tick)"]],
    sources: "NJ SR-1A sales records, NJ Division of Taxation, FHFA, Census Bureau, HMDA.",
  },
  PA: {
    nickname: "The Keystone State",
    commute: [["lodes_work_home_county_share", "Home county", "var(--series-1)"], ["lodes_work_other_pa_share", "Elsewhere in PA", "var(--series-3)"], ["lodes_work_new_jersey_share", "New Jersey", "var(--series-2)"], ["lodes_work_nyc_share", "New York City", "var(--text-secondary)"], ["lodes_work_other_state_share", "Other states", "var(--tick)"]],
    sources: "FHFA, Zillow, Census Bureau, HMDA.",
  },
};

const CAVEAT_IN_DEFINITION: ReadonlySet<string> = new Set(["fhfa_hpi", "fhfa_hpi_all_transactions"]);
const dollars = (value: number) => `$${Math.round(value).toLocaleString("en-US")}`;
const whole = (value: number) => Math.round(value).toLocaleString("en-US");
const CONSTRUCTION = ["permits_total_units", "nj_units_certified", "nj_units_demolished", "nj_net_units_added"];
const linePoints = (values: number[], width: number, height: number) => { const low = Math.min(...values), span = Math.max(...values) - low || 1; return values.map((v, i) => `${(i / Math.max(values.length - 1, 1)) * width},${height - 4 - ((v - low) / span) * (height - 8)}`).join(" "); };


const TOPIC_PANEL: Partial<Record<PlaceStoryTopic, string>> = { pressure: "pressure", lending: "lending", building: "homes", migration: "street", sites: "ground", flood: "ground", water: "living", broadband: "street", schools: "schools", health: "bills", utilities: "bills" };

/** The state as a compact infographic: its counties first, then the figures only a state has. */
export async function StatePoster({ covered }: { covered: CoveredState }) {
  const regionId = covered.regionId;
  const page = STATE_PAGES[covered.code];
  const fips = covered.fips;
  const statewide = await api.summary(regionId, "5y");
  const [packet, destinations, community, pressure, hpi, countyRegions, countyGeo, construction] = await Promise.all([
    api.packet(regionId, "5y"), api.workDestinations(regionId), api.community(regionId), api.housingPressure(regionId), api.observations(regionId, "fhfa_hpi"),
    api.regions(`level=county&state=${covered.code}&limit=100`), api.geo("county", covered.code, 0.002), Promise.all(CONSTRUCTION.map(async (metric) => (await api.observations(regionId, metric))?.observations ?? [])),
  ]);
  const levels = packet?.levels ?? [];
  // The briefing's figures, each among the 50 states (Milestone 72): the full page holds
  // every figure the briefing reads.
  const fifty = await amongTheStates(covered, packet);
  const amongRows = stateFigureRows(fifty.levels, fifty.medians, fifty.sources);
  // Caveats a metric's definition already carries stay there (ARCHITECTURE #146).
  const statewideLevels = statewide?.levels ?? [];
  const statewideNotes = (statewide?.caveat_scopes ?? [])
    .filter((scope) => scope.metric_ids.some((id) => statewideLevels.some((l) => l.metric_id === id)))
    .filter((scope) => !scope.metric_ids.every((id) => CAVEAT_IN_DEFINITION.has(id)))
    .map((scope) => scope.text);
  const level = (id: string) => levels.find((row) => row.metric_id === id);
  const counties = countyRegions?.items ?? [];
  const ids = counties.map((c) => c.region_id);

  // Every county's figure for one measure, read at the period the first county publishes it.
  const sample = ids.length ? await api.packet(ids[0], "5y") : null;
  const across = async (id: string) => {
    const period = sample?.levels.find((row) => row.metric_id === id)?.period_start;
    const rows = period ? await api.marketObservations(id, ids, period) : null;
    return new Map((rows?.regions ?? []).flatMap((row) => { const value = row.series.at(-1)?.value; return value === undefined ? [] : [[row.region_id, value] as const]; }));
  };
  const [sales, values, taxes, incomes, commutes, floods, rents] = await Promise.all(["sr1a_median_sale_price", "zhvi_sfr", "nj_effective_tax_rate", "acs_median_hh_income", "acs_mean_commute_minutes", "fema_flood_homes_share", "zori_all"].map(across));
  const rows: AtlasTown[] = counties.map((c) => ({ id: c.region_id, name: displayName(c).replace(/ County$/, ""), href: regionPath(c.region_id), sale: sales.get(c.region_id) ?? null, value: values.get(c.region_id) ?? null, tax: taxes.get(c.region_id) ?? null, income: incomes.get(c.region_id) ?? null, commute: commutes.get(c.region_id) ?? null, flood: floods.get(c.region_id) ?? null }));
  const byRent = rows.flatMap((c) => { const rent = rents.get(c.id); return rent === undefined ? [] : [{ name: c.name, rent }]; }).sort((a, b) => a.rent - b.rent);
  const bySale = rows.filter((c) => c.sale !== null).sort((a, b) => b.sale! - a.sale!);
  const byTax = rows.filter((c) => c.tax !== null).sort((a, b) => a.tax! - b.tax!);
  const byIncome = rows.filter((c) => c.income !== null).sort((a, b) => a.income! - b.income!);
  const ranges = [
    bySale.length > 1 && { label: "Recent sale", low: dollars(bySale.at(-1)!.sale!), lowName: bySale.at(-1)!.name, high: dollars(bySale[0].sale!), highName: bySale[0].name },
    byTax.length > 1 && { label: "Tax rate", low: `${byTax[0].tax!.toFixed(2)}%`, lowName: byTax[0].name, high: `${byTax.at(-1)!.tax!.toFixed(2)}%`, highName: byTax.at(-1)!.name },
    byIncome.length > 1 && { label: "Household income", low: dollars(byIncome[0].income!), lowName: byIncome[0].name, high: dollars(byIncome.at(-1)!.income!), highName: byIncome.at(-1)!.name },
  ].flatMap((range) => (range ? [range] : []));
  const frame = countyGeo?.features.length ? projector(countyGeo.features.flatMap((f) => ringsOf(f.geometry)), 360, 6) : null;
  const mapShapes = frame ? shapes(countyGeo!.features, 360, frame).shapes : [];

  const sale = level("sr1a_median_sale_price"), q1 = level("sr1a_price_lower_quartile"), q3 = level("sr1a_price_upper_quartile"), sold = level("sr1a_sales_count"), perFoot = level("sr1a_median_price_per_sqft"), tax = level("nj_effective_tax_rate"), population = level("pep_population"), added = level("nj_net_units_added");
  const hpiRows = hpi?.observations ?? [];
  const hpiFrom = hpiRows.length ? `${Number(hpiRows.at(-1)!.period_end.slice(0, 4)) - 10}${hpiRows.at(-1)!.period_end.slice(4)}` : "";
  const index = hpiRows.filter((o) => o.period_end >= hpiFrom).map((o) => o.value);
  const commute = page.commute.flatMap(([id, label, color]) => { const value = level(id)?.value; return value !== undefined ? [{ label, color, value: value * 100 }] : []; });
  const lead = [...commute].sort((a, b) => b.value - a.value)[0];

  const stories = packet ? (Object.keys(PLACE_STORIES) as PlaceStoryTopic[]).filter((topic) => topic !== "past").map((topic) => {
    const record = stampPlaceStory(makePlaceStoryRecord(topic, { region_id: regionId, name: covered.name, level: "state", state_code: covered.code, geoid: fips }, packet.levels, {
      history: topic === "building" ? CONSTRUCTION.map((metricId, i) => ({ metricId, observations: construction[i] })) : [],
      destinations: topic === "commute" ? destinations : null, pressure: topic === "pressure" ? pressure : null,
      community: topic === "broadband" || topic === "health" || topic === "schools" ? community : null }));
    return { topic, summary: summarizePlaceStory(record) };
  }).filter(({ topic, summary }) => topic !== "sales" && topic !== "market" && summary.available && summary.rows.length > 1) : [];
  const figure = (topic: PlaceStoryTopic, label: string) => stories.find((item) => item.topic === topic)?.summary.rows.find((row) => row.label.includes(label))?.formatted;
  const burdened = figure("pressure", "Up to 30%"), fiber = figure("broadband", "Fiber");
  const pressureStory = stories.find((item) => item.topic === "pressure")?.summary, fiberStory = stories.find((item) => item.topic === "broadband")?.summary;
  const monthYear = (date: string) => new Date(`${date}T00:00:00Z`).toLocaleDateString("en-US", { month: "short", year: "numeric", timeZone: "UTC" });
  const snapshot = [
    sale && { value: dollars(sale.value), label: "Typical home sale price", fine: `${sale.period_start ? `${monthYear(sale.period_start)} to ` : ""}${monthYear(sale.period_end)}. NJ SR-1A` },
    tax && { value: `${tax.value.toFixed(2)}%`, label: "Of a home’s market value goes to property tax each year", fine: `Statewide effective rate, ${tax.period_end.slice(0, 4)}. NJ Division of Taxation` },
    added && { value: whole(added.value), label: `More homes in ${added.period_end.slice(0, 4)}, after demolitions`, fine: "Census BPS / NJ DCA" },
    burdened && pressureStory && { value: burdened, label: "Of the lowest-income renters spend too much on housing", fine: `Cost-burdened. ${pressureStory.source}, ${pressureStory.period}` },
    fiber && fiberStory && { value: fiber, label: "Of homes and businesses can get fiber internet", fine: `${fiberStory.source}, ${fiberStory.period.slice(0, 4)}` },
  ].flatMap((item) => (item ? [item] : []));
  const jersey = (COLLECTIONS.find((c) => c.id === page.collection)?.stories ?? []).flatMap((slug) => STORIES.filter((s) => s.href === `/stories/${slug}`));
  const handoffText = (topic: PlaceStoryTopic, fallback: string) => { const found = STORIES.find((entry) => entry.href === `/stories/${PLACE_STORIES[topic].slug}`); return { title: found?.title ?? PLACE_STORIES[topic].title, line: found ? storyPreview(found) : fallback }; };
  // Each chapter asks for its stories by name; anything not named falls to daily life.
  const tileFor = (topics: PlaceStoryTopic[]) => stories.filter(({ topic }) => topics.includes(topic)).map(({ topic, summary }) => <section key={topic} className={`${styles.panel} ${styles[TOPIC_PANEL[topic] ?? "living"]}`}>
    <h2>{summary.headline}</h2>
    <StoryBars rows={summary.rows} />
    <p className={state.note}>{summary.source}, {summary.period}</p>
    <StoryHandoffs items={[{ href: placeStoryHref(topic, regionId), ...handoffText(topic, summary.headline) }]} />
  </section>);
  const LIVING = stories.map(({ topic }) => topic).filter((topic) => !["lending", "pressure", "building", "migration"].includes(topic));
  const links = [{ id: "counties", label: "Counties compared" }, ...(amongRows.length ? [{ id: "among", label: "Among the 50 states" }] : []), ...(sale || tax ? [{ id: "cost", label: "Cost to buy, own & rent" }] : []), { id: "afford", label: "Cost burden & mortgages" }, ...(tileFor(["building", "migration"]).length ? [{ id: "supply", label: "New homes built" }] : []), { id: "living", label: "Living here" }, ...(jersey.length ? [{ id: "visual", label: "Stories" }] : [])];

  // Numbered as they appear, so a chapter with no data leaves no gap.
  let step = 0;
  const head = (title: React.ReactNode, question: React.ReactNode) => <div className={acts.actHead}><b>{++step}</b>{title}{question}</div>;

  return glossTree(<>
    <Masthead />
    <main id="main-content" tabIndex={-1} className={`${styles.poster} ${styles.plain} ${state.page} ${acts.page}`}>
      <Crumbs trail={[{ href: "/", label: "Home" }]} here={covered.name} />
      <PosterNav links={links} end={<StateDownload code={covered.code} name={covered.name} compact />} />
      {/* Milestone 72: the state's address opens its briefing; this is its full page. */}
      <nav className={acts.views} aria-label="View">
        <span aria-current="page">Full page</span>
        <Link href={covered.path}>Briefing</Link>
      </nav>

      <header id="counties" className={state.hero}>
        <div className={state.photo}><PlacePhoto geoid={fips} /></div>
        {page.artwork}
        {frame && <StateDashboard width={frame.width} height={frame.height} shapes={mapShapes.map(({ id, d }) => ({ id, d }))} rows={rows}>
          <p className={state.kicker}>{population ? `${whole(population.value)} residents · ` : ""}{counties.length} counties</p>
          <h1>{covered.name}</h1>
          <p className={state.nickname}>{page.nickname}</p>
          <ComputedBadge />
        </StateDashboard>}
        {snapshot.length > 0 && <dl id="state-note-reference" className={`${state.snapshot} ${state.heroBand}`} aria-label={`${covered.name} at a glance`}>{snapshot.map((item) => <div key={item.label}><dd>{item.value}</dd><dt>{item.label}</dt><dd className={state.snapshotFine}>{item.fine}</dd></div>)}</dl>}
      </header>



      {amongRows.length > 0 && <section id="among" className={acts.act} data-accent="cost">
        {head(<h2>Among the 50 states</h2>, <p>How does {covered.name} compare with the other states?</p>)}
        <div className={state.among}>
          <table>
            {/* No "median" here, and "The median state" below: the word's first use must be one a
                reader sees, in the lower case the rest of the page uses (#389). */}
            <caption className="visually-hidden">{covered.name}’s figures among the 50 states, by measure</caption>
            <thead><tr><th scope="col">Measure</th><th scope="col">{covered.name}</th><th scope="col">The median state</th><th scope="col">Among the 50</th><th scope="col">Source</th></tr></thead>
            <tbody>{amongRows.map((r) => <tr key={r.topic}><th scope="row">{r.label}</th><td>{r.value}</td><td>{r.median ?? "—"}</td><td>{r.among}</td><td>{r.source}</td></tr>)}</tbody>
          </table>
          <p className={state.note}>Each state’s figure is measured the same way in every state, so the 50 can be set side by side. Washington, D.C. and Puerto Rico are left out.</p>
        </div>
      </section>}

      {(sale || tax) && <section id="cost" className={acts.act} data-accent="cost">
        {head(<h2>Cost to buy, own or rent</h2>, <p>What does a home cost in {covered.name}?</p>)}
        <div className={`${styles.compact} ${styles.chapterGrid} ${state.infographic}`}>
        {sale && <section id="price" className={`${styles.panel} ${styles.price}`}>
          <h2>What homes sold for</h2>
          {index.length > 1 && <svg className={state.line} viewBox="0 0 600 100" preserveAspectRatio="none" role="img" aria-label={`FHFA house price index for ${covered.name}, last ten years`}><polyline points={linePoints(index, 600, 100)} fill="none" stroke="currentColor" strokeWidth="2.5" vectorEffect="non-scaling-stroke" /></svg>}
          <p className={state.note}>FHFA house price index, last ten years.</p>
          {q1 && q3 && <div className={state.quartiles}><div><b>{dollars(q1.value)}</b>lower quarter</div><div><b>{dollars(sale.value)}</b>median sale</div><div><b>{dollars(q3.value)}</b>upper quarter</div></div>}
          <p className={state.note}>{sold ? `${whole(sold.value)} sales${sold.period_start ? ` from ${monthYear(sold.period_start)} to ${monthYear(sold.period_end)}` : ""}` : "Recent sales"}{perFoot ? ` · ${dollars(perFoot.value)} per square foot` : ""}. NJ SR-1A records.</p>
        </section>}

        {tax && <section id="tax" className={`${styles.panel} ${styles.tax}`}>
          <h2>Property tax takes {tax.value.toFixed(2)}% of a home’s value a year</h2>
          <p className={state.figure}>{tax.value.toFixed(2)}%</p>
          <p className={state.note}>The statewide effective rate, {tax.period_end.slice(0, 4)}.{sale ? ` On a home at the median recorded sale price of ${dollars(sale.value)}, that rate comes to about ${dollars((tax.value / 100) * sale.value)} a year: an illustration, not any home’s actual bill.` : ""} NJ Division of Taxation.</p>
          {byTax.length > 1 && <p className={state.note}>By county it runs from {byTax[0].tax!.toFixed(2)}% in {byTax[0].name} to {byTax.at(-1)!.tax!.toFixed(2)}% in {byTax.at(-1)!.name}.</p>}
        </section>}

        {byRent.length > 1 && <section id="rent" className={`${styles.panel} ${styles.homes}`}>
          <h2>Rent runs {dollars(byRent[0].rent)} to {dollars(byRent.at(-1)!.rent)} a month across counties</h2>
          <div className={state.rentBars}>{[...byRent.slice(-3).reverse(), ...byRent.slice(0, 3).reverse()].map((c) => <div key={c.name}><span>{c.name}</span><i><b style={{ width: `${(c.rent / byRent.at(-1)!.rent) * 100}%` }} /></i><strong>{dollars(c.rent)}</strong></div>)}</div>
          <p className={state.note}>Three highest and three lowest of {byRent.length} counties. Typical monthly rent, Zillow, which publishes no statewide rent here; the Census’s statewide median rent is under Among the 50 states.</p>
        </section>}

        </div>
      </section>}

      {tileFor(["lending", "pressure"]).length > 0 && <section id="afford" className={acts.act} data-accent="price">
        {head(<h2>Cost burden and mortgages</h2>, <p>Who is stretched, and who gets a loan?</p>)}
        <div className={`${styles.compact} ${styles.chapterGrid} ${state.infographic}`}>{tileFor(["lending", "pressure"])}</div>
      </section>}

      {tileFor(["building", "migration"]).length > 0 && <section id="supply" className={acts.act} data-accent="homes">
        {head(<h2>New homes</h2>, <p>How many homes is {covered.name} adding?</p>)}
        <div className={`${styles.compact} ${styles.chapterGrid} ${state.infographic}`}>{tileFor(["building", "migration"])}</div>
      </section>}

      {(commute.length > 0 || tileFor(LIVING).length > 0) && <section id="living" className={acts.act} data-accent="life">
        {head(<h2>Living here</h2>, <p>What is daily life like around a home?</p>)}
        <div className={`${styles.compact} ${styles.chapterGrid} ${state.infographic}`}>
        {commute.length > 0 && <section id="workday" className={`${styles.panel} ${styles.workday}`}>
          <h2>{lead.value.toFixed(0)}% of workers commute to {lead.label.startsWith("Elsewhere in ") ? `another ${lead.label.slice(13)} county` : lead.label}</h2>
          <div className={styles.stack}>{commute.map((part) => <i key={part.label} title={`${part.label}: ${part.value.toFixed(0)}%`} style={{ flexGrow: part.value, background: part.color }} />)}</div>
          <ul className={styles.key}>{commute.map((part) => <li key={part.label}><i style={{ background: part.color }} />{part.label} {part.value.toFixed(0)}%</li>)}</ul>
          <p className={state.note}>Where residents’ jobs are. Census LODES.</p>
        </section>}

          {tileFor(LIVING)}
        </div>
      </section>}

      {jersey.length > 0 && <section id="visual" className={state.rail}>
        <div className={state.railHead}><h2>Visual stories about {covered.name}</h2><Link href="/stories">All visual stories</Link></div>
        <StoryScroller label={`visual stories about ${covered.name}`}>{jersey.map((story) => <li key={story.href}><Link href={story.href} prefetch={false}><StoryCover story={story} /><span>{story.title}</span></Link></li>)}</StoryScroller>
      </section>}

      {statewideNotes.length > 0 && <StateFigureNotes notes={statewideNotes} />}
      <footer className={styles.close}>Sources: {page.sources}</footer>
    </main>
  </>);
}
