import { Briefing } from "@/components/Briefing";
import { stateMedians, slidesFor, type CountyTowns, type Scope, type TownRange } from "@/components/briefingSlides";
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
 * The title slide's picture is the state map the full page's hero used to carry: a town's
 * county shaded and the town marked, or a county shaded alone. The full page keeps the
 * animated garden motif.
 */
export async function PlaceBriefing({ regionId }: { regionId: number }) {
  const region = await api.region(regionId);
  const state = (region?.state_code === "PA" ? "PA" : "NJ") as "NJ" | "PA";
  const isCounty = region?.level === "county";
  const scope: Scope = { state, stateName: state === "PA" ? "Pennsylvania" : "New Jersey", noun: isCounty ? "county" : "town", nouns: isCounty ? "counties" : "towns" };
  const [catalog, countyGeo, townGeo, medians, packet] = await Promise.all([
    api.metrics(),
    api.geo("county", state, state === "PA" ? 0.003 : 0.002),
    isCounty ? null : api.geo("municipality", state, 0.0005),
    stateMedians(isCounty ? "county" : "municipality", state),
    api.packet(regionId, "5y"),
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
  const frame = countyGeo ? projector(countyGeo.features.flatMap((f) => ringsOf(f.geometry)), 180, 4) : null;
  const counties = countyGeo && frame ? shapes(countyGeo.features, 180, frame).shapes : [];
  const feature = townGeo?.features.find((f) => f.properties.region_id === regionId);
  const town = feature && frame ? shapes([feature], 180, frame).shapes[0] : null;
  const shaded = isCounty ? regionId : county?.region_id;
  const art = frame && (town || isCounty) ? <div className="bf-title-art" aria-hidden="true">
    <svg className="bf-title-map" viewBox={`0 0 ${frame.width} ${frame.height}`}>
      {counties.map((c, n) => <path key={`${c.id}-${n}`} d={c.d} fill={c.id === shaded && isCounty ? "var(--bf)" : "currentColor"} fillOpacity={c.id === shaded ? (isCounty ? 0.85 : 0.5) : 0.16} />)}
      {town && <circle cx={town.centre[0]} cy={town.centre[1]} r="7" fill="var(--bf)" stroke="var(--slide-paper)" strokeWidth="2.5" />}
    </svg>
  </div> : null;
  const towns = isCounty ? await countyTowns(regionId, state) : undefined;
  const slides = slidesFor(data, medians, { art, builtAt: new Date(process.env.SITE_BUILT_AT ?? Date.now()), scope, towns });
  return <>
    <Masthead />
    <main id="main-content" tabIndex={-1} className="shell horizon-page bf-page" data-kind="guide">
      <Crumbs trail={[{ href: "/", label: "Home" }, ...stateCrumbs(region.state_code), ...(county ? [{ href: regionPath(county.region_id), label: displayName(county) }] : [])]} here={name} />
      <h1 className="visually-hidden">{name} briefing</h1>
      <Briefing name={name} slides={slides} fullHref={fullPath(regionId)} download={packet && <PlaceDownload regionId={regionId} geoid={region.geoid} name={name} figures={[...packet.levels, ...packet.metrics]} compact />} />
    </main>
  </>;
}

const rankings = new Map<string, Promise<Map<number, number>>>();

/** A measure's published values for every town in a state, once per build worker. */
function townValues(metric: string, state: "NJ" | "PA"): Promise<Map<number, number>> {
  const key = `${metric}/${state}`;
  if (!rankings.has(key)) rankings.set(key, api.values(metric, "municipality", 5000, state).then((r) =>
    new Map((r?.items ?? []).filter((x) => Number.isFinite(x.value)).map((x) => [x.region_id, x.value]))));
  return rankings.get(key)!;
}

/**
 * A county's towns on price and tax (Milestone 65), for its "Its towns" slide: each end
 * from the same published rankings as the towns' own pages. Price is the recorded sale
 * price where the state has deed records (New Jersey), else Zillow's typical value.
 */
async function countyTowns(countyId: number, state: "NJ" | "PA"): Promise<CountyTowns | undefined> {
  const members = (await api.regions(`level=municipality&parent_id=${countyId}&limit=1000`))?.items ?? [];
  if (members.length === 0) return undefined;
  const names = new Map(members.map((m) => [m.region_id, displayName(m)]));
  const range = (values: Map<number, number>): TownRange | null => {
    const held = members.filter((m) => values.has(m.region_id)).map((m) => ({ id: m.region_id, name: names.get(m.region_id)!, value: values.get(m.region_id)! }));
    if (held.length < 2) return null;
    held.sort((a, b) => a.value - b.value);
    return { low: held[0], high: held.at(-1)!, with: held.length, values: held.map((h) => h.value) };
  };
  const [sale, zillow, tax] = await Promise.all([
    state === "NJ" ? townValues("sr1a_median_sale_price", state) : null,
    townValues("zhvi_sfr", state),
    state === "NJ" ? townValues("modiv_median_tax_bill", state) : null,
  ]);
  const bySale = sale ? range(sale) : null;
  return {
    count: members.length,
    price: bySale ?? range(zillow),
    priceLabel: bySale ? "Median recorded sale price" : "Zillow’s typical home value",
    tax: tax ? range(tax) : null,
  };
}
