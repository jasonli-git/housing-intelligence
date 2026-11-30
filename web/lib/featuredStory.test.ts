import { describe, expect, it } from "vitest";

import { easternDate, featurable, featuredOn } from "./featuredStory";
import { LIBRARY_STORIES, storySlug } from "./storyLibrary";
import type { Posting } from "./storyRegister";

const [a, b, c] = LIBRARY_STORIES.map(storySlug);
const order: Posting[] = [
  { date: "2026-11-20", slug: a, state: "posted" },
  { date: "2026-11-27", slug: b, state: "scheduled" },
  { date: "2026-12-04", slug: c, state: "planned" },
];

describe("featurable", () => {
  it("lists posted and scheduled stories with their title and page, never a planned one", () => {
    const list = featurable(order);
    expect(list.map((e) => [e.date, e.slug])).toEqual([["2026-11-20", a], ["2026-11-27", b]]);
    expect(list[0].title).toBe(LIBRARY_STORIES[0].title);
    expect(list[0].href).toBe(LIBRARY_STORIES[0].href);
  });
  it("leaves out a slug the library does not hold", () => {
    expect(featurable([{ date: "2026-11-20", slug: "no-such-story", state: "posted" }])).toEqual([]);
  });
});

describe("featuredOn", () => {
  const list = featurable(order);
  it("is the newest post whose day has come", () => {
    expect(featuredOn(list, "2026-11-26")?.slug).toBe(a);
  });
  it("counts a scheduled post from its day", () => {
    expect(featuredOn(list, "2026-11-27")?.slug).toBe(b);
    expect(featuredOn(list, "2026-12-10")?.slug).toBe(b);
  });
  it("is the first post before any day has come, and nothing with no posts", () => {
    expect(featuredOn(list, "2026-01-01")?.slug).toBe(a);
    expect(featuredOn([], "2026-11-30")).toBeUndefined();
  });
});

describe("easternDate", () => {
  it("is New York's date, not UTC's", () => {
    // 8 PM Eastern on November 29 is already November 30 in UTC.
    expect(easternDate(new Date("2026-11-30T01:00:00Z"))).toBe("2026-11-29");
    expect(easternDate(new Date("2026-11-30T14:00:00Z"))).toBe("2026-11-30");
  });
});
