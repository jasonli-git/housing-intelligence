import Link from "next/link";
import type { ReactNode } from "react";

import { fittedChange, StoryScatter } from "@/components/StoryScatter";
import { StoryShell } from "@/components/StoryShell";
import { regionPath } from "@/lib/placeRoutes";
import { storyShapes, storyTowns, type StoryState } from "@/lib/storyData";
import { PRICE, relativePrices, type StoryTown } from "@/lib/stories";

const MAP_W = 520;
const pct = (p: number) => `${p >= 0 ? "+" : "−"}${Math.abs(Math.round(p * 100))}%`;
const ft = (v: number) => `${Math.round(v).toLocaleString("en-US")} ft`;
const roundThousand = (v: number) => (Math.round(v / 1000) * 1000).toLocaleString("en-US");

type Band = { to: number; o: number; label: string };
/**
 * What differs between the states. New Jersey's homes run up from the tide, so its bands
 * are fine at the bottom and its list is the towns lowest down. Pennsylvania's run to
 * 2,600 feet and only a handful of towns on the tidal Delaware sit under 10, so its bands
 * are spread across the climb and its list is the highest towns (Milestone 70).
 */
const STATES: Record<StoryState, {
  title: string; name: string; bands: Band[]; ticks: number[];
  list: { heading: string; pick: (towns: StoryTown[]) => StoryTown[]; value: (t: StoryTown) => number; width: (t: StoryTown, top: number) => number; label: (t: StoryTown) => string };
  lede: (high: StoryTown | undefined, lowHomes: number) => ReactNode;
}> = {
  NJ: {
    title: "Living higher",
    name: "New Jersey",
    ticks: [10, 30, 100, 300, 1000],
    bands: [{ to: 10, o: 0.12, label: "under 10 ft" }, { to: 50, o: 0.3, label: "10–50" }, { to: 200, o: 0.5, label: "50–200" }, { to: 500, o: 0.72, label: "200–500" }, { to: Infinity, o: 0.95, label: "500 ft+" }],
    list: {
      heading: "Most homes under 10 feet",
      pick: (towns) => towns.filter((t) => (t.values.elevation_low_homes_share ?? 0) > 0).sort((a, b) => b.values.elevation_low_homes_share! - a.values.elevation_low_homes_share!).slice(0, 15),
      value: (t) => t.values.elevation_low_homes_share!,
      width: (t) => Math.round(t.values.elevation_low_homes_share! * 1000) / 10,
      label: (t) => `${Math.round(t.values.elevation_low_homes_share! * 100)}%`,
    },
    lede: (high, lowHomes) => <>New Jersey&rsquo;s homes run from the edge of the tide to {high ? `${ft(high.values.elevation_homes_feet!)} in ${high.name}` : "the Kittatinny ridge"}. About {roundThousand(lowHomes)} of them stand less than 10 feet above the sea. The chart asks whether height, so often sold as a view, comes at a price.</>,
  },
  PA: {
    title: "Living higher in Pennsylvania",
    name: "Pennsylvania",
    ticks: [10, 30, 100, 300, 1000, 3000],
    bands: [{ to: 300, o: 0.12, label: "under 300 ft" }, { to: 700, o: 0.3, label: "300–700" }, { to: 1100, o: 0.5, label: "700–1,100" }, { to: 1600, o: 0.72, label: "1,100–1,600" }, { to: Infinity, o: 0.95, label: "1,600 ft+" }],
    list: {
      heading: "The highest homes, in feet",
      pick: (towns) => towns.filter((t) => t.values.elevation_homes_feet).sort((a, b) => b.values.elevation_homes_feet! - a.values.elevation_homes_feet!).slice(0, 15),
      value: (t) => t.values.elevation_homes_feet!,
      width: (t, top) => Math.round((t.values.elevation_homes_feet! / top) * 1000) / 10,
      label: (t) => Math.round(t.values.elevation_homes_feet!).toLocaleString("en-US"),
    },
    lede: (high, lowHomes) => <>Pennsylvania&rsquo;s homes climb from the tidal Delaware below Philadelphia to {high ? `${ft(high.values.elevation_homes_feet!)} in ${high.name}` : "the Laurel Highlands"}. Only about {roundThousand(lowHomes)} stand less than 10 feet above the sea, nearly all on the Delaware in Philadelphia and the river towns of Delaware and Bucks counties. The chart asks whether height, so often sold as a view, comes at a price.</>,
  },
};

