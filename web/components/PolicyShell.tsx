import {
  Children,
  isValidElement,
  type ReactElement,
  type ReactNode,
} from "react";

import { PolicyTocSpy } from "@/components/PolicyTocSpy";
import { CohortBar } from "@/components/SourcesCohort";
import styles from "@/components/SourcesCohort.module.css";
import { dayLabel } from "@/lib/freshness";

/**
 * The site's two policies as the prose variant of the set about the data (Milestone 71;
 * critique C2, C4, C6, C9, C11): the same bar, title and type, then the sections as
 * reading text beside a list of them that stays in view on a wide screen. One date, the
 * policy's own, under the title; no build date, which says nothing about the words.
 */
export const POLICIES = [
  { href: "/terms", key: "terms", label: "Terms of use" },
  { href: "/privacy", key: "privacy", label: "Privacy policy" },
] as const;

type PolicyKey = (typeof POLICIES)[number]["key"];

export function PolicyHead({
  current,
  updated,
}: {
  current: PolicyKey;
  updated: string;
}) {
  return (
    <header className={styles.head}>
      <CohortBar pages={POLICIES} current={current} label="Site policies" />
      <h1 className={styles.title}>
        {POLICIES.find((p) => p.key === current)!.label}
      </h1>
      <p className={styles.lead}>Updated {dayLabel(updated)}</p>
    </header>
  );
}

/**
 * One section of a policy. Its heading carries a link to itself on hover, so a part can be
 * cited; it is hidden from screen readers and the tab order, which reach the same address
 * from the list of sections, and so keeps the heading's name its title alone.
 */
export function PolicySection({
  id,
  title,
  children,
}: {
  id: string;
  title: string;
  children: ReactNode;
}) {
  return (
    <section
      id={id}
      aria-labelledby={`${id}-h`}
      className={styles.policySection}
    >
      <h2 id={`${id}-h`}>
        {title}
        <a
          className={styles.anchor}
          href={`#${id}`}
          aria-hidden="true"
          tabIndex={-1}
        >
          #
        </a>
      </h2>
      {children}
    </section>
  );
}

/** The sections, with the list of them drawn from the sections themselves. */
export function PolicyBody({ children }: { children: ReactNode }) {
  const sections = Children.toArray(children).filter(
    (child): child is ReactElement<{ id: string; title: string }> =>
      isValidElement(child) && child.type === PolicySection,
  );
  return (
    <div className={styles.policy}>
      <nav className={styles.policyToc} aria-label="On this page">
        <p>On this page</p>
        <ol>
          {sections.map(({ props }) => (
            <li key={props.id}>
              <a href={`#${props.id}`}>{props.title}</a>
            </li>
          ))}
        </ol>
        <PolicyTocSpy />
      </nav>
      <div className={styles.policyText}>{children}</div>
    </div>
  );
}

/** A link that leaves the site in a new tab, and says so (critique C10). */
export function Out({ href, children }: { href: string; children: ReactNode }) {
  return (
    <a href={href} rel="noreferrer noopener" target="_blank">
      {children}
      <span aria-hidden="true"> ↗</span>
      <span className="visually-hidden"> (opens in a new tab)</span>
    </a>
  );
}
