/**
 * Typed access to the read-only analytics API.
 *
 * Server-side only: pages fetch here during render, so no request goes out from the
 * browser and first paint carries real data.
 *
 * Under `output: "export"` that render happens once, at build time, against an API the
 * build starts and then stops. `cache: "no-store"` used to be set here because the
 * warehouse changes when the pipeline runs rather than on a schedule; it is gone now
 * because it forces dynamic rendering, which a static export cannot do. Freshness is a
 * property of *when the build ran*, which is the same thing the artifact manifest
 * records.
 *
 * One exception, and it is explicit: `publicApiUrl` is rendered into the Markdown
 * export link, which the browser follows to the API directly. That is a URL in an
 * href, not a fetcher shipped to the client.
 */

import type { IncomeLimits } from "./household";
import type { AffordableHousing } from "./affordableHousing";
import type { ScoreSeries } from "./nationalScoreboard";
import type { Catalog } from "./dataCatalog";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type StoryPoints = {
  story_id: string;
  points: { series: string; region_id: number | null; x: string; y: number; label: string | null }[];
  sources: string[];
};

export type Region = {
  region_id: number;
  geoid: string;
  level: string;
  name: string;
  /** TIGER's name with its legal type, "Montgomery township" (ARCHITECTURE #70). */
  name_lsad?: string;
  state_code: string;
  parent_id: number | null;
};

export type Headline = {
  metric_id: string;
  label: string;
  unit: string;
  direction: string;
  window: string;
  start_value: number;
  end_value: number;
  pct_change: number;
  rank: number | null;
  of: number | null;
  /** The change's 90% margin, in percentage points, and its rank range (Milestone 28). */
  pct_change_margin?: number | null;
  rank_best?: number | null;
  rank_worst?: number | null;
  /** The margins of `start_value` and `end_value` (migration 0018). */
  start_margin?: number | null;
  end_margin?: number | null;
};

/** A metric's most recent value and its rank by value, not by change. */
export type LevelReading = {
  metric_id: string;
  label: string;
  unit: string;
  direction: string;
  value: number;
  period_start: string;
  period_end: string;
  source_id: string;
  rank: number | null;
  of: number | null;
  /** The value's 90% margin of error and its rank range; null without margins (M28). */
  margin_of_error?: number | null;
  rank_best?: number | null;
  rank_worst?: number | null;
};

export type Summary = {
  region_id: number;
  name: string;
  level: string;
  window: string;
  headlines: Headline[];
  /** Every metric with an observation, including snapshot-only ones like MOD-IV. */
  levels: LevelReading[];
  caveats: string[];
  /**
   * `caveats` again, in order, each with the metrics it qualifies — none means the whole
   * region. What lets a page set a caveat beside its figures (Milestone 18).
   */
  caveat_scopes: { text: string; metric_ids: string[] }[];
};

/** One entry of `GET /metrics`: a metric and how much of the warehouse carries it. */
export type MetricEntry = {
  metric_id: string;
  label: string;
  unit: string;
  frequency: string;
  direction: string;
  description: string;
  source_id: string;
  regions: number;
  observations: number;
  first_period: string | null;
  last_period: string | null;
};

export type RankedRegion = {
  rank: number;
  of: number;
  percentile: number;
  region_id: number;
  name: string;
  level: string;
  /** The quantity ranked: a percentage change under basis=change, a level otherwise. */
  value: number;
  // Null for a value ranking, which has no window and no starting point.
  pct_change: number | null;
  start_value: number | null;
  end_value: number | null;
  window_start: string | null;
  window_end: string | null;
  /** The ranks it could plausibly hold given margins of error; null without (M28). */
  rank_best?: number | null;
  rank_worst?: number | null;
  /** The margin of `value`, whichever the basis, and of each end of a change (0018). */
  margin_of_error?: number | null;
  start_margin?: number | null;
  end_margin?: number | null;  /** basis=value: the end of the period the value describes. */
  period_end?: string | null;
};

/**
 * A place with a figure a value ranking leaves out (2026-11-09): a survey ranks only its
 * newest edition (`older`), and no figure whose margin is over half of it (`uncertain`).
 */
export type LeftOutRegion = {
  region_id: number;
  name: string;
  value: number;
  margin_of_error: number | null;
  period_start: string;
  period_end: string;
  reason: "older" | "uncertain";
};

export type Ranking = {
  metric_id: string;
  label: string;
  unit: string;
  direction: string;
  basis: "change" | "value";
  window: string;
  level: string;
  /** Full cohort size before the request limit; compare with items.length. */
  total: number;
  items: RankedRegion[];
  /** basis=value only; absent from files published before 2026-11-09. */
  left_out?: LeftOutRegion[];
};

export type WaterSystem = {
  pwsid: string;
  name: string;
  homes: number;
  share_of_homes: number;
  violations: number;
  latest_violation: string | null;
  latest_violation_what: string | null;
  violation_kinds: string | null;
  resolved_violations?: number | null;
  latest_return_to_compliance?: string | null;
  release_id?: number;
  file_sha256?: string;
  fetched_at?: string;
  lead_inventory?: InfrastructureRecord<LeadInventory> | null;
  pfas_samples?: InfrastructureRecord<PfasSamples>[];
};

