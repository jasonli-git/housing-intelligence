"use client";

import { useEffect, useRef } from "react";

/**
 * The bar's disclosures (the Menu and the non-commercial terms) are native `<details>`, which
 * close only from their own button. They now close the way a menu is expected to (critique
 * 2026-12-03): a press anywhere outside, Escape, or focus moving out of them. Only one is
 * open at a time, so on a phone the terms no longer open on top of the Menu.
 */
export function BarPopovers() {
  const ref = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    const bar = ref.current?.closest<HTMLElement>(".bar");
    if (!bar) return;
    const open = () => [...bar.querySelectorAll<HTMLDetailsElement>("details[open]")];
    const press = (event: PointerEvent) => {
      for (const d of open()) if (!(event.target instanceof Node && d.contains(event.target))) d.open = false;
    };
    const key = (event: KeyboardEvent) => {
      if (event.key !== "Escape") return;
      const d = open().find((x) => x.contains(document.activeElement)) ?? open()[0];
      if (!d) return;
      d.open = false;
      d.querySelector("summary")?.focus();
    };
    const leave = (event: FocusEvent) => {
      const d = (event.target as Element | null)?.closest?.("details");
      const next = event.relatedTarget;
      if (d?.open && next instanceof Node && !d.contains(next)) d.open = false;
    };
    // `toggle` does not bubble, so it is caught on the way down.
    const toggled = (event: Event) => {
      const d = event.target;
      if (!(d instanceof HTMLDetailsElement) || !d.open) return;
      for (const other of open()) if (other !== d) other.open = false;
    };
    document.addEventListener("pointerdown", press);
    document.addEventListener("keydown", key);
    bar.addEventListener("focusout", leave);
    bar.addEventListener("toggle", toggled, true);
    return () => {
      document.removeEventListener("pointerdown", press);
      document.removeEventListener("keydown", key);
      bar.removeEventListener("focusout", leave);
      bar.removeEventListener("toggle", toggled, true);
    };
  }, []);
  return <span ref={ref} hidden />;
}
