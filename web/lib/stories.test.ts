import { describe, expect, it } from "vitest";

import { fittedRange } from "@/components/StoryScatter";

import { baseName, centre, crossingYear, extremes, inside, ladder, leadingDestination, logTicks, monthlyCost, PRICE, priceGap, priceTick, priceTicks, ratioBand, traitPremiums, trend, nameHas, wordPremiums, type StoryTown, type Trait } from "./stories";

const town = (id: number, county: number, price: number, extra: Record<string, number> = {}): StoryTown => ({
  id, name: `Town ${id}`, county, countyName: `County ${county}`, values: { [PRICE]: price, ...extra },
});
const trait: Trait = { key: "t", label: "Has it", rule: "", metric: "m", has: (v) => v > 0 };

describe("priceGap", () => {
  it("calls a gap clear only when its 95% range leaves zero", () => {
    const spread = (centre: number) => [-0.02, -0.01, 0, 0.01, 0.02].map((x) => centre + x);
    const tight = priceGap(spread(0.1), spread(0));
    expect(tight.gap).toBeCloseTo(Math.exp(0.1) - 1);
    expect(tight.clear).toBe(true);
    const loose = priceGap([-0.5, 0.5, 0, 0.3], [0.2, -0.4, 0.1, -0.2]);
    expect(loose.low).toBeLessThan(0);
    expect(loose.high).toBeGreaterThan(0);
    expect(loose.clear).toBe(false);
  });
});

describe("fittedRange", () => {
  it("calls a slope clear only when its 95% range leaves zero", () => {
    const line = [0, 0.1, 0.2, 0.3, 0.4, 0.5].map((x, i) => ({ id: i, name: "", x, y: -0.5 * x + (i % 2 ? 0.005 : -0.005) }));
    const clear = fittedRange(line, 0.1);
    expect(clear.change).toBeCloseTo(Math.exp(-0.05) - 1, 2);
    expect(clear.clear).toBe(true);
    const noisy = fittedRange([0, 0.1, 0.2, 0.3].map((x, i) => ({ id: i, name: "", x, y: [0.3, -0.3, 0.2, -0.25][i] })), 0.1);
    expect(noisy.clear).toBe(false);
  });
});

describe("traitPremiums", () => {
  it("compares a town only with its own county", () => {
    // County 1 is dear, county 2 cheap; in each, the towns with the trait are twice the rest.
    const towns = [
      ...[1, 2, 3, 4, 5].map((i) => town(i, 1, 800, { m: 1 })),
      ...[6, 7, 8, 9, 10].map((i) => town(i, 1, 400, { m: 0 })),
      ...[11, 12, 13, 14, 15].map((i) => town(i, 2, 200, { m: 1 })),
      ...[16, 17, 18, 19, 20].map((i) => town(i, 2, 100, { m: 0 })),
    ];
    const [premium] = traitPremiums(towns, [trait]);
    expect(premium.premium).toBeCloseTo(1);
    expect(premium.towns).toBe(10);
    expect(premium.examples[0]).toBe("Town 1");
  });

  it("leaves out a trait too few or too many towns have", () => {
    const towns = [1, 2, 3, 4, 5, 6].map((i) => town(i, 1, 100 * i, { m: i === 1 ? 1 : 0 }));
    expect(traitPremiums(towns, [trait])).toEqual([]);
  });

  it("holds a trait to a minimum group and a maximum share when asked", () => {
    // Ten towns, the first seven with the trait.
    const towns = Array.from({ length: 10 }, (_, i) => town(i + 1, 1, 100 * (i + 1), { m: i < 7 ? 1 : 0 }));
    expect(traitPremiums(towns, [trait], { minTowns: 3 })).toHaveLength(1);
    expect(traitPremiums(towns, [trait], { minTowns: 4 })).toEqual([]);
    expect(traitPremiums(towns, [trait], { minTowns: 3, maxShare: 2 / 3 })).toEqual([]);
  });
});

describe("ladder and extremes", () => {
  it("orders towns by typical home and keeps a missing price missing", () => {
    const rows = ladder([town(1, 1, 300), town(2, 1, 500, { zhvi_bottom_tier: 350 })]);
    expect(rows.map((r) => r.id)).toEqual([2, 1]);
    expect(rows[1].starter).toBeNull();
  });

  it("names each county's priciest and cheapest, widest gap first", () => {
    const counties = new Map([[1, "One"], [2, "Two"]]);
    const towns = [town(1, 1, 900), town(2, 1, 100), town(3, 2, 300), town(4, 2, 200)];
    const out = extremes(towns, [{ id: 9, name: "07001", value: 500, county: 1 }], counties);
    expect(out.map((e) => e.countyName)).toEqual(["One", "Two"]);
    expect(out[0].spread).toBe(9);
    expect(out[0].zipPriciest?.name).toBe("07001");
    expect(out[0].zipCheapest).toBeNull();
  });
});