export type InfrastructureRecord<T> = {
  source_id: string;
  kind: string;
  entity_id: string;
  record_id: string;
  payload: T;
  release_id: number;
  vintage: string;
  file_sha256: string;
  fetched_at: string;
};

export type LeadInventory = {
  name: string;
  lead: number | null;
  galvanized: number | null;
  lead_connectors: number | null;
  unknown: number | null;
  non_lead: number | null;
  submission_year: number;
  category_updated: string | null;
  inventory_url: string | null;
  /** NJDEP's OPRA response (2025 and 2026 submissions): when the system submitted. */
  submitted?: string | null;
  opra_request?: string | null;
};

export type PfasSamples = {
  contaminant: string;
  first_sample: string;
  last_sample: string;
  samples: number;
  detections: number;
  maximum_ng_l: number | null;
  minimum_reporting_limit_ng_l: number;
  maximum_reporting_limit_ng_l: number;
  reference_ng_l: number | null;
  samples_above_reference: number;
};

export type ElectricUtility = {
  name: string;
  year: number;
  sales: { service_type: string; data_type: string; revenue_thousand: number | null;
    mwh: number | null; customers: number | null }[];
  method?: string;
  saidi_all?: number | null;
  saifi_all?: number | null;
  saidi_normal?: number | null;
  saifi_normal?: number | null;
};

export type EnergyContext = {
  name: string;
  year: number;
  acs_window: string;
  annual_energy: number | null;
  mean_annual_income: number | null;
  burden: number | null;
  quality_note: string | null;
};

export type Utilities = {
  region_id: number;
  // `approximate_share` is null and `placed` "county" where a state has no territory map
  // and EIA-861's county list places its utilities (Pennsylvania, Milestone 63).
  providers: { fuel: string; provider: string; approximate_share: number | null; placed: "place" | "county";
    territory: InfrastructureRecord<{ fuel: string; provider: string; eia_id: string | null }>;
    electricity: InfrastructureRecord<ElectricUtility> | null;
    regulatory_reliability?: InfrastructureRecord<{ year: number; caidi_minutes: number;
      saifi: number; url: string; basis: string; published?: string; page?: number;
      table?: number; document?: string; opra_request?: string }>[] }[];
  energy_context: InfrastructureRecord<EnergyContext> | null;
};

export type CommunityRecord<T> = {
  source_id: string; kind: string; entity_id: string; record_id: string;
  payload: T; snapshot: string | null; release_id: number; release_layer: string;
  vintage: string; file_sha256: string; fetched_at: string;
};
export type SchoolPerformance = {
  district_id: string; name: string; school_year: string; url: string; notes: string[];
  indicators: { id: string; label: string; value: number | null; suppression: string | null; basis: string }[];
};
/** NCES's directory entry for a district (#356): why it may have no results of its own. */
export type DistrictStatus = {
  district_id: string; nces_id: string; name: string; status: string; agency_type: string;
  operational_schools: number; grades: string; school_year: string; url: string;
  successor?: { district_id: string; name: string };
};
export type HealthEstimate = {
  measure: string; label: string; year: number; release: string; value: number | null;
  low: number | null; high: number | null; confidence: number; suppression: string | null; basis: string; url: string;
};
export type CrimeAgency = {
  agency: string; ori: string; county: string; year: number; months_reported: number;
  complete: boolean; reported_offenses: number; counts: Record<string, number>; url: string;
};
export type BroadbandSummary = {
  name: string; technology: string; as_of: string; revision: string;
  total_units: number; biz_res: string; area_data_type: string;
  shares: Record<string, number>; basis: string; denominator: string; url: string;
};
/** One place's counts from FCC's location files, summed from 2020 blocks (#372). */
export type BroadbandPlace = {
  locations: number; fiber: number; unserved_wired: number; unserved_terrestrial: number;
  unplaced: number; as_of: string; revision: string; url: string;
};
export type CommunityContext = {
  region_id: number;
  districts: { boundary: CommunityRecord<{ district_id: string; name: string; district_type: string; approximate_share: number }>;
    performance: CommunityRecord<SchoolPerformance> | null;
    status?: CommunityRecord<DistrictStatus> | null }[];
  health: CommunityRecord<HealthEstimate>[]; health_area: string | null; health_level: string | null;
  crime: CommunityRecord<CrimeAgency>[]; crime_county: string | null; broadband_status: string;
  broadband: CommunityRecord<BroadbandSummary>[]; broadband_area: string | null; broadband_level: string | null;
  broadband_place?: CommunityRecord<BroadbandPlace> | null;
};

export type WaterSystems = {
  region_id: number;
  first_year: number;
  last_year: number;
  systems: WaterSystem[];
};

/** Towns like this one whose homes sold for at least 10% less (Milestone 46, #317). */
export type SimilarFigure = {
  metric_id: string;
  label: string;
  unit: string;
  period_end: string | null;
  value: number | null;
};
export type SimilarPlace = { region_id: number; name: string; figures: SimilarFigure[] };
export type SimilarPlaces = {
  region_id: number;
  /** "municipality" or "zip" (#394): places are matched only with their own level. */
  level?: string;
  measures: string[];
  price: string;
  commute: string;
  context: string[];
  min_sales: number;
  cheaper_by: number;
  commute_minutes: number;
  price_from: string | null;
  price_to: string | null;
  here: SimilarPlace;
  matches: SimilarPlace[];
};

