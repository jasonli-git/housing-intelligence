import { Briefing } from "@/components/Briefing";
import { stateMedians, slidesFor, type CountyTowns, type Scope, type TownRange, type TownSpread } from "@/components/briefingSlides";
import { Crumbs } from "@/components/Crumbs";
import { Masthead } from "@/components/Masthead";
import { PlaceDownload } from "@/components/DownloadData";
import { api } from "@/lib/api";
import { loadPlace } from "@/lib/loadPlace";
import { displayName } from "@/lib/names";
import { fullPath, regionPath } from "@/lib/placeRoutes";
import { stateCrumbs } from "@/lib/states";
import { projector, ringsOf, shapes } from "@/lib/storyMap";
import "../app/tool-pages.css";
import "../app/horizon-theme.css";
import "../app/guide/briefing.css";

/**
 * A place's own page: its briefing (ARCHITECTURE #520), with the full page one switch away
 * at `/full`: a New Jersey town's, and since Milestone 65 a county's in either state.
 * Rendered into the static export like every page, so the slides' text is in the HTML (#521).
 *
 * The title slide's picture: for a town, the state map the full page's hero used to carry,
 * its county shaded and the town marked; for a county (Milestone 65), the county itself,
 * its towns shaded by price, since a county is the towns a reader chooses between. Each
 * kind has its own accent (`data-scope`, briefing.css). The full page keeps the animated
 * garden motif.
 */
export async function PlaceBriefing({ regionId }: { regionId: number }) {
  const region = await api.region(regionId);
  const state = (region?.state_code === "PA" ? "PA" : "NJ") as "NJ" | "PA";
  const isCounty = region?.level === "county";
  const scope: Scope = { state, stateName: state === "PA" ? "Pennsylvania" : "New Jersey", noun: isCounty ? "county" : "town", nouns: isCounty ? "counties" : "towns" };
  const [catalog, countyGeo, townGeo, medians, packet, towns] = await Promise.all([
    api.metrics(),
    isCounty ? null : api.geo("county", state, 0.002),
    api.geo("municipality", state, 0.0005),
    stateMedians(isCounty ? "county" : "municipality", state),
    api.packet(regionId, "5y"),
    isCounty ? countyTowns(regionId, state) : undefined,
  ]);
  const newest = Object.fromEntries((catalog ?? []).map((m) => [m.metric_id, m.last_period]));
  const data = await loadPlace(regionId, newest);
  if (!data || !region) return <>
    <Masthead />
    <main id="main-content" tabIndex={-1} className="shell">
      <h1 className="page-title">Region not found</h1>
      <p className="meta">No briefing for region {regionId}, or the API is unreachable.</p>
    </main>
  </>;
  const county = isCounty ? null : region.ancestors.find((a) => a.level === "county") ?? null;
  const name = displayName(region);
  const art = isCounty ? countyArt(townGeo?.features ?? [], towns) : townArt(countyGeo?.features ?? [], townGeo?.features.find((f) => f.properties.region_id === regionId), county?.region_id);
  const slides = slidesFor(data, medians, { art, builtAt: new Date(process.env.SITE_BUILT_AT ?? Date.now()), scope, towns });
  return <>
    <Masthead />
    <main id="main-content" tabIndex={-1} className="shell horizon-page bf-page" data-kind="guide" data-scope={scope.noun}>
      <Crumbs trail={[{ href: "/", label: "Home" }, ...stateCrumbs(region.state_code), ...(county ? [{ href: regionPath(county.region_id), label: displayName(county) }] : [])]} here={name} />
      <h1 className="visually-hidden">{name} briefing</h1>
      <Briefing name={name} slides={slides} fullHref={fullPath(regionId)} download={packet && <PlaceDownload regionId={regionId} geoid={region.geoid} name={name} figures={[...packet.levels, ...packet.metrics]} compact />} />
    </main>
  </>;
}

type GeoFeature = NonNullable<Awaited<ReturnType<typeof api.geo>>>["features"][number];

/** A town's title picture: the state's counties, its own shaded, the town a dot. */
function townArt(counties: GeoFeature[], feature: GeoFeature | undefined, countyId: number | undefined) {
  const frame = counties.length ? projector(counties.flatMap((f) => ringsOf(f.geometry)), 180, 4) : null;
  const town = feature && frame ? shapes([feature], 180, frame).shapes[0] : null;
  if (!frame || !town) return null;
  return <div className="bf-title-art" aria-hidden="true">
    <svg className="bf-title-map" viewBox={`0 0 ${frame.width} ${frame.height}`}>
      {shapes(counties, 180, frame).shapes.map((c, n) => <path key={`${c.id}-${n}`} d={c.d} fill="currentColor" fillOpacity={c.id === countyId ? 0.5 : 0.16} />)}
      <circle cx={town.centre[0]} cy={town.centre[1]} r="7" fill="var(--bf)" stroke="var(--slide-paper)" strokeWidth="2.5" />
    </svg>
  </div>;
}

/** A county's title picture: its own towns, shaded in five steps from its cheapest to its
 *  dearest on the "Its towns" price measure; a town with no price is left pale. */
