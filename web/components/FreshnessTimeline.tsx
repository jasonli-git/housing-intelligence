import type { SourceFreshness } from "@/lib/api";
import { dayLabel, shownStatus, STATUS_COPY, throughLabel, type ShownStatus } from "@/lib/freshness";
import styles from "./SourcesCohort.module.css";

/**
 * `/freshness`'s lead picture (Milestone 71): every source as one mark on a time axis, at
 * the end of the period its figures describe, beside a rule for the day the page was
 * built. How old the site's evidence is shows at a glance, which "Latest edition" in a
 * table cannot: a 2023 survey and last month's sales can both be the newest there is.
 *
 * Marks are stacked by quarter so none hides another. Status is the mark's shape and its
 * word in the legend, never colour alone. The picture is a summary for the eye; the table
 * under it is the record, so the marks are links a mouse can follow to a row but are kept
 * out of the tab order (critique FR24) and the drawing is described in one sentence.
 * Snapshots (a map or register as it stood) and files with no period are left off, and
 * the line under the picture says how many.
 */

const W = 960;
const STEP = 14;
const R = 5;
const AXIS = 28;

export const SHAPE_ORDER: ShownStatus[] = ["current", "pending", "unreachable", "by_hand", "not_tracked"];

/** One mark, centred on (x, y), drawn by status. */
export function Mark({ status, x = 0, y = 0 }: { status: ShownStatus; x?: number; y?: number }) {
  switch (status) {
    case "current":
      return <circle cx={x} cy={y} r={R} className={styles.solid} />;
    case "pending":
      return <rect x={x - R} y={y - R} width={R * 2} height={R * 2} className={styles.solid} />;
    case "unreachable":
      return <path d={`M${x - R} ${y - R}L${x + R} ${y + R}M${x + R} ${y - R}L${x - R} ${y + R}`} className={styles.stroke} />;
    case "by_hand":
      return <rect x={x - R + 0.75} y={y - R + 0.75} width={R * 2 - 1.5} height={R * 2 - 1.5} className={styles.hollow} />;
    default:
      return <circle cx={x} cy={y} r={R - 0.75} className={styles.hollow} />;
  }
}

/** The legend's own small drawing of a mark. */
export function MarkKey({ status }: { status: ShownStatus }) {
  return (
    <svg width="12" height="12" viewBox="-6 -6 12 12" aria-hidden="true" className={styles.key} data-status={status}>
      <Mark status={status} />
    </svg>
  );
}

const quarter = (iso: string) => Number(iso.slice(0, 4)) * 4 + Math.floor((Number(iso.slice(5, 7)) - 1) / 3);

export function FreshnessTimeline({ sources, builtAt }: { sources: SourceFreshness[]; builtAt: string }) {
  const dated = sources
    .filter((s) => !s.snapshot && s.period_observed_end)
    .sort((a, b) => a.period_observed_end!.localeCompare(b.period_observed_end!) || a.name.localeCompare(b.name));
  if (dated.length === 0) return null;

  const first = Number(dated[0].period_observed_end!.slice(0, 4));
  const last = Math.max(Number(dated.at(-1)!.period_observed_end!.slice(0, 4)), Number(builtAt.slice(0, 4)));
  const years = Array.from({ length: last - first + 1 }, (_, i) => first + i);
  const span = years.length * 4;
  const x = (iso: string) => ((quarter(iso) - first * 4 + 0.5) / span) * W;

  const stacks = new Map<number, number>();
  const marks = dated.map((source) => {
    const q = quarter(source.period_observed_end!);
    const level = stacks.get(q) ?? 0;
    stacks.set(q, level + 1);
    return { source, x: x(source.period_observed_end!), level };
  });
  const tallest = Math.max(...stacks.values());
  const H = tallest * STEP + AXIS + 12;
  const base = H - AXIS;
  const builtX = (() => {
    const [y, m, d] = [Number(builtAt.slice(0, 4)), Number(builtAt.slice(5, 7)), Number(builtAt.slice(8, 10))];
    return (((y - first) * 12 + (m - 1) + d / 31) / (years.length * 12)) * W;
  })();

  const middle = dated[Math.floor(dated.length / 2)];
  const oldest = dated[0];
  const left = sources.length - dated.length;

  return (
    <figure className={styles.timeline}>
      {/* On a phone the axis keeps a readable size and scrolls sideways, opening on the
          recent end (`row-reverse`), where most marks are. */}
      {/* The drawing is hidden from assistive technology and described on its scroll box:
          an image may not hold links, even ones kept out of the tab order (axe
          nested-interactive, which stopped the 2026-12-20 deploy). */}
      <div
        className={styles.timelineScroll}
        tabIndex={0}
        role="group"
        aria-label={`Timeline of sources: ${dated.length} sources placed by the last month their figures describe, from ${first} to ${last}. The table below lists each.`}
      >
      <svg viewBox={`0 0 ${W} ${H}`} aria-hidden="true" focusable="false">
        {years.map((year, i) => (
          <g key={year} className={styles.axis}>
            <line x1={(i / years.length) * W} x2={(i / years.length) * W} y1={8} y2={base + 6} />
            <text x={(i / years.length) * W + 6} y={H - 8}>{year}</text>
          </g>
        ))}
        <line x1={0} x2={W} y1={base + 6} y2={base + 6} className={styles.baseline} />
        <g className={styles.today}>
          <line x1={builtX} x2={builtX} y1={0} y2={base + 6} />
          {/* Right of its rule, unless that would run off the end of the axis. */}
          {builtX > W - 170
            ? <text x={builtX - 6} y={12} textAnchor="end">built {dayLabel(builtAt)}</text>
            : <text x={builtX + 6} y={12}>built {dayLabel(builtAt)}</text>}
        </g>
        {marks.map(({ source, x: mx, level }) => {
          const status = shownStatus(source);
          return (
            <a
              key={source.source_id}
              href={`#source-${source.source_id}`}
              tabIndex={-1}
              data-mark
              data-status={status}
              data-coverage={source.coverage}
            >
              <title>{`${source.name}: up to ${throughLabel(source.period_observed_end)} · ${STATUS_COPY[status].label}`}</title>
              <Mark status={status} x={mx} y={base - level * STEP - STEP / 2} />
            </a>
          );
        })}
      </svg>
      </div>
      <figcaption className={styles.caption}>
        Half the sources describe {throughLabel(middle.period_observed_end)} or later; the oldest,{" "}
        {oldest.name}, describes {throughLabel(oldest.period_observed_end)}.
        {left > 0 && <> {left} more are snapshots or reference files with no period, listed in the table only.</>}
      </figcaption>
    </figure>
  );
}
