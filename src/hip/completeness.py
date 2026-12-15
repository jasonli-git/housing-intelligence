"""The completeness standing check (ROADMAP.md, "The completeness standing check").

A platform can look more complete by filling cells — a neighbouring geography's figure,
an old observation, a model shown as a measurement — and become less truthful doing it.
So completeness is measured along six fixed dimensions, the same way every run, and each
run's full report is kept (`reports/completeness/`) so the next can be compared with it.
**A blank that stays blank is not a regression; a blank filled by a proxy the page does
not name is.**

Three dimensions are measured from the warehouse: geographic coverage, the three dates
per source (through the freshness report, Milestone 27), and match quality. The
community records (Milestone 47: schools, crime, health, broadband) are not figures in
`fact_metric_observation` but documents in `community_records`, so their coverage and
quality — suppressed school results, agencies reporting part of a year, CDC intervals —
are measured on their own (`measure_community`, #355). The other
three are judgments, and they are recorded here as data rather than re-judged each run,
because a judgment made afresh every time is not a measurement:

- each metric's **subject** (`METRIC_SUBJECTS`), which a test requires for every
  configured metric, so a new one cannot land unclassified;
- a **fixed list of reader questions** (`QUESTIONS`), taken from the questions ROADMAP
  already names — Milestone 17's views, what they decided not to answer, and Milestone
  27's two pages — rather than invented for the check;
- each licence's **reuse rights** (`LICENCE_RIGHTS`), keyed by the licence text in
  `config/sources.yml`, where "unverified" means the licence as recorded does not say and
  nobody has checked the publisher's terms. That is a finding, not a gap in the check.

An inspection command, not a pipeline stage, like `hip footprint`: it reads and reports.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from typing import Literal

from sqlalchemy import text
from sqlalchemy.orm import Session

from hip.config import Source, load_metrics
from hip.warehouse.freshness import SourceFreshness, build_report

SUBJECTS = (
    "price",
    "rent",
    "financing",
    "taxes",
    # What a home costs to run beyond its mortgage and tax: insurance and utility bills
    # (Milestone 33).
    "running",
    "stock",
    "supply",
    "assistance",
    "hazards",
    "access",
)

# Every configured metric's subject, or "context" for one that describes the people or
# the economy rather than the housing (income, population, jobs, migration, and the
# cost-burden shares, which are outcomes of price and rent rather than either). A ratio
# takes its numerator's subject. HUD's income limits are eligibility thresholds for
# assistance, not a count of assisted homes or vouchers. M41's delivery metrics
# describe municipal reports, separately from these income thresholds.
METRIC_SUBJECTS: dict[str, str] = {
    "nj_ah_present_need": "assistance",
    "nj_ah_prospective_need": "assistance",
    "nj_ah_completed_units": "assistance",
    "nj_ah_trust_balance": "assistance",
    "zhvi_sfr": "price",
    "zhvi_bottom_tier": "price",
    "acs_median_home_value": "price",
    "fhfa_hpi": "price",
    "fhfa_hpi_all_transactions": "price",
    "fhfa_hpi_county": "price",
    "fhfa_hpi_us_monthly": "price",
    "fhfa_hpi_division_monthly": "price",
    "sr1a_median_sale_price": "price",
    "sr1a_sales_count": "price",
    "sr1a_turnover_per_1000": "price",
    "sr1a_price_lower_quartile": "price",
    "sr1a_price_upper_quartile": "price",
    "sr1a_median_sale_price_12m": "price",
    "sr1a_median_year_built_sold": "stock",
    "sr1a_median_price_per_sqft": "price",
    "sr1a_median_sales_ratio": "taxes",
    "nj_revaluation_year": "taxes",
    "modiv_median_assessed_value": "price",
    "price_to_income": "price",
    "sale_price_to_income": "price",
    "price_to_ami": "price",
    "zori_all": "rent",
    "acs_median_gross_rent": "rent",
    "hud_fmr_2br": "rent",
    "hud_fmr_0br": "rent",
    "hud_fmr_1br": "rent",
    "hud_fmr_3br": "rent",
    "hud_fmr_4br": "rent",
    "hud_safmr_0br": "rent",
    "hud_safmr_1br": "rent",
    "hud_safmr_2br": "rent",
    "hud_safmr_3br": "rent",
    "hud_safmr_4br": "rent",
    "rent_to_income": "rent",
    "fmr_to_income": "rent",
    "mortgage_rate_30y": "financing",
    "mortgage_rate_30y_weekly": "financing",
    "realtor_active_listings": "price",
    "realtor_price_reduced_listings": "price",
    "realtor_price_reduced_share": "price",
    "cpi_rent_primary_residence": "rent",
    "housing_starts_saar": "supply",
    "new_home_months_supply": "supply",
    "new_home_median_sale_price": "price",
    "new_home_sales_saar": "supply",
    "us_median_hh_income": "context",
    "hvs_rental_vacancy_rate": "stock",
    "hvs_homeownership_rate": "stock",
    "mortgage_delinquency_rate": "financing",
    "modiv_median_tax_bill": "taxes",
    "nj_general_tax_rate": "taxes",
    "nj_effective_tax_rate": "taxes",
    "nj_director_ratio": "taxes",
    "acs_median_real_estate_taxes": "taxes",
    "acs_median_home_insurance": "running",
    "acs_median_electricity": "running",
    "acs_median_gas": "running",
    "acs_median_water_sewer": "running",
    "acs_median_other_fuel": "running",
    "acs_renters_paying_utilities": "running",
    "acs_vacancy_rate": "stock",
    "acs_homeownership_rate": "stock",
    "modiv_residential_parcels": "stock",
    "modiv_median_year_built": "stock",
    "modiv_median_lot_acres": "stock",
    "modiv_multifamily_share": "stock",
    "modiv_vacant_land_share": "stock",
    "permits_total_units": "supply",
    # Milestone 39: the end of the pipeline permits start, and the stock it adds to.
    "nj_units_certified": "supply",
    "nj_units_certified_1_2": "supply",
    "nj_units_certified_multi": "supply",
    "nj_units_certified_mixed": "supply",
    "nj_units_demolished": "supply",
    "nj_net_units_added": "supply",
    "nj_net_units_per_1000": "supply",
    "nj_certificates_reporting_share": "supply",
    "nj_demolitions_reporting_share": "supply",
    "acs_housing_units": "stock",
    # Milestone 40: flood, contaminated ground and drinking water.
    "fema_flood_homes_share": "hazards",
    "fema_flood_homes_share_moderate": "hazards",
    "fema_flood_homes": "hazards",
    "fema_mapped_homes_share": "hazards",
    "njdep_tidal_homes_share": "hazards",
    "fema_flood_claims": "hazards",
    "fema_flood_claims_paid": "hazards",
    "fema_flood_claims_per_1000": "hazards",
    "fema_flood_claims_unplaced": "hazards",
    "njdep_sites_open": "hazards",
    "njdep_sites_post_remedy": "hazards",
    "njdep_sites_heating_oil": "hazards",
    "water_homes_share_public": "hazards",
    "water_homes_share_violation": "hazards",
    "acs_median_hh_income": "context",
    "saipe_median_hh_income": "context",
    "acs_population": "context",
    "pep_population": "context",
    "unemployment_rate": "context",
    "net_migration_returns": "context",
    "irs_inflow_returns": "context",
    "irs_outflow_returns": "context",
    "irs_net_migration_per_1000": "context",
    "irs_inflow_agi_per_return": "context",
    "irs_outflow_agi_per_return": "context",
    "irs_nonmigrant_agi_per_return": "context",
    "irs_arrival_income_ratio": "context",
    "hud_area_median_income": "context",
    "hud_income_limit_80": "context",
    "acs_renter_cost_burden": "context",
    "chas_owner_cost_burden": "context",
    "chas_renter_cost_burden": "context",
    "chas_renter_severe_burden": "context",
    # Milestone 34's ACS in depth: rents by size to rent, heating fuel to running costs,
    # commuting and car ownership to access, the homes to stock, and the rest — owner
    # costs, severe burden, households and disability — to context.
    "acs_median_rent_studio": "rent",
    "acs_median_rent_1br": "rent",
    "acs_median_rent_2br": "rent",
    "acs_median_rent_3br": "rent",
    "acs_median_rent_4br": "rent",
    "acs_rent_lower_quartile": "rent",
    "acs_rent_upper_quartile": "rent",
    "acs_owner_costs_mortgage": "context",
    "acs_owner_costs_no_mortgage": "context",
    "acs_renter_severe_burden": "context",
    "acs_owner_severe_burden": "context",
    "acs_share_detached": "stock",
    "acs_share_attached": "stock",
    "acs_share_2_4_units": "stock",
    "acs_share_5_19_units": "stock",
    "acs_share_20plus_units": "stock",
    "acs_share_mobile_homes": "stock",
    "acs_median_year_built": "stock",
    "acs_share_built_2000_later": "stock",
    "acs_share_built_1980_1999": "stock",
    "acs_share_built_1940_1979": "stock",
    "acs_share_built_pre_1940": "stock",
    "acs_share_0_1_bedrooms": "stock",
    "acs_share_2_bedrooms": "stock",
    "acs_share_3_bedrooms": "stock",
    "acs_share_4plus_bedrooms": "stock",
    "acs_share_3plus_bedrooms": "stock",
    "acs_overcrowded_share": "stock",
    "acs_lacking_plumbing_share": "stock",
    "acs_lacking_kitchen_share": "stock",
    "acs_avg_household_size": "context",
    "acs_no_vehicle_share": "access",
    "acs_rental_vacancy_rate": "stock",
    "acs_homeowner_vacancy_rate": "stock",
    "acs_vacant_seasonal_share": "stock",
    "acs_vacant_other_share": "stock",
    "acs_heat_gas_share": "running",
    "acs_heat_electric_share": "running",
    "acs_heat_oil_share": "running",
    "acs_heat_propane_share": "running",
    "acs_heat_other_share": "running",
    "acs_commute_transit_share": "access",
    "acs_work_from_home_share": "access",
    "acs_commute_drove_alone_share": "access",
    "acs_commute_walked_share": "access",
    "acs_mean_commute_minutes": "access",
    "acs_commute_60plus_share": "access",
    # Milestone 45: where residents work, and how near homes are to transit.
    "lodes_resident_jobs": "access",
    "lodes_work_same_town_share": "access",
    "lodes_work_home_county_share": "access",
    "lodes_work_other_nj_share": "access",
    "lodes_work_nyc_share": "access",
    "lodes_work_pennsylvania_share": "access",
    "lodes_work_other_pa_share": "access",
    "lodes_work_new_jersey_share": "access",
    "lodes_work_other_state_share": "access",
    "transit_rail_homes_share": "access",
    # Milestone 48: the mortgages buyers here took, and FHA's county limit.
    "hmda_purchase_loans": "financing",
    "hmda_median_rate": "financing",
    "hmda_median_loan_amount": "financing",
    "hmda_median_ltv": "financing",
    "hmda_median_loan_costs": "financing",
    "hmda_median_income": "financing",
    "hmda_conventional_share": "financing",
    "hmda_fha_share": "financing",
    "hmda_va_share": "financing",
    "hmda_denial_rate": "financing",
    "hmda_denial_dti_share": "financing",
    "hmda_denial_value_share": "financing",
    "hmda_denial_credit_share": "financing",
    "hud_fha_limit_1unit": "financing",
    "transit_bus_homes_share": "access",
    "transit_any_homes_share": "access",
    "acs_living_alone_share": "context",
    "acs_married_couple_share": "context",
    "acs_with_children_share": "context",
    "acs_disability_share": "context",
    "acs_k12_private_share": "context",
    "acs_k8_private_share": "context",
    "acs_hs_private_share": "context",
    # The visual stories (2026-10-22): shops, shade, height and street names describe
    # the place rather than its housing.
    "osm_wawa_count": "context",
    "osm_quickchek_count": "context",
    "osm_sheetz_count": "context",
    "osm_starbucks_count": "context",
    "osm_dunkin_count": "context",
    "osm_trader_joes_count": "context",
    "osm_whole_foods_count": "context",
    "osm_diner_count": "context",
    "tree_canopy_homes_share": "context",
    "elevation_homes_feet": "context",
    "elevation_low_homes_share": "context",
    "streets_court_circle_share": "context",
    "streets_street_avenue_share": "context",
    "noise_homes_share_55db": "context",
    "noise_homes_share_65db": "context",
    "lights_homes_radiance": "context",
    "osm_bagel_count": "context",
    "osm_pizza_count": "context",
    # Milestone 60: the Starbucks index and the pizza–bagel line.
    "overture_wawa_count": "context",
    "overture_quickchek_count": "context",
    "overture_sheetz_count": "context",
    "overture_starbucks_count": "context",
    "overture_dunkin_count": "context",
    "overture_trader_joes_count": "context",
    "overture_whole_foods_count": "context",
    "overture_diner_count": "context",
    "overture_bagel_count": "context",
    "overture_pizza_count": "context",
    "overture_kings_count": "context",
    "overture_wegmans_count": "context",
    "overture_playa_bowls_count": "context",
    "overture_mcdonalds_count": "context",
    "overture_dollar_store_count": "context",
    "overture_tennis_count": "context",
    "overture_yoga_count": "context",
    "overture_golf_count": "context",
    "overture_laundromat_count": "context",
    "overture_pawn_count": "context",
    "realtor_median_days_on_market": "price",
    "wikidata_incorporated_year": "context",
    "nj_incorporated_year": "context",
    "wikidata_notable_births": "context",
    "nclimgrid_days_over_90": "hazards",
    "nlcd_impervious_homes_share": "context",
    "msft_median_footprint_sqft": "stock",
}

Answer = Literal["answered", "declined", "unanswered"]


@dataclass(frozen=True)
class Question:
    text: str
    # "answered": the site answers it, at `where` (a route under web/app, checked by a
    # test). "declined": the site itself says it cannot. "unanswered": neither — `where`
    # says what ROADMAP has decided or scheduled instead.
    status: Answer
    where: str


QUESTIONS: tuple[Question, ...] = (
    Question("What can I afford here?", "answered", "/afford"),
    Question(
        "What would it cost me per month to own here?", "answered", "/[state]/[place]"
    ),
    Question(
        "Is it cheaper to rent or to own here, month to month?",
        "answered",
        "/[state]/[place]",
    ),
    Question("What is the property tax bill here?", "answered", "/[state]/[place]"),
    Question(
        "How much has changed since the year I moved here?",
        "answered",
        "/[state]/[place]",
    ),
    Question(
        "Are paychecks keeping up with housing here?", "answered", "/[state]/[place]"
    ),
    Question("What is the housing here like?", "answered", "/[state]/[place]"),
    Question("How does this place rank in New Jersey?", "answered", "/"),
    Question("How current is each figure?", "answered", "/freshness"),
    Question("What changed since the figures were published?", "answered", "/changes"),
    # Declined on the terms page since 2026-10-20 (ROADMAP decided against both on
    # 2026-09-13; Milestone 52 is the descriptive answer to the first).
    Question("Will prices go up?", "declined", "/terms"),
    Question("Is it a good investment, or should I buy?", "declined", "/terms"),
    Question("Is it at risk of flooding?", "answered", "/[state]/[place]"),
    Question("How long is the commute?", "answered", "/[state]/[place]"),
    Question("Where do people who live here work?", "answered", "/[state]/[place]"),
    Question("Is it near a train or a bus?", "answered", "/[state]/[place]"),
    Question("How do people here pay for homes?", "answered", "/[state]/[place]"),
    Question(
        "Where is somewhere like here, but cheaper?", "answered", "/[state]/[place]"
    ),
    Question("What are the schools like?", "answered", "/[state]/[place]"),
    Question("Is it safe?", "declined", "/[state]/[place]"),
)

Right = Literal["yes", "no", "unverified", "inherited"]


@dataclass(frozen=True)
class Rights:
    display: Right
    download: Right
    derived: Right
    commercial: Right


# Keyed by the licence text in config/sources.yml, so a source whose licence changes
# falls out of this table and fails the test that requires every licence be classified.
LICENCE_RIGHTS: dict[str, Rights] = {
    "Creative Commons Attribution 4.0 International": Rights("yes", "yes", "yes", "yes"),
    "Public domain (U.S. Government work)": Rights("yes", "yes", "yes", "yes"),
    "Free for non-commercial use with attribution": Rights(
        "yes", "unverified", "unverified", "no"
    ),
    "Free with attribution; series-level terms vary by originator": Rights(
        "yes", "unverified", "unverified", "unverified"
    ),
    "Open public record": Rights("yes", "unverified", "unverified", "unverified"),
    "Open data": Rights("yes", "unverified", "unverified", "unverified"),
    # Milestone 40. NJDEP's agreement conditions use on its credit and disclaimer and on
    # keeping the metadata with the data, and sets no commercial limit (#303).
    "NJDEP Data Distribution Agreement": Rights("yes", "yes", "yes", "yes"),
    # OpenFEMA's terms forbid re-identification and describe the data as for statistical
    # research or a reporting record; commerce is not addressed in words (#302).
    "OpenFEMA Terms and Conditions": Rights("yes", "yes", "yes", "unverified"),
    # The visual stories (2026-10-22). Any use, credited; a derived database made public
    # is offered under the ODbL too, which the counts published from it are.
    "Open Database License (ODbL) 1.0": Rights("yes", "yes", "yes", "yes"),
    # Milestone 60. CDLA Permissive 2.0 puts no conditions on computed results such as
    # the counts; Apache 2.0 (Foursquare) asks for its notice where the data is shared.
    "CDLA Permissive 2.0 and Apache 2.0, by source": Rights("yes", "yes", "yes", "yes"),
    # The third batch of stories (2026-10-23). CC0 waives every right Wikidata holds.
    "Creative Commons CC0 1.0 (public domain dedication)": Rights(
        "yes", "yes", "yes", "yes"
    ),
    "Derived from cited sources": Rights(
        "inherited", "inherited", "inherited", "inherited"
    ),
}


@dataclass(frozen=True)
class Coverage:
    metric_id: str
    label: str
    subject: str
    newest_period: date
    municipalities: int
    zips: int
    counties: int
    national: bool
    # A single figure for the whole state, like FHFA's state index.
    statewide: bool
    # Share of New Jersey's population in the covered municipalities, or counties where
    # a metric has no municipal figures. None where neither applies: a ZIP-only metric
    # (no ZIP carries a population figure), a statewide one or a national one.
    population_share: float | None
    # Share of the metric's observations joined to their region by each method.
    match_methods: dict[str, float]
    # Share of the metric's observations at its newest period that carry a margin of
    # error (Milestone 28); 0 for a source that publishes none.
    margin_share: float = 0.0


@dataclass(frozen=True)
class Totals:
    municipalities: int
    zips: int
    counties: int


def measure_coverage(session: Session) -> tuple[Totals, list[Coverage]]:
    """Each metric's coverage at its newest period, which is what a reader sees today.

    Coverage at *any* period would count a town a series dropped years ago.
    """
    totals = session.execute(
        text(
            """
            SELECT count(*) FILTER (WHERE level = 'municipality') AS municipalities,
                   count(*) FILTER (WHERE level = 'zip') AS zips,
                   count(*) FILTER (WHERE level = 'county') AS counties
            FROM regions
            """
        )
    ).one()
    rows = session.execute(
        text(
            """
            WITH newest AS (
                SELECT metric_id, max(period_start) AS period_start
                FROM fact_metric_observation GROUP BY metric_id
            ),
            population AS (
                SELECT DISTINCT ON (region_id) region_id, value AS people
                FROM fact_metric_observation
                WHERE metric_id = 'pep_population'
                ORDER BY region_id, period_start DESC
            ),
            state_people AS (
                SELECT sum(p.people) AS people
                FROM population p JOIN regions r USING (region_id)
                WHERE r.level = 'county'
            ),
            covered AS (
                SELECT o.metric_id, n.period_start, r.level, p.people
                FROM fact_metric_observation o
                JOIN newest n
                  ON n.metric_id = o.metric_id AND n.period_start = o.period_start
                JOIN regions r ON r.region_id = o.region_id
                LEFT JOIN population p ON p.region_id = o.region_id
            )
            SELECT c.metric_id, m.label, c.period_start AS newest_period,
                   count(*) FILTER (WHERE c.level = 'municipality') AS municipalities,
                   count(*) FILTER (WHERE c.level = 'zip') AS zips,
                   count(*) FILTER (WHERE c.level = 'county') AS counties,
                   bool_or(c.level = 'nation') AS national,
                   bool_or(c.level = 'state') AS statewide,
                   sum(c.people) FILTER (WHERE c.level = 'municipality')
                       / (SELECT people FROM state_people) AS municipal_share,
                   sum(c.people) FILTER (WHERE c.level = 'county')
                       / (SELECT people FROM state_people) AS county_share
            FROM covered c JOIN metrics m ON m.metric_id = c.metric_id
            GROUP BY c.metric_id, m.label, c.period_start
            ORDER BY c.metric_id
            """
        )
    ).mappings()
    methods: dict[str, dict[str, float]] = {}
    for row in session.execute(
        text(
            """
            SELECT metric_id, match_method,
                   count(*)::float / sum(count(*)) OVER (PARTITION BY metric_id) AS share
            FROM fact_metric_observation
            GROUP BY metric_id, match_method
            ORDER BY metric_id, share DESC
            """
        )
    ).mappings():
        methods.setdefault(row["metric_id"], {})[row["match_method"]] = row["share"]

    margins = {
        row["metric_id"]: row["share"]
        for row in session.execute(
            text(
                """
                WITH newest AS (
                    SELECT metric_id, max(period_start) AS period_start
                    FROM fact_metric_observation GROUP BY metric_id
                )
                SELECT o.metric_id,
                       count(o.margin_of_error)::float / count(*) AS share
                FROM fact_metric_observation o
                JOIN newest n
                  ON n.metric_id = o.metric_id AND n.period_start = o.period_start
                GROUP BY o.metric_id
                """
            )
        ).mappings()
    }

    coverage = []
    for row in rows:
        if row["municipalities"]:
            share = row["municipal_share"]
        elif row["counties"]:
            share = row["county_share"]
        else:
            share = None
        coverage.append(
            Coverage(
                metric_id=row["metric_id"],
                label=row["label"],
                subject=METRIC_SUBJECTS.get(row["metric_id"], "unclassified"),
                newest_period=row["newest_period"],
                municipalities=row["municipalities"],
                zips=row["zips"],
                counties=row["counties"],
                national=bool(row["national"]),
                statewide=bool(row["statewide"]),
                population_share=None if row["national"] else share,
                match_methods=methods.get(row["metric_id"], {}),
                margin_share=margins.get(row["metric_id"], 0.0),
            )
        )
    return Totals(totals.municipalities, totals.zips, totals.counties), coverage


@dataclass(frozen=True)
class CommunityCoverage:
    """One community component's records, the places they reach and their gaps."""

    component: str
    records: int
    # (level, places reached, places at that level), in the order a reader goes down.
    reach: tuple[tuple[str, int, int], ...]
    # What the publisher withheld or left partial, counted, and what the count means.
    gaps: int
    gaps_mean: str


