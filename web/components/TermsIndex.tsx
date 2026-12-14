"use client";

import { useEffect, useRef, useState } from "react";

import type { TermsClass } from "@/lib/sources";
import styles from "./SourcesCohort.module.css";

type Publisher = {
  slug: string;
  name: string;
  sources: { id: string; terms: TermsClass }[];
};
type Terms = { cls: TermsClass; label: string; limits: boolean };

/** One source's terms as a small mark: shape and fill, never colour alone. */
export function TermsMark({ terms }: { terms: TermsClass }) {
  return (
    <i className={styles.termsMark} data-terms={terms} aria-hidden="true" />
  );
}

/**
 * /sources' lead (Milestone 71): every publisher as a cell, its sources as marks shaped by
 * their terms, so who supplies the most and where the conditions sit read at a glance. The
 * key above it is the filter, kept in the address (?terms=non_commercial); it dims marks
 * here and hides the sources and publishers below that do not match. Server-rendered and
 * complete, so with scripts off every source is still listed.
 */
export function TermsIndex({
  publishers,
  terms,
}: {
  publishers: Publisher[];
  terms: Terms[];
}) {
  const [chosen, setChosen] = useState<TermsClass | null>(null);
  const box = useRef<HTMLDivElement>(null);
  const result = useRef<HTMLParagraphElement>(null);
  const all = publishers.flatMap((p) => p.sources);
  const count = (cls: TermsClass) => all.filter((s) => s.terms === cls).length;
  const limited = all.filter((s) =>
    terms.some((t) => t.limits && t.cls === s.terms),
  ).length;

  useEffect(() => {
    const t = new URLSearchParams(window.location.search).get("terms");
    if (t && terms.some((x) => x.cls === t)) setChosen(t as TermsClass);
    // Only on arrival: later changes come from the key.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const main = box.current?.closest("main");
    if (!main) return;
    for (const mark of main.querySelectorAll<HTMLElement>(
      "[data-index] [data-terms]",
    )) {
      mark.toggleAttribute(
        "data-off",
        chosen !== null && mark.dataset.terms !== chosen,
      );
    }
    for (const cell of main.querySelectorAll<HTMLElement>("[data-index] li")) {
      cell.toggleAttribute(
        "data-off",
        chosen !== null && !cell.querySelector(`[data-terms="${chosen}"]`),
      );
    }
    for (const section of main.querySelectorAll<HTMLElement>(
      "section[data-publisher]",
    )) {
      let any = false;
      for (const row of section.querySelectorAll<HTMLElement>(
        "li[data-source-terms]",
      )) {
        const show = chosen === null || row.dataset.sourceTerms === chosen;
        row.hidden = !show;
        any ||= show;
      }
      section.hidden = !any;
    }
    const url = new URL(window.location.href);
    if (chosen) url.searchParams.set("terms", chosen);
    else url.searchParams.delete("terms");
    if (url.href !== window.location.href)
      window.history.replaceState(window.history.state, "", url);
  }, [chosen]);

  const shown = chosen ? count(chosen) : all.length;
  return (
    <div ref={box} className={styles.summary}>
      <p className={styles.figure}>
        <b>{limited}</b> of {all.length} sources limit how their figures may be
        used
      </p>
      <div
        className={styles.legend}
        role="group"
        aria-label="Show sources by their terms"
      >
        {terms.map(({ cls, label }) =>
          count(cls) > 0 ? (
            <button
              key={cls}
              type="button"
              aria-pressed={chosen === cls}
              onClick={() => setChosen(chosen === cls ? null : cls)}
            >
              <TermsMark terms={cls} />
              {label} <span className={styles.legendCount}>{count(cls)}</span>
            </button>
          ) : null,
        )}
      </div>
      <nav aria-label="Publishers">
        <ul className={styles.termsIndex} data-index="">
          {publishers.map((p) => (
            <li key={p.slug}>
              <a
                href={`#${p.slug}`}
                onClick={(event) => {
                  // A publisher the filter has hidden: show everything, then go to it.
                  if (!event.currentTarget.closest("[data-off]")) return;
                  event.preventDefault();
                  setChosen(null);
                  requestAnimationFrame(() =>
                    requestAnimationFrame(() => {
                      window.location.hash = p.slug;
                    }),
                  );
                }}
              >
                <span className={styles.indexName}>{p.name}</span>
                <span className={styles.indexMarks}>
                  {p.sources.map((s) => (
                    <i
                      key={s.id}
                      className={styles.termsMark}
                      data-terms={s.terms}
                      aria-hidden="true"
                    />
                  ))}
                </span>
                <span className={styles.indexCount}>{p.sources.length}</span>
              </a>
            </li>
          ))}
        </ul>
      </nav>
      <p
        ref={result}
        tabIndex={-1}
        className={styles.indexResult}
        aria-live="polite"
      >
        {chosen ? (
          <>
            Showing {shown} of {all.length} sources.{" "}
            <button
              type="button"
              className={styles.reset}
              onClick={() => {
                setChosen(null);
                // The button leaves with the filter; keep the reader's place on the line.
                result.current?.focus();
              }}
            >
              Show all
            </button>
          </>
        ) : null}
      </p>
    </div>
  );
}
