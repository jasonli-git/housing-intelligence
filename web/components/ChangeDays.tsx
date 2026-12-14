import type { RevisionBatch, RevisionGroup } from "@/lib/api";
import { dayLabel } from "@/lib/freshness";
import styles from "./SourcesCohort.module.css";

/**
 * Figures that move by design: a period still under way filling in, or a snapshot
 * replaced by a newer one (a snapshot's "period" is the year it was taken, so its changes
 * always fall within it). The page folds them below each day's corrections.
 */
export const fillingIn = (group: RevisionGroup) => group.under_way;

/** Figures a refresh corrected: those whose period had ended. */
export function corrected(batch: RevisionBatch): number {
  return batch.groups.filter((group) => !fillingIn(group)).reduce((sum, group) => sum + group.figures, 0);
}

const short = (n: number) =>
  n >= 1e6 ? `${(n / 1e6).toFixed(1)}M` : n >= 1e4 ? `${Math.round(n / 1e3)}k` : n.toLocaleString("en-US");
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const monthDay = (day: string) => `${MONTHS[Number(day.slice(5, 7)) - 1]} ${Number(day.slice(8, 10))}`;

/**
 * The fewest refreshes that hold nine in ten corrections, when that is a few of many:
 * "Four refreshes hold 99% of them". Null when corrections are spread out.
 */
export function concentration(batches: RevisionBatch[]): { days: string[]; share: number } | null {
  const total = batches.reduce((sum, batch) => sum + corrected(batch), 0);
  if (total === 0) return null;
  const ranked = [...batches].sort((a, b) => corrected(b) - corrected(a));
  let held = 0;
  const days: string[] = [];
  for (const batch of ranked) {
    if (held / total >= 0.9) break;
    held += corrected(batch);
    days.push(batch.revised_on);
  }
  return days.length * 3 <= batches.length ? { days: days.sort(), share: held / total } : null;
}

/**
 * The ledger of refresh days (Milestone 71): one column per refresh that moved a published
 * figure, oldest on the left. The solid bar is what it corrected; the hollow one, what
 * filled in or came from a newer snapshot. Counts run from one to hundreds of thousands,
 * so heights are on a log scale, said under the picture and marked by its gridlines. Each
 * column links to its day below, which makes the picture the page's index (critique CH6).
 */
export function ChangeDays({ batches }: { batches: RevisionBatch[] }) {
  const days = [...batches].sort((a, b) => a.revised_on.localeCompare(b.revised_on));
  const max = Math.max(1, ...days.map((batch) => Math.max(corrected(batch), batch.figures - corrected(batch))));
  const scale = Math.log10(max + 1);
  const height = (n: number) => (n > 0 ? `${Math.max(3, (Math.log10(n + 1) / scale) * 100)}%` : "0");
  const grid = [10, 1_000, 100_000, 10_000_000].filter((n) => n <= max);

  return (
    <figure className={styles.days}>
      <div className={styles.daysScroll} tabIndex={0} role="group" aria-label="Refreshes that revised published figures">
        <div className={styles.dayPlot}>
        <div className={styles.dayGrid} aria-hidden="true">
          {grid.map((n) => (
            <span key={n} style={{ bottom: height(n) }}>{short(n)}</span>
          ))}
        </div>
        <ol className={styles.dayCols}>
          {days.map((batch, i) => {
            const fixed = corrected(batch);
            const moved = batch.figures - fixed;
            const year = batch.revised_on.slice(0, 4);
            const newYear = i === 0 || days[i - 1].revised_on.slice(0, 4) !== year;
            return (
              <li key={batch.revised_on} className={styles.dayCol}>
                <a href={`#refresh-${batch.revised_on}`}>
                  <span className={styles.dayCount} aria-hidden="true">{short(fixed)}</span>
                  <span className={styles.dayBars} aria-hidden="true">
                    <span className={styles.daySolid} style={{ height: height(fixed) }} />
                    <span className={styles.dayHollow} style={{ height: height(moved) }} />
                  </span>
                  <span className={styles.dayDate} aria-hidden="true">
                    {monthDay(batch.revised_on)}
                    {newYear && <span>{year}</span>}
                  </span>
                  <span className="visually-hidden">
                    {dayLabel(batch.revised_on)}: {fixed.toLocaleString("en-US")} corrected,{" "}
                    {moved.toLocaleString("en-US")} filled in
                  </span>
                </a>
              </li>
            );
          })}
        </ol>
        </div>
      </div>
      <figcaption className={styles.caption}>
        <span className={styles.dayKey}>
          <span className={styles.daySolid} aria-hidden="true" /> corrected
        </span>
        <span className={styles.dayKey}>
          <span className={styles.dayHollow} aria-hidden="true" /> filled in or from a newer snapshot
        </span>
        <span>Heights on a log scale: each gridline is a hundred times the one below. Select a day to go to it.</span>
      </figcaption>
    </figure>
  );
}
