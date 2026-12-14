import type { Metadata } from "next";
import Link from "next/link";

import { DataCoverage } from "@/components/DataCoverage";
import { DataDownloads } from "@/components/DataDownloads";
import { DataExplorer } from "@/components/DataExplorer";
import { DataStory, type Example } from "@/components/DataStory";
import story from "@/components/DataStory.module.css";
import { Masthead } from "@/components/Masthead";
import { CohortBuilt, CohortHead, CohortPage, cohortTitle } from "@/components/SourcesCohort";
import { api, regionsWithData } from "@/lib/api";
import { pageMetadata } from "@/lib/meta";
import { publicSources } from "@/lib/publicSources";

export const metadata: Metadata = pageMetadata({
  title: `${cohortTitle("data")} — Housing`,
  description:
    "How the site's data is organized, where it comes from, how it is transformed and what each figure means, for New Jersey and Pennsylvania.",
  path: "/data",
});

/** MOCK (2026-11-13): the worked example, one real figure followed through the pipeline. */
const EXAMPLE = { region: 344, metric: "modiv_median_tax_bill", parcels: "modiv_residential_parcels" };

const n = (v: number) => v.toLocaleString("en-US");
const roughly = (v: number) => (v >= 1e6 ? `${(v / 1e6).toFixed(1)} million` : n(v));

/**
 * How the data is built (Milestone 59's Data explorer, as one page in the MOCK of
 * 2026-11-13; in the set about the data since Milestone 71). It opens on the scale in
 * one sentence and a map of every town in both states by the values held; who publishes
 * the sources and how current each is are linked to their own pages, not repeated here.
 */
export default async function DataPage() {
  const [catalog, registry, regions, njMap, paMap, towns, packet] = await Promise.all([
    api.catalog(),
    api.sources(),
    regionsWithData(),
    api.geo("municipality", "NJ", 0.0008),
    api.geo("municipality", "PA", 0.01),
    api.coverage("municipality"),
    api.packet(EXAMPLE.region, "5y"),
  ]);
  const places = regions.filter((r) => ["municipality", "county", "zip"].includes(r.level)).length;
  const values = catalog?.metrics.reduce((sum, m) => sum + (m.observations ?? 0), 0) ?? 0;
  // Counted as /sources and the home page count them, not the catalog's config list,
  // which also names two sources not yet in the warehouse.
  const sources = publicSources(registry ?? []).length;

  // The worked example's real values.
  const level = packet?.levels.find((l) => l.metric_id === EXAMPLE.metric);
  const source = packet?.sources.find((s) => s.source_id === level?.source_id);
  const example: Example | null = level && source && packet ? {
    place: packet.region.name, value: level.value, year: level.period_end.slice(0, 4), rank: level.rank, of: level.of,
    source: source.name, fetched: source.fetched_at?.slice(0, 10) ?? null,
    parcels: packet.levels.find((l) => l.metric_id === EXAMPLE.parcels)?.value ?? null,
    model: catalog?.models.find((m) => m.metrics.includes(EXAMPLE.metric))?.name ?? null,
    metric: EXAMPLE.metric, href: "/nj/hoboken/full#tax",
  } : null;

  return <>
    <Masthead />
    <main id="main-content" tabIndex={-1} className="shell">
      <CohortPage>
        {catalog ? <>
          <CohortHead
            current="data"
            lead={<>
              {roughly(values)} public numbers about {n(places)} places in New Jersey and Pennsylvania,
              from <Link href="/sources">{sources} public sources</Link>: how they are fetched, checked and
              combined, and what each one means.
            </>}
          />
          {njMap && paMap && towns && towns.length > 0 && <DataCoverage maps={{ NJ: njMap, PA: paMap }} towns={towns} />}
          <DataStory catalog={catalog} example={example} />
          <DataDownloads />
          {/* MOCK (2026-11-13): the original six tabs, kept whole for technical readers. */}
          <details className={story.developers}>
            <summary><b>For developers</b><span>The original Data explorer: dictionary, schema, lineage, profiling, warehouse and ERD</span></summary>
            <DataExplorer catalog={catalog} />
          </details>
          <CohortBuilt at={new Date().toISOString()} />
        </> : (
          <CohortHead current="data" lead={<>The catalog is unavailable, so there is nothing to show. Try again later, or go to the <Link href="/">home page</Link>.</>} />
        )}
      </CohortPage>
    </main>
  </>;
}
