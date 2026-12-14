import type { Metadata } from "next";
import Link from "next/link";

import { FreshnessTimeline, Mark } from "@/components/FreshnessTimeline";
import { InquiryNote } from "@/components/InquiryNote";
import { Masthead } from "@/components/Masthead";
import { NextRelease } from "@/components/NextRelease";
import { StatusSummary, TableToolbar } from "@/components/SourceFilter";
import { CohortBuilt, CohortHead, CohortPage, cohortTitle } from "@/components/SourcesCohort";
import styles from "@/components/SourcesCohort.module.css";
import { Term } from "@/components/Term";
import { api } from "@/lib/api";
import {
  checkedDaysBefore,
  COVERAGE_LABEL,
  COVERAGE_SHORT,
  coverageSplit,
  dayLabel,
  groupByCadence,
  shownStatus,
  STALE_CHECK_DAYS,
  STATUS_COPY,
  stillUnderWay,
  throughLabel,
  type ShownStatus,
} from "@/lib/freshness";
import { pageMetadata } from "@/lib/meta";

export const metadata: Metadata = pageMetadata({
  title: `${cohortTitle("freshness")} — Housing`,
  description:
    "For every public source behind this site: how recent its data is, when the site last " +
    "asked for something newer, and what is waiting to take effect.",
  path: "/freshness",
});

const STATUSES: ShownStatus[] = ["current", "pending", "unreachable", "by_hand", "not_tracked"];

/**
 * How current each source is (Milestone 27; rebuilt in Milestone 71 as one page of the
 * set about the data). Every source's newest period, when it was last asked for something
 * newer, when it was downloaded, and what the publisher has released but not yet put in
 * force: three dates kept apart, because a source checked yesterday can still describe
 * last year. The timeline shows the first of them for every source at once.
 *
 * Built from `GET /freshness` at publish time like every other page, so what it says is
 * true as of `generated_at`, and the page says when that was.
 */
