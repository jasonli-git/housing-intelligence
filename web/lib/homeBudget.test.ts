import { describe, expect, it } from "vitest";
import type { Place } from "./afford";
import { budgetBuys, budgetHref } from "./homeBudget";

const town = (id: number, state: string, home: number | null): Place =>
  ({ id, name: `T${id}`, level: "municipality", state, detail: null, home, tax: null, rent: null });
const towns = [town(1, "NJ", 280_000), town(2, "NJ", 449_000), town(3, "NJ", 450_000), town(4, "NJ", 500_000), town(5, "NJ", null), town(6, "PA", 200_000)];

it("counts one state's priced towns at or under the budget, and leaves out towns with no value", () => {
  const { within, priced, total } = budgetBuys(towns, "NJ", 450_000);
  expect([within, priced, total]).toEqual([3, 4, 5]);
});

it("gives the towns priced closest under the budget as examples", () => {
  expect(budgetBuys(towns, "NJ", 450_000, 2).examples.map((t) => t.id)).toEqual([3, 2]);
  expect(budgetBuys(towns, "NJ", 100_000).examples).toEqual([]);
});

describe("budgetHref", () => {
  it("opens every home-page way in from a price, on Zillow's estimate", () => {
    expect(budgetHref()).toBe("/atlas?budget=1&start=price&price=zillow");
    expect(budgetHref(450_000)).toBe("/atlas?budget=1&start=price&price-max=450000&price=zillow");
    // New Jersey is the map's default; another covered state is named (Milestone 68).
    expect(budgetHref(450_000, "NJ")).toBe("/atlas?budget=1&start=price&price-max=450000&price=zillow");
    expect(budgetHref(450_000, "PA")).toBe("/atlas?budget=1&start=price&price-max=450000&price=zillow&state=PA");
  });
});
