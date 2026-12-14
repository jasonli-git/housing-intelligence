"use client";

import { useEffect, useRef, useState } from "react";

import { MarkKey } from "@/components/FreshnessTimeline";
import type { SourceCoverage } from "@/lib/api";
import { coversState, type ShownStatus } from "@/lib/freshness";
import styles from "./SourcesCohort.module.css";

type State = "NJ" | "PA";
const STATES: { state: State; label: string }[] = [
  // "Used for": each counts every source that state's pages draw on, shared ones included,
  // so the two overlap; the split under the total counts each source once.
  { state: "NJ", label: "Used for New Jersey" },
  { state: "PA", label: "Used for Pennsylvania" },
];

/**
 * The freshness page's filters: by the state a reader cares about (a national source
 * serves both, Milestone 70) and by status. The page stays server-rendered and complete;
 * this only hides rows, the groups left empty and the timeline's marks, so with scripts
 * off every source is still listed. The choice is kept in the address (critique FR10), so
 * a filtered view can be shared or bookmarked, and a live line says how many remain.
 * Each status button carries its timeline mark, which makes it the picture's legend too.
 */
export function SourceFilter({
  sources,
  statuses,
}: {
  sources: { status: ShownStatus; coverage: SourceCoverage }[];
  statuses: { status: ShownStatus; label: string }[];
}) {
  const [status, setStatus] = useState<ShownStatus | null>(null);
  const [state, setState] = useState<State | null>(null);
  const box = useRef<HTMLDivElement>(null);
  const result = useRef<HTMLParagraphElement>(null);
  const shows = (s: { status: string; coverage: string }) =>
    (!status || s.status === status) && (!state || coversState(s.coverage as SourceCoverage, state));

  // Read the address once: ?state=PA&status=by_hand.
  useEffect(() => {
    const query = new URLSearchParams(window.location.search);
    const s = query.get("state")?.toUpperCase();
    if (s === "NJ" || s === "PA") setState(s);
    const st = query.get("status");
    if (st && statuses.some((x) => x.status === st)) setStatus(st as ShownStatus);
    // Only on arrival: later changes come from the buttons.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const main = box.current?.closest("main");
    if (!main) return;
    for (const group of main.querySelectorAll<HTMLElement>("tbody[data-group]")) {
      let any = false;
      for (const row of group.querySelectorAll<HTMLTableRowElement>("tr[data-status]")) {
        const show = shows({ status: row.dataset.status ?? "", coverage: row.dataset.coverage ?? "" });
        row.hidden = !show;
        any ||= show;
      }
      group.hidden = !any;
    }
    for (const mark of main.querySelectorAll<SVGElement>("[data-mark]")) {
      const show = shows({ status: mark.dataset.status ?? "", coverage: mark.dataset.coverage ?? "" });
      mark.toggleAttribute("data-off", !show);
    }
    const url = new URL(window.location.href);
    if (state) url.searchParams.set("state", state);
    else url.searchParams.delete("state");
    if (status) url.searchParams.set("status", status);
    else url.searchParams.delete("status");
    if (url.href !== window.location.href) window.history.replaceState(window.history.state, "", url);
  });

  const inState = sources.filter((s) => !state || coversState(s.coverage, state));
  const shown = sources.filter(shows).length;
  return (
    <div ref={box} className={styles.filters}>
      <div role="group" aria-labelledby="filter-state" className={styles.filterRow}>
        <span id="filter-state" className={styles.filterName}>State</span>
        {STATES.map(({ state: s, label }) => (
          <button key={s} type="button" aria-pressed={state === s} onClick={() => setState(state === s ? null : s)}>
            {label} <span className={styles.count}>{sources.filter((source) => coversState(source.coverage, s)).length}</span>
          </button>
        ))}
      </div>
      <div role="group" aria-labelledby="filter-status" className={styles.filterRow}>
        <span id="filter-status" className={styles.filterName}>Status</span>
        {statuses.map(({ status: s, label }) => {
          const count = inState.filter((source) => source.status === s).length;
          return count > 0 || status === s ? (
            <button key={s} type="button" aria-pressed={status === s} onClick={() => setStatus(status === s ? null : s)}>
              <MarkKey status={s} /> {label} <span className={styles.count}>{count}</span>
            </button>
          ) : null;
        })}
      </div>
      <p ref={result} tabIndex={-1} className={styles.result} aria-live="polite">
        {status || state ? (
          <>
            Showing {shown} of {sources.length} sources.{" "}
            <button
              type="button"
              className={styles.reset}
              onClick={() => {
                setStatus(null);
                setState(null);
                // The button leaves with the filter; keep the reader's place on the line.
                result.current?.focus();
              }}
            >
              Show all
            </button>
          </>
        ) : null /* the total stands above the filters; this line speaks only once filtered */}
      </p>
    </div>
  );
}
