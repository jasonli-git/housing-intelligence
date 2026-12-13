import { describe, expect, it } from "vitest";
import { budgetHref } from "./homeBudget";

describe("budgetHref", () => {
  it("opens every home-page way in from a price, on Zillow's estimate", () => {
    expect(budgetHref()).toBe("/atlas?budget=1&start=price&price=zillow");
    expect(budgetHref(450_000)).toBe("/atlas?budget=1&start=price&price-max=450000&price=zillow");
    // New Jersey is the map's default; another covered state is named (Milestone 68).
    expect(budgetHref(450_000, "NJ")).toBe("/atlas?budget=1&start=price&price-max=450000&price=zillow");
    expect(budgetHref(450_000, "PA")).toBe("/atlas?budget=1&start=price&price-max=450000&price=zillow&state=PA");
  });
});
