import { describe, expect, it } from "vitest";

import { featuredStory } from "./featuredStory";
import { LIBRARY_STORIES, storySlug } from "./storyLibrary";
import type { Posting } from "./storyRegister";

const [a, b, c] = LIBRARY_STORIES.map(storySlug);
const order: Posting[] = [
  { date: "2026-11-20", slug: a, state: "posted" },
  { date: "2026-11-27", slug: b, state: "scheduled" },
  { date: "2026-12-04", slug: c, state: "planned" },
];

describe("featuredStory", () => {
  it("is the newest post whose day has come", () => {
    expect(storySlug(featuredStory("2026-11-26", order))).toBe(a);
  });
  it("counts a scheduled post from its day", () => {
    expect(storySlug(featuredStory("2026-11-27", order))).toBe(b);
  });
  it("never counts a planned post", () => {
    expect(storySlug(featuredStory("2026-12-10", order))).toBe(b);
  });
  it("falls back to the newest story before anything is posted", () => {
    expect(featuredStory("2026-01-01", order)).toBe(LIBRARY_STORIES.at(-1));
  });
});
