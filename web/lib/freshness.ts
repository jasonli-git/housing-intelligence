/**
 * The freshness page's wording and ordering (Milestone 27, `GET /freshness`).
 *
 * The page exists because *checked today* must never read as *measured today*: a source
 * asked yesterday can still describe last year. So every row keeps three dates apart —
 * the newest period its figures describe, when the site last asked the publisher, and
 * when the data was downloaded — and no date is invented where the source gave none.
 *
 * Dates are labels, sliced from ISO strings rather than parsed into a `Date`, the same
 * rule `lib/periods.ts` keeps: a UTC timestamp formatted in a reader's timezone moves a
 * day for half the world. Only `checkedDaysBefore` does arithmetic, and it does it on
 * UTC calendar days read out of the strings.
 */

import type { FreshnessStatus, SourceCoverage, SourceFreshness } from "@/lib/api";
import { monthLabel } from "@/lib/periods";

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

/**
 * What the page shows for a source's status. The warehouse's four, plus one it cannot
 * know: a source downloaded by hand (config `manual`) has no automated check, which is a
 * different fact from an edition pinned on purpose, so it reads as its own (Milestone 71,
 * critique FR7: Zillow's monthly files read "not tracked").
 */
export type ShownStatus = FreshnessStatus | "by_hand";

export function shownStatus(source: Pick<SourceFreshness, "status" | "manual">): ShownStatus {
  return source.manual && source.status === "not_tracked" ? "by_hand" : source.status;
}

/** Plain wording for each status: a short label, and what it means for a reader. */
export const STATUS_COPY: Record<ShownStatus, { label: string; means: string }> = {
  current: {
    // "Latest edition", not "Current" (critique FR6): a 2023 survey can be the newest
    // there is, and "current" read as recent.
    label: "Latest edition",
    means:
      "When this page was built, the last check had found nothing newer released. The " +
      "newest edition can still describe a year or more ago.",
  },
  pending: {
    label: "Newer release waiting",
    means:
      "When this page was built, the publisher had released a newer edition the site does " +
      "not use yet: it takes effect on a later date, or it is reviewed by hand first. The " +
      "site keeps showing the edition it has until then.",
  },
  unreachable: {
    label: "Could not reach",
    means:
      "When this page was built, the last check could not reach the publisher, so these " +
      "are the figures from the last time it could.",
  },
  by_hand: {
    label: "Downloaded by hand",
    means:
      "The publisher does not let scripts fetch these files, so they are downloaded by " +
      "hand and there is no recorded check for newer editions. “We downloaded” says when.",
  },
  not_tracked: {
    // Deliberately pinned editions. A source that serves one file at a fixed address
    // records each check since #350 and reads "Latest edition".
    label: "Not checked for newer",
    means:
      "The site has no recorded check for newer editions: the source is pinned to an " +
      "edition on purpose. This status is not a currentness guarantee.",
  },
};

// Problems first, so a reader scanning for trouble finds it at the top.
const ORDER: Record<ShownStatus, number> = {
  unreachable: 0,
  pending: 1,
  current: 2,
  by_hand: 3,
  not_tracked: 4,
};

/** Sources in the order the page shows them: by status, then by name. */
export function sortForDisplay(sources: SourceFreshness[]): SourceFreshness[] {
  return [...sources].sort(
    (a, b) => ORDER[shownStatus(a)] - ORDER[shownStatus(b)] || a.name.localeCompare(b.name),
  );
}

export type CadenceGroup = { cadence: string; label: string; sources: SourceFreshness[] };

const CADENCE_ORDER = ["weekly", "monthly", "quarterly", "semiannual", "annual"];
const CADENCE_LABELS: Record<string, string> = {
  semiannual: "Twice a year",
  weekly: "Weekly",
  monthly: "Monthly",
  quarterly: "Quarterly",
  annual: "Yearly",
};

/** Group by publisher update frequency, keeping attention-needed sources first in each table. */
export function groupByCadence(sources: SourceFreshness[]): CadenceGroup[] {
  const groups = new Map<string, SourceFreshness[]>();
  for (const source of sortForDisplay(sources)) {
    const raw = source.cadence.trim().toLowerCase();
    const cadence = raw === "yearly" ? "annual" : raw || "unspecified";
    const members = groups.get(cadence) ?? [];
    members.push(source);
    groups.set(cadence, members);
  }
  return [...groups.entries()]
    .sort(([a], [b]) => {
      const aOrder = CADENCE_ORDER.indexOf(a);
      const bOrder = CADENCE_ORDER.indexOf(b);
      return (aOrder < 0 ? CADENCE_ORDER.length : aOrder) -
        (bOrder < 0 ? CADENCE_ORDER.length : bOrder) || a.localeCompare(b);
    })
    .map(([cadence, members]) => ({
      cadence,
      label: CADENCE_LABELS[cadence] ?? cadence.replace(/^./, (letter) => letter.toUpperCase()),
      sources: members,
    }));
}

/** "Sep 26, 2026" from "2026-09-26" or "2026-09-26T00:51:05Z"; "—" for nothing. */
export function dayLabel(iso: string | null): string {
  if (!iso) return "—";
  const month = Number(iso.slice(5, 7));
  return `${MONTHS[month - 1]} ${Number(iso.slice(8, 10))}, ${iso.slice(0, 4)}`;
}

