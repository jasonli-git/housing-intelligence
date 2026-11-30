import { STATE_AND_TERRITORY_NAMES } from "./names";

/**
 * The states the site publishes in full, and where each one's own page is (2026-10-21,
 * ARCHITECTURE #407). The one list every page and tool reads to say what is covered,
 * which tools enumerate, and where a place's state links, so adding a state is an entry
 * here rather than a search for "New Jersey". A state's name alone (`stateName`) is
 * vocabulary, never a claim of coverage.
 */export type CoveredState = {
  code: string;
  /** The state's two-digit FIPS code, its GEOID. */
  fips: string;
  name: string;
  path: string;
  regionId: number;
  /** Where the home map's pointer to the state sits, [longitude, latitude]. */
  locator: readonly [number, number];
};

export const COVERED_STATES: ReadonlyArray<CoveredState> = [
  { code: "NJ", fips: "34", name: "New Jersey", path: "/states/new-jersey", regionId: 1, locator: [-74.5, 40] },
  // Milestone 63. Region ids are the warehouse's own, so this one is valid in the
  // database Pennsylvania was first loaded into (ARCHITECTURE: region ids are pinned).
  { code: "PA", fips: "42", name: "Pennsylvania", path: "/states/pennsylvania", regionId: 393710, locator: [-77.6, 40.9] },
];

/** The state the home map points to and flies into. With several covered, the first:
 * a home map for several states is a design of its own, not yet made. */
export const PRIMARY_STATE: CoveredState = COVERED_STATES[0];

/** The covered states' names as a reader lists them: "A", "A and B", "A, B and C"; or
    "A or B" where either one will do, as in the home search's placeholder. */
export function coveredNames(joiner: "and" | "or" = "and"): string {
  const names = COVERED_STATES.map((state) => state.name);
  return names.length < 2 ? names.join("") : `${names.slice(0, -1).join(", ")} ${joiner} ${names.at(-1)}`;
}

/** The covered state with this postal code, or null. */
export function coveredState(code: string | null | undefined): CoveredState | null {
  const upper = code?.toUpperCase();
  return COVERED_STATES.find((state) => state.code === upper) ?? null;
}

/** The crumb for a place's state: its own page where the state is covered, else none. */
export function stateCrumbs(code: string | null | undefined): { href: string; label: string }[] {
  const state = coveredState(code);
  return state ? [{ href: state.path, label: state.name }] : [];
}

/**
 * A search typed as the full name of a state the site does not cover, or null (Milestone
 * 67). "California" otherwise matched only California borough, Pennsylvania, as if that
 * were the answer; the search says the state is not covered yet instead, above any places
 * that share its name ("Washington" is also many New Jersey townships).
 */
export function uncoveredStateName(query: string): string | null {
  const typed = query.trim().replace(/\s+/g, " ").toLowerCase();
  if (!typed) return null;
  const hit = Object.entries(STATE_AND_TERRITORY_NAMES).find(([, name]) => name.toLowerCase() === typed);
  return hit && !coveredState(hit[0]) ? hit[1] : null;
}
