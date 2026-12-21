import type { Metadata } from "next";
import { Fragment } from "react";

import { Masthead } from "@/components/Masthead";
import {
  CohortBuilt,
  CohortHead,
  CohortPage,
  cohortTitle,
} from "@/components/SourcesCohort";
import styles from "@/components/SourcesCohort.module.css";
import { TermsIndex, TermsMark } from "@/components/TermsIndex";
import { api } from "@/lib/api";
import { dayLabel } from "@/lib/freshness";
import { pageMetadata } from "@/lib/meta";
import { publicSources } from "@/lib/publicSources";
import {
  byInstitution,
  indexName,
  publisherSlug,
  TERMS,
  termsClass,
} from "@/lib/sources";

export const metadata: Metadata = pageMetadata({
  title: `${cohortTitle("sources")} — Housing`,
  description:
    "Every source behind the site's figures: who publishes it, the terms it sets, and the notice each requires.",
  path: "/sources",
});

/** A notice with any address in it made a link: FRED's requires a link to its terms. */
function linked(notice: string) {
  return notice.split(/(https:\/\/\S+)/).map((part, index) =>
    part.startsWith("https://") ? (
      <a key={index} href={part} rel="noreferrer noopener" target="_blank">
        {part.replace(/^https:\/\//, "")}
      </a>
    ) : (
      part
    ),
  );
}

/**
 * The notices every one of a publisher's sources carries, said once under its name, as its
 * shared licence is (Zillow's three indexes ask for the same line); null when they differ.
 */
function sharedNotices(sources: { notices?: string[] }[]): string[] | null {
  const first = sources[0]?.notices ?? [];
  if (sources.length < 2 || first.length === 0) return null;
  return sources.every((s) => (s.notices ?? []).join("\n") === first.join("\n"))
    ? first
    : null;
}

/**
 * Every source's terms and required notice, in full (2026-10-19, ARCHITECTURE #386;
 * rebuilt in Milestone 71 as one page of the set about the data). The footer keeps on
 * every page only what must be there and links here for the rest. It opens on the
 * publishers as an index, each source a mark shaped by its terms; the list below gives
 * each source's terms, the day we read them, and its notice. How current each is belongs
 * to /freshness, linked from every source rather than repeated. Rendered from
 * `GET /sources`, as the footer is.
 */
export default async function SourcesPage() {
  const external = publicSources((await api.sources()) ?? []);
  const institutions = byInstitution(external).sort((a, b) =>
    indexName(a.publisher).localeCompare(indexName(b.publisher), "en"),
  );
  const builtAt = new Date().toISOString();

  return (
    <>
      <Masthead />
      <main id="main-content" tabIndex={-1} className="shell">
        <CohortPage>
          <CohortHead
            current="sources"
            lead={
              <>
                Every figure on this site comes from one of these{" "}
                {external.length} sources, from {institutions.length}{" "}
                publishers. Each is listed with the terms it sets and, where it
                asks for one, its notice in full.
              </>
            }
          />

          <TermsIndex
            terms={TERMS}
            publishers={institutions.map((institution) => ({
              slug: publisherSlug(institution.publisher),
              name: indexName(institution.publisher),
              sources: institution.sources.map((source) => ({
                id: source.source_id,
                terms: termsClass(source),
              })),
            }))}
          />

          <details className={styles.explainer}>
            <summary>What the terms mean</summary>
            <dl>
              {TERMS.map(({ cls, label, means }) => (
                <div key={cls} style={{ display: "contents" }}>
                  <dt>{label}</dt>
                  <dd>{means}</dd>
                </div>
              ))}
              <dt>Read</dt>
              <dd>The day we last read the publisher&rsquo;s terms in full.</dd>
            </dl>
          </details>

          {institutions.map((institution) => {
            const shared = sharedNotices(institution.sources);
            return (
              <section
                key={institution.publisher}
                id={publisherSlug(institution.publisher)}
                tabIndex={-1}
                className={styles.publisher}
                data-publisher=""
                aria-label={institution.publisher}
              >
                <h2>{institution.publisher}</h2>
                {institution.license && (
                  <p className={styles.publisherLicence} data-terms="off">
                    {institution.license}
                  </p>
                )}
                {shared?.map((notice) => (
                  <blockquote className={styles.notice} key={notice} data-terms="off">
                    {linked(notice)}
                  </blockquote>
                ))}
                <ul className={styles.sourceList}>
                  {institution.sources.map((source) => {
                    const terms = termsClass(source);
                    return (
                      <li
                        key={source.source_id}
                        id={`source-${source.source_id}`}
                        data-source-terms={terms}
                      >
                        <p className={styles.sourceName}>
                          <a
                            href={source.homepage}
                            rel="noreferrer noopener"
                            target="_blank"
                          >
                            {source.name} <span aria-hidden="true">↗</span>
                          </a>
                          <span className={styles.termsTag}>
                            <TermsMark terms={terms} />
                            {TERMS.find((t) => t.cls === terms)!.label}
                          </span>
                        </p>
                        <p className={styles.sourceMeta}>
                          {[
                            source.cadence
                              ? source.cadence[0].toUpperCase() +
                                source.cadence.slice(1)
                              : null,
                            source.originators?.length
                              ? `series owned by ${source.originators.join(" and ")}`
                              : null,
                            !institution.license ? source.license : null,
                            source.terms_url ? (
                              <>
                                <a
                                  href={source.terms_url}
                                  rel="noreferrer noopener"
                                  target="_blank"
                                >
                                  Terms
                                </a>
                                {source.terms_checked && (
                                  <> read {dayLabel(source.terms_checked)}</>
                                )}
                              </>
                            ) : null,
                            <a href={`/freshness#source-${source.source_id}`}>
                              How current
                            </a>,
                          ]
                            .filter(Boolean)
                            .map((part, i) => (
                              <Fragment key={i}>
                                {i > 0 && " · "}
                                {part}
                              </Fragment>
                            ))}
                        </p>
                        {!shared &&
                          source.notices?.map((notice) => (
                            <blockquote className={styles.notice} key={notice} data-terms="off">
                              {linked(notice)}
                            </blockquote>
                          ))}
                      </li>
                    );
                  })}
                </ul>
              </section>
            );
          })}

          <CohortBuilt at={builtAt} />
        </CohortPage>
      </main>
    </>
  );
}
