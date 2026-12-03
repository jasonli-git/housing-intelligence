"use client";

import { useEffect, useRef, type ReactNode } from "react";

/**
 * MOCK (2026-11-11): a `<details>` menu that also opens while a mouse rests on it. Click and
 * keyboard still toggle it; touch screens, which have no hover, only tap. A short delay on
 * leaving lets the pointer cross the gap between the button and the panel.
 *
 * A pointer that opens the menu by hovering usually clicks next, and the click used to
 * toggle it straight shut, so the Menu seemed to ignore it (critique 2026-12-01). A click
 * on the button of a menu that hover opened now keeps it open; the next click closes it.
 */
export function HoverMenu({ className, children }: { className: string; children: ReactNode }) {
  const ref = useRef<HTMLDetailsElement>(null);
  const timer = useRef<number | undefined>(undefined);
  useEffect(() => {
    const el = ref.current;
    if (!el || !window.matchMedia("(hover: hover) and (pointer: fine)").matches) return;
    let byHover = false;
    const enter = () => { window.clearTimeout(timer.current); if (!el.open) { el.open = true; byHover = true; } };
    const leave = () => { timer.current = window.setTimeout(() => { if (!el.contains(document.activeElement)) { el.open = false; byHover = false; } }, 180); };
    const click = (event: MouseEvent) => {
      if (!(event.target instanceof Element) || event.target.closest("summary")?.parentElement !== el) return;
      if (byHover && el.open) event.preventDefault();
      byHover = false;
    };
    el.addEventListener("mouseenter", enter);
    el.addEventListener("mouseleave", leave);
    el.addEventListener("click", click);
    return () => { el.removeEventListener("mouseenter", enter); el.removeEventListener("mouseleave", leave); el.removeEventListener("click", click); window.clearTimeout(timer.current); };
  }, []);
  return <details ref={ref} className={className}>{children}</details>;
}
