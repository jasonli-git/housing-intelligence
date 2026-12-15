import { Briefing } from "@/components/Briefing";
import { STATE_MEASURES, stateSlidesFor, type CountyTowns, type TownRange } from "@/components/briefingSlides";
import { Crumbs } from "@/components/Crumbs";
import { PlaceDownload } from "@/components/DownloadData";
import { Masthead } from "@/components/Masthead";
import { api, type PacketLevel, type RankedRegion, type Ranking } from "@/lib/api";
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
  const ids = [...new Set(Object.values(STATE_MEASURES).flat())];
  const [packet, catalog, registry, countyGeo, fifty, countyPrice] = await Promise.all([
    api.packet(covered.regionId, "5y"),
    api.metrics(),
    api.sources(),
    api.geo("county", covered.code, 0.002),
    Promise.all(ids.map((id) => api.values(id, "state", 60))),
    api.values("zhvi_sfr", "county", 100, covered.code),
  ]);
  if (!packet) return <>
    <Masthead />
    <main id="main-content" tabIndex={-1} className="shell">
      <h1 className="page-title">Briefing not available</h1>
      <p className="meta">No briefing for {covered.name}, or the API is unreachable.</p>
    </main>
  </>;
  const medians = Object.fromEntries(ids.flatMap((id, n) => {
    const v = (fifty[n]?.items ?? []).map((x) => x.value).filter(Number.isFinite).sort((a, b) => a - b);
    return v.length ? [[id, v.length % 2 ? v[(v.length - 1) / 2] : (v[v.length / 2 - 1] + v[v.length / 2]) / 2]] : [];
  }));
  // Each measure's standing from the same 50-state ranking the medians are read from:
  // days on the market is read only by the stories, so it is not in the state's packet.
  const sourceOf = new Map((catalog ?? []).map((m) => [m.metric_id, m.source_id]));
  const levels = ids.flatMap((id, n) => {
    const fromPacket = packet.levels.find((l) => l.metric_id === id);
    const ranking = fifty[n];
    const mine = ranking?.items.find((x) => x.region_id === covered.regionId);
    return mine && ranking ? [standingAmong(ranking, mine, fromPacket, sourceOf.get(id) ?? null)] : [];
  });
  // The sources these slides read, not every source in the state's packet: a derived
  // figure names the sources it is worked out from, and the counties' Zillow.
  const read = new Set(levels.flatMap((l) => (l.source_id === "hip_derived" ? ["fema_nfip_claims", "census_acs"] : l.source_id ? [l.source_id] : [])));
  read.add("zillow_zhvi");
  // FRED's terms require crediting the series' owner too: days on market is Realtor.com's.
  const sources = (registry ?? []).filter((x) => read.has(x.source_id))
    .map((x) => (x.source_id === "fred" ? { ...x, publisher: `Realtor.com, via ${x.publisher}` } : x));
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

/** A state's figure as the deck reads it: its value and rank among the 50 states. */
function standingAmong(ranking: Ranking, mine: RankedRegion, fromPacket: PacketLevel | undefined, source: string | null): PacketLevel {
  return {
    metric_id: ranking.metric_id, label: ranking.label, unit: ranking.unit, direction: ranking.direction,
    value: mine.value, rank: mine.rank, of: mine.of, percentile: mine.percentile,
    period_start: fromPacket?.period_start ?? mine.period_end ?? "", period_end: mine.period_end ?? fromPacket?.period_end ?? "",
    release_id: fromPacket?.release_id ?? null, source_id: fromPacket?.source_id ?? source, match_method: fromPacket?.match_method ?? null,
  };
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
