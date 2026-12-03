"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";

import s from "./RegionMap.module.css";
import { unpack, type PackedOutline } from "@/lib/mapdata";
import type { Outline } from "@/lib/globe";
import { COVERAGE_HOME, COVERAGE_REGIONS, coverageScene, regionViewport, STATE_DESTINATIONS, stateLabels, type CoverageRegion, type CoverageViewport } from "@/lib/coverageMap";
import { DIVISION_PRICE_SOURCE, DIVISION_STATES, type RegionPanel } from "@/lib/regionFigures";

export type CoveredCard = { code: string; name: string; path: string; towns: number; examples: { name: string; href: string }[] };

const REGIONS = Object.keys(COVERAGE_REGIONS) as CoverageRegion[];
const regionOf = (code: string) => REGIONS.find((r) => (COVERAGE_REGIONS[r] as readonly string[]).includes(code)) ?? null;
const percent = (share: number) => `${Math.round(share * 100)}%`;

/**
 * The home page's map (Milestone 67, ARCHITECTURE #539): the country in the coverage
 * artwork's style, explored one level deep by Census region. A region button, or a click
 * on any state outside the covered ones, zooms to that region and shows its figures
 * beside the map; a covered state is a link to its own page. No dragging and no free
 * zoom: anything further is the housing map's job, linked from the panel.
 *
 * The outlines load once the band nears the screen, as the coverage map's did. Figures
 * arrive as props, computed on the server at build time.
 */
