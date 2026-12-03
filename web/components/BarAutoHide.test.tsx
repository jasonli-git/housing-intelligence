// @vitest-environment jsdom
import { cleanup, render } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { BarAutoHide } from "./BarAutoHide";

let phone = true;
beforeEach(() => {
  phone = true;
  vi.stubGlobal("matchMedia", (query: string) => ({ get matches() { return phone; }, media: query, addEventListener() {}, removeEventListener() {} }));
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); window.scrollY = 0; });

const scrollTo = (y: number) => { Object.defineProperty(window, "scrollY", { value: y, configurable: true, writable: true }); window.dispatchEvent(new Event("scroll")); };

function bar() {
  const { container } = render(<nav className="bar"><BarAutoHide /><input aria-label="Search" /><button>Theme</button></nav>);
  return container.querySelector<HTMLElement>(".bar")!;
}

it("tucks the bar away scrolling down on a phone and brings it back scrolling up", () => {
  const el = bar();
  scrollTo(600);
  expect(el.hasAttribute("data-tucked")).toBe(true);
  scrollTo(500);
  expect(el.hasAttribute("data-tucked")).toBe(false);
});

it("stays put while a search in it is being typed, and on wider screens", () => {
  const el = bar();
  el.querySelector("input")!.focus();
  scrollTo(600);
  expect(el.hasAttribute("data-tucked")).toBe(false);
  (document.activeElement as HTMLElement).blur();
  phone = false;
  scrollTo(1200);
  expect(el.hasAttribute("data-tucked")).toBe(false);
});

it("still tucks when a button only kept focus, as the Menu's does after closing", () => {
  const el = bar();
  el.querySelector("button")!.focus();
  scrollTo(600);
  expect(el.hasAttribute("data-tucked")).toBe(true);
});
