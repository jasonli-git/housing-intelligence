import type { Metadata } from "next";
import Link from "next/link";

import { StoryShell } from "@/components/StoryShell";
import { pageMetadata } from "@/lib/meta";
import { regionPath } from "@/lib/placeRoutes";
import { storyShapes, storyTowns } from "@/lib/storyData";
import { PRICE, priceGap, relativePrices } from "@/lib/stories";
import "../../horizon-theme.css";
import "../stories.css";

export const metadata: Metadata = pageMetadata({
  title: "The Sheetz–Wawa line — Housing",
  description: "Where Sheetz gives way to Wawa across Pennsylvania, and what homes cost on each side.",
  path: "/stories/the-sheetz-wawa-line",
});

const MAP_W = 520;
/**
 * Pennsylvania's own story (Milestone 70), New Jersey's Wawa line turned on its side: the
 * two chains divide the state west from east, so the bands are columns of the map and the
 * line is drawn upright. Counts are Overture's, as the Wawa line's are.
 */
export default async function SheetzWawaLinePage() {
  const [towns, map] = await Promise.all([storyTowns([PRICE, "overture_sheetz_count", "overture_wawa_count"], "PA"), storyShapes("municipality", MAP_W, "PA")]);
  const byId = new Map(towns.map((t) => [t.id, t]));
  const centres = new Map(map.shapes.map((s) => [s.id, s.centre]));
  const side = (t: (typeof towns)[number]) => {
    const s = t.values.overture_sheetz_count ?? 0, w = t.values.overture_wawa_count ?? 0;
    return s && !w ? "sheetz" : w && !s ? "wawa" : s && w ? "both" : null;
  };
  // In each band of the map from west to east, Wawa's share of the two chains' stores.
  const BANDS = 14;
  const bands = Array.from({ length: BANDS }, (_, i) => ({ i, sheetz: 0, wawa: 0, counties: new Map<string, number>() }));
  for (const t of towns) {
    const c = centres.get(t.id);
    if (!c) continue;
    const b = bands[Math.min(BANDS - 1, Math.floor((c[0] / MAP_W) * BANDS))];
    b.sheetz += t.values.overture_sheetz_count ?? 0;
    b.wawa += t.values.overture_wawa_count ?? 0;
    b.counties.set(t.countyName, (b.counties.get(t.countyName) ?? 0) + 1);
  }
  const bandName = (b: (typeof bands)[number]) => [...b.counties].sort((x, y) => y[1] - x[1])[0]?.[0] ?? "";
  // Where Wawa first holds more than half going east: the line, as a map x.
  const crossing = bands.find((b) => b.sheetz + b.wawa > 0 && b.wawa > b.sheetz);
  const lineX = crossing ? Math.round((crossing.i / BANDS) * MAP_W) : null;
  // Prices on each side, each town against its own county, in counties with both kinds.
  const rel = relativePrices(towns);
  const sheetzCounties = new Set(towns.filter((t) => side(t) === "sheetz").map((t) => t.county));
  const mixed = new Set(towns.filter((t) => side(t) === "wawa" && sheetzCounties.has(t.county)).map((t) => t.county));
  const group = (k: string) => towns.filter((t) => side(t) === k && mixed.has(t.county) && rel.has(t.id));
  const sheetzTowns = group("sheetz"), wawaTowns = group("wawa");
  // A gap is stated only when its 95% range leaves zero.
  const { gap, clear } = priceGap(sheetzTowns.map((t) => rel.get(t.id)!), wawaTowns.map((t) => rel.get(t.id)!));
  const total = { sheetz: towns.reduce((a, t) => a + (t.values.overture_sheetz_count ?? 0), 0), wawa: towns.reduce((a, t) => a + (t.values.overture_wawa_count ?? 0), 0) };
  const slot = { sheetz: "s1", wawa: "s2", both: "s3" } as const;
  const height = map.projector.height;
  return (
    <StoryShell
      title="The Sheetz–Wawa line"
      takeaway={!sheetzTowns.length || !wawaTowns.length ? undefined : !clear
        ? <><b>Sheetz or Wawa, homes cost about the same.</b> Across the {mixed.size} counties holding both kinds of town, the {Math.abs(Math.round(gap * 100))}% gap between the two sides is too small to call.</>
        : <><b>Homes in Wawa towns cost {Math.abs(Math.round(gap * 100))}% {gap > 0 ? "more" : "less"} than in Sheetz towns</b> of the same county, across the {mixed.size} counties holding both kinds.</>}
      lede={<>Pennsylvania settles where it belongs by its convenience stores. Sheetz, from Altoona, holds the west and the middle; Wawa, from the Delaware County village it is named for, holds the southeast. Overture lists {total.sheetz} Sheetz and {total.wawa} Wawa stores in the state, and the line where one gives way to the other runs north to south through the east of the state.</>}
      note={<>Stores: Overture Maps Foundation, overturemaps.org, from Meta, Microsoft, Foursquare and other providers; closed places left out, a store listed twice counted once, and a store only All the Places lists left out, so the counts are a floor. A Sheetz is its brand, or an unbranded fuel or convenience listing named for it; its car washes and offices are left out. Prices: Zillow&rsquo;s typical home value, each town against its own county&rsquo;s average, compared only in counties holding both kinds of town.</>}
    >
      <div className="story-two story-wide">
        <figure className="story-figure" tabIndex={0}>
          <p className="ladder-key"><span><i style={{ background: "var(--story-1)" }} />Sheetz only</span><span><i style={{ background: "var(--story-2)" }} />Wawa only</span><span><i style={{ background: "var(--story-3)" }} />Both</span></p>
          <svg className="map" viewBox={`0 0 ${MAP_W} ${height}`} role="img" aria-label="Map of Pennsylvania's towns coloured by whether they have Sheetz stores, Wawa stores, both or neither, with the line where Wawa takes over.">
            {map.shapes.map((s) => {
              const t = byId.get(s.id), k = t ? side(t) : null;
              return <path key={s.id} d={s.d} className={`town ${k ? slot[k] : "muted"}`} fillOpacity={k ? 0.85 : 1}><title>{t ? `${t.name}: ${t.values.overture_sheetz_count ?? 0} Sheetz, ${t.values.overture_wawa_count ?? 0} Wawa` : s.name}</title></path>;
            })}
            {lineX !== null && (
              <g aria-hidden="true">
                <line x1={lineX} x2={lineX} y1={0} y2={height} className="ratio-line" strokeWidth={2} />
                <text className="place" x={lineX - 6} y={14} textAnchor="end" style={{ fontSize: "7px", strokeWidth: "1.5px" }}>← Sheetz country</text>
                <text className="place" x={lineX + 6} y={14} style={{ fontSize: "7px", strokeWidth: "1.5px" }}>Wawa country →</text>
              </g>
            )}
          </svg>
        </figure>
        <div>
          <h2 className="story-h">Wawa&rsquo;s share, west to east</h2>
          <p className="story-note">Each bar is a band down the map, from the Ohio line to the Delaware: Wawa&rsquo;s share of the two chains&rsquo; stores there.</p>
          <ul className="count-bars">
            {bands.filter((b) => b.sheetz + b.wawa > 0).map((b) => {
              const share = b.wawa / (b.sheetz + b.wawa);
              return (
                <li key={b.i}>
                  <span>{bandName(b)}<small> {b.i === 0 ? "· west" : b.i === BANDS - 1 ? "· east" : ""}</small></span>
                  <span className="stacked-bar" role="img" aria-label={`${Math.round(share * 100)}% Wawa`}>
                    {b.sheetz ? <i style={{ width: `${(1 - share) * 100}%`, background: "var(--story-1)" }} /> : null}
                    {b.wawa ? <i style={{ width: `${share * 100}%`, background: "var(--story-2)" }} /> : null}
                  </span>
                  <small>{b.sheetz} Sheetz · {b.wawa} Wawa</small>
                </li>
              );
            })}
          </ul>
          {sheetzTowns.length > 0 && wawaTowns.length > 0 && <>
            <h2 className="story-h">Either side, same county</h2>
            <p className="story-note">{sheetzTowns.length} Sheetz-only towns against {wawaTowns.length} Wawa-only towns, in {mixed.size} counties holding both. Pricier on the Wawa side: {[...wawaTowns].sort((a, b) => rel.get(b.id)! - rel.get(a.id)!).slice(0, 3).map((t, i) => <span key={t.id}>{i ? ", " : ""}<Link href={regionPath(t.id)}>{t.name}</Link></span>)}.</p>
          </>}
        </div>
      </div>
    </StoryShell>
  );
}