/** Where a place's residents work: its ten leading destinations (Milestone 45, #313). */
/** Moves in and out of a region's county, from the IRS (Milestone 50, #332-#333). */
export type MigrationYear = {
  year: number;
  inflow_returns: number | null;
  outflow_returns: number | null;
  net_returns: number | null;
  net_per_1000: number | null;
  inflow_income: number | null;
  outflow_income: number | null;
  stayer_income: number | null;
  arrival_income_ratio: number | null;
};
export type MigrationFlow = {
  rank: number; name: string; region_id: number | null; returns: number; people: number;
  income_per_return: number | null; share: number;
};
export type Migration = {
  region_id: number;
  county_id: number;
  county_name: string;
  via: "self" | "parent" | "crosswalk";
  years: MigrationYear[];
  flows_year: number | null;
  arrivals: MigrationFlow[];
  departures: MigrationFlow[];
  fetched_at: string | null;
  source: string;
};

export type WorkDestinations = {
  region_id: number;
  year: number;
  total_jobs: number;
  destinations: {
    rank: number;
    name: string;
    /** The municipality's region, for a destination in New Jersey. */
    region_id: number | null;
    jobs: number;
    share: number;
  }[];
};

export type Observation = {
  metric_id: string;
  period_start: string;
  period_end: string;
  value: number;
  source_id: string;
  vintage: string;
  match_method: string;
  /** A survey estimate's 90% margin of error; null for any other source (M28). */
  margin_of_error?: number | null;
};

/**
 * The analysis packet, mirroring `config/packet-v1.json`. Hand-written rather than
 * generated: one file, and a generator in the build would be a dependency for less
 * than a hundred lines. `packet_version` is what a consumer checks before trusting
 * the shape — bump it here when the published schema's major version changes.
 */
export type PacketMetric = {
  metric_id: string;
  label: string;
  unit: string;
  direction: string;
  window_start: string;
  window_end: string;
  start_value: number;
  end_value: number;
  pct_change: number;
  cagr: number | null;
  rank: number | null;
  of: number | null;
  percentile: number | null;
  release_id: number | null;
  source_id: string | null;
  match_method: string | null;
  // Packet 1.2: the observation behind `start_value`, often an older release.
  start_release_id?: number | null;
  start_match_method?: string | null;
  // Packet 1.4 (Milestone 31): what kind of figure it is, and the licence it carries.
  record_type?: string | null;
  licence_class?: string | null;
  // Packet 1.7: how many regions share `rank`, this one included.
  ties?: number | null;
};

export type PacketLevel = {
  metric_id: string;
  label: string;
  unit: string;
  direction: string;
  value: number;
  period_start: string;
  period_end: string;
  rank: number | null;
  of: number | null;
  percentile: number | null;
  release_id: number | null;
  source_id: string | null;
  match_method: string | null;
  // Packet 1.4 (Milestone 31): what kind of figure it is, and the licence it carries.
  record_type?: string | null;
  licence_class?: string | null;
  // In every packet since 1.3 (Milestone 28); typed here for the decision guide's
  // evidence rules (Milestone 49), which read them from the published file.
  survey?: boolean;
  margin_of_error?: number | null;
  // Packet 1.7: how many regions share `rank`, this one included.
  ties?: number | null;
  // The rank range a survey figure's margin of error allows; equal to `rank` otherwise.
  rank_best?: number | null;
  rank_worst?: number | null;
};

export type Packet = {
  packet_version: string;
  region: {
    region_id: number;
    geoid: string;
    level: string;
    name: string;
    label: string;
    state_code: string;
    parent: { region_id: number; name: string; level: string } | null;
  };
  window: { label: string; start: string; end: string };
  metrics: PacketMetric[];
  levels: PacketLevel[];
  comparisons: { peer_level: string; peer_scope: string; peer_count: number };
  highlights: {
    metric_id: string;
    label: string;
    position: "leading" | "trailing";
    rank: number;
    of: number;
    pct_change: number;
  }[];
  caveats: string[];
  sources: {
    source_id: string;
    name: string;
    publisher: string;
    license: string;
    url: string;
    vintage: string;
    fetched_at: string;
    release_ids: number[];
  }[];
};

export type Feature = {
  type: "Feature";
  id: number;
  geometry: { type: string; coordinates: number[][][] | number[][][][] };
  properties: {
    region_id: number;
    geoid: string;
    name: string;
    /** TIGER's NAMELSAD — what tells "Boonton town" from "Boonton township" (#70). */
    name_lsad: string;
    level: string;
  };
};

export type FeatureCollection = {
  type: "FeatureCollection";
  features: Feature[];
};

/** A backdrop feature is keyed by its USPS code, because no region answers to it. */
export type BackdropFeature = {
  type: "Feature";
  geometry: { type: string; coordinates: number[][][] | number[][][][] };
  properties: { code: string; name: string; level: string };
};

export type BackdropCollection = {
  type: "FeatureCollection";
  features: BackdropFeature[];
};

// How often a failed request is tried before the build gives up, and the first wait.
const ATTEMPTS = 4;
const BACKOFF_MS = 500;

