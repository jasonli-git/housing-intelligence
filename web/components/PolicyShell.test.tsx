// @vitest-environment jsdom
import { afterEach, expect, it } from "vitest";
import { cleanup, render, screen, within } from "@testing-library/react";

import { Out, PolicyBody, PolicySection } from "./PolicyShell";

afterEach(cleanup);

it("lists every section from the sections themselves, and keeps each heading's name its title", () => {
  render(
    <PolicyBody>
      <PolicySection id="a" title="Who runs this site"><p>One.</p></PolicySection>
      <PolicySection id="b" title="No warranty"><p>Two.</p></PolicySection>
    </PolicyBody>,
  );
  const list = screen.getByRole("navigation", { name: "On this page" });
  expect(within(list).getAllByRole("link").map((a) => [a.textContent, a.getAttribute("href")])).toEqual([
    ["Who runs this site", "#a"],
    ["No warranty", "#b"],
  ]);
  expect(screen.getByRole("heading", { name: "No warranty" })).toBeTruthy();
  expect(screen.getByRole("region", { name: "Who runs this site" }).id).toBe("a");
});

it("says when a link opens in a new tab", () => {
  render(<Out href="https://example.org/">its own privacy policy</Out>);
  const link = screen.getByRole("link");
  expect(link.getAttribute("target")).toBe("_blank");
  expect(link.textContent).toContain("(opens in a new tab)");
});
