/**
 * Finding a place by name (Milestone 17): the index `search.json` is built from, and the
 * matching the search box does over it in the browser.
 *
 * Every result carries what tells it apart — a municipality's legal type and county,
 * because New Jersey has two Boontons in Morris County, a town and a township, and a
 * list reading "Boonton, Boonton" is no answer. ZIP codes carry no county: a ZIP is
 * many-to-many with municipalities and counties, and naming one would be a guess.
 */

import type { Region } from "@/lib/api";
import { regionPath } from "@/lib/placeRoutes";
import { STATE_DESTINATIONS } from "@/lib/coverageMap";
import { displayName, legalType } from "@/lib/names";

/** `code` is a state's postal code, carried so "nj" finds New Jersey; only states have one. */
export type SearchEntry = { id: number; name: string; detail: string; level: string; code?: string };

// The order results of equal fit are listed in: a state before a county before a town
// before a ZIP. States are searchable because the platform is not New Jersey's alone;
// New Jersey is simply the first state it covers.
const LEVEL_ORDER: Record<string, number> = { state: 0, county: 1, municipality: 2, zip: 3 };

/** Where picking an entry goes: a covered state's own page, otherwise the region page. */
export function entryPath(entry: SearchEntry): string {
  return (entry.code && STATE_DESTINATIONS[entry.code]) || regionPath(entry.id);
}

function capitalised(text: string): string {
  return `${text.charAt(0).toUpperCase()}${text.slice(1)}`;
}

/** One entry per searchable region: states, counties, municipalities and ZIP codes with data. */
export function searchEntries(regions: Region[]): SearchEntry[] {
  const counties = new Map(
    regions.filter((r) => r.level === "county").map((r) => [r.region_id, displayName(r)]),
  );
  return regions
    .filter((r) => r.level in LEVEL_ORDER)
    .map((r) => {
      if (r.level === "state") return { id: r.region_id, name: r.name, detail: "State", level: r.level, code: r.state_code };
      // The state's code on every place (#362): Mercer County is in New Jersey and in
      // Pennsylvania, and a second state would make "County" ambiguous.
      const state = r.state_code ? `, ${r.state_code}` : "";
      if (r.level === "county") return { id: r.region_id, name: displayName(r), detail: `County${state}`, level: r.level };
      if (r.level === "zip") return { id: r.region_id, name: displayName(r), detail: `ZIP code${state}`, level: r.level };
      const kind = capitalised(legalType(r) ?? "municipality");
      const county = r.parent_id === null ? undefined : counties.get(r.parent_id);
      return { id: r.region_id, name: r.name, detail: `${county ? `${kind} in ${county}` : kind}${state}`, level: r.level };
    })
    .sort((a, b) => LEVEL_ORDER[a.level] - LEVEL_ORDER[b.level] || a.name.localeCompare(b.name));
}

function normalised(text: string): string {
  return text
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase()
    .replace(/\s+/g, " ")
    .trim();
}

/**
 * The entries a query finds, best first: names that start with it, then names with a
 * word that does, then names containing it. Within each, counties lead, then shorter
 * names, so "Mercer" puts Mercer County above Mercerville.
 */
export function matchEntries(entries: SearchEntry[], query: string, limit = 8): SearchEntry[] {
  const q = normalised(query);
  if (!q) return [];
  const scored: [number, SearchEntry][] = [];
  for (const entry of entries) {
    const name = normalised(entry.name);
    const fit = name.startsWith(q) || (entry.code !== undefined && entry.code.toLowerCase() === q)
      ? 0
      : name.split(" ").some((word) => word.startsWith(q))
        ? 1
        : name.includes(q)
          ? 2
          : -1;
    if (fit >= 0) scored.push([fit, entry]);
  }
  return scored
    .sort(
      ([fa, a], [fb, b]) =>
        fa - fb ||
        LEVEL_ORDER[a.level] - LEVEL_ORDER[b.level] ||
        a.name.length - b.name.length ||
        a.name.localeCompare(b.name),
    )
    .slice(0, limit)
    .map(([, entry]) => entry);
}

/** Edit distance between two strings, a swap of neighbours counting as one edit. */
function distance(a: string, b: string, cap: number): number {
  if (Math.abs(a.length - b.length) > cap) return cap + 1;
  let prev2: number[] = [], prev = Array.from({ length: b.length + 1 }, (_, j) => j);
  for (let i = 1; i <= a.length; i++) {
    const row = [i];
    let best = i;
    for (let j = 1; j <= b.length; j++) {
      const cost = a[i - 1] === b[j - 1] ? 0 : 1;
      let d = Math.min(prev[j] + 1, row[j - 1] + 1, prev[j - 1] + cost);
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) d = Math.min(d, prev2[j - 2] + 1);
      row.push(d);
      best = Math.min(best, d);
    }
    if (best > cap) return cap + 1;
    prev2 = prev; prev = row;
  }
  return prev[b.length];
}

/**
 * Near misses for a query that matched nothing (critique 2026-12-01): "Hobokn" finds
 * Hoboken. A name, or the start of one as long as the query, within one edit (two from
 * seven letters), best first. Queries under four letters get none: too many names are
 * one edit from "Ab".
 */
export function suggestEntries(entries: SearchEntry[], query: string, limit = 3): SearchEntry[] {
  const q = normalised(query);
  if (q.length < 4) return [];
  const cap = q.length >= 7 ? 2 : 1;
  const scored: [number, SearchEntry][] = [];
  for (const entry of entries) {
    const name = normalised(entry.name);
    const d = Math.min(distance(q, name, cap), name.length > q.length ? distance(q, name.slice(0, q.length), cap) : cap + 1);
    if (d <= cap) scored.push([d, entry]);
  }
  return scored
    .sort(([da, a], [db, b]) => da - db || LEVEL_ORDER[a.level] - LEVEL_ORDER[b.level] || a.name.length - b.name.length || a.name.localeCompare(b.name))
    .slice(0, limit)
    .map(([, entry]) => entry);
}

/**
 * MOCK (2026-11-15): the name a result shows when other places share it. New Jersey has
 * five Franklins and six Washingtons, so a shared name carries its county,
 * "Franklin (Somerset)"; where the county is shared too, as with a borough inside a
 * township of the same name, the kind leads, "Chatham Borough (Morris)". A name no other
 * place has is shown as it is.
 */
export function shownNames(entries: SearchEntry[]): Map<number, string> {
  const parts = (e: SearchEntry) => {
    const m = e.detail.match(/^(\w[\w ]*?) in (.+?) County\b/);
    return m ? { kind: m[1], county: m[2] } : null;
  };
  const byName = new Map<string, SearchEntry[]>();
  for (const e of entries) if (e.level === "municipality") byName.set(e.name, [...(byName.get(e.name) ?? []), e]);
  const out = new Map<number, string>();
  for (const [name, same] of byName) {
    if (same.length < 2) continue;
    for (const e of same) {
      const p = parts(e);
      if (!p) continue;
      const shared = same.some((o) => o !== e && parts(o)?.county === p.county);
      out.set(e.id, shared ? `${name} ${p.kind} (${p.county})` : `${name} (${p.county})`);
    }
  }
  return out;
}
