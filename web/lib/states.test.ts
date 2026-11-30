import { describe, expect, it } from "vitest";

import { STATE_DESTINATIONS } from "./coverageMap";
import { regionPath } from "./placeRoutes";
import { COVERED_STATES, coveredNames, coveredState, stateCrumbs , uncoveredStateName } from "./states";

describe("covered states", () => {
  it("are one list every page reads", () => {
    for (const state of COVERED_STATES) {
      expect(STATE_DESTINATIONS[state.code]).toBe(state.path);
      expect(regionPath(state.regionId)).toBe(state.path);
    }
    expect(coveredNames()).toBe(COVERED_STATES.map((s) => s.name).join(" and "));
  });
  it("give a state crumb only for a covered state", () => {
    expect(stateCrumbs("nj")).toEqual([{ href: "/states/new-jersey", label: "New Jersey" }]);
    expect(stateCrumbs("pa")).toEqual([{ href: "/states/pennsylvania", label: "Pennsylvania" }]);
    expect(stateCrumbs("OH")).toEqual([]);
    expect(coveredState("OH")).toBeNull();
  });
});

describe("uncoveredStateName", () => {
  it("answers a state the site does not cover, however it is typed", () => {
    expect(uncoveredStateName("California")).toBe("California");
    expect(uncoveredStateName("  new   york ")).toBe("New York");
  });
  it("is silent for a covered state, a partial name or a place", () => {
    expect(uncoveredStateName("New Jersey")).toBeNull();
    expect(uncoveredStateName("pennsylvania")).toBeNull();
    expect(uncoveredStateName("Califor")).toBeNull();
    expect(uncoveredStateName("Hoboken")).toBeNull();
    expect(uncoveredStateName("")).toBeNull();
  });
});
