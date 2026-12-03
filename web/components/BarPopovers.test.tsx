// @vitest-environment jsdom
import { cleanup, fireEvent, render } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";
import { BarPopovers } from "./BarPopovers";

afterEach(cleanup);

function bar() {
  const { container } = render(<>
    <nav className="bar"><BarPopovers />
      <details className="menu"><summary>Menu</summary><a href="/x">X</a></details>
      <details className="terms"><summary>Terms</summary><p>Text</p></details>
    </nav>
    <main><button>Outside</button></main>
  </>);
  const [menu, terms] = [...container.querySelectorAll("details")];
  return { menu, terms, outside: container.querySelector("main button")! };
}

it("closes an open disclosure on a press outside it, not inside", () => {
  const { menu, outside } = bar();
  menu.open = true;
  fireEvent.pointerDown(menu.querySelector("a")!);
  expect(menu.open).toBe(true);
  fireEvent.pointerDown(outside);
  expect(menu.open).toBe(false);
});

it("closes on Escape and gives focus back to its button", () => {
  const { menu } = bar();
  menu.open = true;
  menu.querySelector("a")!.focus();
  fireEvent.keyDown(document, { key: "Escape" });
  expect(menu.open).toBe(false);
  expect(document.activeElement).toBe(menu.querySelector("summary"));
});

it("closes when focus moves out of it", () => {
  const { menu, outside } = bar();
  menu.open = true;
  fireEvent.focusOut(menu.querySelector("a")!, { relatedTarget: outside });
  expect(menu.open).toBe(false);
});

it("keeps one open at a time", () => {
  const { menu, terms } = bar();
  menu.open = true;
  terms.open = true;
  fireEvent(terms, new Event("toggle"));
  expect(menu.open).toBe(false);
  expect(terms.open).toBe(true);
});
