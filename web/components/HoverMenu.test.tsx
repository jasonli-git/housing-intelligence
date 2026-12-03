// @vitest-environment jsdom
import { cleanup, fireEvent, render } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { HoverMenu } from "./HoverMenu";

beforeEach(() => {
  vi.stubGlobal("matchMedia", (query: string) => ({ matches: true, media: query, addEventListener() {}, removeEventListener() {} }));
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

function menu() {
  const { container } = render(<HoverMenu className="m"><summary>Menu</summary><a href="/x">X</a></HoverMenu>);
  return { details: container.querySelector("details")!, summary: container.querySelector("summary")! };
}

it("keeps a hover-opened menu open on the click that follows, and closes it on the next", () => {
  const { details, summary } = menu();
  fireEvent.mouseEnter(details);
  expect(details.open).toBe(true);
  // jsdom does not toggle <details> on a summary click; a prevented default is what keeps it open.
  expect(fireEvent.click(summary)).toBe(false);
  expect(fireEvent.click(summary)).toBe(true);
});

it("leaves a click without a hover first to toggle as usual", () => {
  const { summary } = menu();
  expect(fireEvent.click(summary)).toBe(true);
});
