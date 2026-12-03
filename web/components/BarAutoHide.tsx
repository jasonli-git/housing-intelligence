"use client";

import { useEffect, useRef } from "react";

/**
 * On a phone the sticky bar is two rows once its search shows, 97px of an 812px screen,
 * and it covered what the reader scrolled to (critique 2026-12-01). It now tucks away
 * while the reader scrolls down and comes back on the first scroll up, the way a phone
 * browser's own address bar does. It stays put while anything in it is open or focused:
 * the Menu, the terms, or a search being typed.
 */
export function BarAutoHide() {
  const ref = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    const bar = ref.current?.closest<HTMLElement>(".bar");
    if (!bar) return;
    const phone = window.matchMedia("(max-width: 760px)");
    let last = window.scrollY;
    const onScroll = () => {
      const y = window.scrollY, moved = y - last;
      if (Math.abs(moved) < 6) return;
      last = y;
      // A search being typed or an open disclosure keeps it; a button that merely kept focus
      // after closing the Menu does not (critique 2026-12-03).
      const typing = document.activeElement instanceof HTMLInputElement && bar.contains(document.activeElement);
      const busy = typing || bar.querySelector("details[open]") !== null;
      if (phone.matches && moved > 0 && y > bar.offsetHeight * 2 && !busy) bar.setAttribute("data-tucked", "");
      else if (moved < 0 || !phone.matches) bar.removeAttribute("data-tucked");
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => { window.removeEventListener("scroll", onScroll); bar.removeAttribute("data-tucked"); };
  }, []);
  return <span ref={ref} hidden />;
}
