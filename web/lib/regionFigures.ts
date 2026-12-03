import { monthLabel, quarterLabel } from "./nationalScoreboard";

/**
 * What the home page's region map says about each of the Census Bureau's four regions
 * (Milestone 67, ARCHITECTURE #539): how fast prices of the same homes are moving in each
 * of its divisions (FHFA), and its new homes, built and sold, and what they sell for
 * (Census Bureau, via FRED). Each figure is its latest reading against the same month or
 * quarter a year earlier, the way the US market block below it reads its own.
 *
 * Built on the server from the warehouse's census-region and census-division regions; the
 * map's client component only shows what this returns.
 */

export type Reading = { value: number; period_start: string };
export type Source = { name: string; href: string };
export type RegionFigure = { id: string; label: string; value: string; change: string | null; period: string; source: Source };
export type DivisionPrice = { name: string; change: string; period: string };
export type RegionPanel = {
  name: string;
  /** Each division's price change, the fastest first. */
  prices: DivisionPrice[];
  figures: RegionFigure[];
  /** The region's share of the new homes the country sold, over the latest three months. */
  salesShare: number | null;
};

export type RegionSeries = {
  name: string;
  /** FRED's suffix for the region's series: NE, MW, S, W. */
  fred: string;
  divisions: { name: string; hpi: readonly Reading[] }[];
  starts: readonly Reading[];
  sales: readonly Reading[];
  price: readonly Reading[];
};

const FRED = (series: string) => `https://fred.stlouisfed.org/series/${series}`;
const FHFA: Source = { name: "FHFA", href: "https://www.fhfa.gov/data/hpi/datasets?tab=monthly-data" };

function ordered(readings: readonly Reading[]): Reading[] {
  return readings.filter((r) => Number.isFinite(r.value)).sort((a, b) => a.period_start.localeCompare(b.period_start));
}

/** The latest reading and the one exactly a year before it, or null without both. */
export function overYear(readings: readonly Reading[]): { now: Reading; then: Reading } | null {
  const rows = ordered(readings), now = rows.at(-1);
  if (!now) return null;
  const target = `${Number(now.period_start.slice(0, 4)) - 1}${now.period_start.slice(4)}`;
  const then = rows.find((r) => r.period_start === target);
  return then ? { now, then } : null;
}

/** "+4.2%", "−1.3%", with a true minus sign; "0.0%" for no change. */
export function signedPercent(now: number, then: number): string {
  const pct = (now / then - 1) * 100;
  // A change that rounds to nothing carries no sign: "0.0%", never "−0.0%".
  if (Math.abs(pct) < 0.05) return "0.0%";
  return `${pct > 0 ? "+" : "−"}${Math.abs(pct).toFixed(1)}%`;
}

const dollars = (n: number) => `$${Math.round(n).toLocaleString("en-US")}`;

/**
 * Each month as the mean of it and the two before it. A region's monthly new-home counts
 * are small samples: the Northeast's sales fell 63% from one October to the next while
 * the three months to October fell far less. The panel reads the three-month average,
 * and says so, the way the Census Bureau itself warns against reading one month.
 */
export function threeMonthMean(readings: readonly Reading[]): Reading[] {
  const rows = ordered(readings);
  return rows.flatMap((r, i) => {
    if (i < 2) return [];
    const window = rows.slice(i - 2, i + 1);
    // Only three consecutive months make an average: a gap in the series makes none.
    const months = window.map((w) => Number(w.period_start.slice(0, 4)) * 12 + Number(w.period_start.slice(5, 7)));
    if (months[2] - months[0] !== 2) return [];
    return [{ period_start: r.period_start, value: window.reduce((sum, w) => sum + w.value, 0) / 3 }];
  });
}

/** The states in each Census division, so a division's name says where it is (critique 2026-12-03). */
export const DIVISION_STATES: Record<string, string> = {
  "New England": "CT, ME, MA, NH, RI, VT",
  "Middle Atlantic": "NJ, NY, PA",
  "East North Central": "IL, IN, MI, OH, WI",
  "West North Central": "IA, KS, MN, MO, NE, ND, SD",
  "South Atlantic": "DE, DC, FL, GA, MD, NC, SC, VA, WV",
  "East South Central": "AL, KY, MS, TN",
  "West South Central": "AR, LA, OK, TX",
  "Mountain": "AZ, CO, ID, MT, NV, NM, UT, WY",
  "Pacific": "AK, CA, HI, OR, WA",
};

/** 21,400 → "21,000 a year": a yearly pace in words rather than "21K/yr". */
const perYear = (n: number) => `${(n >= 10_000 ? Math.round(n / 1_000) * 1_000 : Math.round(n / 100) * 100).toLocaleString("en-US")} a year`;
const MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

/** One region's panel. `nationSales` gives the region's share of the country's sales. */
export function regionPanel(series: RegionSeries, nationSales: readonly Reading[] = []): RegionPanel {
  const prices = series.divisions.flatMap((d) => {
    const pair = overYear(d.hpi);
    return pair ? [{ name: d.name, change: signedPercent(pair.now.value, pair.then.value), period: monthLabel(pair.now.period_start), pct: pair.now.value / pair.then.value }] : [];
  }).sort((a, b) => b.pct - a.pct).map(({ name, change, period }) => ({ name, change, period }));

  const figures: RegionFigure[] = [];
  const add = (id: string, label: string, readings: readonly Reading[], show: (n: number) => string, period: (d: string) => string, series: string) => {
    const rows = ordered(readings), now = rows.at(-1);
    if (!now) return;
    const pair = overYear(rows);
    figures.push({ id, label, value: show(now.value), change: pair ? signedPercent(pair.now.value, pair.then.value) : null, period: period(now.period_start), source: { name: "Census", href: FRED(series) } });
  };
  add("price", "Newly built homes, median price", series.price, dollars, quarterLabel, `MSP${series.fred}`);
  // "Averaged over Aug–Oct 2026": the three months the figure is the mean of.
  const threeMonths = (d: string) => { const m = Number(d.slice(5, 7)) - 1; return `Averaged over ${MONTH_NAMES[(m + 10) % 12]}–${monthLabel(d)}`; };
  add("sales", "New homes sold", threeMonthMean(series.sales), perYear, threeMonths, `HSN1F${series.fred}`);
  add("starts", "New homes started", threeMonthMean(series.starts), perYear, threeMonths, `HOUST${series.fred}`);

  // The share of the country's sales, over the same three months.
  const sold = threeMonthMean(series.sales).at(-1);
  const all = sold && threeMonthMean(nationSales).find((r) => r.period_start === sold.period_start);
  return { name: series.name, prices, figures, salesShare: sold && all && all.value > 0 ? sold.value / all.value : null };
}

export { FHFA as DIVISION_PRICE_SOURCE };