/**
 * GET a path from the API.
 *
 * A 404 is an answer — the thing does not exist — and returns null, so a page renders a
 * message instead of crashing. Any other failure is not an answer, and until 2026-09-12
 * it was treated as one: a static build hits the API from several workers at once, 61
 * requests failed with a 500 under that load during `make publish`, this returned null
 * for them, and eleven county reports shipped reading "No report". So a failure is
 * retried with backoff, and if it persists this throws, which fails the build instead of
 * baking an error page into the site. `make check-dist` refuses such a page as well.
 */
/**
 * At most this many requests in flight from one build worker (ARCHITECTURE #132).
 *
 * `next build` renders from several worker processes at once — six on the machine this
 * was sized on — and every page fires several fetches, so unbounded the build asked for
 * far more than the API's 40 connections (#69) can serve: at 150 build-shaped requests
 * at once, 116 of 600 timed out waiting for one. Six workers at five each is 30, under
 * the pool with room left for dbt or psql. A machine with more cores runs more workers,
 * so the product is what has to stay under 40.
 */
const MAX_IN_FLIGHT = 5;
let inFlight = 0;
const waiting: (() => void)[] = [];

function acquire(): Promise<void> {
  if (inFlight < MAX_IN_FLIGHT) {
    inFlight += 1;
    return Promise.resolve();
  }
  return new Promise((resolve) => waiting.push(resolve));
}

function release(): void {
  // Hand the slot straight to the next caller, so the count never overshoots.
  const next = waiting.shift();
  if (next) next();
  else inFlight -= 1;
}

async function tryGet<T>(path: string): Promise<T | null> {
  let last = "";
  for (let attempt = 1; attempt <= ATTEMPTS; attempt += 1) {
    await acquire();
    try {
      const response = await fetch(`${API_URL}${path}`);
      if (response.ok) return (await response.json()) as T;
      if (response.status === 404) return null;
      last = `HTTP ${response.status}`;
    } catch (error) {
      last = error instanceof Error ? error.message : String(error);
    } finally {
      release();
    }
    if (attempt < ATTEMPTS) {
      await new Promise((resolve) =>
        setTimeout(resolve, BACKOFF_MS * 2 ** (attempt - 1)),
      );
    }
  }
  throw new Error(
    `GET ${API_URL}${path} failed ${ATTEMPTS} times (last: ${last}). A static export ` +
      `needs every answer: check the API is running (\`make api\`) and its log for errors.`,
  );
}

/**
 * One figure in a model's prose, bound to the packet field that licensed it
 * (`hip.packets.citations.Citation`). `start` and `end` are offsets into the body.
 */
export type Citation = {
  text: string;
  start: number;
  end: number;
  value: number;
  packet_value: number;
  field: string | null;
  kind:
    | "value"
    | "start"
    | "change"
    | "annualised"
    | "rank"
    | "cohort"
    | "percentile"
    | "margin"
    | "year"
    | "vintage"
    | "text";
  metric_id: string | null;
  label: string | null;
  period_start: string | null;
  period_end: string | null;
  match_method: string | null;
  release_ids: number[];
  alternatives: number;
};

export type CitedRelease = {
  release_id: number;
  source_id: string;
  name: string;
  publisher: string;
  vintage: string;
  fetched_at: string;
};

export type Binding = {
  citations: Citation[];
  releases: CitedRelease[];
  unbound: { text: string; start: number; end: number; value: number }[];
};

/**
 * A model-written note about a region. Every field that lets a reader discount it is
 * required, because the failure this type guards against is prose being mistaken for a
 * measurement: `kind` is always the literal "interpretation", the model is named, and
 * `stale` says whether the numbers moved since the text was written.
 *
 * `binding` is null for text written before figures were checked (Milestone 13) — a
 * reader is told its figures are unverified rather than shown an empty citation list,
 * which would claim there was nothing to check.
 */
/** One answer in a consumer reading: its fixed question, and where the answer sits in
 * the reading's `body`, as character offsets like a citation's (Milestone 30). */
export type ReadingSection = { id: string; heading: string; start: number; end: number };

export type Explanation = {
  kind: "interpretation";
  /** Who it is written for. Absent from responses published before Milestone 30,
   * every one of which was an analyst reading. */
  audience?: "analyst" | "consumer";
  region_id: number;
  window: string;
  body: string;
  /** A consumer reading's answers, in order; null for an analyst reading. */
  sections?: ReadingSection[] | null;
  model_id: string;
  model_label: string;
  runtime: string;
  generated_at: string;
  stale: boolean;
  binding: Binding | null;
  disclaimer: string;
};

export type HousingPressure = {region_id:number;period:string;basis:"direct"|"county_sum";areas:number;source:string;source_url:string;releases:{release_id:number;file_sha256:string;fetched_at:string}[];bands:{tenure:"renter"|"owner";band:number;total:number;burdened:number;severe:number;unknown:number;share:number|null;margin:number|null}[]};

