// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";

import { PlacePicker } from "./PlacePicker";

afterEach(cleanup);

const entries = [
  { id: 1, name: "California", detail: "Borough in Washington County, PA", level: "municipality" },
  { id: 2, name: "Hoboken", detail: "City in Hudson County, NJ", level: "municipality" },
];

const typeInto = (text: string) => {
  render(<PlacePicker entries={entries} onPick={() => {}} label="Search" placeholder="" name="q" />);
  const box = screen.getByRole("combobox");
  fireEvent.focus(box);
  fireEvent.change(box, { target: { value: text } });
};

it("heads the places sharing an uncovered state's name with the notice, in one dropdown", () => {
  typeInto("California");
  const notice = screen.getByRole("status");
  const list = screen.getByRole("listbox");
  expect(notice.textContent).toContain("California isn't covered yet");
  // Both in the one positioned dropdown, the notice first: never two panels drawn over each other.
  expect(notice.closest(".search-results")).toBe(list.closest(".search-results"));
  expect(notice.compareDocumentPosition(list) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  expect(screen.getByRole("option").textContent).toContain("Washington County, PA");
});

it("names the covered states when nothing matches", () => {
  typeInto("zzzz");
  expect(screen.getByRole("status").textContent).toMatch(/No place by that name in New Jersey and Pennsylvania/);
  expect(screen.queryByRole("listbox")).toBeNull();
});

it("chooses nothing in advance under an uncovered state's notice, so Enter does not open the borough", () => {
  let picked: string | null = null;
  render(<PlacePicker entries={entries} onPick={(e) => { picked = e.name; }} label="Search" placeholder="" name="q" />);
  const box = screen.getByRole("combobox");
  fireEvent.focus(box);
  fireEvent.change(box, { target: { value: "California" } });
  fireEvent.keyDown(box, { key: "Enter" });
  expect(picked).toBeNull();
  fireEvent.keyDown(box, { key: "ArrowDown" });
  fireEvent.keyDown(box, { key: "Enter" });
  expect(picked).toBe("California");
});

it("offers a near miss for a typo, chosen only on purpose", () => {
  let picked: string | null = null;
  render(<PlacePicker entries={entries} onPick={(e) => { picked = e.name; }} label="Search" placeholder="" name="q" />);
  const box = screen.getByRole("combobox");
  fireEvent.focus(box);
  fireEvent.change(box, { target: { value: "Hobokn" } });
  expect(screen.getByText(/Did you mean/)).toBeTruthy();
  expect(screen.getByRole("option").textContent).toContain("Hoboken");
  fireEvent.keyDown(box, { key: "Enter" });
  expect(picked).toBeNull();
});

it("adds the caller's way forward to the no-match message", () => {
  render(<PlacePicker entries={entries} onPick={() => {}} label="Search" placeholder="" name="q" emptyAction={<a href="/atlas?budget=1">Or start from a budget</a>} />);
  const box = screen.getByRole("combobox");
  fireEvent.focus(box);
  fireEvent.change(box, { target: { value: "zzzz" } });
  expect(screen.getByRole("link", { name: "Or start from a budget" })).toBeTruthy();
});
