// @vitest-environment jsdom
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import type { PacketLevel } from "@/lib/api";
import type { GuideData } from "@/lib/guide";
import { amongStates, stateFigureRows, slidesFor, stateSlidesFor, type CountyTowns, type Scope } from "./briefingSlides";

/** A figure with a statewide standing: `percentile` is the share of towns it does better than. */
function level(metric_id: string, value: number, percentile: number | null, extra: Partial<PacketLevel> = {}): PacketLevel {
  return {
    metric_id, label: metric_id, unit: "usd", direction: "neutral", value,
    period_start: "2025-01-01", period_end: "2025-12-31", rank: percentile == null ? null : 10, of: percentile == null ? null : 564, percentile,
    release_id: 1, source_id: "src", match_method: "fips", ...extra,
  };
}

function town(levels: PacketLevel[]): GuideData {
  return {
    region: { region_id: 344, geoid: "3401732250", level: "municipality", name: "Hoboken", label: "Hoboken, NJ", state_code: "NJ", parent: { region_id: 4, name: "Hudson", level: "county" } },
    levels, countyLevels: [], incomeLimits: null, turnover: [], water: null, community: null, utilities: null, newest: {},
    sources: [{ source_id: "src", name: "A source", publisher: "A publisher", license: "", url: "", vintage: "", fetched_at: "", release_ids: [] }],
  };
}

afterEach(cleanup);

const builtAt = new Date("2026-11-13T15:00:00Z");
const hoboken = town([
  level("sr1a_median_sale_price", 850_000, 86),
  level("modiv_median_tax_bill", 9_000, 37),
  level("fema_flood_homes_share", 0.64, 94, { unit: "share" }),
  level("modiv_median_year_built", 1999, 99, { unit: "year" }),
  level("sr1a_turnover_per_1000", 35, 93, { unit: "rate" }),
  level("acs_mean_commute_minutes", 31, 50, { unit: "minutes" }),
]);

describe("a town's briefing", () => {
  it("is the same seven slides, in the same order, for every town (#520)", () => {
    expect(slidesFor(hoboken, {}, { builtAt }).map((s) => s.key)).toEqual(["title", "bottom", "price", "tax", "flood", "homes", "sources"]);
    expect(slidesFor(town([]), {}, { builtAt }).map((s) => s.key)).toEqual(["title", "bottom", "price", "tax", "flood", "homes", "sources"]);
  });

  it("states each slide's conclusion in its title", () => {
    const by = Object.fromEntries(slidesFor(hoboken, {}, { builtAt }).map((s) => [s.key, s.headline]));
    expect(by.bottom).toBe("Hoboken stands out on the age of its homes, flood risk and how often homes sell");
    expect(by.price).toBe("Homes here cost more than in 86% of NJ towns");
    expect(by.flood).toBe("The share of homes in a flood zone is higher than in 94% of NJ towns");
    expect(by.homes).toBe("Homes here are newer than in 99% of NJ towns");
  });

  it("gives the commute no slide of its own, though At a glance may still pick it", () => {
    const slides = slidesFor(town([level("acs_mean_commute_minutes", 55, 99, { unit: "minutes" })]), {}, { builtAt });
    expect(slides.some((s) => /commute/i.test(s.kicker))).toBe(false);
    expect(slides.find((s) => s.key === "bottom")!.headline).toBe("Hoboken stands out on commutes");
  });

  it("says plainly when a figure is not published", () => {
    const by = Object.fromEntries(slidesFor(town([]), {}, { builtAt }).map((s) => [s.key, s]));
    expect(by.flood.headline).toBe("Flood zones are not published here");
    expect(by.flood.figure).toBeUndefined();
  });

  it("sets each figure beside New Jersey's median town and dates the briefing by its build", () => {
    const slides = slidesFor(hoboken, { fema_flood_homes_share: 0.06 }, { builtAt });
    expect(slides.find((s) => s.key === "flood")!.figure!.versus).toBe("NJ median town: 6%");
    render(<>{slides[0].body}</>);
    expect(screen.getByText(/Prepared November 13, 2026/)).toBeTruthy();
  });

  it("sends every figure to the town's full page", () => {
    render(<>{slidesFor(hoboken, {}, { builtAt }).at(-1)!.body}</>);
    expect(screen.getByRole("link", { name: "Hoboken’s full page" }).getAttribute("href")).toBe("/nj/hoboken/full");
  });
});

const PA: Scope = { state: "PA", stateName: "Pennsylvania", noun: "county", nouns: "counties" };
const NJ_COUNTY: Scope = { state: "NJ", stateName: "New Jersey", noun: "county", nouns: "counties" };

function county(levels: PacketLevel[], state = "PA"): GuideData {
  const base = town(levels);
  return { ...base, region: { region_id: 393733, geoid: "42003", level: "county", name: "Allegheny", label: `Allegheny County, ${state}`, state_code: state, parent: null } };
}

