/**
 * Which section of a region page a metric belongs to.
 *
 * A presentation concern, so it lives with the pages rather than in `config/metrics.yml`:
 * the warehouse has no stake in how a page is sectioned. The cost of keeping it here is
 * drift — a metric added to the config and not to this table — and the fallback is the
 * guard: an unlisted metric lands in "Other measures", never nowhere, and the test beside
 * this file lists the catalog so a new metric shows up there as a failure to classify.
 *
 * Within a group, rows follow the order listed here: the figure a reader looks for first
 * leads.
 */

export type Group = {
  key: string;
  title: string;
  metrics: readonly string[];
  /** The map ramp, where the group has none of its own: one of the four in tokens.css. */
  ramp?: "prices" | "affordability" | "incomes" | "housing";
};

export const GROUPS: readonly Group[] = [
  {
    key: "assistance",
    title: "Affordable housing and assistance",
    ramp: "affordability",
    metrics: ["nj_ah_present_need", "nj_ah_prospective_need", "nj_ah_completed_units", "nj_ah_trust_balance"],
  },
  {
    key: "prices",
    title: "Prices",
    metrics: [
      "zhvi_sfr",
      // ARCHITECTURE #424: the cheapest third of homes, beside the typical one.
      "zhvi_bottom_tier",
      // Beside the index on purpose. One is modelled, one is what buyers actually
      // paid, and SPEC principle 11 turns on a reader being able to see which is
      // which — adjacent is where that comparison is unavoidable.
      "sr1a_median_sale_price",
      "acs_median_home_value",
      "modiv_median_assessed_value",
      "zori_all",
      "acs_median_gross_rent",
      // What a place rents for by size, then how wide its rents run (Milestone 34).
      "acs_median_rent_studio",
      "acs_median_rent_1br",
      "acs_median_rent_2br",
      "acs_median_rent_3br",
      "acs_median_rent_4br",
      "acs_rent_lower_quartile",
      "acs_rent_upper_quartile",
      "hud_fmr_2br",
      // Every size, county and ZIP, for the rent comparison (Milestone 35).
      "hud_fmr_0br",
      "hud_fmr_1br",
      "hud_fmr_3br",
      "hud_fmr_4br",
      "hud_safmr_0br",
      "hud_safmr_1br",
      "hud_safmr_2br",
      "hud_safmr_3br",
      "hud_safmr_4br",
      "fhfa_hpi",
      "fhfa_hpi_us_monthly",
      "fhfa_hpi_division_monthly",
      "fhfa_hpi_all_transactions",
      // Milestone 52: inputs to the long-run comparison, `shown: false`; grouped so the
      // catalog stays whole, never listed on a page.
      "fhfa_hpi_county",
      // Milestone 57: the home page's national scoreboard, `shown: false`.
      "realtor_active_listings",
      "realtor_price_reduced_listings",
      "realtor_price_reduced_share",
      "cpi_rent_primary_residence",
      "housing_starts_saar",
      "new_home_months_supply",
      "new_home_median_sale_price",
      "new_home_sales_saar",
      "us_median_hh_income",
      "hvs_rental_vacancy_rate",
      "hvs_homeownership_rate",
      "mortgage_delinquency_rate",
    ],
  },
  {
    key: "affordability",
    title: "Affordability",
    metrics: [
      "price_to_income",
      // ARCHITECTURE #416: what buyers paid, its own measure beside Zillow's.
      "sale_price_to_income",
      "price_to_ami",
      "rent_to_income",
      "fmr_to_income",
      "acs_renter_cost_burden",
      "acs_renter_severe_burden",
      "chas_renter_cost_burden",
      "chas_renter_severe_burden",
      "chas_owner_cost_burden",
      "acs_owner_severe_burden",
      // What owners already pay, beside the cost of buying today (Milestone 34).
      "acs_owner_costs_mortgage",
      "acs_owner_costs_no_mortgage",
      "modiv_median_tax_bill",
      // Pennsylvania's tax bill: what owners report, from the Census (Milestone 68).
      "acs_median_real_estate_taxes",
      "nj_effective_tax_rate",
      "nj_general_tax_rate",
      // Not an affordability measure, but the figure that explains why the two rates
      // above differ, and a reader looking at them is exactly who needs it.
      "nj_director_ratio",
      "mortgage_rate_30y",
      "mortgage_rate_30y_weekly",
    ],
  },
  {
    // The running costs of a home beyond its mortgage and tax (Milestone 33): what the
    // cost of owning reads its insurance and utility bills from, shown as levels and
    // never ranked, because the Census gives them only in brackets (ARCHITECTURE #279).
    key: "running",
    title: "Running costs",
    ramp: "affordability",
    metrics: [
      "acs_median_home_insurance",
      "acs_median_electricity",
      "acs_median_gas",
      "acs_median_water_sewer",
      "acs_median_other_fuel",
      "acs_renters_paying_utilities",
      // What the homes here are heated with, which sets the winter bills (Milestone 34).
      "acs_heat_gas_share",
      "acs_heat_electric_share",
      "acs_heat_oil_share",
      "acs_heat_propane_share",
      "acs_heat_other_share",
    ],
  },
  {
    key: "incomes",
    title: "Incomes and jobs",
    metrics: [
      "acs_median_hh_income",
      "saipe_median_hh_income",
      "hud_area_median_income",
      "hud_income_limit_80",
      "unemployment_rate",
    ],
  },
  {
    key: "housing",
    title: "Homes and people",
    metrics: [
      "permits_total_units",
      // What was built and what came down (Milestone 39), after what was permitted.
      "nj_units_certified",
      "nj_units_certified_1_2",
      "nj_units_certified_multi",
      "nj_units_certified_mixed",
      "nj_units_demolished",
      "nj_net_units_added",
      "nj_net_units_per_1000",
      "nj_certificates_reporting_share",
      "nj_demolitions_reporting_share",
      "acs_housing_units",
      "acs_vacancy_rate",
      "acs_homeownership_rate",
      "acs_population",
      "pep_population",
      "net_migration_returns",
      // Milestone 50: who moves in and out, and what they earn.
      "irs_inflow_returns",
      "irs_outflow_returns",
      "irs_net_migration_per_1000",
      "irs_inflow_agi_per_return",
      "irs_outflow_agi_per_return",
      "irs_nonmigrant_agi_per_return",
      "irs_arrival_income_ratio",
      "modiv_residential_parcels",
      "modiv_multifamily_share",
      "modiv_vacant_land_share",
      "modiv_median_year_built",
      "modiv_median_lot_acres",
    ],
  },
  {
    // The homes themselves, from the ACS in depth (Milestone 34): what kind, how old, how
    // big, in what condition, and how many stand empty and why. Bands of a distribution
    // are listed in order and never ranked (ARCHITECTURE #283).
    key: "homes",
    title: "The homes",
    ramp: "housing",
    metrics: [
      "acs_share_detached",
      "acs_share_attached",
      "acs_share_2_4_units",
      "acs_share_5_19_units",
      "acs_share_20plus_units",
      "acs_share_mobile_homes",
      "acs_median_year_built",
      "acs_share_built_2000_later",
      "acs_share_built_1980_1999",
      "acs_share_built_1940_1979",
      "acs_share_built_pre_1940",
      "acs_share_0_1_bedrooms",
      "acs_share_2_bedrooms",
      "acs_share_3_bedrooms",
      "acs_share_4plus_bedrooms",
      "acs_share_3plus_bedrooms",
      "acs_overcrowded_share",
      "acs_lacking_plumbing_share",
      "acs_lacking_kitchen_share",
      "acs_rental_vacancy_rate",
      "acs_homeowner_vacancy_rate",
      "acs_vacant_seasonal_share",
      "acs_vacant_other_share",
    ],
  },
  {
    // How homes change hands (Milestone 36): what the deeds say, beside the median sale
    // price in "Prices", and when the town last brought assessments back to market.
    key: "sales",
    title: "How homes sell",
    ramp: "prices",
    metrics: [
      "sr1a_median_sale_price_12m",
      "sr1a_price_lower_quartile",
      "sr1a_price_upper_quartile",
      "sr1a_sales_count",
      // Milestone 49: how often homes here change hands, for their number.
      "sr1a_turnover_per_1000",
      "sr1a_median_price_per_sqft",
      "sr1a_median_year_built_sold",
      "sr1a_median_sales_ratio",
      "nj_revaluation_year",
    ],
  },
  {
    // Who lives here and how they get around (Milestone 34).
    key: "people",
    title: "Households and getting around",
    ramp: "incomes",
    metrics: [
      "acs_avg_household_size",
      "acs_living_alone_share",
      "acs_married_couple_share",
      "acs_with_children_share",
      "acs_disability_share",
      "acs_k12_private_share",
      "acs_k8_private_share",
      "acs_hs_private_share",
      "acs_no_vehicle_share",
      "acs_commute_transit_share",
      "acs_work_from_home_share",
      "acs_commute_drove_alone_share",
      "acs_commute_walked_share",
      "acs_mean_commute_minutes",
      "acs_commute_60plus_share",
    ],
  },
  {
    // Where residents work and how near homes are to transit (Milestone 45). Shares of
    // jobs from LODES and of homes from the National Transit Map, never ranked.
    key: "getting-around",
    title: "Where people work and transit nearby",
    ramp: "incomes",
    metrics: [
      "lodes_resident_jobs",
      "lodes_work_same_town_share",
      "lodes_work_home_county_share",
      "lodes_work_other_nj_share",
      "lodes_work_nyc_share",
      "lodes_work_pennsylvania_share",
      "lodes_work_other_pa_share",
      "lodes_work_new_jersey_share",
      "lodes_work_other_state_share",
      "transit_rail_homes_share",
      "transit_bus_homes_share",
      "transit_any_homes_share",
    ],
  },
  {
    // The mortgages buyers here took, from HMDA, and FHA's county limit (Milestone 48).
    key: "lending",
    title: "Mortgages",
    ramp: "incomes",
    metrics: [
      "hmda_purchase_loans",
      "hmda_median_rate",
      "hmda_median_loan_amount",
      "hmda_median_ltv",
      "hmda_median_loan_costs",
      "hmda_median_income",
      "hmda_conventional_share",
      "hmda_fha_share",
      "hmda_va_share",
      "hmda_denial_rate",
      "hmda_denial_dti_share",
      "hmda_denial_value_share",
      "hmda_denial_credit_share",
      "hud_fha_limit_1unit",
    ],
  },
  {
    // Flood, contamination and drinking water (Milestone 40). Shares of homes are
    // estimates over 2020's homes; counts of sites are never ranked (ARCHITECTURE #303).
    key: "hazards",
    title: "Flood and environment",
    ramp: "affordability",
    metrics: [
      "fema_flood_homes_share",
      "fema_flood_homes_share_moderate",
      "fema_flood_homes",
      "fema_mapped_homes_share",
      "njdep_tidal_homes_share",
      "fema_flood_claims",
      "fema_flood_claims_per_1000",
      "fema_flood_claims_paid",
      "fema_flood_claims_unplaced",
      "njdep_sites_open",
      "njdep_sites_post_remedy",
      "njdep_sites_heating_oil",
      "water_homes_share_public",
      "water_homes_share_violation",
    ],
  },
  {
    // Read only by the visual stories (2026-10-22); `shown: false`, unranked, so no
    // picker or figure list offers them. Listed so the catalogue stays complete.
    key: "stories",
    title: "Visual stories only",
    metrics: [
      "osm_wawa_count",
      "osm_quickchek_count",
      "osm_sheetz_count",
      "osm_starbucks_count",
      "osm_dunkin_count",
      "osm_trader_joes_count",
      "osm_whole_foods_count",
      "osm_diner_count",
      "tree_canopy_homes_share",
      "elevation_homes_feet",
      "elevation_low_homes_share",
      "streets_court_circle_share",
      "streets_street_avenue_share",
      "noise_homes_share_55db",
      "noise_homes_share_65db",
      "lights_homes_radiance",
      "osm_bagel_count",
      "osm_pizza_count",
      "overture_wawa_count",
      "overture_quickchek_count",
      "overture_sheetz_count",
      "overture_starbucks_count",
      "overture_dunkin_count",
      "overture_trader_joes_count",
      "overture_whole_foods_count",
      "overture_diner_count",
      "overture_bagel_count",
      "overture_pizza_count",
      "overture_kings_count",
      "overture_wegmans_count",
      "overture_playa_bowls_count",
      "overture_mcdonalds_count",
      "overture_dollar_store_count",
      "overture_tennis_count",
      "overture_yoga_count",
      "overture_golf_count",
      "overture_laundromat_count",
      "overture_pawn_count",
      "realtor_median_days_on_market",
      "wikidata_incorporated_year",
      "nj_incorporated_year",
      "wikidata_notable_births",
      "nclimgrid_days_over_90",
      "nlcd_impervious_homes_share",
      "msft_median_footprint_sqft",
    ],
  },
];

