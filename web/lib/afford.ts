/**
 * "What can I afford here" (Milestone 17): which places' typical home is within reach of
 * an income, owned or rented.
 *
 * Within reach means the typical monthly cost is at most 30% of gross income — HUD's
 * cost-burden line, decided with the owner at the start of the milestone (TODO). Owning
 * uses the profile's full ownership calculation and shared assumptions; renting is observed rent only. A place
 * lacking a figure the mode needs is left out rather than guessed: owning without a tax
 * bill would flatter every place in the state with the highest property taxes. Other
 * required missing costs remain visible as incomplete, never marked within budget.
 */

import { BURDEN_SHARE } from "@/lib/cost";
import { eachMonth, upFront } from "./ownership";
import { ownershipInputs } from "./budgetScenario";
import type { Personal } from "./costScenario";

export type Place = {
  id: number;
  name: string;
  level: "county" | "municipality";
  /** Its state's postal code: which state's cost rules apply. */
  state: string;
  /** County containing this place; null on the county rows themselves. */
  parentId?: number | null;
  /** What tells a municipality apart in a list — "Township in Morris County". */
  detail: string | null;
  home: number | null;
  /** The median recorded sale price: a second way to price the place, never mixed into
   *  `home` (#359). `priceBy` swaps it in for every place at once. */
  sale?: number | null;
  tax: number | null;
  rent: number | null;
  insurance?: number | null;
  utilities?: number | null;
};

/** Where each state's tax bill comes from (Milestone 68): New Jersey's assessment records,
 *  and, for Pennsylvania, which publishes nothing like them statewide, the Census's
 *  median of what owners report paying (B25103), the owner's choice "for now"; millage
 *  rates are in TODO. A state not listed here has no tax bill, so owning is not priced. */
export const TAX_FROM: Readonly<Record<string, "records" | "survey">> = { NJ: "records", PA: "survey" };

/** Places with no price and no rent, counted rather than listed: by state, then counties,
 *  and towns by their county's id, "all" for the whole state. */
export type Unpriced = Record<string, { counties: number; towns: Record<string, number> }>;

/**
 * The places a budget can price, with the rest counted (Milestone 68). A place with no home
 * value, sale price or rent can never be within or over a budget, only "No figure", so the
 * map needs how many there are, not each one: Pennsylvania's 1,894 such towns were about
 * 430 KB of the map page's 600 KB of budget data.
 */
export function setAsideUnpriced<T extends { counties: Place[]; towns: Place[] }>(data: T): T & { unpriced: Unpriced } {
  const unpriced: Unpriced = {};
  const priced = (p: Place) => p.home != null || p.sale != null || p.rent != null;
  const tally = (p: Place) => {
    const state = (unpriced[p.state] ??= { counties: 0, towns: {} });
    if (p.level === "county") { state.counties += 1; return; }
    state.towns.all = (state.towns.all ?? 0) + 1;
    if (p.parentId != null) state.towns[p.parentId] = (state.towns[p.parentId] ?? 0) + 1;
  };
  for (const p of [...data.counties, ...data.towns]) if (!priced(p)) tally(p);
  return { ...data, counties: data.counties.filter(priced), towns: data.towns.filter(priced), unpriced };
}

export type Mode = "own" | "rent";

/** Which price a comparison is run on: Zillow's estimate, or what homes sold for. */
export type PriceBasis = "zillow" | "sales";

/**
 * The same places priced on one basis. A ranking compares towns with each other, so every
 * price in it is the same measure (#359): on "sales" a town with no recorded median has
 * no price, even where Zillow has one, and the reverse.
 */
export function priceBy(places: Place[], basis: PriceBasis): Place[] {
  return basis === "zillow" ? places : places.map((place) => ({ ...place, home: place.sale ?? null }));
}

export type Reached = {
  place: Place;
  /** The typical monthly cost in this mode. */
  monthly: number;
  within: boolean;
  /** The monthly cost as a share of monthly gross income. */
  share: number;
  missing: string[];
  upfront: { low: number; high: number } | null;
};

/** How a place sits against a budget on the map (#495): within, up to 15% over, or over. */
export type BudgetFit = "within" | "near" | "over" | "none";
export const NEAR_BUDGET = 1.15;

/** A row's shade. A place missing a cost it needs is never shown as fitting, as in the list. */
export function budgetFit(row: Reached, budget: number): BudgetFit {
  if (row.missing.length > 0) return "none";
  return row.within ? "within" : row.monthly <= budget * NEAR_BUDGET ? "near" : "over";
}

/** The most a month's housing may cost at this income and stay within reach. */
export function monthlyBudget(income: number): number {
  return (income / 12) * BURDEN_SHARE;
}

/** Every place with the figures the mode needs, cheapest first, each marked within reach or not. */
export function reach(
  places: Place[],
  options: { mode: Mode; income: number; downPct: number; ratePct: number; personal?: Personal },
): Reached[] {
  const { mode, income, downPct, ratePct } = options;
  const budget = monthlyBudget(income);
  const monthlyIncome = income / 12;
  return places
    .flatMap((place): Reached[] => {
      let monthly: number;
      let missing: string[] = [];
      let upfront: Reached["upfront"] = null;
      if (mode === "own") {
        if (place.home === null || place.tax === null) return [];
        const input = ownershipInputs({ state: place.state, price: place.home, ratePct, taxYear: place.tax,
          insuranceYear: place.insurance ?? null, utilitiesMonth: place.utilities ?? null, rentMonth: place.rent,
        }, { ...options.personal, downPct });
        const month = eachMonth(input);
        monthly = month.total;
        missing = month.missing;
        upfront = upFront(input);
      } else {
        if (place.rent === null) return [];
        monthly = place.rent;
      }
      return [{ place, monthly, within: monthly <= budget && missing.length === 0, share: monthly / monthlyIncome, missing, upfront }];
    })
    .sort((a, b) => a.monthly - b.monthly);
}

/**
 * Every place against a price the reader names rather than an income (owner, 2026-12-01):
 * a typical home price at most `cap` dollars to buy, or a typical rent at most `cap` a
 * month to rent. Rows are shaped as `reach`'s, so the map shades them the same way, but
 * `monthly` holds the price or rent compared, and nothing else is counted: no loan, tax
 * or upkeep. A place with no figure for the comparison is left out, as `reach` does.
 */
export function withinPrice(places: Place[], mode: Mode, cap: number): Reached[] {
  return places
    .flatMap((place): Reached[] => {
      const value = mode === "own" ? place.home : place.rent;
      if (value === null || !(cap > 0)) return [];
      return [{ place, monthly: value, within: value <= cap, share: value / cap, missing: [], upfront: null }];
    })
    .sort((a, b) => a.monthly - b.monthly);
}

/**
 * One place, owned and rented, at one income (Milestone 23's "can I afford this place?").
 * Either side is null where the place lacks a figure that side needs, by `reach`'s rule.
 */
export function checkPlace(
  place: Place,
  options: { income: number; downPct: number; ratePct: number; personal?: Personal },
): { own: Reached | null; rent: Reached | null } {
  const [own] = reach([place], { ...options, mode: "own" });
  const [rent] = reach([place], { ...options, mode: "rent" });
  return { own: own ?? null, rent: rent ?? null };
}
