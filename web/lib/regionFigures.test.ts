import { describe, expect, it } from "vitest";

import { overYear, regionPanel, signedPercent, threeMonthMean } from "./regionFigures";

const r = (period_start: string, value: number) => ({ period_start, value });
/** Consecutive monthly readings from `start` ("2026-08"). */
const months = (start: string, values: number[]) => values.map((value, i) => {
  const at = Number(start.slice(0, 4)) * 12 + Number(start.slice(5, 7)) - 1 + i;
  return r(`${Math.floor(at / 12)}-${String((at % 12) + 1).padStart(2, "0")}-01`, value);
});

describe("overYear", () => {
  it("pairs the latest reading with the same period a year earlier", () => {
    expect(overYear([r("2025-08-01", 100), r("2026-07-01", 103), r("2026-08-01", 105)])).toEqual({ now: r("2026-08-01", 105), then: r("2025-08-01", 100) });
  });
  it("is null without a reading a year earlier", () => {
    expect(overYear([r("2026-07-01", 103), r("2026-08-01", 105)])).toBeNull();
    expect(overYear([])).toBeNull();
  });
});

describe("signedPercent", () => {
  it("writes a sign, one decimal and a true minus", () => {
    expect(signedPercent(105, 100)).toBe("+5.0%");
    expect(signedPercent(98.7, 100)).toBe("−1.3%");
    expect(signedPercent(531_900, 532_000)).toBe("0.0%");
  });
});

describe("regionPanel", () => {
  const panel = regionPanel({
    name: "Northeast",
    fred: "NE",
    divisions: [
      { name: "New England", hpi: [r("2025-08-01", 400), r("2026-08-01", 412)] },
      { name: "Middle Atlantic", hpi: [r("2025-08-01", 300), r("2026-08-01", 315)] },
      { name: "No history", hpi: [r("2026-08-01", 200)] },
    ],
    starts: months("2025-08", [100_000, 100_000, 100_000]).concat(months("2026-08", [95_000, 95_000, 95_000])),
    sales: months("2025-08", [20_000, 20_000, 20_000]).concat(months("2026-08", [12_000, 15_000, 18_000])),
    price: [r("2025-07-01", 600_000), r("2026-07-01", 647_000)],
  }, months("2026-08", [700_000, 700_000, 700_000]));

  it("orders the divisions by their price change, fastest first, and drops one without a year", () => {
    expect(panel.prices).toEqual([
      { name: "Middle Atlantic", change: "+5.0%", period: "Aug 2026" },
      { name: "New England", change: "+3.0%", period: "Aug 2026" },
    ]);
  });
  it("reads the new-home figures against a year earlier, each citing its own FRED series", () => {
    expect(panel.figures.map((f) => [f.id, f.value, f.change, f.period, f.source.href.split("/").at(-1)])).toEqual([
      ["price", "$647,000", "+7.8%", "Q3 2026", "MSPNE"],
      ["sales", "15,000 a year", "−25.0%", "Averaged over Aug–Oct 2026", "HSN1FNE"],
      ["starts", "95,000 a year", "−5.0%", "Averaged over Aug–Oct 2026", "HOUSTNE"],
    ]);
  });
  it("gives the region's share of the country's sales over the same three months", () => {
    expect(panel.salesShare).toBeCloseTo(15_000 / 700_000);
  });
  it("leaves out a figure with no readings and a share with no national month", () => {
    const empty = regionPanel({ name: "West", fred: "W", divisions: [], starts: [], sales: months("2026-08", [9, 9, 9]), price: [] });
    expect(empty.figures.map((f) => f.id)).toEqual(["sales"]);
    expect(empty.salesShare).toBeNull();
  });
});

describe("threeMonthMean", () => {
  it("averages each month with the two before it", () => {
    expect(threeMonthMean(months("2026-01", [3, 6, 9, 12]))).toEqual([r("2026-03-01", 6), r("2026-04-01", 9)]);
  });
  it("makes no average across a gap in the months", () => {
    expect(threeMonthMean([r("2026-01-01", 3), r("2026-02-01", 6), r("2026-04-01", 9)])).toEqual([]);
  });
  it("averages across a year end", () => {
    expect(threeMonthMean(months("2025-11", [3, 6, 9]))).toEqual([r("2026-01-01", 6)]);
  });
});
