import { describe, expect, it } from "vitest";

import type { RevisedPlace, RevisionGroup } from "@/lib/api";
import {
  changeLabel,
  otherPeriods,
  periodSpan,
  placeName,
  placeNames,
  revisedPeriod,
  revisedValue,
  sizeLabel,
  summaryLine,
} from "@/lib/changes";

function place(fields: Partial<RevisedPlace>): RevisedPlace {
  return {
    region_id: 1,
    name: "X",
    level: "municipality",
    county: null,
    has_page: true,
    period_start: "2026-01-01",
    period_end: "2026-01-31",
    old_value: 1,
    new_value: 2,
    change: 1,
    periods: 1,
    ...fields,
  };
}

function group(fields: Partial<RevisionGroup>): RevisionGroup {
  return {
    metric_id: "zhvi_sfr",
    label: "Home value index, single-family",
    unit: "usd",
    frequency: "monthly",
    source_id: "zillow_zhvi",
    under_way: false,
    figures: 1,
    places: 1,
    earliest_period: "2026-01-31",
    latest_period: "2026-01-31",
    rose: 1,
    fell: 0,
    median_change: 0.01,
    largest: [],
    ...fields,
  };
}

describe("placeName", () => {
  it("names a place the way the rest of the site does, with its county", () => {
    expect(placeName(place({ name: "Margate City", county: "Atlantic" }))).toBe(
      "Margate City, Atlantic County",
    );
    expect(placeName(place({ name: "08402", level: "zip" }))).toBe("ZIP 08402");
    expect(placeName(place({ name: "Hudson", level: "county" }))).toBe("Hudson County");
    // Two states since Milestone 70: both have a Somerset County.
    expect(placeName(place({ name: "Somerset", level: "county", state: "PA" }))).toBe("Somerset County, PA");
    expect(placeName(place({ name: "15448", level: "zip", state: "PA" }))).toBe("ZIP 15448, PA");
    expect(placeName(place({ name: "Pennsylvania", level: "state", state: "PA" }))).toBe("Pennsylvania");
    // A region since removed keeps the id the API labels it by.
    expect(placeName(place({ name: "region -1", level: null }))).toBe("region -1");
  });
});

describe("periodSpan", () => {
  it("labels periods by their ends, one label when there is one period", () => {
    expect(periodSpan(group({ earliest_period: "2000-01-31", latest_period: "2026-07-31" }))).toBe(
      "Jan 2000 – Jul 2026",
    );
    expect(
      periodSpan(
        group({
          metric_id: "price_to_income",
          earliest_period: "2019-12-31",
          latest_period: "2024-12-31",
        }),
      ),
    ).toBe("2019 – 2024");
    expect(periodSpan(group({}))).toBe("Jan 2026");
  });
});

describe("otherPeriods", () => {
  it("counts a place's other revised periods in its metric's own unit", () => {
    expect(otherPeriods(place({ periods: 30 }), "monthly")).toBe("and 29 other months");
    expect(otherPeriods(place({ periods: 2 }), "annual")).toBe("and 1 other year");
    expect(otherPeriods(place({ periods: 3 }), null)).toBe("and 2 other periods");
    expect(otherPeriods(place({ periods: 1 }), "monthly")).toBe("");
  });
});

describe("summaryLine", () => {
  it("says how many moved, where, when, which way and by how much", () => {
    expect(
      summaryLine(
        group({
          figures: 294469,
          places: 955,
          earliest_period: "2000-01-31",
          latest_period: "2026-07-31",
          rose: 22944,
          fell: 271525,
          median_change: 0.0106,
        }),
      ),
    ).toBe(
      "294,469 figures across 955 places, Jan 2000 – Jul 2026: " +
        "271,525 revised down and 22,944 up, typically by 1.1%.",
    );
  });

  it("does not call a single figure typical", () => {
    expect(summaryLine(group({ figures: 1, rose: 1 }))).toBe(
      "1 figure across 1 place, Jan 2026: revised up.",
    );
  });

  it("says all when every figure moved the same way", () => {
    expect(summaryLine(group({ figures: 105, places: 21, rose: 0, fell: 105 }))).toContain(
      ": all revised down, typically by 1.0%.",
    );
  });
});