/** The newest period a source's figures describe, at month precision: "Jul 2026". */
export function throughLabel(periodEnd: string | null): string {
  return periodEnd ? monthLabel(periodEnd) : "—";
}

/**
 * Whether a source's newest period ends after the page was built. Figures set in advance —
 * a Fair Market Rent year (Oct–Sep), an income-limit year — describe a period still under
 * way, and "through Sep 2026" printed on Sep 26 without saying so reads as measured to a
 * date not yet reached. Compared as ISO day strings, like everything else here.
 */
export function stillUnderWay(generatedAt: string, periodEnd: string | null): boolean {
  return periodEnd !== null && periodEnd.slice(0, 10) > generatedAt.slice(0, 10);
}

const WEEKDAYS = ["sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday"];

export type NextRelease = { label: string; detail: string | null };

/**
 * What comes next, only where the publisher itself has said (#298): a release already
 * out and waiting to take effect ("2027, from Oct 1, 2026"); else the first date on
 * the publisher's calendar not yet past on `today` (an ISO day, the reader's); else the
 * next day a weekly release keeps; else that no date is announced — never a date guessed
 * from history.
 */
export function nextRelease(source: SourceFreshness, today: string): NextRelease {
  if (source.pending) {
    return {
      label: source.pending_from ? `${source.pending}, from ${dayLabel(source.pending_from)}` : source.pending,
      detail: "published, not yet in force",
    };
  }
  const upcoming = (source.expected ?? []).find((r) =>
    r.precision === "month" ? r.day.slice(0, 7) >= today.slice(0, 7) : r.day >= today,
  );
  if (upcoming) {
    return {
      label: upcoming.precision === "month" ? monthLabel(upcoming.day) : dayLabel(upcoming.day),
      detail: upcoming.covers,
    };
  }
  if (source.expected_weekly) {
    const want = WEEKDAYS.indexOf(source.expected_weekly);
    const day = new Date(`${today}T00:00:00Z`);
    day.setUTCDate(day.getUTCDate() + ((want - day.getUTCDay() + 7) % 7));
    return {
      label: dayLabel(day.toISOString().slice(0, 10)),
      detail: `weekly, ${source.expected_weekly[0].toUpperCase()}${source.expected_weekly.slice(1)}s`,
    };
  }
  // One wording for a calendar run out and a publisher with none: either way the
  // publisher has announced no date, and the Census Bureau, say, keeps a calendar it has
  // not yet filled in for the next ACS edition.
  return { label: "No date announced", detail: null };
}

/** The label alone, for a plain cell. */
export function nextLabel(source: SourceFreshness, today: string): string {
  return nextRelease(source, today).label;
}

function utcDay(iso: string): number {
  return Date.UTC(Number(iso.slice(0, 4)), Number(iso.slice(5, 7)) - 1, Number(iso.slice(8, 10)));
}

/** Whole UTC days between when a source was last asked and when this page was built. */
export function checkedDaysBefore(generatedAt: string, checkedAt: string | null): number | null {
  if (!checkedAt) return null;
  return Math.round((utcDay(generatedAt) - utcDay(checkedAt)) / 86_400_000);
}

// A week's refresh plus a day's grace: past this, "last checked" is old enough that a
// reader should be told rather than left to do the subtraction.
export const STALE_CHECK_DAYS = 8;

/**
 * How long ago a page was built, beside its build date: "today", "3 days ago". The page
 * is a snapshot, rebuilt when a figure or a source's status changes, so a quiet stretch
 * leaves it as it was, and its age is what tells a reader how far "Current" reaches
 * (ARCHITECTURE #233). Counted in UTC days, like every other date here.
 */
export function builtAgo(generatedAt: string, now: Date): string {
  const today = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate());
  const days = Math.max(0, Math.round((today - utcDay(generatedAt)) / 86_400_000));
  if (days === 0) return "today";
  if (days === 1) return "yesterday";
  return `${days} days ago`;
}

/** Whose places a source covers, in words (Milestone 70). */
export const COVERAGE_LABEL: Record<SourceCoverage, string> = {
  nj_pa: "New Jersey and Pennsylvania",
  nj: "New Jersey only",
  pa: "Pennsylvania only",
  national: "National figures only",
};

/** The same, as postal codes for the table's source column (the full name stays for
 *  screen readers). National series serve both states' pages. */
export const COVERAGE_SHORT: Record<SourceCoverage, string> = {
  nj_pa: "NJ PA",
  nj: "NJ",
  pa: "PA",
  national: "US",
};

/** Whether a source serves a reader looking at one state: national figures serve both. */
export function coversState(coverage: SourceCoverage, state: "NJ" | "PA"): boolean {
  return coverage !== (state === "NJ" ? "pa" : "nj");
}

/** The sources split by which state's pages they reach, each counted once: national series
 *  (the mortgage rate) reach both states' pages, so they count as shared. */
export function coverageSplit(sources: readonly { coverage: SourceCoverage }[]): { shared: number; nj: number; pa: number } {
  const nj = sources.filter((s) => s.coverage === "nj").length;
  const pa = sources.filter((s) => s.coverage === "pa").length;
  return { shared: sources.length - nj - pa, nj, pa };
}