export const OTHER: Omit<Group, "metrics"> = {
  key: "other",
  title: "Other measures",
};

export type Section<T> = { key: string; title: string; rows: T[] };

/** Rows sorted into sections in page order; an empty section is left out. */
export function groupRows<T extends { metric_id: string }>(
  rows: T[],
): Section<T>[] {
  const sections: Section<T>[] = GROUPS.map((g) => ({
    key: g.key,
    title: g.title,
    rows: [],
  }));
  const other: Section<T> = { ...OTHER, rows: [] };
  const position = new Map<string, [number, number]>();
  GROUPS.forEach((g, gi) =>
    g.metrics.forEach((m, mi) => position.set(m, [gi, mi])),
  );

  for (const row of rows) {
    const at = position.get(row.metric_id);
    (at ? sections[at[0]] : other).rows.push(row);
  }
  for (const section of sections) {
    section.rows.sort(
      (a, b) => position.get(a.metric_id)![1] - position.get(b.metric_id)![1],
    );
  }
  return [...sections, other].filter((s) => s.rows.length > 0);
}

/**
 * The sequential ramp a measure's map is drawn in, by the group it belongs to.
 *
 * Hue says what kind of question the map is answering — a price, an affordability
 * ratio, an income, the housing stock — while lightness goes on meaning magnitude, as a
 * sequential ramp must. The two never compete, because a reader sees one measure at a
 * time: within a map the hue is constant and only the lightness moves.
 *
 * Deliberately one hue per *group*, not per metric. A shade of its own for each of the
 * 29 measures would carry no information the label does not already give — nobody sees
 * two measures at once — while leaving a reader unable to tell whether a color
 * difference means "a different measure" or "a different figure", which is the one thing
 * the ramp exists to say. It would also need 29 ramps validated in two themes to buy it.
 *
 * "Other measures" falls back to the plain blue, so an unlisted metric is drawn rather
 * than dropped — the same guard `groupRows` gives it.
 */
export function rampFor(metricId: string): string[] {
  const group = GROUPS.find((g) => g.metrics.includes(metricId));
  // A group added after the four ramps (Milestone 33's running costs had none until
  // Milestone 34) borrows one, rather than naming a ramp tokens.css never defined.
  const name = group ? (group.ramp ?? group.key) : "prices";
  return ["100", "250", "400", "550", "700"].map(
    (step) => `var(--seq-${name}-${step})`,
  );
}