export const api = {
  housingPressure: (id:number) => tryGet<HousingPressure>(`/regions/${id}/housing-pressure`),
  regions: (query: string) =>
    tryGet<{ total: number; items: Region[] }>(`/regions?${query}`),
  /** Every region a query matches, a page of 1,000 at a time (the endpoint's cap):
   * Pennsylvania has 2,571 towns (Milestone 63). Null if any page cannot be read. */
  allRegions: async (query: string): Promise<{ total: number; items: Region[] } | null> => {
    const items: Region[] = [];
    for (let offset = 0; ; offset += 1000) {
      const page = await tryGet<{ total: number; items: Region[] }>(`/regions?${query}&limit=1000&offset=${offset}`);
      if (!page) return null;
      items.push(...page.items);
      if (items.length >= page.total || page.items.length === 0) return { total: page.total, items };
    }
  },
  region: (id: number) =>
    tryGet<Region & { ancestors: Region[] }>(`/regions/${id}`),
  summary: (id: number, window: string) =>
    tryGet<Summary>(`/regions/${id}/summary?window=${window}`),
  rankings: (
    metricId: string,
    level: string,
    window: string,
    limit = 25,
    basis: "change" | "value" = "change",
  ) =>
    tryGet<Ranking>(
      `/rankings?metric_id=${metricId}&level=${level}&window=${window}` +
        `&limit=${limit}&basis=${basis}`,
    ),
  /**
   * A metric's most recent value for every region at a level, ranked.
   *
   * Separate from `rankings` because a value ranking has no window: the endpoint's
   * `window` is a five-way literal with no "latest" in it and rejects the word, while
   * the storage keys value rankings under exactly that sentinel. `hip publish` splits
   * them for the same reason.
   */
  /** A value ranking; with `state`, that state's places alone (they rank within it). */
  values: (metricId: string, level: string, limit = 1000, state?: string) =>
    tryGet<Ranking>(
      `/rankings?metric_id=${metricId}&level=${level}&limit=${limit}&basis=value${state ? `&state=${state}` : ""}`,
    ),
  /** Every place of a level with how many values it holds, for /data's map (Milestone 71). */
  coverage: (level: "municipality" | "county" | "zip", state?: string) =>
    tryGet<{ region_id: number; state_code: string; values: number; zillow: boolean }[]>(
      `/coverage/${level}${state ? `?state=${state}` : ""}`,
    ),
  /** Every series a region has, at the endpoint's ceiling, as `hip publish` writes it. */
  regionObservations: (id: number) =>
    tryGet<{ total: number; observations: Observation[] }>(`/regions/${id}/metrics?limit=20000`),
  observations: (id: number, metricId: string) =>
    tryGet<{ total: number; observations: Observation[] }>(
      `/regions/${id}/metrics?metric_id=${metricId}`,
    ),
  /** Build-time only: unranked annual ACS cost inputs, in ascending survey order. */
  costObservations: (metricId: string, ids: number[]) =>
    tryGet<{ regions: { region_id: number; series: { period_start: string; value: number }[] }[] }>(
      `/compare?metric_id=${encodeURIComponent(metricId)}` + ids.map((id) => `&region_ids=${id}`).join(""),
    ),
  /** Build-time market portrait: only one common month, never undated latest ranks. */
  marketObservations: (metricId: string, ids: number[], period: string) =>
    tryGet<import("./marketPortrait").MarketComparison>(
      `/compare?metric_id=${encodeURIComponent(metricId)}&from=${period}&to=${period}` + ids.map(id => `&region_ids=${id}`).join(""),
    ),
  packet: (id: number, window: string) =>
    tryGet<Packet>(`/regions/${id}/packet?window=${window}`),
  geo: (level: string, state: string, simplify?: number) =>
    tryGet<FeatureCollection>(
      `/geo/${level}?state=${encodeURIComponent(state.toUpperCase())}` +
        (simplify === undefined ? "" : `&simplify=${simplify}`),
    ),
  /**
   * Every state's outline, drawn as context on the map.
   *
   * Not `geo(level)`: these are not regions and carry no `region_id`, which is the whole
   * reason they live in a table of their own (migration 0012). The platform covers New
   * Jersey; a map of New Jersey alone cannot be panned.
   */
  backdrop: () => tryGet<BackdropCollection>(`/geo/backdrop`),
  explanation: (id: number, window: string) =>
    tryGet<Explanation>(`/regions/${id}/explanation?window=${window}`),
  /**
   * Every model's reading of one region, in preference order.
   *
   * Separate from `explanation` rather than replacing it: the singular endpoint is a
   * published contract with an artifact tree behind it, and the plural is additive
   * (Milestone 19). 404s to null like everything else here, because a region with no
   * generated prose is the ordinary state, not an error.
   */
  explanations: (id: number, window: string) =>
    tryGet<{ region_id: number; window: string; explanations: Explanation[] }>(
      `/regions/${id}/explanations?window=${window}`,
    ),
  sources: () => tryGet<SourceEntry[]>(`/sources`),
  catalog: () => tryGet<Catalog>(`/catalog`),
  /** How current each source is (Milestone 27). */
  freshness: () => tryGet<FreshnessReport>(`/freshness`),
  // Every refresh the API keeps (up to a year of Fridays), not its default dozen (critique CH7).
  revisions: () => tryGet<RevisionReport>(`/revisions?batches=52`),
  /** The place's shown figures that changed after first publication (#410). */
  regionRevisions: (id: number) => tryGet<RegionRevisions>(`/regions/${id}/revisions`),
  /**
   * HUD's income limits for the region's county, every band and household size
   * (Milestone 35). Null for the state, and for a ZIP the crosswalk does not place.
   */
  incomeLimits: (id: number) => tryGet<IncomeLimits>(`/regions/${id}/income-limits`),
  affordableHousing: (id: number, overview = true) => tryGet<AffordableHousing>(`/regions/${id}/affordable-housing${overview ? "?overview=true" : ""}`),
  /**
   * The community water systems serving a town or ZIP code, with their health-based
   * violations over five calendar years (Milestone 40). Null for a county or the state,
   * and for a town whose homes are all on private wells.
   */
  waterSystems: (id: number) => tryGet<WaterSystems>(`/regions/${id}/water-systems`),
  similarPlaces: (id: number) => tryGet<SimilarPlaces>(`/regions/${id}/similar-places`),
  /** The region's county's moves (Milestone 50): a town reads its county's. */
  migration: (id: number) => tryGet<Migration>(`/regions/${id}/migration`),
  /** Today's price-to-income against its own history (Milestone 52): counties and the state. */
  persistence: (id: number) => tryGet<Persistence>(`/regions/${id}/persistence`),
  /** A visual story's rows beyond the measures (#438): a daily count, a distribution, a label. */
  storyPoints: (story: string) => tryGet<StoryPoints>(`/stories/${story}/points`),
  workDestinations: (id: number) =>
    tryGet<WorkDestinations>(`/regions/${id}/work-destinations`),
  utilities: (id: number) => tryGet<Utilities>(`/regions/${id}/utilities`),
  community: (id: number) => tryGet<CommunityContext>(`/regions/${id}/community`),
  /** The metric catalog, for the New Jersey page's measure picker. */
  metrics: () => tryGet<MetricEntry[]>(`/metrics`),
};

