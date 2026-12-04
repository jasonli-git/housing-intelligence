import { TAX_FROM, type Place } from "@/lib/afford";
import { api, nationalMortgageRate, type RankedRegion } from "@/lib/api";
import { displayName } from "@/lib/names";
import { periodLabel, surveyYears } from "@/lib/periods";
import { searchEntries } from "@/lib/search";
import { utilityTotal } from "./budgetScenario";
import { COVERED_STATES } from "./states";

export type AffordData = {
  counties: Place[];
  towns: Place[];
  rate: { value: number; asOf: string };
  asOf: { home: string; rent: string; tax: string; sale?: string; insurance?: string; utilities?: string; taxSurvey?: string };
};

async function latest(metricId: string, level: string): Promise<Map<number, RankedRegion>> {
  // Every covered state's places in one list (5,000 is the endpoint's cap): at 1,000,
  // New Jersey's and Pennsylvania's 3,135 towns were cut short (Milestone 63).
  const ranking = await api.rankings(metricId, level, "5y", 5000, "value");
  return new Map((ranking?.items ?? []).map((item) => [item.region_id, item]));
}

/** A level's regions in every covered state, or null if any state's request failed. Paged
 *  (critique 2026-12-03): one request of 1,000 cut Pennsylvania's 2,571 towns short. */
async function coveredRegions(level: string) {
  const parts = await Promise.all(
    COVERED_STATES.map((state) => api.allRegions(`level=${level}&state=${state.code}`)),
  );
  return parts.every((part) => part) ? { items: parts.flatMap((part) => part!.items) } : null;
}

/** The one server-built affordability payload shared by `/` and the durable `/afford` URL. */
export async function affordData(): Promise<AffordData | null> {
  const [counties, towns, catalog, rate, ...series] = await Promise.all([
    coveredRegions("county"),
    coveredRegions("municipality"),
    api.metrics(),
    nationalMortgageRate(),
    latest("zhvi_sfr", "county"),
    latest("modiv_median_tax_bill", "county"),
    latest("zori_all", "county"),
    latest("zhvi_sfr", "municipality"),
    latest("modiv_median_tax_bill", "municipality"),
    latest("zori_all", "municipality"),
    latest("sr1a_median_sale_price", "county"),
    latest("sr1a_median_sale_price", "municipality"),
  ]);
  if (!counties || !towns || !rate) return null;

  const [homeC, taxC, rentC, homeM, taxM, rentM, saleC, saleM] = series;
  // These ACS inputs are deliberately unranked. Read their annual survey series via
  // the existing comparison endpoint rather than inventing ranks or one request per town.
  // Each ACS survey has a fixed five-year span, so latest start is also latest end.
  const ids = [...counties.items, ...towns.items].map((region) => region.region_id);
  const chunks = Array.from({ length: Math.ceil(ids.length / 90) }, (_, i) => ids.slice(i * 90, (i + 1) * 90));
  const [insurance, electric, gas, water, surveyTax] = await Promise.all(
    ["acs_median_home_insurance", "acs_median_electricity", "acs_median_gas", "acs_median_water_sewer", "acs_median_real_estate_taxes"].map(async (metric) => {
      const batches = await Promise.all(chunks.map((chunk) => api.costObservations(metric, chunk)));
      return new Map(batches.flatMap((batch) => (batch?.regions ?? []).flatMap((region) => {
        const last = region.series.at(-1);
        return last ? [[region.region_id, last.value] as const] : [];
      })));
    }),
  );
  const costValue = (map: Map<number, number>, id: number) => map.get(id) ?? null;
  const value = (map: Map<number, RankedRegion>, id: number) => map.get(id)?.value ?? null;
  // Each place's tax bill from its own state's source, never one state's filling in for
  // another's (Milestone 68).
  const taxOf = (state: string, records: Map<number, RankedRegion>, id: number) =>
    TAX_FROM[state] === "records" ? value(records, id) : TAX_FROM[state] === "survey" ? costValue(surveyTax, id) : null;
  const details = new Map(searchEntries([...counties.items, ...towns.items]).map((entry) => [entry.id, entry.detail]));
  const countyPlaces: Place[] = counties.items.map((county) => ({
    id: county.region_id, name: displayName(county), level: "county", parentId: null, detail: null, state: county.state_code,
    home: value(homeC, county.region_id), sale: value(saleC, county.region_id), tax: taxOf(county.state_code, taxC, county.region_id), rent: value(rentC, county.region_id),
    insurance: costValue(insurance, county.region_id), utilities: utilityTotal(costValue(electric, county.region_id), costValue(gas, county.region_id), costValue(water, county.region_id)),
  }));
  const townPlaces: Place[] = towns.items.map((town): Place => ({
    id: town.region_id, name: town.name, level: "municipality", parentId: town.parent_id, detail: details.get(town.region_id) ?? null, state: town.state_code,
    home: value(homeM, town.region_id), sale: value(saleM, town.region_id), tax: taxOf(town.state_code, taxM, town.region_id), rent: value(rentM, town.region_id),
    insurance: costValue(insurance, town.region_id), utilities: utilityTotal(costValue(electric, town.region_id), costValue(gas, town.region_id), costValue(water, town.region_id)),
  })); // Keep missing-data towns selectable. Sale prices ride beside Zillow's, never in its place (#359, #493).
  const lastPeriod = (metricId: string) => {
    const period = catalog?.find((metric) => metric.metric_id === metricId)?.last_period;
    return period ? periodLabel(period, metricId) : "latest";
  };
  return {
    counties: countyPlaces,
    towns: townPlaces,
    rate: { value: rate.value, asOf: periodLabel(rate.period_start) },
    asOf: {
      home: lastPeriod("zhvi_sfr"), sale: lastPeriod("sr1a_median_sale_price"), rent: lastPeriod("zori_all"), tax: lastPeriod("modiv_median_tax_bill"),
      insurance: lastPeriod("acs_median_home_insurance"), utilities: lastPeriod("acs_median_electricity"),
      // A five-year survey's years, "2020–2024", not its first month (the catalog holds
      // only where the last estimate's period starts).
      taxSurvey: (() => {
        const start = catalog?.find((metric) => metric.metric_id === "acs_median_real_estate_taxes")?.last_period;
        return start ? surveyYears(start, `${Number(start.slice(0, 4)) + 4}-12-31`) : undefined;
      })(),
    },
  };
}

/** The statewide payload pared down for one county profile's local affordability mode. */
export function affordabilityForCounty(data: AffordData, countyId: number): AffordData {
  return {
    ...data,
    counties: data.counties.filter((place) => place.id === countyId),
    towns: data.towns.filter((place) => place.parentId === countyId),
  };
}
