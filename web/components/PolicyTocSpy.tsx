"use client";

import { useEffect, useRef } from "react";

/**
 * Marks the section being read in a policy's list of sections (Milestone 71). The list is
 * server-rendered and works without this; this only moves `aria-current` as the reader
 * scrolls, to the last section whose top has passed just under the site's bar.
 */
export function PolicyTocSpy() {
  const mark = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    const nav = mark.current?.closest("nav");
    const links = [...(nav?.querySelectorAll<HTMLAnchorElement>("a[href^='#']") ?? [])];
    const sections = links.map((a) => document.getElementById(a.hash.slice(1))).filter((s): s is HTMLElement => s !== null);
    let frame = 0;
    const update = () => {
      // Just below where a section jumped to lands (the page's scroll padding), so that
      // section counts at once and a short one after it does not.
      const line = (document.querySelector(".bar")?.getBoundingClientRect().bottom ?? 0) + 160;
      const atEnd = window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 2;
      const current = atEnd ? sections.at(-1) : sections.filter((s) => s.getBoundingClientRect().top <= line).at(-1);
      for (const a of links) {
        if (current && a.hash === `#${current.id}`) a.setAttribute("aria-current", "location");
        else a.removeAttribute("aria-current");
      }
    };
    const schedule = () => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(update);
    };
    update();
    window.addEventListener("scroll", schedule, { passive: true });
    window.addEventListener("resize", schedule);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("scroll", schedule);
      window.removeEventListener("resize", schedule);
    };
  }, []);
  return <span ref={mark} hidden />;
}