/**
 * The API's public origin, for links the *browser* follows — the Markdown export is
 * a direct download from the API, not a page this app renders. Everything else in
 * this module is fetched during server render, which is why `API_URL` otherwise stays
 * off the client.
 */
export const publicApiUrl = API_URL;

export { formatValue, formatChange } from "./format";

/** The Census Bureau's regions and divisions (Milestone 67, ARCHITECTURE #539): regions
 *  that carry figures for the home page's map but are not places, so they get no page,
 *  address or search entry. */
export const CENSUS_AREA_LEVELS: ReadonlySet<string> = new Set(["census_region", "census_division"]);

/**
 * Every region that carries at least one observation, for `generateStaticParams`.
 *
 * Asks the API rather than reading `hip publish`'s manifest off disk: the dashboard and
 * the Python side share no code and communicate only over HTTP (ARCHITECTURE #5), and
 * reading its output files would be a second kind of coupling for the sake of one list.
 * The `has_data` filter exists precisely so this question has an HTTP answer — without
 * it the only options were to build 2,181 blank tract pages or to read the manifest.
 *
 * Pages explicitly, because `limit` is capped at 1000 by the endpoint and New Jersey
 * alone returns 1,135. A silent single-page fetch would have dropped 135 regions and
 * produced a site with holes that nothing would have flagged.
 */
export async function regionsWithData(): Promise<Region[]> {
  const all: Region[] = [];
  const limit = 1000;
  for (let offset = 0; ; offset += limit) {
    const page = await tryGet<{ total: number; items: Region[] }>(
      `/regions?has_data=true&limit=${limit}&offset=${offset}`,
    );
    if (!page) {
      // A build that cannot reach the API should fail loudly rather than emit a site
      // with three pages in it.
      throw new Error(
        `Cannot reach the API at ${API_URL}. A static export needs it running: ` +
          `start it with \`make api\` before \`npm run build\`.`,
      );
    }
    all.push(...page.items);
    if (all.length >= page.total || page.items.length === 0) return all.filter((r) => !CENSUS_AREA_LEVELS.has(r.level));
  }
}

const nationalRates = new Map<string, Promise<Observation[] | null>>();

/**
 * One national series — the 30-year rate's, FHFA's index, the scoreboard's — fetched once per build worker
 * rather than once per page: it is one series for the whole country, and every region
 * page and the affordability page asking for it would be thousands of requests.
 */
function nationalRateSeries(metricId: string): Promise<Observation[] | null> {
  let series = nationalRates.get(metricId);
  if (!series) {
    series = (async () => {
      const nation = (await api.regions("level=nation&limit=1"))?.items[0];
      if (!nation) return null;
      return (await api.observations(nation.region_id, metricId))?.observations ?? null;
    })();
    nationalRates.set(metricId, series);
  }
  return series;
}

/**
 * The Census Bureau's four regions, each with its divisions' monthly price index and its
 * new-home series, for the home page's region map (Milestone 67). Read from the
 * census-region and census-division regions migration 0040 added; a warehouse without
 * them returns an empty list and the map shows no figures.
 */