describe("sizeLabel", () => {
  it("never rounds a real move to zero", () => {
    expect(sizeLabel(-0.4597)).toBe("46.0%");
    expect(sizeLabel(0.0004)).toBe("less than 0.1%");
  });
});

describe("revisedValue and changeLabel", () => {
  it("formats values as the site does, with rates and shares to the hundredth", () => {
    expect(revisedValue(83024.39, group({}))).toBe("$83,024");
    expect(revisedValue(6.81, group({ unit: "percent", metric_id: "mortgage_rate_30y" }))).toBe(
      "6.81%",
    );
    expect(revisedValue(0.2205, group({ unit: "ratio", metric_id: "rent_to_income" }))).toBe(
      "22.05%",
    );
    expect(revisedValue(null, group({}))).toBe("—");
  });

  it("puts a revised survey figure's margin beside it, and nothing where none was kept", () => {
    const income = group({ metric_id: "acs_median_hh_income" });
    expect(revisedValue(100645, income, 2565)).toBe("$100,645 ± $2,565");
    expect(revisedValue(100645, income, null)).toBe("$100,645");
  });

  it("gives the change relative to the earlier value", () => {
    const usd = group({});
    expect(changeLabel(place({ change: -0.4597 }), usd)).toBe("−46.0%");
    expect(changeLabel(place({ change: 0.0649 }), usd)).toBe("+6.5%");
    expect(changeLabel(place({ change: 13.5 }), usd)).toBe("+1,350.0%");
    expect(changeLabel(place({ change: null }), usd)).toBe("—");
  });

  it("gives a share or a rate's change in points, never relative to near zero", () => {
    const share = group({ metric_id: "acs_no_vehicle_share", unit: "ratio" });
    const rate = group({ metric_id: "mortgage_rate_30y", unit: "percent" });
    // Shamokin, Milestone 70's critique: 0.0% → 0.3% once read "+1933112.6%".
    expect(changeLabel(place({ change: 19331.126, difference: 0.003 }), share)).toBe("+0.30 pts");
    expect(changeLabel(place({ change: 38041.673, difference: 0.0000001 }), share)).toBe("less than 0.01 pts");
    expect(changeLabel(place({ change: -0.01, difference: -0.05 }), rate)).toBe("−0.05 pts");
    expect(revisedValue(0.003, share)).toBe("0.30%");
    expect(summaryLine(group({ ...share, figures: 4, places: 4, rose: 4, median_difference: 0.012 }))).toContain("typically by 1.20 pts");
  });
});

describe("placeNames (Milestone 71)", () => {
  it("adds the legal type where the API gives one, for a name shared in its county (critique CH9)", () => {
    const base = { level: "municipality", county: "Hunterdon", state: "NJ" as const };
    const names = placeNames([
      place({ ...base, region_id: 1, name: "Clinton", name_lsad: "Clinton town" }),
      place({ ...base, region_id: 2, name: "Clinton", name_lsad: "Clinton township" }),
      place({ ...base, region_id: 3, name: "Lebanon", name_lsad: null }),
    ]);
    expect(names).toEqual([
      "Clinton town, Hunterdon County, NJ",
      "Clinton township, Hunterdon County, NJ",
      "Lebanon, Hunterdon County, NJ",
    ]);
  });
  it("names a census division as one (critique CH22)", () => {
    expect(placeName(place({ name: "Mountain", level: "census_division", county: null, state: null }))).toBe("Mountain division");
  });
});

describe("revisedPeriod", () => {
  it("gives an annual figure its year, even from a start date (critique CH16)", () => {
    expect(revisedPeriod(place({ period_end: "2020-01-01" }), { frequency: "annual", metric_id: "x" })).toBe("2020");
  });
});
