import { beforeEach, expect, it, vi } from "vitest";
import { api, nationalMortgageRate } from "./api";
import { affordData } from "./affordData";

vi.mock("./api", () => ({
  api: { allRegions: vi.fn(), metrics: vi.fn(), rankings: vi.fn(), costObservations: vi.fn() },
  nationalMortgageRate: vi.fn(),
}));

beforeEach(() => {
  vi.clearAllMocks();
  // One covered state's places; the others' (Pennsylvania, Milestone 63) come back empty.
  vi.mocked(api.allRegions).mockImplementation(async (query) => ({ items: !query.includes("state=NJ") ? [] : query.includes("county")
    ? [{ region_id: 1, name: "Test County", level: "county", parent_id: null }]
    : Array.from({ length: 95 }, (_, i) => ({ region_id: i + 2, name: `Town ${i}`, level: "municipality", parent_id: 1 })), total: 1 }) as never);
  vi.mocked(api.metrics).mockResolvedValue([]);
  vi.mocked(nationalMortgageRate).mockResolvedValue({ value: 6, period_start: "2026-09-01" } as never);
  vi.mocked(api.rankings).mockResolvedValue({ items: Array.from({ length: 96 }, (_, i) => ({ region_id: i + 1, value: 1000 })) } as never);
  vi.mocked(api.costObservations).mockImplementation(async (metric, ids) => ({ regions: ids.map((id) => ({
    region_id: id, series: [{ value: 12, period_start: "2018-01-01" }, { value: metric.includes("water") ? 120 : 100, period_start: "2019-01-01" }],
  })) }) as never);
});

it("reads unranked cost inputs in bounded batches and uses the latest annual observations", async () => {
  const data = await affordData();
  expect(data?.counties[0]).toMatchObject({ insurance: 100, utilities: 210 });
  expect(data?.towns).toHaveLength(95);
  expect(data?.towns[94]).toMatchObject({ insurance: 100, utilities: 210 });
  // Five inputs (insurance, three utilities, the survey tax, Milestone 68), two batches each.
  expect(api.costObservations).toHaveBeenCalledTimes(10);
  for (const [, ids] of vi.mocked(api.costObservations).mock.calls) expect(ids.length).toBeLessThanOrEqual(90);
  for (const [metric] of vi.mocked(api.rankings).mock.calls) expect(metric).not.toContain("acs_");
});

it("keeps missing observations missing instead of inventing a zero insurance or utility cost", async () => {
  vi.mocked(api.costObservations).mockResolvedValue(null);
  const data = await affordData();
  expect(data?.counties[0]).toMatchObject({ insurance: null, utilities: null });
});

it("keeps towns without indexed prices or rents selectable without substituting sale prices", async () => {
  vi.mocked(api.rankings).mockResolvedValue({ items: [] } as never);
  const data = await affordData();
  expect(data?.towns).toHaveLength(95);
  expect(data?.towns[0]).toMatchObject({ home: null, rent: null, sale: null });
});

it("keeps Zillow's index and recorded sales as two separate prices, never one filling in for the other (#359, #493)", async () => {
  // The comparison ranks towns against each other, so every price in one ranking must be
  // the same measure. Recorded sales joined on 2026-11-10 (owner) as a second basis the
  // reader switches to, in a field of its own. Any metric added here fails this test
  // until someone decides the comparison can hold it.
  vi.mocked(api.rankings).mockImplementation(async (metric) => ({ items: metric === "sr1a_median_sale_price" ? [{ region_id: 2, value: 777 }] : metric === "zhvi_sfr" ? [{ region_id: 3, value: 555 }] : [] }) as never);
  const data = await affordData();
  expect(data?.towns.find((town) => town.id === 2)).toMatchObject({ home: null, sale: 777 });
  expect(data?.towns.find((town) => town.id === 3)).toMatchObject({ home: 555, sale: null });
  const read = new Set(vi.mocked(api.rankings).mock.calls.map(([metric]) => metric));
  expect([...read].sort()).toEqual(["modiv_median_tax_bill", "sr1a_median_sale_price", "zhvi_sfr", "zori_all"]);
  for (const [metric] of vi.mocked(api.costObservations).mock.calls) {
    expect(metric).toMatch(/^acs_median_(home_insurance|electricity|gas|water_sewer|real_estate_taxes)$/);
  }
});


it("takes each state's tax bill from its own source: New Jersey's records, Pennsylvania's survey (Milestone 68)", async () => {
  vi.mocked(api.allRegions).mockImplementation(async (query) => ({ items: query.includes("county")
    ? (query.includes("state=NJ") ? [{ region_id: 1, name: "Test County", level: "county", parent_id: null, state_code: "NJ" }] : [{ region_id: 50, name: "Penn County", level: "county", parent_id: null, state_code: "PA" }])
    : (query.includes("state=NJ") ? [{ region_id: 2, name: "Jersey Town", level: "municipality", parent_id: 1, state_code: "NJ" }] : [{ region_id: 51, name: "Penn Borough", level: "municipality", parent_id: 50, state_code: "PA" }]),
  total: 1 }) as never);
  vi.mocked(api.rankings).mockImplementation(async (metric) => ({ items: metric === "modiv_median_tax_bill" ? [{ region_id: 2, value: 9000 }, { region_id: 51, value: 1 }] : [] }) as never);
  vi.mocked(api.costObservations).mockImplementation(async (metric, ids) => ({ regions: ids.map((id) => ({
    region_id: id, series: [{ value: metric === "acs_median_real_estate_taxes" ? 4100 : 100, period_start: "2019-01-01" }],
  })) }) as never);
  const data = await affordData();
  expect(data?.towns.find((t) => t.id === 2)?.tax).toBe(9000);
  // A New Jersey figure never stands in for Pennsylvania's, nor the survey for New Jersey's.
  expect(data?.towns.find((t) => t.id === 51)?.tax).toBe(4100);
  expect(data?.counties.find((t) => t.id === 50)?.tax).toBe(4100);
});
