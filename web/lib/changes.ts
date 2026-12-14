/**
 * The "what changed" page's wording (Milestone 27, `GET /revisions`).
 *
 * The API has already summarised: a refresh's revisions arrive per metric, with counts
 * and the three places that moved most. What is left here is saying it plainly — one
 * sentence per metric, and each example as "was → now". Every change is relative to the
 * earlier value, the one rule that means the same thing for a price, a rent and a rate.
 */

import type { RevisedPlace, RevisionGroup } from "@/lib/api";
import { formatMetric, SHARE_METRICS } from "@/lib/format";
import { marginLabel } from "@/lib/uncertainty";
import { displayName } from "@/lib/names";
import { periodLabel } from "@/lib/periods";

const count = (n: number) => n.toLocaleString("en-US");

/**
 * "Margate City, Atlantic County, NJ", "ZIP 15448, PA", "Somerset County, PA". The state
 * since Milestone 70: both states have a Somerset County, and a bare ZIP names neither.
 * A state's own row is its name alone.
 */
export function placeName(place: RevisedPlace, legal = false): string {
  const name =
    legal && place.name_lsad
      ? place.name_lsad
      : place.level === "census_division"
        ? `${place.name} division` // "Mountain" alone reads as a town (critique CH22)
        : place.level === "census_region"
          ? `${place.name} region`
          : place.level
            ? displayName({ name: place.name, level: place.level })
            : place.name;
  const within = place.county ? `${name}, ${place.county} County` : name;
  return place.state && place.level !== "state" ? `${within}, ${place.state}` : within;
}

/**
 * Each row's name, with the legal type added where two rows would otherwise read the same:
 * Hunterdon County has a Clinton town and a Clinton township (critique CH9).
 */
export function placeNames(places: RevisedPlace[]): string[] {
  const plain = places.map((place) => placeName(place));
  return places.map((place, i) =>
    plain.indexOf(plain[i]) !== plain.lastIndexOf(plain[i]) ? placeName(place, true) : plain[i],
  );
}

/**
 * A revised place's period: an annual figure as its year alone. Where the observation is
 * gone the API falls back to its start date, which read "Jan 2020" on a yearly series
 * (critique CH16).
 */
export function revisedPeriod(place: RevisedPlace, group: Pick<RevisionGroup, "frequency" | "metric_id">): string {
  return group.frequency === "annual" ? place.period_end.slice(0, 4) : periodLabel(place.period_end, group.metric_id);
}

/**
 * Whether a metric's revisions are told in percentage points: a rate or a share, whose
 * change relative to a figure near zero is meaningless — 0.0% → 0.3% once read
 * "+1933112.6%" (Milestone 70).
 */
export function inPoints(group: Pick<RevisionGroup, "unit" | "metric_id">): boolean {
  return group.unit === "percent" || (group.unit === "ratio" && SHARE_METRICS.has(group.metric_id));
}

/**
 * A difference as points, to the hundredth like the values beside it: "0.30 pts",
 * "0.01 pts"; "less than 0.01 pts" below that. Ratio shares are fractions.
 */
function pointsLabel(difference: number, group: Pick<RevisionGroup, "unit">): string {
  const points = Math.abs(group.unit === "ratio" ? difference * 100 : difference);
  return points < 0.005 ? "less than 0.01 pts" : `${points.toFixed(2)} pts`;
}

/** The revised periods, as the site labels them elsewhere: "Jan 2000 – Jul 2026", "2019". */
export function periodSpan(group: RevisionGroup): string {
  const first = periodLabel(group.earliest_period, group.metric_id);
  const last = periodLabel(group.latest_period, group.metric_id);
  return first === last ? first : `${first} – ${last}`;
}

const NOUNS: Record<string, [string, string]> = {
  weekly: ["week", "weeks"],
  monthly: ["month", "months"],
  quarterly: ["quarter", "quarters"],
  annual: ["year", "years"],
};

/** "and 29 other months", for a place whose several periods moved; "" for one. */
export function otherPeriods(place: RevisedPlace, frequency: string | null): string {
  const others = place.periods - 1;
  if (others < 1) return "";
  const [one, many] = NOUNS[frequency ?? ""] ?? ["period", "periods"];
  return `and ${count(others)} other ${others === 1 ? one : many}`;
}