const towns: CountyTowns = {
  count: 130,
  priceLabel: "Zillow’s typical home value",
  price: { low: { id: 395000, name: "Braddock", value: 52_000 }, high: { id: 395917, name: "Edgeworth", value: 1_058_000 }, with: 48, values: [52_000, 200_000, 1_058_000] },
  tax: null,
  ids: new Set([395000, 395917]),
  spread: {},
};

describe("a county's briefing (Milestone 65)", () => {
  const allegheny = county([
    level("zhvi_sfr", 240_000, 61, { of: 67 }),
    level("fema_flood_homes_share", 0.01, 2, { unit: "share", of: 67 }),
    level("acs_median_year_built", 1955, 15, { unit: "year", of: 67 }),
  ]);

  it("adds Its towns after the price slide, and names the county in full", () => {
    const slides = slidesFor(allegheny, {}, { builtAt, scope: PA, towns });
    expect(slides.map((s) => s.key)).toEqual(["title", "bottom", "price", "towns", "tax", "flood", "homes", "sources"]);
    expect(slides[0].headline).toBe("Allegheny County");
  });

  it("is set against its state's counties, not New Jersey's towns", () => {
    const by = Object.fromEntries(slidesFor(allegheny, { zhvi_sfr: 200_000 }, { builtAt, scope: PA, towns }).map((s) => [s.key, s]));
    expect(by.price.headline).toBe("Homes here cost more than in 61% of PA counties");
    expect(by.price.figure!.versus).toBe("PA median county: $200,000");
    expect(by.homes.headline).toBe("Homes here are older than in 85% of PA counties");
    expect(by.bottom.why).toBe("Only three of the six figures this slide compares are published here; each is set against Pennsylvania’s median county.");
  });

  it("says Pennsylvania's tax bills are not published, rather than dropping the slide", () => {
    const tax = slidesFor(allegheny, {}, { builtAt, scope: PA, towns }).find((s) => s.key === "tax")!;
    expect(tax.headline).toBe("Pennsylvania’s tax bills are not published here");
    expect(tax.figure).toBeUndefined();
  });

  it("gives the spread between its towns, each end linked, and counts the towns with no figure", () => {
    const slide = slidesFor(allegheny, {}, { builtAt, scope: PA, towns }).find((s) => s.key === "towns")!;
    expect(slide.headline).toBe("Its dearest town costs 20.3 times its cheapest");
    expect(slide.figure!.value).toBe("20.3×");
    render(<>{slide.body}</>);
    expect(screen.getByRole("link", { name: "Edgeworth" }).getAttribute("href")).toMatch(/^\/pa\//);
    expect(screen.getByText(/48 of 130 towns have a figure/)).toBeTruthy();
  });

  it("leaves Its towns out where fewer than two towns have a figure", () => {
    const slides = slidesFor(allegheny, {}, { builtAt, scope: PA, towns: { ...towns, price: null } });
    expect(slides.some((s) => s.key === "towns")).toBe(false);
  });

  it("ranks a county's tax bill by place only near the top, never \"20th highest of 21\"", () => {
    const tax = (percentile: number, rank: number) => slidesFor(county([level("modiv_median_tax_bill", 9_000, percentile, { of: 21, rank })], "NJ"), {}, { builtAt, scope: NJ_COUNTY }).find((s) => s.key === "tax")!.headline;
    expect(tax(95, 2)).toBe("Taxes here are the 2nd highest of 21 NJ counties");
    expect(tax(5, 20)).toBe("Taxes here are lower than in 95% of NJ counties");
  });

  it("draws its towns beneath the county's own line, on the slide's measure", () => {
    const spread = { zhvi_sfr: { metric: "zhvi_sfr", of: 677, values: new Map([[1, 100_000], [2, 300_000]]), pcts: [10, 70] } };
    const withSpread = { ...towns, spread: { ...spread, price: spread.zhvi_sfr } };
    const slide = slidesFor(allegheny, {}, { builtAt, scope: PA, towns: withSpread }).find((s) => s.key === "price")!;
    const { container } = render(<>{slide.body}</>);
    expect([...container.querySelectorAll(".bf-strip-towns i")].map((i) => (i as HTMLElement).style.left)).toEqual(["10%", "70%"]);
    expect(container.textContent).toContain("Its 2 towns with a figure, among PA’s 677");
  });

  it("says why a flood share is missing where FEMA's map falls short", () => {
    const capeMay = county([level("fema_mapped_homes_share", 0.846, 50, { unit: "ratio", of: 21 })], "NJ");
    const flood = slidesFor(capeMay, {}, { builtAt, scope: NJ_COUNTY }).find((s) => s.key === "flood")!;
    expect(flood.headline).toBe("FEMA’s flood map covers only 85% of homes here");
    expect(flood.why).toMatch(/at least 95%/);
  });

  it("does not say a top county beats 100% of counties", () => {
    const top = county([level("sr1a_median_sale_price", 900_000, 100, { of: 21 })], "NJ");
    expect(slidesFor(top, {}, { builtAt, scope: NJ_COUNTY }).find((s) => s.key === "price")!.headline).toBe("Homes here cost more than in any other NJ county");
  });
});

describe("a state's briefing (Milestone 72)", () => {
  // A state ranks among the 50: rank 1 is the best, so for a "lower is better" figure the
  // largest value; `percentile` is the share of states it does better than.
  const among = (metric_id: string, value: number, rank: number, direction = "neutral", unit = "usd") =>
    level(metric_id, value, ((50 - rank) / 50) * 100, { rank, of: 50, direction, unit, source_id: "src" });
  const nj = [
    among("zhvi_sfr", 560_000, 8),
    among("acs_median_gross_rent", 1_650, 6, "neutral", "usd_month"),
    among("acs_renter_cost_burden", 0.52, 40, "lower_is_better", "ratio"),
    among("acs_median_real_estate_taxes", 9_800, 1),
    among("fema_flood_claims_per_1000", 3.2, 47, "lower_is_better", "per_1000_homes"),
    among("acs_median_year_built", 1968, 45, "neutral", "year"),
    among("realtor_median_days_on_market", 41, 30, "neutral", "days"),
  ];
  const sources = [{ source_id: "src", name: "A source", publisher: "A publisher" }];
  const medians = { zhvi_sfr: 300_000, acs_median_real_estate_taxes: 2_900, fema_flood_claims_per_1000: 0.7, acs_median_year_built: 1980, acs_median_gross_rent: 1_200, acs_renter_cost_burden: 0.47 };
  const slides = stateSlidesFor({ name: "New Jersey", levels: nj, sources, medians, builtAt, fullHref: "/states/new-jersey/full" });

  it("is the town and county order, its counties after price when they are known", () => {
    expect(slides.map((s) => s.key)).toEqual(["title", "bottom", "price", "rent", "tax", "flood", "homes", "sources"]);
    const counties: CountyTowns = {
      count: 21, ids: new Set([4, 5]), priceLabel: "Zillow’s typical home value", taxLabel: "Median property tax paid",
      price: { low: { id: 5, name: "Cumberland County", value: 250_000 }, high: { id: 4, name: "Bergen County", value: 800_000 }, with: 21, values: [250_000, 800_000] },
      tax: null, spread: {},
    };
    const withCounties = stateSlidesFor({ name: "New Jersey", levels: nj, sources, medians, builtAt, counties, fullHref: "/states/new-jersey/full" });
    expect(withCounties.map((s) => s.key)).toEqual(["title", "bottom", "price", "counties", "rent", "tax", "flood", "homes", "sources"]);
    expect(withCounties.find((s) => s.key === "counties")!.kicker).toBe("Its counties");
  });

  it("sets each figure against the median of the 50 states", () => {
    const tax = slides.find((s) => s.key === "tax")!;
    expect(tax.headline).toBe("Property taxes here are the highest of the 50 states");
    expect(tax.figure?.versus).toBe("Median state: $2,900");
    expect(slides.find((s) => s.key === "price")!.headline).toBe("Homes here cost more than in 42 of the 50 states");
  });

  it("gives rent its own slide, with the share of renters stretched by it", () => {
    const rent = slides.find((s) => s.key === "rent")!;
    expect(rent.kicker).toBe("What renting costs");
    expect(rent.headline).toBe("Rents here are higher than in 44 of the 50 states");
    expect(rent.figure).toEqual({ value: "$1,650", label: "median rent a month, utilities included", versus: "Median state: $1,200" });
    // Rank 40 of 50 on a lower-is-better share is the eleventh-largest share.
    const { container } = render(<>{rent.body}</>);
    expect(container.textContent).toContain("52% of renters spend over 30% of income on housing: more than in 39 of the 50 states (median state: 47%).");
  });

  it("reads a lower-is-better figure by its size, not its rank", () => {
    // Rank 47 of 50 on a lower-is-better figure is the fourth-largest claim rate.
    expect(slides.find((s) => s.key === "flood")!.headline).toBe("Flood insurance claims here are more frequent than in 46 of the 50 states");
  });

  it("leads At a glance with the figures furthest from the median state", () => {
    expect(slides.find((s) => s.key === "bottom")!.headline).toBe("New Jersey stands out on property taxes, flood claims and the age of its homes");
  });

  it("lists the same figures for the full page, in the deck's order", () => {
    const rows = stateFigureRows(nj, medians, sources);
    expect(rows.map((r) => r.topic)).toEqual(["price", "rent", "burden", "tax", "flood", "built", "market"]);
    expect(rows.find((r) => r.topic === "rent")).toMatchObject({ value: "$1,650", median: "$1,200", among: "Higher than in 44 of the 50 states", source: "A publisher, 2025" });
    expect(rows.find((r) => r.topic === "burden")!.label).toBe("renters spending over 30% of income on housing");
  });

  it("names the ends of the 50 in words", () => {
    const words = { more: "more", less: "less", most: "the most", least: "the least" };
    expect(amongStates(among("x", 1, 1), words)).toBe("the most of the 50 states");
    expect(amongStates(among("x", 1, 50), words)).toBe("the least of the 50 states");
    expect(amongStates(among("x", 1, 40), words)).toBe("less than in 39 of the 50 states");
  });
});
