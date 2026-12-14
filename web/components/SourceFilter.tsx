"use client";

import { useEffect, useRef, useState } from "react";

import type { FreshnessStatus, SourceCoverage } from "@/lib/api";
import { coversState } from "@/lib/freshness";

type State = "NJ" | "PA";
const STATES: { state: State; label: string }[] = [
  { state: "NJ", label: "New Jersey" },
  { state: "PA", label: "Pennsylvania" },
];

/**
 * The freshness page's filters: by status (2026-10-15) and, since the site covers two
 * states (Milestone 70), by the state a reader cares about — a national source serves
 * both. The table stays server-rendered and complete; this only hides rows, and the
 * groups left empty, so with scripts off every source is still listed. A live line says
 * how many remain, so a screen reader hears what pressing a filter did.
 */
export function SourceFilter({
  sources,
  statuses,
}: {
  sources: { status: FreshnessStatus; coverage: SourceCoverage }[];
  statuses: { status: FreshnessStatus; label: string }[];
}) {
  const [status, setStatus] = useState<FreshnessStatus | null>(null);
  const [state, setState] = useState<State | null>(null);
  const box = useRef<HTMLDivElement>(null);
  const result = useRef<HTMLParagraphElement>(null);
  const shows = (s: { status: string; coverage: string }) =>
    (!status || s.status === status) && (!state || coversState(s.coverage as SourceCoverage, state));

  useEffect(() => {
    const main = box.current?.closest("main");
    if (!main) return;
    if (status || state) main.dataset.filter = "on";
    else delete main.dataset.filter;
    for (const group of main.querySelectorAll<HTMLElement>(".fresh-cadence-group")) {
      let any = false;
      for (const row of group.querySelectorAll<HTMLTableRowElement>("tbody tr[data-status]")) {
        const show = shows({ status: row.dataset.status ?? "", coverage: row.dataset.coverage ?? "" });
        row.hidden = !show;
        any ||= show;
      }
      group.hidden = !any;
    }
  });

  const inState = sources.filter((s) => !state || coversState(s.coverage, state));
  const shown = sources.filter(shows).length;
  return (
    <div ref={box} className="source-filter">
      <p className="source-filter-label" id="filter-state">State</p>
      <ul className="data-tally" aria-labelledby="filter-state">
        {STATES.map(({ state: s, label }) => (
          <li key={s} data-state={s}>
            <button type="button" aria-pressed={state === s} onClick={() => setState(state === s ? null : s)}>
              <b>{sources.filter((source) => coversState(source.coverage, s)).length}</b> for {label}
            </button>
          </li>
        ))}
      </ul>
      <p className="source-filter-label" id="filter-status">Status</p>
      <ul className="data-tally" aria-labelledby="filter-status">
        {statuses.map(({ status: s, label }) => {
          const count = inState.filter((source) => source.status === s).length;
          return count > 0 || status === s ? (
            <li key={s} data-status={s}>
              <button type="button" aria-pressed={status === s} onClick={() => setStatus(status === s ? null : s)}>
                <b>{count}</b> {label}
              </button>
            </li>
          ) : null;
        })}
      </ul>
      <p ref={result} tabIndex={-1} className="meta source-filter-result" aria-live="polite">
        {status || state ? (
          <>
            Showing {shown} of {sources.length} sources.{" "}
            <button type="button" className="source-filter-reset" onClick={() => {
              setStatus(null);
              setState(null);
              // The button leaves with the filter; keep the reader's place on the line.
              result.current?.focus();
            }}>
              Show all
            </button>
          </>
        ) : (
          <>{sources.length} sources.</>
        )}
      </p>
    </div>
  );
}