export async function censusRegionSeries(): Promise<import("./regionFigures").RegionSeries[]> {
  const [regions, divisions] = await Promise.all([
    api.regions("level=census_region&limit=10"),
    api.regions("level=census_division&limit=20"),
  ]);
  const read = async (id: number, metric: string) => ((await api.observations(id, metric))?.observations ?? []).filter((o) => o.value !== null).map((o) => ({ value: o.value as number, period_start: o.period_start }));
  const FRED_SUFFIX: Record<string, string> = { "1": "NE", "2": "MW", "3": "S", "4": "W" };
  return Promise.all((regions?.items ?? []).map(async (region) => ({
    name: region.name,
    fred: FRED_SUFFIX[region.geoid] ?? "",
    divisions: await Promise.all((divisions?.items ?? []).filter((d) => d.parent_id === region.region_id).map(async (d) => ({ name: d.name, hpi: await read(d.region_id, "fhfa_hpi_division_monthly") }))),
    starts: await read(region.region_id, "housing_starts_saar"),
    sales: await read(region.region_id, "new_home_sales_saar"),
    price: await read(region.region_id, "new_home_median_sale_price"),
  })));
}

/** The home page's national scoreboard (Milestone 57): every series it reads, cached. */
export async function nationalScoreSeries(rateMetricId?: string): Promise<ScoreSeries> {
  const read = async (id: string) => (await nationalRateSeries(id)) ?? [];
  const [rate, hpi, listings, priceCutShare, daysOnMarket, rentCpi, starts, newHomeSupply, newHomePrice, newHomeSales, income, rentalVacancy, homeownership, delinquency] = await Promise.all([
    rateMetricId ? read(rateMetricId) : Promise.resolve([]),
    read("fhfa_hpi_us_monthly"),
    read("realtor_active_listings"),
    read("realtor_price_reduced_share"),
    read("realtor_median_days_on_market"),
    read("cpi_rent_primary_residence"),
    read("housing_starts_saar"),
    read("new_home_months_supply"),
    read("new_home_median_sale_price"),
    read("new_home_sales_saar"),
    read("us_median_hh_income"),
    read("hvs_rental_vacancy_rate"),
    read("hvs_homeownership_rate"),
    read("mortgage_delinquency_rate"),
  ]);
  return {
    rate: rateMetricId ? { metricId: rateMetricId, readings: rate } : null,
    hpi, listings, priceCutShare, daysOnMarket, rentCpi, starts, newHomeSupply, newHomePrice,
    newHomeSales, income, rentalVacancy, homeownership, delinquency,
  };
}

/**
 * Today's national 30-year rate: Freddie Mac's latest weekly benchmark (Milestone 26).
 *
 * The monthly average was used until then, which priced September 2026's cards at
 * August's 6.67% while that week's benchmark was 6.95%. Falls back to the monthly
 * series only where no weekly reading has been loaded, so a warehouse built before the
 * weekly series existed still prices a card rather than printing none.
 */
export async function nationalMortgageRate(): Promise<{
  value: number;
  period_start: string;
  metric_id: string;
} | null> {
  for (const metricId of ["mortgage_rate_30y_weekly", "mortgage_rate_30y"]) {
    const latest = (await nationalRateSeries(metricId))?.at(-1);
    if (latest) {
      return { value: latest.value, period_start: latest.period_start, metric_id: metricId };
    }
  }
  return null;
}

/**
 * The national rate in one month, "2021-07", or null where the series has no reading then:
 * the rate buyers faced when a past rise in value began (Milestone 23).
 */
export async function nationalMortgageRateIn(
  month: string,
): Promise<{ value: number; period_start: string } | null> {
  const reading = (await nationalRateSeries("mortgage_rate_30y"))?.find(
    (o) => o.period_start.slice(0, 7) === month,
  );
  return reading
    ? { value: reading.value, period_start: reading.period_start }
    : null;
}

/**
 * Origin the published JSON artifacts are served from, for links the browser follows.
 *
 * Separate from `publicApiUrl` because the two halves are deployed to different places:
 * HTML to a static host with a file-count limit, artifacts to object storage without
 * one. In development both default to the same local API.
 */
export const artifactUrl = process.env.NEXT_PUBLIC_ARTIFACT_URL ?? API_URL;

/** A source and the terms it was published under, for the site-wide attribution. */
export type SourceEntry = {
  source_id: string;
  name: string;
  publisher: string;
  license: string;
  /** Canonical root, as the packet records it — may be an API endpoint. */
  url: string;
  /** Where to send a reader; equals `url` when the source has no separate page. */
  homepage: string;
  cadence: string;
  /** Milestone 31: what its terms allow, and the statements they require the site to show. */
  licence_class?: string | null;
  terms_url?: string | null;
  terms_checked?: string | null;
  terms_note?: string | null;
  notices?: string[];
  /** Who owns series it redistributes (FRED serves Freddie Mac's mortgage rate). */
  originators?: string[];
  releases: { vintage: string; fetched_at: string; row_count: number }[];
};

/** One source's freshness (Milestone 27, `GET /freshness`). */
export type FreshnessStatus = "current" | "pending" | "unreachable" | "not_tracked";

export type SourceCoverage = "nj_pa" | "nj" | "pa" | "national";