function countyArt(all: GeoFeature[], towns: CountyTowns | undefined) {
  const price = towns?.spread.price;
  const members = towns ? all.filter((f) => towns.ids.has(Number(f.properties.region_id))) : [];
  if (!towns || members.length === 0) return null;
  const { shapes: drawn, projector: frame } = shapes(members, 180);
  const sorted = price ? [...price.values.values()].sort((a, b) => a - b) : [];
  const step = (v: number) => Math.min(4, Math.floor((sorted.findIndex((x) => x >= v) / sorted.length) * 5));
  const OPACITY = [0.18, 0.34, 0.52, 0.72, 0.95];
  return <div className="bf-title-art bf-county-art" aria-hidden="true">
    <svg className="bf-title-map" viewBox={`0 0 ${frame.width} ${frame.height}`}>
      {drawn.map((t, n) => {
        const v = price?.values.get(t.id);
        return <path key={`${t.id}-${n}`} d={t.d} fill={v == null ? "currentColor" : "var(--bf)"} fillOpacity={v == null ? 0.07 : OPACITY[step(v)]} stroke="var(--slide-paper)" strokeWidth="0.6" />;
      })}
    </svg>
    {price && <p className="bf-map-key"><span>{towns.priceLabel}: lower</span><i>{OPACITY.map((o) => <b key={o} style={{ opacity: o }} />)}</i><span>higher</span>{price.values.size < towns.count && <span className="bf-map-none">pale: no figure</span>}</p>}
  </div>;
}

type TownRanking = { direction: string; of: number; values: Map<number, number>; pct: Map<number, number> };
const rankings = new Map<string, Promise<TownRanking | null>>();

/** A measure's published ranking of every town in a state, once per build worker. */
function townRanking(metric: string, state: "NJ" | "PA"): Promise<TownRanking | null> {
  const key = `${metric}/${state}`;
  if (!rankings.has(key)) rankings.set(key, api.values(metric, "municipality", 5000, state).then((r) => {
    if (!r) return null;
    const items = r.items.filter((x) => Number.isFinite(x.value) && x.percentile != null);
    // Percentiles count "better than"; a dot on a slide's line sits by size, as `sizePct` does.
    const size = (p: number) => (r.direction === "lower_is_better" ? 100 - p : p);
    return { direction: r.direction, of: r.total, values: new Map(items.map((x) => [x.region_id, x.value])), pct: new Map(items.map((x) => [x.region_id, size(x.percentile!)])) };
  }));
  return rankings.get(key)!;
}

/** The measures a county's slides set its towns beside, by the slide's own metric. */
const SPREAD_OF = ["sr1a_median_sale_price", "zhvi_sfr", "modiv_median_tax_bill", "fema_flood_homes_share", "modiv_median_year_built", "acs_median_year_built"] as const;

/**
 * A county's towns (Milestone 65): for "Its towns", the cheapest and dearest on price and
 * the lowest and highest tax bills; for every figure slide, where each town sits among the
 * state's towns on that slide's measure; for the title map, each town's price. All from
 * the same published rankings as the towns' own pages. Price is the recorded sale price
 * where the state has deed records (New Jersey), else Zillow's typical value.
 */
async function countyTowns(countyId: number, state: "NJ" | "PA"): Promise<CountyTowns | undefined> {
  const members = (await api.regions(`level=municipality&parent_id=${countyId}&limit=1000`))?.items ?? [];
  if (members.length === 0) return undefined;
  const names = new Map(members.map((m) => [m.region_id, displayName(m)]));
  const ranked = Object.fromEntries(await Promise.all(SPREAD_OF.map(async (m) => [m, await townRanking(m, state)] as const)));
  const spreadOf = (metric: string): TownSpread | null => {
    const r = ranked[metric];
    if (!r) return null;
    const held = members.filter((m) => r.values.has(m.region_id));
    if (held.length < 2) return null;
    return { metric, of: r.of, values: new Map(held.map((m) => [m.region_id, r.values.get(m.region_id)!])), pcts: held.map((m) => r.pct.get(m.region_id)!) };
  };
  const range = (s: TownSpread | null): TownRange | null => {
    if (!s) return null;
    const held = [...s.values].map(([id, value]) => ({ id, name: names.get(id)!, value })).sort((a, b) => a.value - b.value);
    return { low: held[0], high: held.at(-1)!, with: held.length, values: held.map((h) => h.value) };
  };
  const spread: Record<string, TownSpread> = {};
  for (const m of SPREAD_OF) { const s = spreadOf(m); if (s) spread[m] = s; }
  const sale = spread.sr1a_median_sale_price ?? null;
  spread.price = sale ?? spread.zhvi_sfr;
  if (!spread.price) delete spread.price;
  return {
    count: members.length,
    ids: new Set(members.map((m) => m.region_id)),
    price: range(spread.price ?? null),
    priceLabel: sale ? "Median recorded sale price" : "Zillow’s typical home value",
    tax: range(spread.modiv_median_tax_bill ?? null),
    spread,
  };
}
