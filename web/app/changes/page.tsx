import type { Metadata } from "next";
import Link from "next/link";

import { ChangeDays, concentration, corrected, fillingIn } from "@/components/ChangeDays";
import { Glossed } from "@/components/Glossed";
import { Masthead } from "@/components/Masthead";
import { CohortBuilt, CohortHead, CohortPage, cohortTitle } from "@/components/SourcesCohort";
import styles from "@/components/SourcesCohort.module.css";
import { StoryLink } from "@/components/StoryLink";
import { Term } from "@/components/Term";
import { api, type RevisionBatch, type RevisionGroup } from "@/lib/api";
import { PLATFORM_SOURCE_ID } from "@/lib/publicSources";
import { changeLabel, otherPeriods, placeNames, revisedParts, revisedPeriod, summaryLine } from "@/lib/changes";
import { dayLabel } from "@/lib/freshness";
import { pageMetadata } from "@/lib/meta";
import { regionPath } from "@/lib/placeRoutes";

export const metadata: Metadata = pageMetadata({
  title: `${cohortTitle("changes")} — Housing`,
  description:
    "Figures this site had already published that a later refresh revised: how many, " +
    "which way, by how much, and the places that moved most.",
  path: "/changes",
});

const CAPTION = (
  <>
    When a publisher corrects a figure we already showed, for New Jersey or Pennsylvania,
    it&rsquo;s recorded here: what it was, what it is now. Newest first.
  </>
);

/**
 * Figures revised after publication (Milestone 27, rebuilt in the set's shell in Milestone
 * 71): the `fact_revision` rows Milestone 29 began recording, summarised per refresh and
 * metric by `GET /revisions`, never row by row (one refresh alone revised 313,536 figures).
 * It opens on the answer, how many figures were corrected and when, as the ledger of
 * refresh days, which is also the index to the days below.
 */
export default async function ChangesPage() {
  const report = await api.revisions();
  if (!report) {
    return (
      <>
        <Masthead />
        <main id="main-content" tabIndex={-1} className="shell">
          <CohortPage>
            <CohortHead
              current="changes"
              lead={
                <>
                  This page could not be built: the site&rsquo;s data service did not answer. Try
                  again later, or go back to the <Link href="/">home page</Link>.
                </>
              }
            />
          </CohortPage>
        </main>
      </>
    );
  }

  const earlier = report.total_batches - report.batches.length;
  const total = report.batches.reduce((sum, batch) => sum + corrected(batch), 0);
  const oldest = report.batches.at(-1)?.revised_on;
  const held = concentration(report.batches);

  return (
    <>
      <Masthead />
      <main id="main-content" tabIndex={-1} className="shell">
        <CohortPage>
          <CohortHead current="changes" lead={CAPTION} />

          {report.batches.length === 0 ? (
            <p className={styles.figure}>No figure this site has published has been revised yet.</p>
          ) : (
            <div className={styles.summary}>
              <p className={styles.figure}>
                <b>{total.toLocaleString("en-US")}</b> figures corrected in{" "}
                {report.batches.length} refreshes{oldest && <> since {dayLabel(oldest)}</>}
              </p>
              {held && (
                <p className={styles.figureNote}>
                  {held.days.length} refreshes hold {Math.floor(held.share * 100)}% of them:{" "}
                  {held.days.map((day, i) => (
                    <span key={day}>
                      {i > 0 && (i === held.days.length - 1 ? " and " : ", ")}
                      <Link href={`#refresh-${day}`}>{dayLabel(day)}</Link>
                    </span>
                  ))}
                  .
                </p>
              )}
              <ChangeDays batches={report.batches} />
            </div>
          )}

          <details className={styles.explainer}>
            <summary>How to read this page</summary>
            <dl>
              <dt>Corrected</dt>
              <dd>A figure for a period that had ended, changed by its publisher after we showed it.</dd>
              <dt>Filled in</dt>
              <dd>A figure for a period still under way, which fills in as the period goes on; expected, not a correction.</dd>
              <dt>Newer snapshot</dt>
              <dd>A map, register or list replaced by a newer one; its figures moved with it.</dd>
              <dt>Change</dt>
              <dd>Relative to the earlier value, except a share or a rate, whose change is in percentage points.</dd>
              <dt>Withdrawn</dt>
              <dd>The publisher no longer gives the figure, for example a value above a survey&rsquo;s top code.</dd>
              <dt>± margins</dt>
              <dd>
                A survey figure&rsquo;s margin of error at 90%, kept for revisions recorded from Oct 8,
                2026; earlier records kept values alone.
                {report.recorded_since && <> Earlier values kept since {dayLabel(report.recorded_since)}.</>}
              </dd>
            </dl>
          </details>

          {[...report.batches].map((batch) => (
            <section
              key={batch.revised_on}
              className={`${styles.section} ${styles.changeDay}`}
              id={`refresh-${batch.revised_on}`}
              aria-labelledby={`batch-${batch.revised_on}`}
            >
              <h2 id={`batch-${batch.revised_on}`}>
                {dayLabel(batch.revised_on)} <span>{dayCount(batch)}</span>
              </h2>
              {batch.groups.filter((group) => !fillingIn(group)).map((group) => (
                <ChangeGroup key={`${group.metric_id}-false`} group={group} day={batch.revised_on} />
              ))}
              <FillingIn groups={batch.groups.filter(fillingIn)} day={batch.revised_on} />
            </section>
          ))}

          {earlier > 0 && (
            <p className={styles.figureNote}>
              {earlier} earlier {earlier === 1 ? "refresh" : "refreshes"} also revised figures; only
              the most recent {report.batches.length} are shown.
            </p>
          )}
          <StoryLink href="/stories/how-data-gets-rewritten" />
          <CohortBuilt at={report.generated_at} />
        </CohortPage>
      </main>
    </>
  );
}

