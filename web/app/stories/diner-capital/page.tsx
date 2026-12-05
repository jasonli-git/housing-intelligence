import type { Metadata } from "next";
import Link from "next/link";

import { StoryShell } from "@/components/StoryShell";
import { pageMetadata } from "@/lib/meta";
import { regionPath } from "@/lib/placeRoutes";
import { latestFor, storyCounties, storyTowns } from "@/lib/storyData";
import "../../horizon-theme.css";
import "../stories.css";

export const metadata: Metadata = pageMetadata({
  title: "Diner capital — Housing",
  description: "Where New Jersey's diners are, county by county and town by town, per resident.",
  path: "/stories/diner-capital",
});

/** Towns smaller than this are left off the per-resident list, where one diner would top it. */
const MIN_PEOPLE = 5_000;

export default async function DinerCapitalPage() {
  const counties = await storyCounties();
  const ids = [...counties.keys()];
  const [byCounty, towns] = await Promise.all([
    latestFor(["overture_diner_count", "overture_starbucks_count", "acs_population"], "county", ids),
    storyTowns(["overture_diner_count", "acs_population"]),
  ]);
  const rows = ids
    .map((id) => {
      const v = byCounty.get(id) ?? {};
      const people = v.acs_population ?? 0;
      return { id, name: counties.get(id)!, diners: v.overture_diner_count ?? 0, starbucks: v.overture_starbucks_count ?? 0, per: people ? ((v.overture_diner_count ?? 0) / people) * 100_000 : 0 };
    })
    .sort((a, b) => b.per - a.per);
  const total = rows.reduce((t, r) => t + r.diners, 0);
  const max = Math.max(...rows.map((r) => r.per));
  const townRows = towns
    .filter((t) => (t.values.acs_population ?? 0) >= MIN_PEOPLE && (t.values.overture_diner_count ?? 0) > 0)
    .map((t) => ({ t, per: (t.values.overture_diner_count! / t.values.acs_population!) * 10_000 }))
    .sort((a, b) => b.per - a.per)
    .slice(0, 15);
  const townMax = Math.max(...townRows.map((r) => r.per));
  const moreDiners = rows.filter((r) => r.diners > r.starbucks).length;
  return (
    <StoryShell
      title="Diner capital"
      takeaway={<><b>{rows[0]?.name} has the most diners for its size</b>, {rows[0]?.per.toFixed(1)} for every 100,000 residents, and in {moreDiners} of the 21 counties diners still outnumber Starbucks.</>}
      lede={<>New Jersey calls itself the diner capital of the world. {total} diners are listed across its 21 counties.</>}
      note={<>Diners and Starbucks: Overture Maps Foundation, overturemaps.org, from Meta, Microsoft, Foursquare and other providers; closed places left out, a place listed twice counted once, and a place only All the Places lists left out. A diner is what Overture files as one, so a few luncheonettes, cafés and strays are in it and a diner filed under another kind is not; Starbucks is matched on its brand. Residents: the Census Bureau&rsquo;s five-year American Community Survey. Towns under {MIN_PEOPLE.toLocaleString("en-US")} people are left off the town list.</>}
    >
      <div className="story-two">
        <div>
          <h2 className="story-h">Diners per 100,000 residents, by county</h2>
          <ul className="count-bars">
            {rows.map((r) => (
              <li key={r.id}>
                <span><Link href={regionPath(r.id)}>{r.name}</Link></span>
                <span className="bar-line"><i style={{ width: `${Math.round((r.per / max) * 1000) / 10}%`, background: "var(--story-2)" }} />{r.per.toFixed(1)}</span>
                <small>{r.diners} {r.diners === 1 ? "diner" : "diners"} · {r.starbucks} Starbucks</small>
              </li>
            ))}
          </ul>
        </div>
        <div>
          <h2 className="story-h">The most diners per resident, by town</h2>
          <ul className="count-bars">
            {townRows.map((r) => (
              <li key={r.t.id}>
                <span><Link href={regionPath(r.t.id)}>{r.t.name}</Link></span>
                <span className="bar-line"><i style={{ width: `${Math.round((r.per / townMax) * 1000) / 10}%`, background: "var(--story-2)" }} />{r.per.toFixed(1)} per 10,000</span>
                <small>{r.t.values.overture_diner_count} {r.t.values.overture_diner_count === 1 ? "diner" : "diners"} · {Math.round(r.t.values.acs_population!).toLocaleString("en-US")} people · {r.t.countyName}</small>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </StoryShell>
  );
}