export function RegionMap({ panels, covered }: { panels: RegionPanel[]; covered: CoveredCard[] }) {
  const [outlines, setOutlines] = useState<Outline[]>([]);
  const [failed, setFailed] = useState(false);
  const [region, setRegion] = useState<CoverageRegion | null>(null);
  const stage = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const controller = new AbortController();
    let started = false;
    const load = () => {
      if (started) return;
      started = true;
      fetch("/states.json", { signal: controller.signal })
        .then((response) => (response.ok ? response.json() : Promise.reject(response.status)))
        .then((body: { outlines: PackedOutline[] }) => {
          if (controller.signal.aborted) return;
          if (!body.outlines?.length) throw new Error("No state outlines");
          setOutlines(unpack(body.outlines));
        })
        .catch(() => { if (!controller.signal.aborted) setFailed(true); });
    };
    const observer = typeof IntersectionObserver !== "undefined"
      ? new IntersectionObserver((entries) => { if (entries.some((e) => e.isIntersecting)) { load(); observer?.disconnect(); } }, { rootMargin: "300px" })
      : null;
    if (observer && stage.current) observer.observe(stage.current);
    else load();
    return () => { observer?.disconnect(); controller.abort(); };
  }, []);

  const drawing = useMemo(() => coverageScene(outlines), [outlines]);
  const labels = useMemo(() => stateLabels(outlines), [outlines]);
  const views = useMemo(() => Object.fromEntries(REGIONS.map((r) => [r, regionViewport(outlines, r)])) as Record<CoverageRegion, CoverageViewport | null>, [outlines]);
  const viewport = (region && views[region]) || COVERAGE_HOME;
  const panel = region ? panels.find((p) => p.name === region) : undefined;
  const here = region ? covered.filter((c) => regionOf(c.code) === region) : [];
  const choose = (next: CoverageRegion | null) => setRegion((current) => (current === next ? null : next));

  return <div className={s.wrap} data-region={region ?? "all"}>
    <div className={s.bar} role="group" aria-label="Show a part of the country">
      <button type="button" aria-pressed={region === null} onClick={() => setRegion(null)}>All</button>
      {REGIONS.map((r) => <button key={r} type="button" aria-pressed={region === r} aria-controls="region-panel" onClick={() => choose(r)}>{r}</button>)}
    </div>
    <div className={s.body}>
      <div ref={stage} className={s.stage}>
        {drawing ? <svg className={s.map} viewBox="0 0 900 480" role="group" aria-label={region ? `Map of the ${region}` : "Map of the contiguous United States"}>
          <defs><pattern id="region-map-stipple" width="7" height="7" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".55" /></pattern></defs>
          <g className={s.view} style={{ transform: `translate(${viewport.x}px, ${viewport.y}px) scale(${viewport.scale})` }}>
            {drawing.states.map((state) => {
              const code = String(state.id), home = regionOf(code), destination = STATE_DESTINATIONS[code];
              const inside = region === null || home === region;
              return destination
                ? <Link key={code} href={destination} className={s.covered} data-in={inside} aria-label={`${state.name}: housing figures for every town`}><path d={state.base} pathLength="1" /></Link>
                : <path key={code} className={s.state} data-in={inside} d={state.base} pathLength="1" aria-hidden="true" onClick={() => home && choose(home)} />;
            })}
            {/* A zoomed region names its states; the whole country is left unlabelled. */}
            {region && <g className={s.labels} aria-hidden="true" style={{ fontSize: `${11 / viewport.scale}px` }}>
              {labels.filter((l) => regionOf(l.code) === region).map((l) => <text key={l.code} x={l.x} y={l.y}>{l.code}</text>)}
            </g>}
          </g>
          <g className={s.guides} aria-hidden="true">
            <path d="M38 393H862M86 44V425M814 44V425" />
          </g>
        </svg> : <div className={s.placeholder}><p>{failed ? "The map didn't load. The regions' figures are still here." : "Loading the map…"}</p></div>}
        <p className={s.key}><i aria-hidden="true" />Filled: figures for every town. Others: regional figures only. Alaska and Hawaii not shown.</p>
      </div>

      <section id="region-panel" className={s.panel} aria-live="polite" aria-label={region ? `${region} figures` : "Regions"}>
        {panel ? <>
          <h3>{panel.name}</h3>
          {panel.prices.length > 0 && <div className={s.block}>
            <h4>Existing homes, price change in a year</h4>
            <ul className={s.prices}>{panel.prices.map((d) => <li key={d.name}><span>{d.name}{DIVISION_STATES[d.name] && <small className={s.states}>{DIVISION_STATES[d.name]}</small>}</span><b>{d.change}</b></li>)}</ul>
            <p className={s.cite}>Same homes resold, {panel.prices[0].period} · <a href={DIVISION_PRICE_SOURCE.href} target="_blank" rel="noreferrer noopener">{DIVISION_PRICE_SOURCE.name}</a></p>
          </div>}
          <dl className={s.figures}>
            {panel.figures.map((f) => <div key={f.id}>
              <dt>{f.label}</dt>
              <dd><b>{f.value}</b>{f.change && <span>{f.change} in a year</span>}</dd>
              <dd className={s.cite}>{f.period} · <a href={f.source.href} target="_blank" rel="noreferrer noopener">{f.source.name}</a>{f.id === "sales" && panel.salesShare !== null && <> · {percent(panel.salesShare)} of US new-home sales</>}</dd>
            </div>)}
          </dl>
          {here.length > 0 ? <div className={s.cards}>
            <h4>Every town, in detail</h4>
            {here.map((c) => <div key={c.code} className={s.card}>
              <Link href={c.path}><b>{c.name}</b> <span>{c.towns.toLocaleString("en-US")} towns →</span></Link>
              <p>Try {c.examples.map((e, i) => <span key={e.href}>{i ? " or " : ""}<Link href={e.href} prefetch={false}>{e.name}</Link></span>)}</p>
            </div>)}
          </div> : <p className={s.later}>Town-by-town figures cover {covered.map((c) => c.name).join(" and ")} so far.</p>}
        </> : <>
          <h3>Pick a part of the country</h3>
          <p className={s.intro}>How prices and new homes are moving in each Census region.</p>
          <ul className={s.overview}>
            {REGIONS.map((r) => { const p = panels.find((x) => x.name === r), price = p?.figures.find((f) => f.id === "price"); return <li key={r}>
              <button type="button" onClick={() => choose(r)} aria-controls="region-panel">
                <b>{r}</b>
                <span>{price ? <>New homes sell for about {price.value}</> : "Figures not loaded"}{p?.salesShare != null && <> · {percent(p.salesShare)} of US new-home sales</>}</span>
                <i aria-hidden="true">→</i>
              </button>
            </li>; })}
          </ul>
        </>}
        <Link className={s.more} href="/atlas">Open the full housing map →</Link>
      </section>
    </div>
  </div>;
}
