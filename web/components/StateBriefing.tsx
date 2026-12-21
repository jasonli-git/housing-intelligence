import { Briefing } from "@/components/Briefing";
import { stateSlidesFor, type CountyTowns, type TownRange } from "@/components/briefingSlides";
import { Crumbs } from "@/components/Crumbs";
import { PlaceDownload } from "@/components/DownloadData";
import { Masthead } from "@/components/Masthead";
import { api, type RankedRegion } from "@/lib/api";
import { amongTheStates } from "@/lib/stateFigures";
import { fullPath } from "@/lib/placeRoutes";
import type { CoveredState } from "@/lib/states";
import { shapes } from "@/lib/storyMap";
import "../app/tool-pages.css";
import "../app/horizon-theme.css";
import "../app/guide/briefing.css";

/**
 * A covered state's own page: its briefing (Milestone 72), with the full page one switch
 * away at `/full`, as for towns (#520) and counties (#579). Every figure is set against
 * the median of the 50 states, read from the same published rankings as the state's
 * figures, the other 48 held as regions for comparison only. "Its counties" and the title
 * map read the state's counties on Zillow's typical value.
 */
export async function StateBriefing({ covered }: { covered: CoveredState }) {
  const [packet, countyGeo, countyPrice] = await Promise.all([
    api.packet(covered.regionId, "5y"),
    api.geo("county", covered.code, 0.002),
    api.values("zhvi_sfr", "county", 100, covered.code),
  ]);
  if (!packet) return <>
    <Masthead />
    <main id="main-content" tabIndex={-1} className="shell">
      <h1 className="page-title">Briefing not available</h1>
      <p className="meta">No briefing for {covered.name}, or the API is unreachable.</p>
    </main>
  </>;
  const { levels, medians, sources } = await amongTheStates(covered, packet);
  const features = countyGeo?.features ?? [];
  const counties = stateCounties(features.map((f) => Number(f.properties.region_id)), countyPrice?.items ?? []);
  const art = stateArt(features, counties);
  const slides = stateSlidesFor({
    name: covered.name, levels, sources, medians, art, counties,
    builtAt: new Date(process.env.SITE_BUILT_AT ?? Date.now()), fullHref: fullPath(covered.regionId),
  });
  return <>
    <Masthead />
    <main id="main-content" tabIndex={-1} className="shell horizon-page bf-page" data-kind="guide" data-scope="state">
      <Crumbs trail={[{ href: "/", label: "Home" }]} here={covered.name} />
      <h1 className="visually-hidden">{covered.name} briefing</h1>
      <Briefing name={covered.name} slides={slides} fullHref={fullPath(covered.regionId)} download={<PlaceDownload regionId={covered.regionId} geoid={covered.fips} name={covered.name} figures={[...packet.levels, ...packet.metrics]} compact />} />
    </main>
  </>;
}

/** The ends of the state's counties on one measure, and every county's value. */
function range(items: RankedRegion[], members: Set<number>): TownRange | null {
  const mine = items.filter((x) => members.has(x.region_id) && Number.isFinite(x.value)).sort((a, b) => a.value - b.value);
  if (mine.length < 2) return null;
  const end = (x: RankedRegion) => ({ id: x.region_id, name: `${x.name} County`, value: x.value });
  return { low: end(mine[0]), high: end(mine.at(-1)!), with: mine.length, values: mine.map((x) => x.value) };
}

/** "Its counties": the cheapest and dearest on Zillow's value. A county's tax paid is not
 *  ranked (`ranked: false`), so it has no published ranking to read ends from. */
function stateCounties(ids: number[], price: RankedRegion[]): CountyTowns | undefined {
  if (ids.length === 0) return undefined;
  const members = new Set(ids);
  const values = new Map(price.filter((x) => members.has(x.region_id)).map((x) => [x.region_id, x.value]));
  return {
    count: ids.length, ids: members, priceLabel: "Zillow’s typical home value",
    price: range(price, members), tax: null,
    spread: { price: { metric: "zhvi_sfr", of: ids.length, values, pcts: [] } },
  };
}

type GeoFeature = NonNullable<Awaited<ReturnType<typeof api.geo>>>["features"][number];
/** The title picture: the state's counties, shaded in five steps by Zillow's typical value;
 *  a county with no figure is left pale. */
function stateArt(features: GeoFeature[], counties: CountyTowns | undefined) {
  if (features.length === 0) return null;
  const values = counties?.spread.price?.values ?? new Map<number, number>();
  const { shapes: drawn, projector: frame } = shapes(features, 180);
  const sorted = [...values.values()].sort((a, b) => a - b);
  const step = (v: number) => Math.min(4, Math.floor((sorted.findIndex((x) => x >= v) / sorted.length) * 5));
  const OPACITY = [0.18, 0.34, 0.52, 0.72, 0.95];
  return <div className="bf-title-art bf-county-art" aria-hidden="true">
    <svg className="bf-title-map" viewBox={`0 0 ${frame.width} ${frame.height}`}>
      {drawn.map((c, n) => {
        const v = values.get(c.id);
        return <path key={`${c.id}-${n}`} d={c.d} fill={v == null ? "currentColor" : "var(--bf)"} fillOpacity={v == null ? 0.07 : OPACITY[step(v)]} stroke="var(--slide-paper)" strokeWidth="0.6" />;
      })}
    </svg>
    {sorted.length > 0 && <p className="bf-map-key"><span>Zillow’s typical home value: lower</span><i>{OPACITY.map((o) => <b key={o} style={{ opacity: o }} />)}</i><span>higher</span>{values.size < features.length && <span className="bf-map-none">pale: no figure</span>}</p>}
  </div>;
}
