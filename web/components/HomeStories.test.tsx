// @vitest-environment jsdom
import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";
import { HomeStories } from "./HomeStories";
import { EDITOR_PICKS, LIBRARY_STORIES, storyBySlug } from "@/lib/storyLibrary";

afterEach(cleanup);

it("shows three real stories by title, each its own link, and the way to the rest", () => {
  render(<HomeStories />);
  const section = screen.getByRole("region", { name: "Visual stories" });
  const stories = within(section).getAllByRole("listitem");
  expect(stories).toHaveLength(3);
  const picks = EDITOR_PICKS.slice(0, 3).map(storyBySlug);
  expect(stories.map((s) => within(s).getByRole("heading").textContent)).toEqual(picks.map((p) => p.title));
  expect(stories.map((s) => within(s).getByRole("link").getAttribute("href"))).toEqual(picks.map((p) => p.href));
  expect(within(section).getByRole("link", { name: `All ${LIBRARY_STORIES.length} stories →` }).getAttribute("href")).toBe("/stories");
});

it("leaves out the story the first screen already features", () => {
  render(<HomeStories exclude={EDITOR_PICKS[0]} />);
  const hrefs = within(screen.getByRole("list")).getAllByRole("link").map((a) => a.getAttribute("href"));
  expect(hrefs).toHaveLength(3);
  expect(hrefs).not.toContain(storyBySlug(EDITOR_PICKS[0]).href);
});
