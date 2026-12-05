import type { FhaLimit } from "@/lib/financing";

/*
 * What a place's cost of owning is worked out from. These lived with the report's
 * Cost to own card, removed in Milestone 64; the place page's figures still use them.
 */

/** A figure and when it is from, already labelled for a reader: "Jul 2026". */
export type Dated = { value: number; asOf: string };

/** The typical home's change in value over the page's window, spread over its months. */
export type Gain = { perMonth: number; from: string; to: string };

/**
 * The price the owning card is worked out from, and what may be said about it.
 *
 * Two different claims, deliberately not one type with a flag. `index` is Zillow's model
 * of what a typical home here *is worth*, so the card can speak of "the typical home".
 * `transactions` is the median of what actually *sold* over a stated window, which
 * describes the homes that changed hands rather than the housing stock — so the card
 * speaks of a purchase at a stated price, and names the window.
 */
export type HomePrice =
  | ({ basis: "index" } & Dated)
  | ({ basis: "transactions"; from: string; to: string } & Dated);

/**
 * A month of utility bills for a home here (Milestone 33): the typical electricity and gas
 * bills and a twelfth of the yearly water and sewer bill, among homes billed for each, from
 * the Census's brackets. Heating oil and other fuels are left out — a home that burns oil
 * rarely pays for gas too, and adding both would bill one home for two heating systems.
 */
export type Utilities = {
  month: number;
  electricity: number | null;
  gas: number | null;
  waterYear: number | null;
  asOf: string;
};

export type CostProps = {
  /** The place's state: whose seller fees and deposit cap apply (`rulesFor`). */
  state: string;
  home: HomePrice;
  rate: Dated;
  tax: Dated | null;
  /** Homeowners insurance a year, owners with a mortgage, from the Census's brackets. */
  insurance: Dated | null;
  utilities: Utilities | null;
  /** The share of renters here paying at least one utility on top of rent. */
  rentersPayUtilities: Dated | null;
  rent: Dated | null;
  /** Why the tax bill is missing, when it is. */
  noTax: string | null;
  gain: Gain | null;
  /** The national rate when the gain began. */
  rateThen: Dated | null;
  /** FHA's limit for a one-unit home in this county (Milestone 48), where held. */
  fhaLimit?: FhaLimit | null;
};