describe("placing a ZIP code", () => {
  const square = [[0, 0, 2, 0, 2, 2, 0, 2, 0, 0]];
  it("finds the centre and tests it against an outline", () => {
    expect(centre(square)).toEqual([0.8, 0.8]);
    expect(inside([1, 1], square)).toBe(true);
    expect(inside([3, 1], square)).toBe(false);
  });
});

describe("the newer stories' arithmetic", () => {
  it("bands a town by home value to income", () => {
    expect(ratioBand(100, 250)).toBe("under3");
    expect(ratioBand(100, 500)).toBe("3to5");
    expect(ratioBand(100, 501)).toBe("over5");
  });

  it("builds a month only where the home value and tax bill exist", () => {
    const flat = (p: number) => p / 100;
    expect(monthlyCost({ [PRICE]: 500 }, 6, flat)).toBeNull();
    const m = monthlyCost({ [PRICE]: 500, modiv_median_tax_bill: 120, acs_median_gas: 50 }, 6, flat)!;
    expect(m.mortgage).toBe(4);
    expect(m.tax).toBe(10);
    expect(m.gas).toBe(50);
    expect(m.insurance).toBe(0);
  });

  it("skips the town itself and the catch-alls for its leading destination", () => {
    const d = [
      { name: "Montclair", region_id: 1, share: 0.2 },
      { name: "Elsewhere in New York", region_id: null, share: 0.1 },
      { name: "Other states", region_id: null, share: 0.08 },
      { name: "Newark", region_id: 2, share: 0.05 },
    ];
    expect(leadingDestination(d, 1)?.name).toBe("Newark");
    expect(leadingDestination(d.slice(0, 3), 1)).toBeNull();
  });
});

describe("chart helpers", () => {
  it("picks round ratio-scale ticks", () => {
    expect(logTicks(150_000, 3_000_000)).toEqual([200_000, 500_000, 1_000_000, 2_000_000]);
    // A price axis drops ticks hugging its ends and labels the rest briefly.
    expect(priceTicks(95_000, 5_100_000, 7)).toEqual([200_000, 500_000, 1_000_000, 2_000_000]);
    expect([500_000, 1_000_000, 2_500_000].map(priceTick)).toEqual(["$500K", "$1M", "$2.5M"]);
  });
  it("fits a straight line", () => {
    const t = trend([[0, 1], [1, 3], [2, 5]]);
    expect(t.slope).toBeCloseTo(2);
    expect(t.intercept).toBeCloseTo(1);
  });
});

describe("the experimental stories", () => {
  it("prices a word in town names against its own county", () => {
    const towns = [
      ...[1, 2, 3, 4, 5].map((i) => ({ ...town(i, 1, 200), name: `Lake ${i}` })),
      ...[6, 7, 8, 9, 10].map((i) => ({ ...town(i, 1, 100), name: `Plain ${i}` })),
    ];
    const [lake] = wordPremiums(towns, ["Lake"]);
    expect(lake.towns).toHaveLength(5);
    expect(lake.premium).toBeCloseTo(Math.SQRT2 - 1);
  });

  it("matches a word at a word's start or end, never inside it or inside a longer listed word", () => {
    const words = ["Ridge", "Bridge", "Wood", "Lake", "Field"];
    expect(nameHas("Ridgewood", "Ridge", words)).toBe(true);
    expect(nameHas("Glen Ridge", "Ridge", words)).toBe(true);
    expect(nameHas("Wood-Ridge", "Ridge", words)).toBe(true);
    expect(nameHas("Woodbridge", "Ridge", words)).toBe(false);
    expect(nameHas("Bridgeton", "Ridge", words)).toBe(false);
    expect(nameHas("Woodbridge", "Bridge", words)).toBe(true);
    expect(nameHas("Ridgewood", "Wood", words)).toBe(true);
    expect(nameHas("Bloomfield", "Field", words)).toBe(true);
    expect(nameHas("Interlaken", "Lake", words)).toBe(false);
    expect(nameHas("Franklin Lakes", "Lake", words)).toBe(true);
  });

  it("gives each word's premium a 95% range", () => {
    const towns = [
      ...[1, 2, 3, 4, 5].map((i) => ({ ...town(i, 1, 200 + i), name: `Lake ${i}` })),
      ...[6, 7, 8, 9, 10].map((i) => ({ ...town(i, 1, 100 + i), name: `Plain ${i}` })),
    ];
    const [lake] = wordPremiums(towns, ["Lake"]);
    expect(lake.low).toBeLessThan(lake.premium);
    expect(lake.high).toBeGreaterThan(lake.premium);
  });

  it("reads a name without its legal type", () => {
    expect(baseName("Trenton city")).toBe("Trenton");
    expect(baseName("Jersey City city")).toBe("Jersey City");
    expect(baseName("Ventnor City")).toBe("Ventnor City");
  });

  it("finds the year a series first crossed a line", () => {
    expect(crossingYear([{ year: 2000, value: 1 }, { year: 2001, value: 5 }], 5)).toBe(2001);
    expect(crossingYear([{ year: 2000, value: 1 }], 5)).toBeNull();
  });

});
