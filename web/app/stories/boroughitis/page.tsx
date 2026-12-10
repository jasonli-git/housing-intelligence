import type { Metadata } from "next";

import { StoryShell } from "@/components/StoryShell";
import { pageMetadata } from "@/lib/meta";
import { storyTowns } from "@/lib/storyData";
import "../../horizon-theme.css";
import "../stories.css";

export const metadata: Metadata = pageMetadata({
  title: "Boroughitis — Housing",
  description: "Why New Jersey has 564 towns: every municipality by the year it was incorporated, and the 1890s rush of new boroughs.",
  path: "/stories/boroughitis",
});

const W = 880, L = 30, R = 20, DOT = 6, FROM = 1660, TO = 2020;
/** Snyder's state history first; Wikidata's inception only for a town the book does not
 *  date, since Wikidata often records a settlement date instead (review of 2026-11-06). */
const BOOK = "nj_incorporated_year", WIKI = "wikidata_incorporated_year", YEAR = "year";
/** A town's legal type is the last word of its Census name ("Haworth borough"). */
const TYPES = [
  { key: "borough", label: "Borough", slot: "s2" },
  { key: "township", label: "Township", slot: "s1" },
  { key: "city", label: "City", slot: "s3" },
  { key: "town", label: "Town or village", slot: "s4" },
  // A name with no type word: Princeton, the borough and township merged in 2013.
  { key: "other", label: "Other", slot: "s7" },
] as const;
const kind = (name: string) => {
  const last = name.split(" ").at(-1) ?? "";
  return TYPES.find((t) => t.key === last)?.key ?? (last === "village" ? "town" : "other");
};

export default async function BoroughitisPage() {
  const towns = (await storyTowns([BOOK, WIKI]))
    .map((t) => ({ ...t, values: { ...t.values, [YEAR]: t.values[BOOK] ?? t.values[WIKI] } as Partial<Record<string, number>> }))
    .filter((t) => t.values[YEAR] !== undefined);
  const fromBook = towns.filter((t) => t.values[BOOK] !== undefined).length;
  // The book ends in 1968; a later year is a change it could not record (Princeton, 2013).
  const since = towns.filter((t) => t.values[BOOK] !== undefined && t.values[BOOK]! > 1968);
  const x = (y: number) => L + ((Math.max(FROM, Math.min(TO, y)) - FROM) / (TO - FROM)) * (W - L - R);
  // A beeswarm: each town stacked over its year, alternating above and below the axis.
  const stacks = new Map<number, number>();
  const dots = [...towns].sort((a, b) => a.values[YEAR]! - b.values[YEAR]!).map((t) => {
    const y = Math.round(t.values[YEAR]!);
    const col = Math.round(x(y) / DOT);
    const n = stacks.get(col) ?? 0;
    stacks.set(col, n + 1);
    return { t, y, cx: col * DOT, k: kind(t.name), level: n % 2 ? -Math.ceil(n / 2) : Math.ceil(n / 2) };
  });
  const reach = Math.max(1, ...dots.map((d) => Math.abs(d.level)));
  const MID = reach * DOT + 24, H = MID * 2 + 30;
  const decade = (from: number) => dots.filter((d) => d.k === "borough" && d.y >= from && d.y < from + 10).length;
  const peak = new Map<number, number>();
  for (const d of dots) peak.set(d.y, (peak.get(d.y) ?? 0) + 1);
  const [busiestYear, busiestCount] = [...peak].sort((a, b) => b[1] - a[1])[0] ?? [1894, 0];
  const boroughs = towns.filter((t) => kind(t.name) === "borough").length;
  const others = towns.filter((t) => kind(t.name) === "other");
  const shown = TYPES.filter((t) => dots.some((d) => d.k === t.key));
  return (
    <StoryShell
      title="Boroughitis"
      takeaway={<><b>One decade made {Math.round((decade(1890) / Math.max(1, boroughs)) * 100)}% of New Jersey&rsquo;s boroughs.</b> {decade(1890)} of the {boroughs} with a date became boroughs in the 1890s, and {busiestCount} towns in {busiestYear} alone.</>}
      lede={<>New Jersey has 564 municipalities, more for its size than almost any state, and many of them came in one burst. In the 1890s a law let any neighbourhood that wanted its own school district become a borough, and dozens did. Each dot is a town, at the year it became the kind of municipality it is today, coloured by that kind.</>}
      note={<>Dates: John P. Snyder&rsquo;s <i>The Story of New Jersey&rsquo;s Civil Boundaries, 1606&ndash;1968</i> (New Jersey Geological Survey, 1969), for {fromBook - since.length} towns: the year each became a borough, township, city, town or village, a rename keeping the earlier year, and read by hand where the scan is unreadable. {since.length > 0 && <>{since.length} took their present form after the book ends: {since.map((t) => `${t.name} (${t.values[BOOK]})`).join(", ")}. </>}{towns.length > fromBook && <>For the {towns.length - fromBook} it does not date, Wikidata&rsquo;s inception (CC0), which can be a settlement date. </>}{564 - towns.length} towns have no date and are not drawn; {boroughs} of the {towns.length} drawn are boroughs. Types are today&rsquo;s, from the Census Bureau&rsquo;s names, so a town that became a city later is drawn as a city{others.length > 0 && <>; {others.map((t) => t.name).join(", ")}, whose name carries no type, is drawn as other</>}. Years before {FROM} are gathered at the left edge.</>}
    >
      <figure className="story-figure" tabIndex={0}>
        <p className="ladder-key">{shown.map((t) => <span key={t.key}><i style={{ background: `var(--story-${t.slot.slice(1)})` }} />{t.label}</span>)}</p>
        <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Beeswarm of ${towns.length} New Jersey towns by the year each became its present kind of municipality, coloured by type, with a dense cluster of boroughs in the 1890s.`}>
          <g className="grid" aria-hidden="true">
            {Array.from({ length: (TO - FROM) / 50 + 1 }, (_, i) => FROM + i * 50).map((y) => <g key={y}><line x1={x(y)} x2={x(y)} y1={12} y2={H - 24} /><text x={x(y)} y={H - 8} textAnchor="middle">{y}</text></g>)}
          </g>
          <rect x={x(1890)} y={12} width={x(1900) - x(1890)} height={H - 36} className="muted" fillOpacity={0.4} aria-hidden="true" />
          {dots.map((d) => (
            <circle key={d.t.id} cx={d.cx} cy={MID - d.level * DOT} r={DOT / 2 - 0.4} className={TYPES.find((t) => t.key === d.k)!.slot}>
              <title>{`${d.t.name}, ${d.t.countyName}: ${d.y}`}</title>
            </circle>
          ))}
          <text className="place" x={x(1895)} y={24} textAnchor="middle">The borough rush</text>
        </svg>
      </figure>
      <h2 className="story-h">New boroughs, by decade</h2>
      <ul className="count-bars">
        {[1860, 1870, 1880, 1890, 1900, 1910, 1920, 1930].map((d) => (
          <li key={d}><span>{d}s</span><span className="bar-line"><i style={{ width: `${Math.round((decade(d) / Math.max(1, decade(1890))) * 1000) / 10}%`, background: "var(--story-2)" }} />{decade(d)}</span></li>
        ))}
      </ul>
    </StoryShell>
  );
}
