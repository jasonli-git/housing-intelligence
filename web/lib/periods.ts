/**
 * A period in the terms its source publishes in.
 *
 * Dates arrive from the API as ISO strings, and four conventions cover every source
 * loaded: HUD's Fair Market Rents run by federal fiscal year (a window ending
 * 2026-09-30 is FY2026), FHFA's indexes by calendar quarter, an annual series ends on 31
 * December and is named by its year, and a monthly series — Zillow's indexes — by
 * month, December included: read by its date alone, Zillow's 2018-12-31 reading, where
 * "Since 2019" starts, showed as "2018". A period is a label, so nothing here does date arithmetic or builds a `Date`,
 * which would shift a 31 December into the next year in any timezone east of UTC.
 */

const MONTHS = [
  "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
];

// Series read month by month, whose December reading is a month like any other. Named by
// metric rather than by `frequency` in config/metrics.yml, which says how a source
// publishes: building permits are published monthly but loaded as yearly totals.
const MONTHLY_PREFIXES = ["zhvi_", "zori_", "unemployment_"];

// Series read week by week, whose reading is a day: Freddie Mac's weekly benchmark is
// "Sep 17, 2026", and "Sep 2026" would claim the month (Milestone 26).
const WEEKLY_METRICS = new Set(["mortgage_rate_30y_weekly"]);

/** One endpoint of a period, e.g. "2023", "Jul 2026", "FY2026", "Q2 2026", "Sep 17, 2026". */
export function periodLabel(date: string, metricId?: string): string {
  const year = date.slice(0, 4);
  const month = Number(date.slice(5, 7));
  if (metricId && WEEKLY_METRICS.has(metricId)) {
    return `${MONTHS[month - 1]} ${Number(date.slice(8, 10))}, ${year}`;
  }
  if (metricId?.startsWith("hud_fmr") || metricId?.startsWith("hud_safmr")) return `FY${year}`;
  if (metricId === "fhfa_hpi_us_monthly" || metricId === "fhfa_hpi_division_monthly") return `${MONTHS[month - 1]} ${year}`;
  if (metricId?.startsWith("fhfa_")) return `Q${Math.ceil(month / 3)} ${year}`;
  const monthly = MONTHLY_PREFIXES.some((prefix) => metricId?.startsWith(prefix));
  if (date.slice(5, 10) === "12-31" && !monthly) return year;
  return `${MONTHS[month - 1]} ${year}`;
}

/**
 * One endpoint at month precision, always: "Jun 2026", "Dec 2025".
 *
 * `periodLabel` shortens a 31 December date to its year alone, which is right for an
 * annual figure and wrong for one end of a span — "Jan 2023 to 2025" reads as though the
 * two ends were measured differently. A window says both ends the same way.
 */
export function monthLabel(date: string): string {
  return `${MONTHS[Number(date.slice(5, 7)) - 1]} ${date.slice(0, 4)}`;
}

/** A change window, e.g. "2019 → 2023" or "Jul 2021 → Jul 2026". */
export function windowLabel(start: string, end: string, metricId?: string): string {
  return `${periodLabel(start, metricId)} → ${periodLabel(end, metricId)}`;
}

/**
 * The survey years behind an ACS five-year estimate, e.g. "2019–2023".
 *
 * An estimate for "2023" pools five years of sample, so a reader who sees only the end
 * year takes it for a count on a date. The observation's own start and end say which.
 */
export function surveyYears(periodStart: string, periodEnd: string): string {
  return `${periodStart.slice(0, 4)}–${periodEnd.slice(0, 4)}`;
}
