import type { Place } from "@/lib/afford";

/**
 * The home page's ways into the Budget explorer, all opening it the same way (critique
 * 2026-12-03): from a price, on Zillow's typical home value, the figure the budget band
 * counts. The Menu's own entry keeps the explorer's defaults.
 */
export function budgetHref(priceMax?: number, state?: string): string {
  // The map opens on New Jersey; another covered state is named (Milestone 68).
  return `/atlas?budget=1&start=price${priceMax ? `&price-max=${priceMax}` : ""}&price=zillow${state && state !== "NJ" ? `&state=${state}` : ""}`;
}

/** The price points the home page's budget band reads at (owner, 2026-12-03). */
export const HOME_BUDGETS = [300_000, 450_000, 650_000] as const;

/**
 * One state's towns against one price: how many have a typical home value at or under it,
 * out of how many have a value at all, out of how many towns the state has, and the few priced
 * closest under it, as examples of what that budget reaches. A town with no value is left out
 * rather than counted as cheap; `total` says how many that leaves out (Zillow values 677 of
 * Pennsylvania's 2,571 towns, critique 2026-12-03).
 */
export function budgetBuys(towns: Place[], state: string, budget: number, examples = 3) {
  const all = towns.filter((t) => t.state === state);
  const priced = all.filter((t) => t.home !== null);
  const within = priced.filter((t) => t.home! <= budget).sort((a, b) => b.home! - a.home! || a.name.localeCompare(b.name));
  return { within: within.length, priced: priced.length, total: all.length, examples: within.slice(0, examples) };
}
