import Link from "next/link";
import type { ReactNode } from "react";

import { BuiltAgo } from "@/components/BuiltAgo";
import { dayLabel } from "@/lib/freshness";
import styles from "./SourcesCohort.module.css";

/**
 * The four pages about the data, as one set (Milestone 71, owner 2026-12-14): one bar
 * naming all four, one name each, used for the bar, the page's heading and the footer's
 * link, so a page is never called three things (critique FR14, CH13). The bar replaces
 * each page's breadcrumb and the two-page tabs `/freshness` and `/changes` had.
 */
export const COHORT = [
  { href: "/data", key: "data", label: "How it’s built", title: "How the data is built" },
  { href: "/sources", key: "sources", label: "Sources", title: "Every source and its terms" },
  { href: "/freshness", key: "freshness", label: "How current", title: "How current each source is" },
  { href: "/changes", key: "changes", label: "Revisions", title: "Figures revised after publication" },
] as const;

export type CohortKey = (typeof COHORT)[number]["key"];

export function cohortTitle(key: CohortKey): string {
  return COHORT.find((page) => page.key === key)!.title;
}

/** The bar, the heading and the lead sentence every page in the set opens with. */
export function CohortHead({ current, lead, children }: { current: CohortKey; lead: ReactNode; children?: ReactNode }) {
  return (
    <header className={styles.head}>
      <nav className={styles.bar} aria-label="About the data">
        <ul>
          {COHORT.map((page) => (
            <li key={page.key}>
              <Link href={page.href} aria-current={page.key === current ? "page" : undefined}>
                {page.label}
              </Link>
            </li>
          ))}
        </ul>
      </nav>
      <h1 className={styles.title}>{cohortTitle(current)}</h1>
      <p className={styles.lead}>{lead}</p>
      {children}
    </header>
  );
}

/** When the page was built, at its foot: one line, the same on every page of the set. */
export function CohortBuilt({ at, version }: { at: string; version?: string }) {
  return (
    <p className={styles.built}>
      Built {dayLabel(at)}
      <BuiltAgo at={at} />
      {version && <> · site version {version}</>} · dates are UTC
    </p>
  );
}

/** The page's outer frame: the set's width and type. */
export function CohortPage({ children }: { children: ReactNode }) {
  return <div className={styles.page}>{children}</div>;
}