# The levels a component reaches, as `community_records.entity_id` prefixes them, and the
# `regions` level each counts against. Tracts are regions too (Milestone 47's spine).
_COMMUNITY_LEVELS = (
    ("state", "state"),
    ("county", "county"),
    ("municipality", "municipality"),
    ("zip", "zip"),
    ("tract", "tract"),
    # School districts are not regions; their count stands alone.
    ("district", "district"),
)


def measure_community(session: Session) -> list[CommunityCoverage]:
    """Milestone 47's community records: what each holds, where, and what it lacks.

    Counted from the payloads as loaded, so a publisher suppressing more school results
    or an agency reporting fewer months shows here on the next run, and a missing place
    is a place not reached rather than a zero. Empty where nothing is loaded.
    """
    totals = {
        row["level"]: row["n"]
        for row in session.execute(
            text("SELECT level, count(*) AS n FROM regions GROUP BY level")
        ).mappings()
    }
    reached: dict[str, dict[str, int]] = {}
    records: dict[str, int] = {}
    for row in session.execute(
        text(
            """
            SELECT kind, split_part(entity_id, ':', 1) AS level,
                   count(*) AS records, count(DISTINCT entity_id) AS places
            FROM community_records GROUP BY 1, 2
            """
        )
    ).mappings():
        reached.setdefault(row["kind"], {})[row["level"]] = row["places"]
        records[row["kind"]] = records.get(row["kind"], 0) + row["records"]

    def reach(kind: str) -> tuple[tuple[str, int, int], ...]:
        return tuple(
            (level, reached[kind][prefix], totals.get(level, 0))
            for prefix, level in _COMMUNITY_LEVELS
            if prefix in reached.get(kind, {})
        )

    gaps = (
        session.execute(
            text(
                """
            SELECT
              (SELECT count(*) FROM community_records r,
                      jsonb_array_elements(r.payload -> 'indicators') i
               WHERE r.kind = 'school_performance'
                 AND (i ->> 'suppression' IS NOT NULL OR i ->> 'value' IS NULL))
                AS school_withheld,
              (SELECT count(*) FROM community_records r,
                      jsonb_array_elements(r.payload -> 'indicators') i
               WHERE r.kind = 'school_performance') AS school_indicators,
              -- A district area with no results of its own that NCES's directory does
              -- not explain (#356): not a district running no schools, and not one
              -- closed into a successor whose results are loaded.
              (SELECT count(*) FROM community_records a
               LEFT JOIN community_records d
                 ON d.kind = 'district_status'
                AND d.record_id = a.payload ->> 'district_id'
               WHERE a.kind = 'school_area'
                 AND NOT EXISTS (
                     SELECT 1 FROM community_records p
                     WHERE p.kind = 'school_performance'
                       AND p.record_id IN (a.payload ->> 'district_id',
                                           d.payload -> 'successor' ->> 'district_id'))
                 AND NOT (coalesce(d.payload ->> 'status', 'Closed') <> 'Closed'
                          AND (d.payload ->> 'operational_schools')::int = 0))
                AS areas_unmatched,
              (SELECT count(DISTINCT d.record_id) FROM community_records d
               JOIN community_records a
                 ON a.kind = 'school_area'
                AND a.payload ->> 'district_id' = d.record_id
               WHERE d.kind = 'district_status' AND d.payload ->> 'status' = 'Closed'
                 AND d.payload -> 'successor' IS NULL) AS closed_unmapped,
              (SELECT count(*) FROM community_records
               WHERE kind = 'crime_agency'
                 AND (payload ->> 'months_reported')::int < 12) AS agencies_partial,
              -- `->>` reads a JSON null as SQL NULL, as it does a missing key.
              (SELECT count(*) FROM community_records
               WHERE kind = 'health_estimate'
                 AND (payload ->> 'low' IS NULL OR payload ->> 'high' IS NULL))
                AS health_no_interval,
              (SELECT count(*) FROM community_records
               WHERE kind = 'broadband_summary'
                 AND NOT (payload -> 'shares' ? 'speed_100_20')) AS broadband_missing,
              (SELECT coalesce(sum((payload ->> 'unplaced')::bigint), 0)
               FROM community_records
               WHERE kind = 'broadband_place' AND entity_id = 'state:34')
                AS broadband_unplaced
            """
            )
        )
        .mappings()
        .one()
    )

    components = (
        (
            "school_performance",
            "School results (NJDOE)",
            gaps["school_withheld"],
            f"of {gaps['school_indicators']:,} district results suppressed or "
            "not reported",
        ),
        (
            "school_area",
            "School district areas",
            gaps["areas_unmatched"],
            "district areas with no NJDOE results that NCES's directory does not explain",
        ),
        (
            "district_status",
            "School district status (NCES)",
            gaps["closed_unmapped"],
            "closed districts still on the boundary map with no reviewed successor",
        ),
        (
            "crime_agency",
            "Crime by agency (NJSP)",
            gaps["agencies_partial"],
            "agencies reporting fewer than 12 months",
        ),
        (
            "health_estimate",
            "Health estimates (CDC PLACES)",
            gaps["health_no_interval"],
            "estimates without their 95% interval",
        ),
        (
            "broadband_summary",
            "Broadband (FCC)",
            gaps["broadband_missing"],
            "summaries without the 100/20 Mbps share",
        ),
        (
            "broadband_place",
            "Broadband by place (FCC locations)",
            gaps["broadband_unplaced"],
            "locations in blocks no town holds",
        ),
    )
    return [
        CommunityCoverage(
            component=label,
            records=records[kind],
            reach=reach(kind),
            gaps=count,
            gaps_mean=means,
        )
        for kind, label, count, means in components
        if kind in records
    ]


