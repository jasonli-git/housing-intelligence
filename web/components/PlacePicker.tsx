"use client";

import { type KeyboardEvent, type ReactNode, useId, useMemo, useState } from "react";

import { matchEntries, shownNames, suggestEntries, type SearchEntry } from "@/lib/search";
import { COVERED_STATES, coveredNames, uncoveredStateName } from "@/lib/states";

/**
 * A combobox over a list of places: type, arrow through the matches, Enter or a click to
 * pick one, Escape to close. Each match says what it is — "Township in Morris County" —
 * so two places with one name are two different answers. Shared by the bar's search
 * (#150) and the affordability page's "check a place" (Milestone 23); the caller says what
 * picking does.
 *
 * It avoids what iOS reads as an address field — autofill, autocorrect, capitalisation and
 * spelling off — and reopens its list whenever it is focused with text in it, so a value
 * AutoFill typed in is never a dead end that has to be deleted and retyped.
 */
export function PlacePicker({
  entries,
  onPick,
  onFocus,
  label,
  placeholder,
  name,
  initialQuery = "",
  keepPicked = false,
  failed = false,
  className,
  role,
  emptyAction,
}: {
  /** The places to match, or null while they load. */
  entries: SearchEntry[] | null;
  onPick: (entry: SearchEntry) => void;
  onFocus?: () => void;
  /** Read to a screen reader in place of a visible label. */
  label: string;
  placeholder: string;
  name: string;
  initialQuery?: string;
  /** Leave the picked place's name in the box, rather than clearing it. */
  keepPicked?: boolean;
  failed?: boolean;
  className?: string;
  role?: string;
  /** Offered after "No place by that name", such as the home page's budget way in. */
  emptyAction?: ReactNode;
}) {
  const [query, setQuery] = useState(initialQuery);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const id = useId();

  const matched = entries ? matchEntries(entries, query) : [];
  const showing = open && query.trim().length > 0;
  const uncovered = uncoveredStateName(query);
  // Near misses when nothing matched (critique 2026-12-01): "Hobokn" offers Hoboken.
  const suggested = useMemo(() => (entries && showing && matched.length === 0 && !uncovered ? suggestEntries(entries, query) : []), [entries, showing, matched.length, uncovered, query]);
  const results = matched.length ? matched : suggested;
  // Nothing is chosen in advance under a notice or a guess: Enter on "California" must not
  // open the borough in Pennsylvania the notice has just said is not the state.
  const firstActive = (text: string) => (uncoveredStateName(text) || (entries && matchEntries(entries, text).length === 0) ? -1 : 0);

  function pick(entry: SearchEntry) {
    setOpen(false);
    setQuery(keepPicked ? (shown.get(entry.id) ?? entry.name) : "");
    onPick(entry);
  }

  const shown = useMemo(() => shownNames(entries ?? []), [entries]);
  function onKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      setOpen(true);
      if (results.length === 0) return;
      const step = event.key === "ArrowDown" ? 1 : -1;
      setActive((at) => showing && at >= 0 ? (at + step + results.length) % results.length : step === 1 ? 0 : results.length - 1);
    } else if (event.key === "Enter" && showing && results[active]) {
      event.preventDefault();
      pick(results[active]);
    } else if (event.key === "Escape") {
      setOpen(false);
    }
  }

  return (
    <div className={className} role={role}>
      <label className="visually-hidden" htmlFor={`${id}-input`}>
        {label}
      </label>
      <input
        id={`${id}-input`}
        name={name}
        type="text"
        role="combobox"
        placeholder={placeholder}
        autoComplete="off"
        autoCorrect="off"
        autoCapitalize="off"
        spellCheck={false}
        enterKeyHint="go"
        aria-autocomplete="list"
        aria-expanded={showing && results.length > 0}
        aria-controls={showing && results.length > 0 ? `${id}-list` : undefined}
        aria-activedescendant={showing && results[active] ? `${id}-option-${active}` : undefined}
        value={query}
        onFocus={() => {
          onFocus?.();
          setOpen(true);
        }}
        onBlur={() => setOpen(false)}
        onChange={(event) => {
          setQuery(event.target.value);
          setActive(firstActive(event.target.value));
          setOpen(true);
        }}
        onKeyDown={onKeyDown}
      />
      {/* One dropdown (2026-11-30): an uncovered state's notice heads the list of places
          sharing its name, rather than a second panel the list was drawn over. */}
      {showing && (uncovered || results.length > 0) && <div className="search-results" onMouseDown={(event) => event.preventDefault()}>
        {uncovered && <p className="search-coverage" role="status">{uncovered} isn&apos;t covered yet. <CoveredLinks /></p>}
        {uncovered && results.length > 0 && <p className="search-group" id={`${id}-group`}>Places named {uncovered} in {coveredNames()}</p>}
        {suggested.length > 0 && <p className="search-group" role="status">No place by that name. Did you mean:</p>}
        {results.length > 0 && (
        <ul id={`${id}-list`} role="listbox" className="search-list" aria-label={uncovered ? `Places named ${uncovered}` : suggested.length ? "Places with a similar name" : "Places"}>
          {results.map((entry, index) => (
            <li
              key={entry.id}
              id={`${id}-option-${index}`}
              role="option"
              aria-selected={index === active}
              // mousedown, not click: a click lands after the input's blur has closed the list.
              onMouseDown={(event) => {
                event.preventDefault();
                pick(entry);
              }}
              onMouseEnter={() => setActive(index)}
            >
              <span className="result-name">{shown.get(entry.id) ?? entry.name}</span>
              <span className="result-detail">{entry.detail}</span>
            </li>
          ))}
        </ul>
        )}
      </div>}
      {showing && results.length === 0 && !uncovered && <div className="search-results search-empty" role="status" onMouseDown={(event) => event.preventDefault()}>
        {failed ? "Search is unavailable right now." : entries ? <>No place by that name in {coveredNames()}. <CoveredLinks />{emptyAction && <span className="search-empty-action">{emptyAction}</span>}</> : "Loading places…"}
      </div>}
    </div>
  );
}

/** The covered states, as links: what an empty or uncovered search can still offer. */
function CoveredLinks() {
  return <>Covered so far: {COVERED_STATES.map((s, i) => <span key={s.code}>{i ? " · " : ""}<a href={s.path}>{s.name}</a></span>)}.</>;
}