export async function LivingHigher({ state }: { state: StoryState }) {
  const cfg = STATES[state];
  const [towns, map] = await Promise.all([storyTowns([PRICE, "elevation_homes_feet", "elevation_low_homes_share", "acs_housing_units"], state), storyShapes("municipality", MAP_W, state)]);
  const rel = relativePrices(towns);
  const byId = new Map(towns.map((t) => [t.id, t]));
  // Height on a ratio scale: the step from 10 to 20 feet matters as much as 400 to 800.
  const points = towns.flatMap((t) => (rel.has(t.id) && t.values.elevation_homes_feet ? [{ id: t.id, name: t.name, x: Math.log10(Math.max(1, t.values.elevation_homes_feet)), y: rel.get(t.id)!, slot: 1, tip: `${t.name}: homes at ${ft(t.values.elevation_homes_feet)}` }] : []));
  const listed = cfg.list.pick(towns);
  const top = listed.length ? cfg.list.value(listed[0]) : 1;
  const highest = [...towns].filter((t) => t.values.elevation_homes_feet).sort((a, b) => b.values.elevation_homes_feet! - a.values.elevation_homes_feet!)[0];
  const lowHomes = towns.reduce((t, x) => t + (x.values.elevation_low_homes_share ?? 0) * (x.values.acs_housing_units ?? 0), 0);
  const band = (v: number) => cfg.bands.find((b) => v < b.to)!;
  return (
    <StoryShell
      title={cfg.title}
      lede={cfg.lede(highest, lowHomes)}
      note={<>Height: USGS&rsquo;s 3D Elevation Program, bare earth, read at about 100 metres at each census block holding homes, weighted by its homes. Ground height, not flood risk: a seawall, a dune or a raised first floor is not in it, and the site&rsquo;s flood measures on each town&rsquo;s page are the ones to read for that. Prices: Zillow&rsquo;s typical home value, each town against its own county.</>}
    >
      <div className={state === "PA" ? "story-two story-wide" : "story-two"}>
        <figure className="story-figure" tabIndex={0}>
          <p className="ladder-key">{cfg.bands.map((b) => <span key={b.label}><i style={{ background: "var(--story-1)", opacity: b.o }} />{b.label}</span>)}</p>
          <svg className="map" viewBox={`0 0 ${MAP_W} ${map.projector.height}`} role="img" aria-label={`Map of ${cfg.name}'s towns shaded by the height above sea level of their homes.`}>
            {map.shapes.map((s) => {
              const t = byId.get(s.id), v = t?.values.elevation_homes_feet;
              return <path key={s.id} d={s.d} className={`town ${v === undefined ? "muted" : "s1"}`} fillOpacity={v === undefined ? 1 : band(v).o}><title>{t && v !== undefined ? `${t.name}: homes at ${ft(v)}` : s.name}</title></path>;
            })}
          </svg>
        </figure>
        <div>
          <h2 className="story-h">{cfg.list.heading}</h2>
          <ul className="count-bars">
            {listed.map((t) => (
              <li key={t.id}>
                <span><Link href={regionPath(t.id)}>{t.name}</Link></span>
                <span className="bar-line"><i style={{ width: `${cfg.list.width(t, top)}%`, background: "var(--story-2)" }} />{cfg.list.label(t)}</span>
                <small>{t.countyName}</small>
              </li>
            ))}
          </ul>
        </div>
      </div>
      <figure className="story-figure" tabIndex={0}>
        <h2 className="story-h">{Math.abs(fittedChange(points, Math.log10(2))) < 0.05 ? "Does height cost more? Barely, if at all" : `Each doubling of height: ${pct(fittedChange(points, Math.log10(2)))} on price`}</h2>
        <StoryScatter
          points={points}
          xLabel="Height of the town's homes above sea level"
          xFormat={(v) => ft(10 ** v)}
          xTicks={cfg.ticks.map(Math.log10)}
          label="Scatter plot: each town's height above sea level at its homes against how much dearer its homes are than its county's."
          trendLabel={(per) => `${pct(per(Math.log10(2)))} each time height doubles`}
        />
      </figure>
    </StoryShell>
  );
}
