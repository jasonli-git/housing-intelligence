import { describe, expect, it } from "vitest";

import type { SourceFreshness } from "@/lib/api";
import {
  checkedDaysBefore,
  dayLabel,
  groupByCadence,
  nextLabel,
  nextRelease,
  sortForDisplay,
  shownStatus,
  STATUS_COPY,
  builtAgo,
  coversState,
  coverageSplit,
  stillUnderWay,
  throughLabel,
} from "@/lib/freshness";

function source(fields: Partial<SourceFreshness>): SourceFreshness {
  return {
    source_id: "x",
    name: "X",
    publisher: "P",
    cadence: "annual",
    coverage: "nj_pa",
    status: "current",
    period_observed_start: null,
    period_observed_end: null,
    published: null,
    checked_at: null,
    pending: null,
    pending_from: null,
    acquired_at: null,
    ...fields,
  };
}

describe("sortForDisplay", () => {
  it("puts problems first, then orders by name within a status", () => {
    const sorted = sortForDisplay([
      source({ name: "Zillow", status: "not_tracked" }),
      source({ name: "BLS", status: "current" }),
      source({ name: "HUD FMR", status: "pending" }),
      source({ name: "ACS", status: "current" }),
      source({ name: "MOD-IV", status: "unreachable" }),
    ]);
    expect(sorted.map((s) => s.name)).toEqual(["MOD-IV", "HUD FMR", "ACS", "BLS", "Zillow"]);
  });

  it("does not reorder the array it was given", () => {
    const input = [source({ name: "B" }), source({ name: "A" })];
    sortForDisplay(input);
    expect(input.map((s) => s.name)).toEqual(["B", "A"]);
  });
});

describe("groupByCadence", () => {
  it("puts FCC's twice-yearly publications between quarterly and annual sources", () => {
    const groups = groupByCadence([
      source({ name: "ACS", cadence: "annual" }),
      source({ name: "FCC", cadence: "semiannual" }),
      source({ name: "Index", cadence: "quarterly" }),
    ]);
    expect(groups.map((group) => group.label)).toEqual(["Quarterly", "Twice a year", "Yearly"]);
  });
  it("shows only represented frequencies and orders attention-needed sources within each", () => {
    const groups = groupByCadence([
      source({ name: "Zillow", cadence: "monthly", status: "current" }),
      source({ name: "ACS", cadence: "annual", status: "unreachable" }),
      source({ name: "BLS", cadence: "monthly", status: "pending" }),
      source({ name: "Special release", cadence: "as needed" }),
    ]);
    expect(groups.map((group) => group.label)).toEqual(["Monthly", "Yearly", "As needed"]);
    expect(groups[0].sources.map((entry) => entry.name)).toEqual(["BLS", "Zillow"]);
    expect(groups.flatMap((group) => group.sources)).toHaveLength(4);
  });

  it("groups yearly and annual under the same heading", () => {
    const groups = groupByCadence([
      source({ name: "A", cadence: "annual" }),
      source({ name: "B", cadence: "yearly" }),
    ]);
    expect(groups).toHaveLength(1);
    expect(groups[0].label).toBe("Yearly");
  });
});

describe("dayLabel", () => {
  it("reads the calendar day from the string, never through a local-time Date", () => {
    // 00:51 UTC is the previous evening in New York; the label stays the UTC day.
    expect(dayLabel("2026-09-26T00:51:05.932711Z")).toBe("Sep 26, 2026");
    expect(dayLabel("2025-09-11")).toBe("Sep 11, 2025");
  });

  it("says nothing rather than inventing a date", () => {
    expect(dayLabel(null)).toBe("—");
  });
});

describe("throughLabel", () => {
  it("names the month, so a 31 December end does not read as a whole year", () => {
    expect(throughLabel("2025-12-31")).toBe("Dec 2025");
    expect(throughLabel("2026-07-31")).toBe("Jul 2026");
    expect(throughLabel(null)).toBe("—");
  });
});

describe("stillUnderWay", () => {
  it("flags a period that ends after the build, by UTC day", () => {
    // HUD's FY2026 Fair Market Rents run to 30 September 2026.
    expect(stillUnderWay("2026-09-26T08:00:00Z", "2026-09-30")).toBe(true);
    expect(stillUnderWay("2026-09-26T08:00:00Z", "2026-09-26")).toBe(false);
    expect(stillUnderWay("2026-09-26T08:00:00Z", "2026-07-31")).toBe(false);
    expect(stillUnderWay("2026-09-26T08:00:00Z", null)).toBe(false);
  });
});