# Matched on a code the publisher and the spine share, as against a name, which is the
# one method here that can pick the wrong place (four NJ pairs share a name and county).
_BY_NAME = {"name_county"}


_PLURAL = {
    "state": "state",
    "county": "counties",
    "municipality": "towns",
    "zip": "ZIP codes",
    "tract": "tracts",
    "district": "districts",
}


def _pct(share: float | None) -> str:
    return "—" if share is None else f"{share:.0%}"


def render(session: Session, sources: dict[str, Source], run_on: date) -> str:
    """The full report, as Markdown: one section per dimension."""
    totals, coverage = measure_coverage(session)
    community = measure_community(session)
    freshness = build_report(session, sources)
    discoveries = {
        row["source_id"]: row
        for row in session.execute(
            text(
                "SELECT source_id, newest, pending, pending_reason "
                "FROM source_discoveries"
            )
        ).mappings()
    }
    # The newest vintage held, preferring a dated one: HUD's crosswalk is `current` and
    # its income limits are years, and "current" would hide FY2026. Not the one fetched
    # last, which for a source backfilling its history is its oldest year.
    vintages = {
        row["source_id"]: row["vintage"]
        for row in session.execute(
            text(
                """
                SELECT source_id,
                       COALESCE(max(vintage) FILTER (WHERE vintage ~ '^[0-9]'),
                                max(vintage)) AS vintage
                FROM source_releases GROUP BY source_id
                """
            )
        ).mappings()
    }
    held = {s: [c for c in coverage if c.subject == s] for s in SUBJECTS}

    lines = [
        f"# Completeness standing check — {run_on.isoformat()}",
        "",
        "Generated by `hip completeness`; the dimensions are defined in ROADMAP.md, "
        '"The completeness standing check". Coverage is at each metric\'s newest '
        "period. Population is the Census Population Estimates' newest vintage.",
        "",
        "## Summary",
        "",
        summary(coverage, totals, freshness.sources, sources, community),
        "",
        "## Geographic",
        "",
        f"Of {totals.municipalities} municipalities, {totals.zips} ZIP codes and "
        f"{totals.counties} counties.",
        "",
        "| Metric | Newest period | Municipalities | ZIPs | Counties | Population |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for c in coverage:
        people = (
            "national"
            if c.national
            else "statewide"
            if c.statewide and c.population_share is None
            else _pct(c.population_share)
        )
        lines.append(
            f"| `{c.metric_id}` | {c.newest_period.isoformat()} | {c.municipalities} "
            f"| {c.zips} | {c.counties} | {people} |"
        )

    lines += [
        "",
        "## Temporal",
        "",
        "Three dates, not one: the newest release the publisher has out, the one "
        "acquired, and the newest period the site publishes from it.",
        "",
        "| Source | Status | Newest available | Acquired | Published through |",
        "|---|---|---|---|---|",
    ]
    for s in freshness.sources:
        found = discoveries.get(s.source_id)
        if found is None:
            available = "not tracked"
        elif found["pending"]:
            # Waiting on a date (HUD's fiscal year), or on a review before use (TIGER).
            waiting = (
                f"in force from {s.pending_from}"
                if s.pending_from
                else found["pending_reason"] or "not yet used"
            )
            available = f"{found['pending']} ({waiting})"
        else:
            available = found["newest"] or "—"
        acquired = s.acquired_at.date().isoformat() if s.acquired_at else "—"
        vintage = vintages.get(s.source_id)
        lines.append(
            f"| `{s.source_id}` | {s.status.replace('_', ' ')} | {available} "
            f"| {vintage + ', ' if vintage else ''}{acquired} "
            f"| {s.period_observed_end or '—'} |"
        )

    lines += ["", "## Subject", "", "| Subject | Held | Metrics |", "|---|---|---|"]
    for subject in SUBJECTS:
        metrics = held[subject]
        names = ", ".join(f"`{c.metric_id}`" for c in metrics) or "—"
        lines.append(f"| {subject} | {'yes' if metrics else 'no'} | {names} |")

    lines += [
        "",
        "## Statistical quality",
        "",
        "How each observation was matched to its region, and — since Milestone 28 — "
        "the share of each metric's newest figures that carry a 90% margin of error. "
        "The Census's survey and HUD's tabulation of it publish margins, and the ratios "
        "divided by its income inherit them. No sample counts are loaded; suppression "
        "is counted for the community records, below.",
        "",
        "| Metric | Matched by | With a margin |",
        "|---|---|---:|",
    ]
    for c in coverage:
        methods = ", ".join(
            f"{method}{' (by name)' if method in _BY_NAME else ''} {share:.0%}"
            for method, share in c.match_methods.items()
        )
        margin = f"{c.margin_share:.0%}" if c.margin_share else "—"
        lines.append(f"| `{c.metric_id}` | {methods} | {margin} |")

    lines += [
        "",
        "## Community records",
        "",
        "Milestone 47's schools, crime, health and broadband are records rather than "
        "figures, so the tables above do not count them. Each component's records, the "
        "places they reach, and what the publisher withheld or left partial — counted, "
        "never filled.",
        "",
        "| Component | Records | Reaches | Gaps |",
        "|---|---:|---|---|",
    ]
    for part in community:
        reach = "; ".join(
            f"{covered:,} of {total:,} {_PLURAL[level]}"
            if total
            else f"{covered:,} {_PLURAL[level]}"
            for level, covered, total in part.reach
        )
        lines.append(
            f"| {part.component} | {part.records:,} | {reach} "
            f"| {part.gaps:,} {part.gaps_mean} |"
        )

    lines += ["", "## Usability", "", "| Question | Status | Where |", "|---|---|---|"]
    for q in QUESTIONS:
        lines.append(f"| {q.text} | {q.status} | {q.where} |")

    lines += [
        "",
        "## Reuse rights",
        "",
        "As the licence recorded in `config/sources.yml` states them; *unverified* "
        "means it does not say, and the publisher's own terms have not been checked.",
        "",
        "| Source | Licence | Display | Download | Derived figures | Commercial |",
        "|---|---|---|---|---|---|",
    ]
    for s in freshness.sources:
        licence = sources[s.source_id].license
        rights = LICENCE_RIGHTS[licence]
        lines.append(
            f"| `{s.source_id}` | {licence} | {rights.display} | {rights.download} "
            f"| {rights.derived} | {rights.commercial} |"
        )
    return "\n".join(lines) + "\n"


def summary(
    coverage: list[Coverage],
    totals: Totals,
    freshness: list[SourceFreshness],
    sources: dict[str, Source],
    community: Sequence[CommunityCoverage] = (),
) -> str:
    """One paragraph per run, for the ROADMAP record."""
    municipal = [c for c in coverage if c.municipalities]
    most = sum(1 for c in municipal if c.municipalities >= 0.95 * totals.municipalities)
    held = [s for s in SUBJECTS if any(c.subject == s for c in coverage)]
    missing = [s for s in SUBJECTS if s not in held]
    statuses: dict[str, int] = {}
    for s in freshness:
        statuses[s.status] = statuses.get(s.status, 0) + 1
    answered = sum(1 for q in QUESTIONS if q.status == "answered")
    declined = sum(1 for q in QUESTIONS if q.status == "declined")
    by_name = sum(1 for c in coverage if any(m in _BY_NAME for m in c.match_methods))
    margined = sum(1 for c in coverage if c.margin_share > 0)
    public = sum(
        1
        for s in freshness
        if sources[s.source_id].license == "Public domain (U.S. Government work)"
    )
    return (
        f"**Geographic:** {len(coverage)} metrics; {len(municipal)} reach "
        f"municipalities, {most} of them at least 95% of the {totals.municipalities}. "
        f"**Temporal:** {len(freshness)} sources — "
        + ", ".join(
            f"{n} {status.replace('_', ' ')}" for status, n in sorted(statuses.items())
        )
        + ". "
        f"**Subject:** {len(held)} of {len(SUBJECTS)} held; "
        f"{', '.join(missing) or 'none'} not held. "
        f"**Statistical quality:** match method on every observation, {by_name} "
        f"metrics partly matched by name; margins of error on {margined} metrics — the "
        "survey's and HUD's tabulation of it, and the ratios built on them; no sample "
        "counts. "
        + (
            f"**Community records:** {sum(c.records for c in community):,} in "
            f"{len(community)} components; "
            + "; ".join(f"{c.gaps:,} {c.gaps_mean}" for c in community)
            + ". "
            if community
            else ""
        )
        + f"**Usability:** {answered} of {len(QUESTIONS)} fixed questions answered, "
        f"{declined} declined on the site, "
        f"{len(QUESTIONS) - answered - declined} neither. "
        f"**Reuse rights:** {public} of {len(freshness)} sources public domain; the rest "
        "carry at least one use the recorded licence leaves unverified."
    )


def run(session: Session, sources: dict[str, Source], run_on: date) -> str:
    """The report, after checking every configured metric has a subject."""
    unclassified = sorted(set(load_metrics()) - set(METRIC_SUBJECTS))
    if unclassified:
        raise ValueError(
            f"metrics without a subject: {', '.join(unclassified)} — add them to "
            "METRIC_SUBJECTS in hip/completeness.py"
        )
    return render(session, sources, run_on)
