"use client";

import Link from "next/link";
import { useEffect, useRef, useSyncExternalStore, type ReactNode } from "react";

import { MarkKey } from "@/components/FreshnessTimeline";
import type { SourceCoverage } from "@/lib/api";
import { coversState, type ShownStatus } from "@/lib/freshness";
import styles from "./SourcesCohort.module.css";

type State = "NJ" | "PA";
type Choice = { state: State | null; status: ShownStatus | null };
type Source = { status: ShownStatus; coverage: SourceCoverage };

/*
 * The freshness page's two filters live apart (Milestone 71): the status key under the
 * summary bar at the top, the state switch on the table's toolbar. They share one choice
 * through this small store, so either control, the address and the page agree.
 *
 * The page stays server-rendered and complete: the filter only hides rows, the groups left
 * empty and the timeline's marks, so with scripts off every source is still listed. The
 * choice is kept in the address (critique FR10), so a filtered view can be shared.
 */
const NONE: Choice = { state: null, status: null };
let choice: Choice = NONE;
const listeners = new Set<() => void>();
function choose(next: Partial<Choice>) {
  choice = { ...choice, ...next };
  for (const listener of listeners) listener();
}
function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}
function useChoice(): Choice {
  return useSyncExternalStore(subscribe, () => choice, () => NONE);
}
const shows = (c: Choice, s: { status: string; coverage: string }) =>
  (!c.status || s.status === c.status) && (!c.state || coversState(s.coverage as SourceCoverage, c.state));

/**
 * The page's answer first: how many sources are on their latest edition, as a figure and
 * as one bar split by status, with the key under it doubling as the status filter. It
 * follows the state chosen on the table's toolbar, so it always describes what is listed.
 */
export function StatusSummary({
  sources,
  statuses,
  exceptions,
}: {
  sources: Source[];
  statuses: { status: ShownStatus; label: string }[];
  /** The sources that need a look (a newer release waiting, or unreachable), by name. */
  exceptions: (Source & { id: string; name: string })[];
}) {
  const c = useChoice();
  const box = useRef<HTMLDivElement>(null);

  // Read the address once: ?state=PA&status=by_hand.
  useEffect(() => {
    const query = new URLSearchParams(window.location.search);
    const s = query.get("state")?.toUpperCase();
    const st = query.get("status");
    choose({
      state: s === "NJ" || s === "PA" ? s : null,
      status: st && statuses.some((x) => x.status === st) ? (st as ShownStatus) : null,
    });
    // Only on arrival: later changes come from the controls.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Apply the choice to the server-rendered table and timeline, and to the address. It
  // reads the store's current choice, which can be newer than this render's.
  useEffect(() => {
    const main = box.current?.closest("main");
    if (!main) return;
    const c = choice;
    for (const group of main.querySelectorAll<HTMLElement>("tbody[data-group]")) {
      let any = false;
      for (const row of group.querySelectorAll<HTMLTableRowElement>("tr[data-status]")) {
        const show = shows(c, { status: row.dataset.status ?? "", coverage: row.dataset.coverage ?? "" });
        row.hidden = !show;
        any ||= show;
      }
      group.hidden = !any;
    }
    for (const mark of main.querySelectorAll<SVGElement>("[data-mark]")) {
      mark.toggleAttribute("data-off", !shows(c, { status: mark.dataset.status ?? "", coverage: mark.dataset.coverage ?? "" }));
    }
    const url = new URL(window.location.href);
    if (c.state) url.searchParams.set("state", c.state);
    else url.searchParams.delete("state");
    if (c.status) url.searchParams.set("status", c.status);
    else url.searchParams.delete("status");
    if (url.href !== window.location.href) window.history.replaceState(window.history.state, "", url);
  }, [c]);

  const inState = sources.filter((s) => !c.state || coversState(s.coverage, c.state));
  const count = (status: ShownStatus) => inState.filter((s) => s.status === status).length;
  const flagged = exceptions.filter((s) => !c.state || coversState(s.coverage, c.state));
  const place = c.state === "NJ" ? " used for New Jersey" : c.state === "PA" ? " used for Pennsylvania" : "";

  return (
    <div ref={box} className={styles.summary}>
      <p className={styles.figure}>
        <b>{count("current")}</b> of {inState.length} sources{place} are on their latest edition
      </p>
      <div className={styles.statusBar} aria-hidden="true">
        {statuses.map(({ status }) =>
          count(status) > 0 ? (
            <span
              key={status}
              data-status={status}
              data-off={c.status && c.status !== status ? "" : undefined}
              style={{ flexGrow: count(status) }}
            />
          ) : null,
        )}
      </div>
      <div role="group" aria-label="Show only sources that are" className={styles.legend}>
        {statuses.map(({ status, label }) =>
          count(status) > 0 || c.status === status ? (
            <button
              key={status}
              type="button"
              aria-pressed={c.status === status}
              onClick={() => choose({ status: c.status === status ? null : status })}
            >
              <MarkKey status={status} /> {label} <span className={styles.count}>{count(status)}</span>
            </button>
          ) : null,
        )}
      </div>
      {flagged.length > 0 && (
        <p className={styles.exceptions}>
          {statuses
            .filter(({ status }) => flagged.some((s) => s.status === status))
            .map(({ status, label }) => (
              <span key={status} data-status={status}>
                <span className={styles.exceptionLabel}>{label}:</span>{" "}
                {flagged
                  .filter((s) => s.status === status)
                  .map((s, i) => (
                    <span key={s.id}>
                      {i > 0 && ", "}
                      <Link href={`#source-${s.id}`}>{s.name}</Link>
                    </span>
                  ))}
              </span>
            ))}
        </p>
      )}
    </div>
  );
}

const STATES: { state: State | null; label: string; name: string }[] = [
  { state: null, label: "All", name: "Both states" },
  { state: "NJ", label: "NJ", name: "Used for New Jersey" },
  { state: "PA", label: "PA", name: "Used for Pennsylvania" },
];

/**
 * The table's toolbar: which state's sources to list (a national source serves both,
 * Milestone 70), the split of the total by state, and, once filtered, how many remain.
 */
export function TableToolbar({ sources, split }: { sources: Source[]; split: ReactNode }) {
  const c = useChoice();
  const result = useRef<HTMLParagraphElement>(null);
  const shown = sources.filter((s) => shows(c, s)).length;
  return (
    <div className={styles.toolbar}>
      <div role="group" aria-label="State" className={styles.switch}>
        {STATES.map(({ state, label, name }) => (
          <button
            key={label}
            type="button"
            aria-pressed={c.state === state}
            title={name}
            onClick={() => choose({ state })}
          >
            {label}
          </button>
        ))}
      </div>
      <p className={styles.splitNote}>{split}</p>
      <p ref={result} tabIndex={-1} className={styles.result} aria-live="polite">
        {c.status || c.state ? (
          <>
            Showing {shown} of {sources.length} sources.{" "}
            <button
              type="button"
              className={styles.reset}
              onClick={() => {
                choose(NONE);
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