export type SourceFreshness = {
  source_id: string;
  name: string;
  publisher: string;
  cadence: string;
  /** Whose places it covers (Milestone 70). */
  coverage: SourceCoverage;
  /** A picture taken when downloaded, not figures for a period (Milestone 70). */
  snapshot?: boolean;
  /** Downloaded by hand: no automated check can see a newer edition (Milestone 71). */
  manual?: boolean;
  /** Where the publisher's dataset is, for a reader (Milestone 71). */
  homepage?: string | null;
  status: FreshnessStatus;
  /** The newest period actually loaded, not merely discovered. ISO dates. */
  period_observed_start: string | null;
  period_observed_end: string | null;
  /** For HUD's income limits, the day the newest year's took effect (#350). */
  in_force_from?: string | null;
  /** What the publisher itself said, when it said anything. */
  published: string | null;
  /** When the publisher was last asked. ISO timestamp. */
  checked_at: string | null;
  pending: string | null;
  pending_from: string | null;
  /** When this source's data was last downloaded. ISO timestamp. */
  acquired_at: string | null;
  /** The publisher's announced releases from the build day on, as its calendar says. */
  expected?: { day: string; precision: "day" | "month"; covers: string }[];
  /** The weekday a weekly release keeps, where that is the calendar. */
  expected_weekly?: string | null;
  /** Where the publisher's calendar is, when it has one. */
  calendar_url?: string | null;
  /** Whether `expected` is the publisher's calendar or what it told the project (#370). */
  expected_by?: "calendar" | "inquiry" | null;
  /** What the publisher told the project directly (#370). */
  inquiries?: Inquiry[];
};

/** A publisher's direct answer to the project, by email or a records request (#370). */
export type Inquiry = {
  answered: string;
  office: string;
  via: "email" | "records request";
  /** The publisher's words, for an email. */
  said?: string | null;
  /** What was released, for a records request. */
  received?: string | null;
  expected?: { day: string; precision: "day" | "month"; covers: string } | null;
};

export type FreshnessReport = {
  site_version: string;
  /** When the report — and so the page — was built. ISO timestamp. */
  generated_at: string;
  sources: SourceFreshness[];
};

/** One place's largest revision in a group, standing for all of that place's (`GET /revisions`). */
export type RevisedPlace = {
  region_id: number;
  name: string;
  /** TIGER's legal name, "Clinton town", only where its county has a same-named place (M71). */
  name_lsad?: string | null;
  level: string | null;
  /** The containing county, for a municipality. */
  county: string | null;
  /** Its state's postal code (Milestone 70); none for the nation. */
  state?: "NJ" | "PA" | null;
  /** Whether the site has a page for this place to link to. */
  has_page: boolean;
  period_start: string;
  /** The observation's own end date, for labelling ("2015", not "Jan 2015"). */
  period_end: string;
  old_value: number | null;
  new_value: number | null;
  /** Survey margins at 90% beside each value; null before 2026-10-08, when none were kept. */
  old_margin?: number | null;
  new_margin?: number | null;
  /** (new − old) / |old|, a fraction; null when either side is missing or old is zero. */
  change: number | null;
  /** new − old in the metric's unit: points, for a share or rate (Milestone 70). */
  difference?: number | null;
  /** How many of this place's periods moved in this group. */
  periods: number;
};

/** A shown figure that changed after this site first published it (`GET /regions/{id}/revisions`). */
export type RevisedFigure = {
  metric_id: string;
  period_start: string;
  first_value: number;
  latest_value: number;
  revisions: number;
  last_revised_on: string;
};
export type RegionRevisions = { region_id: number; figures: RevisedFigure[] };

/** One metric's revisions in one refresh, split by whether the period had ended. */
export type RevisionGroup = {
  metric_id: string;
  label: string;
  unit: string;
  frequency: string | null;
  source_id: string | null;
  /** The period had not ended when the figure changed: a month filling in, not a correction. */
  under_way: boolean;
  /** This site changed how it computes the figure that day: what a reader is told (M28). */
  method_change?: string | null;
  figures: number;
  places: number;
  /** End dates of the earliest and latest revised periods. */
  earliest_period: string;
  latest_period: string;
  rose: number;
  fell: number;
  /** The median |change| across the group's figures, a fraction. */
  median_change: number | null;
  /** The median |new − old|, in the metric's unit. */
  median_difference?: number | null;
  /** Its source is a snapshot replaced by a newer one, not a period filling in. */
  snapshot?: boolean;
  largest: RevisedPlace[];
};

/** Every figure one refresh revised, by UTC day. */
export type RevisionBatch = {
  revised_on: string;
  figures: number;
  groups: RevisionGroup[];
};

export type RevisionReport = {
  generated_at: string;
  /** When the oldest kept revision was written; null if none ever was. */
  recorded_since: string | null;
  /** Every batch ever recorded, including those beyond `batches`. */
  total_batches: number;
  /** The most recent refreshes that revised anything, newest first. */
  batches: RevisionBatch[];
};

/** Today's price-to-income against the region's own history (Milestone 52). */
export type PersistenceEpisode = {
  start: number;
  end: number;
  years: number;
  peak_year: number;
  peak_vs_median: number;
  back_to_median: number | null;
};

export type Persistence = {
  region_id: number;
  first_year: number;
  last_year: number;
  years: number;
  missing_years: number[];
  vs_median: number | null;
  vs_median_low: number | null;
  vs_median_high: number | null;
  rank: number | null;
  rank_best: number | null;
  rank_worst: number | null;
  peak_year: number | null;
  peak_vs_median: number | null;
  above_median_since: number | null;
  episodes: PersistenceEpisode[];
  series: { year: number; vs_median: number }[];
  validation: { from: number; to: number; index_change: number; dollar_change: number; agrees: boolean } | null;
  withheld: string | null;
  fetched_at: string | null;
  sources: string[];
};
