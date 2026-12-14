import type { FeatureCollection } from "@/lib/api";
import { compactPaths, projector, ringsOf } from "@/lib/storyMap";
import styles from "./SourcesCohort.module.css";

export type TownCoverage = { region_id: number; state_code: string; values: number; zillow: boolean };

const n = (v: number) => v.toLocaleString("en-US");
const middle = (v: number[]) => [...v].sort((a, b) => a - b)[Math.floor(v.length / 2)] ?? 0;
const STATES = [
  { code: "NJ", name: "New Jersey", at: [-73.95, 41.6] as [number, number], anchor: "end" as const },
  { code: "PA", name: "Pennsylvania", at: [-77.75, 41.05] as [number, number], anchor: "middle" as const },
];

/**
 * /data's lead (Milestone 71): every town in both states, shaded by how many values the
 * site holds for it, in four bands of about a quarter of the towns each. Drawn on the
 * server as one compact path per band, so 3,135 towns cost about as much as New Jersey's
 * 564 did drawn one by one; there is no pointer readout, and the counts beside the map
 * say what a reader would have pointed for. Zillow's monthly history is most of the
 * difference between towns, so the note splits on it.
 */
export function DataCoverage({ maps, towns }: { maps: { NJ: FeatureCollection; PA: FeatureCollection }; towns: TownCoverage[] }) {
  const held = new Map(towns.map((t) => [t.region_id, t.values]));
  const features = [...maps.PA.features, ...maps.NJ.features];
  const frame = projector(features.flatMap((f) => ringsOf(f.geometry)), 720);
  const paths = compactPaths(features, frame);

  const sorted = towns.map((t) => t.values).sort((a, b) => a - b);
  const at = (f: number) => sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * f))];
  // Quartile tops, a tie kept once, so no band is empty and no key reads backwards.
  const bands = [...new Set([at(0.25), at(0.5), at(0.75), sorted.at(-1)!])];
  const band = (v: number) => Math.max(0, bands.findIndex((b) => v <= b));
  const drawn = bands.map(() => [] as string[]);
  const shade = (i: number) => 0.15 + (i * 0.75) / Math.max(1, bands.length - 1);
  features.forEach((f, i) => drawn[band(held.get(Number(f.properties.region_id)) ?? 0)].push(paths[i]));

  const tracked = towns.filter((t) => t.zillow), untracked = towns.filter((t) => !t.zillow);
  const per = STATES.map((s) => {
    const mine = towns.filter((t) => t.state_code === s.code);
    return { ...s, towns: mine.length, values: mine.reduce((sum, t) => sum + t.values, 0), middle: middle(mine.map((t) => t.values)), label: frame.point(s.at) };
  });

  return (
    <figure className={styles.coverage}>
      <svg
        className={styles.coverageMap}
        viewBox={`0 0 ${frame.width} ${frame.height}`}
        role="img"
        aria-label={`Map of ${n(towns.length)} towns in New Jersey and Pennsylvania, shaded by how many values the site holds for each, from ${n(sorted[0])} to ${n(sorted.at(-1)!)}.`}
      >
        {drawn.map((d, i) => <path key={i} d={d.join("")} fillOpacity={shade(i)} />)}
        {per.map((s) => <text key={s.code} x={s.label[0]} y={s.label[1]} textAnchor={s.anchor}>{s.name}</text>)}
      </svg>
      <figcaption className={styles.coverageSide}>
        <dl className={styles.coverageStates}>
          {per.map((s) => (
            <div key={s.code}>
              <dt>{s.name}</dt>
              <dd><b>{n(s.towns)}</b> towns · {n(s.values)} values</dd>
              <dd>About {n(s.middle)} a town</dd>
            </div>
          ))}
        </dl>
        <ul className={styles.coverageKey}>
          {bands.map((b, i) => (
            <li key={i}>
              <i style={{ opacity: shade(i) }} />
              {i === 0 ? `${n(sorted[0])}–${n(b)}` : `${n(bands[i - 1] + 1)}–${n(b)}`} values
            </li>
          ))}
        </ul>
        <p className={styles.coverageNote}>
          Towns Zillow tracks ({n(tracked.length)}) hold about {n(middle(tracked.map((t) => t.values)))}, its monthly history; the rest about {n(middle(untracked.map((t) => t.values)))}.
        </p>
      </figcaption>
    </figure>
  );
}
