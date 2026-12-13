/**
 * The home page's ways into the Budget explorer, all opening it the same way (critique
 * 2026-12-03): from a price, on Zillow's typical home value. The Menu's own entry keeps the
 * explorer's defaults. The budget band that also used it left the home page on 2026-12-13.
 */
export function budgetHref(priceMax?: number, state?: string): string {
  // The map opens on New Jersey; another covered state is named (Milestone 68).
  return `/atlas?budget=1&start=price${priceMax ? `&price-max=${priceMax}` : ""}&price=zillow${state && state !== "NJ" ? `&state=${state}` : ""}`;
}