export default async function FreshnessPage() {
  const report = await api.freshness();
  if (!report) {
    return (
      <>
        <Masthead />
        <main id="main-content" tabIndex={-1} className="shell">
          <CohortPage>
            <CohortHead
              current="freshness"
              lead={<>This page could not be built: the site’s data service did not answer. Try again later, or go to the <Link href="/">home page</Link>.</>}
            />
          </CohortPage>
        </main>
      </>
    );
  }

  const groups = groupByCadence(report.sources);
  const split = coverageSplit(report.sources);
  const shown = report.sources.map((s) => ({ status: shownStatus(s), coverage: s.coverage }));

  return (
    <>
      <Masthead />
      <main id="main-content" tabIndex={-1} className="shell">
        <CohortPage>
          <CohortHead
            current="freshness"
            lead={
              <>
                Every source behind the site, for New Jersey and Pennsylvania: how recent its data
                is, and when we last checked for newer.
              </>
            }
          />

          <StatusSummary
            sources={shown}
            statuses={STATUSES.map((status) => ({ status, label: STATUS_COPY[status].label }))}
            exceptions={report.sources
              .filter((s) => ["pending", "unreachable"].includes(shownStatus(s)))
              .map((s) => ({ id: s.source_id, name: s.name, status: shownStatus(s), coverage: s.coverage }))}
          />
          <FreshnessTimeline sources={report.sources} builtAt={report.generated_at} />

          <details className={styles.explainer}>
            <summary>How to read these dates</summary>
            <dl>
              <dt>NJ, PA, US</dt>
              <dd>Whose places a source covers: New Jersey, Pennsylvania or both. US marks national figures, such as the mortgage rate, which serve both states&rsquo; pages.</dd>
              <dt>Covers up to</dt>
              <dd>The latest period a source&rsquo;s figures describe. &ldquo;Still under way&rdquo; marks a period set in advance, such as a rent year, that has not ended yet.</dd>
              <dt>Snapshot</dt>
              <dd>A map, register or list as it stood when taken, not figures for a period.</dd>
              <dt>We last checked</dt>
              <dd>When we asked the publisher for anything newer. We check every Friday.</dd>
              <dt>We downloaded</dt>
              <dd>When the data the site shows was fetched.</dd>
              <dt>Next release</dt>
              <dd>The publisher&rsquo;s own calendar, linked where it publishes one; never a date we guessed.</dd>
              <dt>Notes</dt>
              <dd>What a publisher told us when we asked, where no published page says it.</dd>
            </dl>
          </details>

          <section aria-labelledby="fresh-heading" className={styles.section}>
            <h2 id="fresh-heading">Every source, by how often it is published</h2>
            <TableToolbar
              sources={shown}
              split={
                // Each source once, by which state's pages it reaches; national series count
                // as shared. The same total the home page leads with.
                <>
                  {report.sources.length} public sources: {split.shared} shared, {split.nj} NJ only,{" "}
                  {split.pa} PA only
                </>
              }
            />
            <div className={styles.scroll} tabIndex={0} role="region" aria-labelledby="fresh-heading">
              <table className={styles.ledger}>
                <thead>
                  <tr>
                    <th scope="col">Source</th>
                    <th scope="col">Status</th>
                    <th scope="col">Covers up to</th>
                    <th scope="col">We last checked</th>
                    <th scope="col">We downloaded</th>
                    <th scope="col">Next release</th>
                    <th scope="col">Notes</th>
                  </tr>
                </thead>
                {groups.map((group) => (
                  <tbody key={group.cadence} data-group={group.cadence}>
                    <tr className={styles.group}>
                      <th scope="colgroup" colSpan={7}>
                        {group.label} <span>{group.sources.length} {group.sources.length === 1 ? "source" : "sources"}</span>
                      </th>
                    </tr>
                    {group.sources.map((source) => {
                      const status = shownStatus(source);
                      const daysOld = checkedDaysBefore(report.generated_at, source.checked_at);
                      return (
                        <tr key={source.source_id} id={`source-${source.source_id}`} data-status={status} data-coverage={source.coverage}>
                          <th scope="row">
                            {source.homepage ? (
                              <a href={source.homepage} rel="noreferrer noopener" target="_blank" data-terms="off">
                                {source.name}
                                <span className="visually-hidden"> (opens in a new tab)</span>
                              </a>
                            ) : (
                              <span data-terms="off">{source.name}</span>
                            )}
                            <span className="fresh-sub">{source.publisher}</span>
                            <span className={`fresh-sub ${styles.states}`}>
                              <span aria-hidden="true">{COVERAGE_SHORT[source.coverage]}</span>
                              <span className="visually-hidden">{COVERAGE_LABEL[source.coverage]}</span>
                            </span>
                          </th>
                          <td data-label="Status">
                            <span className={styles.status}>
                              <svg width="12" height="12" viewBox="-6 -6 12 12" aria-hidden="true" className={styles.key}>
                                <Mark status={status} />
                              </svg>
                              <Term id={`fresh-${status}`} definition={STATUS_COPY[status].means} why={null}>{STATUS_COPY[status].label}</Term>
                            </span>
                          </td>
                          <td data-label="Covers up to">
                            {source.snapshot ? (
                              // A map, register or list as it stood (Milestone 70): its
                              // loaded period is only the year it was taken.
                              <>Snapshot<span className="fresh-sub">{source.published ? `as published ${dayLabel(source.published)}` : "as it stood when we downloaded it"}</span></>
                            ) : source.in_force_from ? (
                              // HUD's income limits: a year set in advance, in force from
                              // HUD's own date rather than "through December" (#350).
                              <>FY{source.period_observed_end?.slice(0, 4)} limits<span className="fresh-sub">in force since {dayLabel(source.in_force_from)}</span></>
                            ) : (
                              <>
                                {throughLabel(source.period_observed_end)}
                                {stillUnderWay(report.generated_at, source.period_observed_end) && (
                                  <span className="fresh-sub">still under way</span>
                                )}
                              </>
                            )}
                            {source.published && !source.snapshot && (
                              <span className="fresh-sub">released {dayLabel(source.published)}</span>
                            )}
                          </td>
                          <td data-label="We last checked">
                            {status === "by_hand" ? "By hand" : dayLabel(source.checked_at)}
                            {status !== "by_hand" && daysOld !== null && daysOld > STALE_CHECK_DAYS && (
                              <span className="fresh-sub">{daysOld} days before this page was built</span>
                            )}
                          </td>
                          <td data-label="We downloaded">{dayLabel(source.acquired_at)}</td>
                          <td data-label="Next release">
                            <NextRelease source={source} builtAt={report.generated_at} />
                          </td>
                          {/* What a publisher told us when we asked (the newest answer), where
                              no published page says it. Empty for most sources. */}
                          <td data-label="Notes" className={styles.notes}>
                            {source.inquiries?.at(-1) && (
                              <InquiryNote
                                inquiry={source.inquiries.at(-1)!}
                                headline={source.expected_by === "inquiry" ? `${source.inquiries.at(-1)!.office} told us` : undefined}
                              />
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                ))}
              </table>
            </div>
          </section>

          <CohortBuilt at={report.generated_at} version={report.site_version} />
        </CohortPage>
      </main>
    </>
  );
}
