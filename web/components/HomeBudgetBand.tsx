import Link from "next/link";
import type { AffordData } from "@/lib/affordData";
import { budgetBuys, HOME_BUDGETS } from "@/lib/homeBudget";
import { regionPath } from "@/lib/placeRoutes";
import { COVERED_STATES } from "@/lib/states";
import band from "./HomeBudgetBand.module.css";

const money = (n: number) => `$${n.toLocaleString("en-US")}`;
const short = (n: number) => `$${Math.round(n / 1000)}k`;

/**
 * What a budget buys in each covered state, right under the home page's search (owner,
 * 2026-12-03, version A of the home-page critique's sketch): at three price points, how many
 * towns have a typical home value at or under it, and three priced closest under it.
 *
 * It reads Zillow's typical home value, not recorded sale prices: Zillow covers both states,
 * sale prices only New Jersey. The map's budget explorer covers New Jersey only, so the
 * link opens it on Zillow's values at the same price, where the count matches this one.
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
        {COVERED_STATES.map((state) => {
          const { within, priced, examples } = budgetBuys(data.towns, state.code, budget);
          return <div key={state.code} className={band.stateRow}>
            <p><b>{within.toLocaleString("en-US")}</b> of {priced.toLocaleString("en-US")} {state.name} towns with a typical value</p>
            {examples.length > 0 && <p className={band.towns}>{examples.map((t, i) => <span key={t.id}>{i ? " · " : ""}<Link href={regionPath(t.id)}>{t.name}</Link> <small>{short(t.home!)}</small></span>)}</p>}
          </div>;
        })}
        <Link className={band.go} href={`/atlas?budget=1&start=price&price-max=${budget}&price=zillow`}>See New Jersey&apos;s on the map →</Link>
      </section>)}
    </div>
  </section>;
}
