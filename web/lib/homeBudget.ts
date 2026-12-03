import type { Place } from "@/lib/afford";

/** The price points the home page's budget band reads at (owner, 2026-12-03). */
export const HOME_BUDGETS = [300_000, 450_000, 650_000] as const;

/**
 * One state's towns against one price: how many have a typical home value at or under it,
 * out of how many have a value at all, and the few priced closest under it, as examples of
 * what that budget reaches. A town with no value is left out rather than counted as cheap.
 */
export function budgetBuys(towns: Place[], state: string, budget: number, examples = 3) {
  const priced = towns.filter((t) => t.state === state && t.home !== null);
  const within = priced.filter((t) => t.home! <= budget).sort((a, b) => b.home! - a.home! || a.name.localeCompare(b.name));
  return { within: within.length, priced: priced.length, examples: within.slice(0, examples) };
}