const percent = (n: number) =>
  n.toLocaleString("en-US", { minimumFractionDigits: 1, maximumFractionDigits: 1 });

/** A relative change as a reader says it: "1.1%", "1,350.0%", or "less than 0.1%". */
export function sizeLabel(fraction: number): string {
  const pct = Math.abs(fraction) * 100;
  return pct < 0.1 ? "less than 0.1%" : `${percent(pct)}%`;
}

function direction(group: RevisionGroup): string {
  const { figures, rose, fell } = group;
  if (figures === 1) return rose ? "revised up" : fell ? "revised down" : "revised";
  if (rose && fell) {
    return fell >= rose
      ? `${count(fell)} revised down and ${count(rose)} up`
      : `${count(rose)} revised up and ${count(fell)} down`;
  }
  if (fell) return fell === figures ? "all revised down" : `${count(fell)} revised down`;
  if (rose) return rose === figures ? "all revised up" : `${count(rose)} revised up`;
  return "revised";
}

/**
 * One sentence for a metric's revisions in a refresh: "294,469 figures across 955 places,
 * Jan 2000 – Jul 2026: 271,525 revised down and 22,944 up, typically by 1.1%."
 */
export function summaryLine(group: RevisionGroup): string {
  const figures = group.figures === 1 ? "1 figure" : `${count(group.figures)} figures`;
  const places = group.places === 1 ? "1 place" : `${count(group.places)} places`;
  const typical =
    group.figures <= 1
      ? ""
      : inPoints(group)
        ? group.median_difference != null ? `, typically by ${pointsLabel(group.median_difference, group)}` : ""
        : group.median_change !== null ? `, typically by ${sizeLabel(group.median_change)}` : "";
  return `${figures} across ${places}, ${periodSpan(group)}: ${direction(group)}${typical}.`;
}

/**
 * A revised value as the site shows it, except rates, which get two decimals: a monthly
 * mortgage-rate average moves by hundredths as each week's reading arrives, and
 * "6.8% → 6.9%" would overstate a move from 6.81 to 6.86.
 */
export function revisedValue(
  value: number | null,
  group: RevisionGroup,
  margin: number | null = null,
): string {
  if (value === null) return "—";
  // Shares to two decimals too, so a revised value never reads the same before and after.
  const shown =
    group.unit === "percent"
      ? `${value.toFixed(2)}%`
      : inPoints(group)
        ? `${(value * 100).toFixed(2)}%`
        : formatMetric(value, group.unit, group.metric_id);
  // A survey figure's margin beside it, as everywhere else on the site (#350). A
  // revision recorded before 2026-10-08 kept no margin; the page says so once.
  if (margin === null) return shown;
  const label = marginLabel(value, margin, group.unit, group.metric_id);
  return label ? `${shown} ${label}` : shown;
}

/**
 * The same, as the value and its margin apart, so a table can set the margin on its own
 * line: side by side they pushed Now and Change off a phone's screen (critique CH5).
 */
export function revisedParts(
  value: number | null,
  group: RevisionGroup,
  margin: number | null = null,
): { value: string; margin: string | null } {
  if (value === null) return { value: "—", margin: null };
  const shown = revisedValue(value, group);
  const label = margin === null ? null : marginLabel(value, margin, group.unit, group.metric_id);
  return { value: shown, margin: label || null };
}

/**
 * The change: in points for a share or rate ("+0.3 pts"), else relative to the earlier
 * value ("+6.5%", "-46.0%"); "—" where there is none.
 */
export function changeLabel(place: RevisedPlace, group: Pick<RevisionGroup, "unit" | "metric_id">): string {
  if (inPoints(group)) {
    if (place.difference == null) return "—";
    const label = pointsLabel(place.difference, group);
    // No sign on a move too small to show: "+less than 0.01 pts" read oddly.
    return label.startsWith("less") ? label : `${place.difference >= 0 ? "+" : "−"}${label}`;
  }
  if (place.change === null) return "—";
  const pct = place.change * 100;
  // A true minus sign, the width of the plus (critique CH21).
  return `${pct >= 0 ? "+" : "−"}${percent(Math.abs(pct))}%`;
}
