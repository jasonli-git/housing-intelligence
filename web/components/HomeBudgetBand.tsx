import Link from "next/link";
import type { AffordData } from "@/lib/affordData";
import { budgetBuys, budgetHref, HOME_BUDGETS } from "@/lib/homeBudget";
import { regionPath } from "@/lib/placeRoutes";
import { COVERED_STATES } from "@/lib/states";
import band from "./HomeBudgetBand.module.css";

const money = (n: number) => `$${n.toLocaleString("en-US")}`;
const short = (n: number) => `$${Math.round(n / 1000)}k`;

/**
 * What a budget buys in each covered state, right under the home page's search (owner,
 * 2026-12-03, version A of the home-page critique's sketch): at three price points, how many
 * towns have a typical home value at or under it, and, behind a tap, three priced closest under it.
 *
 * It reads Zillow's typical home value, not recorded sale prices: Zillow covers both states,
 * sale prices only New Jersey. Each state's link opens the map's budget explorer in that
 * state on Zillow's values at the same price, where the count matches this one (both
 * states since Milestone 68; New Jersey's alone before).
 */
export function HomeBudgetBand({ data }: { data: AffordData }) {
  return <section className={band.band} aria-labelledby="budget-band-heading">
    <div className={band.head}>
      <h2 id="budget-band-heading">What a budget buys</h2>
      <span>Typical home value, {data.asOf.home} · <a href="https://www.zillow.com/research/data/" target="_blank" rel="noreferrer noopener">Zillow</a></span>
    </div>
    <div className={band.budgets}>
      {HOME_BUDGETS.map((budget) => <section key={budget} className={band.budget} aria-labelledby={`buys-${budget}`}>
        <h3 id={`buys-${budget}`}><span>Up to</span> {money(budget)}</h3>
        {/* Counts first; the example towns fold behind a tap (critique 2026-12-03): three
            cards of nine linked towns each ran past 1,100px on a phone. */}
        {COVERED_STATES.map((state) => {
          // Says how many towns have a value, out of how many the state has (critique
          // 2026-12-03): "of 240 priced" read as if Pennsylvania had 240 towns.
          const { within, priced, total } = budgetBuys(data.towns, state.code, budget);
          const n = (x: number) => x.toLocaleString("en-US");
          return <p key={state.code} className={band.stateRow}><b>{n(within)}</b> of the {n(priced)} {state.name} towns with a Zillow value <span>(of {n(total)})</span></p>;
        })}
        <details className={band.examples}>
          <summary>Towns near {short(budget)}</summary>
          {COVERED_STATES.map((state) => {
            const { examples } = budgetBuys(data.towns, state.code, budget);
            return examples.length > 0 && <div key={state.code}>
              <h4>{state.name}</h4>
              <ul>{examples.map((t) => <li key={t.id}><Link href={regionPath(t.id)}><span>{t.name}</span><small>{short(t.home!)}</small></Link></li>)}</ul>
            </div>;
          })}
        </details>
        <p className={band.go}>On the map: {COVERED_STATES.map((state, i) => <span key={state.code}>{i > 0 && " · "}<Link href={budgetHref(budget, state.code)}>{state.name}</Link></span>)}</p>
      </section>)}
    </div>
  </section>;
}
