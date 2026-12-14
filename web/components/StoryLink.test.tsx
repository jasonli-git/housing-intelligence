// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";

const path = vi.hoisted(() => ({ current: "/tax" }));
vi.mock("next/navigation", () => ({ usePathname: () => path.current }));

import { StoryLink } from "./StoryLink";

afterEach(cleanup);

it("hands on with the story's screenshot card: its title and one line, no state label", () => {
  path.current = "/tax";
  render(<StoryLink href="/stories/same-house-different-tax-bill" />);
  const link = screen.getByRole("link");
  expect(link.getAttribute("href")).toBe("/stories/same-house-different-tax-bill");
  expect(link.textContent).toContain("Same house, different tax bill");
  expect(link.textContent).not.toMatch(/across|Visual story/);
  expect(link.querySelectorAll("img")).toHaveLength(2);
});

it("hides on the story it points at, and for a story that no longer exists", () => {
  path.current = "/stories/who-moves-in";
  const { container } = render(<StoryLink href="/stories/who-moves-in" />);
  expect(container.innerHTML).toBe("");
  path.current = "/tax";
  render(<StoryLink href="/stories/how-data-gets-rewritten" />);
  expect(screen.queryByRole("link")).toBeNull();
});