describe("nextRelease", () => {
  const calendar = {
    calendar_url: "https://example.gov/calendar",
    expected: [
      { day: "2026-10-28", precision: "day" as const, covers: "September 2026" },
      { day: "2027-03-01", precision: "month" as const, covers: "counties" },
    ],
  };

  it("puts a release already out and waiting first", () => {
    expect(nextLabel(source({ pending: "2027", pending_from: "2026-10-01" }), "2026-09-26")).toBe(
      "2027, from Oct 1, 2026",
    );
    expect(nextLabel(source({ pending: "2027" }), "2026-09-26")).toBe("2027");
  });

  it("reads the next date on the publisher's calendar from the reader's day", () => {
    expect(nextRelease(source(calendar), "2026-10-02")).toEqual({
      label: "Oct 28, 2026",
      detail: "September 2026",
    });
    expect(nextLabel(source(calendar), "2026-10-28")).toBe("Oct 28, 2026");
    // A month-precise date stays until its month ends, and prints no day.
    expect(nextLabel(source(calendar), "2026-10-29")).toBe("Mar 2027");
    expect(nextLabel(source(calendar), "2027-03-20")).toBe("Mar 2027");
  });

  it("says no date is announced when a calendar has run out or there is none", () => {
    expect(nextLabel(source(calendar), "2027-04-01")).toBe("No date announced");
    expect(nextLabel(source({}), "2026-10-02")).toBe("No date announced");
  });

  it("counts forward to a weekly release's day", () => {
    const weekly = source({ expected_weekly: "thursday", calendar_url: "https://x" });
    expect(nextRelease(weekly, "2026-10-02")).toEqual({
      label: "Oct 8, 2026",
      detail: "weekly, Thursdays",
    });
    expect(nextLabel(weekly, "2026-10-08")).toBe("Oct 8, 2026");
  });
});

describe("checkedDaysBefore", () => {
  it("counts whole UTC days between the last check and the build", () => {
    expect(checkedDaysBefore("2026-09-26T08:00:00Z", "2026-09-26T00:51:00Z")).toBe(0);
    expect(checkedDaysBefore("2026-10-05T08:00:00Z", "2026-09-26T00:51:00Z")).toBe(9);
    expect(checkedDaysBefore("2026-09-26T08:00:00Z", null)).toBeNull();
  });
});

describe("STATUS_COPY", () => {
  it("never claims an untracked source was checked", () => {
    // Since #350 a fixed-address source records its checks and reads "Current"; what
    // is left untracked is pinned or imported by hand, and nothing checks it.
    expect(STATUS_COPY.not_tracked.means).toContain("no recorded check");
    expect(STATUS_COPY.not_tracked.means).not.toMatch(/\bchecked\b/);
  });
});

describe("builtAgo", () => {
  it("counts whole UTC days since the build, as a reader would say it", () => {
    const built = "2026-09-26T08:00:00Z";
    expect(builtAgo(built, new Date("2026-09-26T23:59:00Z"))).toBe("today");
    expect(builtAgo(built, new Date("2026-09-27T00:01:00Z"))).toBe("yesterday");
    expect(builtAgo(built, new Date("2026-10-06T12:00:00Z"))).toBe("10 days ago");
  });

  it("never reads a clock set behind the build as the future", () => {
    expect(builtAgo("2026-09-26T08:00:00Z", new Date("2026-09-20T00:00:00Z"))).toBe("today");
  });
});

describe("STATUS_COPY", () => {
  it("says every status is as of the build, not as of the reading", () => {
    for (const status of ["current", "pending", "unreachable"] as const) {
      expect(STATUS_COPY[status].means).toMatch(/^When this page was built/);
    }
  });
});

describe("coversState", () => {
  it("serves a state its own and both states' sources, and national figures", () => {
    expect(coversState("nj_pa", "PA")).toBe(true);
    expect(coversState("national", "PA")).toBe(true);
    expect(coversState("pa", "PA")).toBe(true);
    expect(coversState("nj", "PA")).toBe(false);
    expect(coversState("pa", "NJ")).toBe(false);
  });
});

describe("shownStatus (Milestone 71)", () => {
  it("says a source downloaded by hand is that, not untracked", () => {
    expect(shownStatus({ status: "not_tracked", manual: true })).toBe("by_hand");
    expect(STATUS_COPY.by_hand.label).toBe("Downloaded by hand");
  });
  it("keeps every other status as the warehouse gave it", () => {
    expect(shownStatus({ status: "not_tracked", manual: false })).toBe("not_tracked");
    expect(shownStatus({ status: "current", manual: true })).toBe("current");
  });
  it("calls the newest edition that, not current (critique FR6)", () => {
    expect(STATUS_COPY.current.label).toBe("Latest edition");
  });
});

describe("coverageSplit", () => {
  it("counts each source once, with national series as shared", () => {
    const sources = (["nj_pa", "nj_pa", "national", "nj", "nj", "pa"] as const).map((coverage) => ({ coverage }));
    expect(coverageSplit(sources)).toEqual({ shared: 3, nj: 2, pa: 1 });
  });
});