const plural = (n: number, one: string) => `${n.toLocaleString("en-US")} ${n === 1 ? one : `${one}s`}`;

/** "2 corrected · 982 filled in", "No corrections · 11 filled in" (critique CH19). */
function dayCount(batch: RevisionBatch): string {
  const fixed = corrected(batch);
  const moved = batch.figures - fixed;
  const head = fixed ? `${fixed.toLocaleString("en-US")} corrected` : "No corrections";
  return moved ? `${head} · ${moved.toLocaleString("en-US")} filled in` : head;
}

/**
 * Figures that move by design, folded below a day's corrections (Milestone 70): listed in
 * full they were 67 of 115 groups, burying the corrections the page is for. Open, they sit
 * on a rail, so where the fold ends is plain (critique CH23).
 */
function FillingIn({ groups, day }: { groups: RevisionGroup[]; day: string }) {
  if (groups.length === 0) return null;
  const snapshots = groups.filter((group) => group.snapshot).length;
  const periods = groups.length - snapshots;
  const parts = [
    snapshots && `${plural(snapshots, "measure")} from a newer snapshot`,
    periods && `${plural(periods, "measure")} for a period still under way`,
  ].filter(Boolean);
  return (
    <details className={styles.fold}>
      <summary>Also updated, not corrected: {parts.join("; ")}</summary>
      <div className={styles.foldBody}>
        {groups.map((group) => (
          <ChangeGroup key={`${group.metric_id}-true`} group={group} day={day} />
        ))}
      </div>
    </details>
  );
}

/** Why a measure moved, where it is not simply a publisher's correction: plain text, each
 *  worded apart (critique CH10, CH14), rather than look-alike pills. */
function GroupNotes({ group }: { group: RevisionGroup }) {
  const notes = [
    group.source_id === PLATFORM_SOURCE_ID &&
      "Computed by this site from the publishers’ figures, so it moves when they are revised.",
    group.snapshot && "The publisher’s map, register or list was replaced by a newer one, and these figures moved with it.",
    group.under_way && !group.snapshot && "The period is still under way, so these figures fill in as it goes on.",
  ].filter((note): note is string => Boolean(note));
  if (notes.length === 0 && !group.method_change) return null;
  return (
    <p className={styles.groupNote}>
      {notes.join(" ")}
      {group.method_change && (
        <>
          {notes.length > 0 && " "}
          <b>We changed how it is computed:</b> <Glossed text={group.method_change} />
        </>
      )}
    </p>
  );
}

function ChangeGroup({ group, day }: { group: RevisionGroup; day: string }) {
  const id = `${day}-${group.metric_id}${group.under_way ? "-under-way" : ""}`;
  const names = placeNames(group.largest);
  return (
    <article className={styles.changeGroup} aria-labelledby={id}>
      <h3 id={id}>
        <Term id={group.metric_id}>{group.label}</Term>
      </h3>
      <GroupNotes group={group} />
      <p className={styles.groupSummary}>{summaryLine(group)}</p>
      <table className={styles.changes}>
        <caption className="visually-hidden" data-terms="off">
          The places whose figures for {group.label} moved most, one row per place
        </caption>
        <colgroup>
          <col className={styles.colPlace} />
          <col className={styles.colPeriod} />
          <col className={styles.colValue} />
          <col className={styles.colValue} />
          <col className={styles.colChange} />
        </colgroup>
        <thead>
          <tr>
            <th scope="col">Biggest changes</th>
            <th scope="col" className={styles.period}>Period</th>
            <th scope="col" className={styles.num}>Was</th>
            <th scope="col" className={styles.num}>Now</th>
            <th scope="col" className={styles.num}>Change</th>
          </tr>
        </thead>
        <tbody>
          {group.largest.map((place, i) => {
            const period = revisedPeriod(place, group);
            const more = otherPeriods(place, group.frequency);
            const was = revisedParts(place.old_value, group, place.old_margin ?? null);
            const now = revisedParts(place.new_value, group, place.new_margin ?? null);
            const withdrawn = place.old_value !== null && place.new_value === null;
            const added = place.old_value === null && place.new_value !== null;
            return (
              <tr key={place.region_id}>
                <th scope="row">
                  {place.has_page ? <Link href={regionPath(place.region_id)}>{names[i]}</Link> : names[i]}
                  {more && <span className={`fresh-sub ${styles.wide}`}>{more}</span>}
                  {/* On a phone the period folds in here, so Was, Now and Change fit. */}
                  <span className={`fresh-sub ${styles.narrow}`}>{more ? `${period} · ${more}` : period}</span>
                </th>
                <td className={styles.period}>{period}</td>
                <td className={styles.num}>
                  {added ? <span className={styles.quiet}>none</span> : was.value}
                  {was.margin && <span className="fresh-sub">{was.margin}</span>}
                </td>
                <td className={styles.num}>
                  {/* A figure the publisher no longer gives, said rather than "—" (CH8). */}
                  {withdrawn ? <span className={styles.quiet}>Withdrawn</span> : now.value}
                  {now.margin && <span className="fresh-sub">{now.margin}</span>}
                </td>
                <td className={styles.num}>{withdrawn || added ? "" : changeLabel(place, group)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </article>
  );
}
