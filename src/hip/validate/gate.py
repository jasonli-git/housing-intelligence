"""The gate between staging and the warehouse.

A failed load is worse than a skipped one: the warehouse keeps serving the previous
release, which is stale but coherent, whereas a half-sane load is confidently wrong.
This module answers "is this release sane" once, and `hip load` refuses to run when the
answer is no.

Checks are declarative so the report names the failing rule rather than a line number,
and every check reports its count even when it passes — a report that only appears on
failure gives no way to notice a metric quietly losing half its coverage.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

import duckdb

from hip.geography.matching import OBSERVATION_TABLE, REJECT_TABLE, UNBOUNDED_LEVELS

# A home value index below this is a data error, not a cheap house. Deliberately wide:
# the gate is here to catch a file whose shape changed, not to second-guess Zillow.
VALUE_BOUNDS = {
    "hud_area_median_income": (5_000.0, 500_000.0),
    "hud_income_limit_80": (5_000.0, 500_000.0),
    "nj_ah_present_need": (0.0, 1_000_000.0),
    "nj_ah_prospective_need": (0.0, 1_000_000.0),
    "nj_ah_completed_units": (0.0, 1_000_000.0),
    # Preserve negative municipal reports, not abs() or a zero clamp.
    "nj_ah_trust_balance": (-10_000_000_000.0, 10_000_000_000.0),
    "zhvi_sfr": (1_000.0, 100_000_000.0),
    "zori_all": (100.0, 100_000.0),
    "acs_median_hh_income": (5_000.0, 500_000.0),
    "acs_median_gross_rent": (200.0, 10_000.0),
    "acs_population": (0.0, 50_000_000.0),
    # Same shape as the ACS figure it sits beside; the two differ in method, not in
    # plausible range. Bounded on arrival rather than later, because the one metric
    # family that reached the warehouse unbounded is still an open item in TODO.md.
    "pep_population": (0.0, 50_000_000.0),
    "sr1a_median_sale_price": (10_000.0, 20_000_000.0),
    # Rates are per $100 of value. The ceiling looks absurd and is real: Winfield
    # Township assesses at a small fraction of market value and its published general
    # rate reached 229.192 in 2017. The effective rate, which is against market value,
    # stays inside a tenth of that.
    "nj_general_tax_rate": (0.0, 300.0),
    "nj_effective_tax_rate": (0.0, 30.0),
    # A percentage, but not bounded by 100: a municipality whose assessments predate a
    # market fall can be assessed above market. Observed range 7.02 to 194.17.
    "nj_director_ratio": (0.0, 300.0),
    "acs_median_home_value": (10_000.0, 10_000_000.0),
    "acs_renter_cost_burden": (0.0, 1.0),
    "permits_total_units": (0.0, 1_000_000.0),
    "fhfa_hpi": (1.0, 10_000.0),
    "fhfa_hpi_us_monthly": (1.0, 10_000.0),
    # The nine divisions ran 95 to 609 from 1991 to 2026.
    "fhfa_hpi_division_monthly": (1.0, 10_000.0),
    "mortgage_rate_30y": (0.5, 25.0),
    "mortgage_rate_30y_weekly": (0.5, 25.0),
    # Milestone 57's national scoreboard. Listings ran 0.4 to 1.4 million 2016-2026;
    # starts 0.48 to 2.27 million a year since 1959; supply 3.3 to 12.2 months.
    "realtor_active_listings": (50_000.0, 5_000_000.0),
    "realtor_price_reduced_listings": (0.0, 5_000_000.0),
    "realtor_price_reduced_share": (0.0, 100.0),
    "cpi_rent_primary_residence": (10.0, 2_000.0),
    # Bounds hold the four census regions too (Milestone 67): the Northeast's starts
    # fell to 36,000 a year and its new-house sales to 12,000; measured 2026-11-30.
    "housing_starts_saar": (10_000.0, 5_000_000.0),
    "new_home_months_supply": (0.5, 30.0),
    # $17,000 in 1963 to about $440,000 at its peak.
    "new_home_median_sale_price": (10_000.0, 2_000_000.0),
    # The 2026-11-05 additions. New-home sales ran 270,000 to 1.4 million a year since
    # 1963; the rates are percents, not fractions as the ACS's are.
    "new_home_sales_saar": (5_000.0, 5_000_000.0),
    "us_median_hh_income": (5_000.0, 500_000.0),
    "hvs_rental_vacancy_rate": (0.0, 100.0),
    "hvs_homeownership_rate": (0.0, 100.0),
    "mortgage_delinquency_rate": (0.0, 100.0),
    # Milestone 48: HMDA's medians and FHA's limit. Rates as reported by lenders; a
    # loan amount is HMDA's rounded midpoint; the limit sits between HUD's national floor
    # and ceiling, with room for either to move.
    "hmda_median_rate": (0.5, 25.0),
    "hmda_median_loan_amount": (5_000.0, 20_000_000.0),
    "hmda_median_income": (1_000.0, 100_000_000.0),
    "hud_fha_limit_1unit": (100_000.0, 3_000_000.0),
    "unemployment_rate": (0.0, 60.0),
    # Net migration is a signed difference and can legitimately be large and negative.
    "net_migration_returns": (-1_000_000.0, 1_000_000.0),
    # Milestone 50. Rates per 1,000 returns: New Jersey's counties ran -20 to +15 from
    # 2018 to 2023, so 200 either way would be a parse error, not a move. Incomes are
    # means per return; the ratio is arrivals' over stayers' (0.6 to 1.7 measured).
    "irs_inflow_returns": (0.0, 1_000_000.0),
    "irs_outflow_returns": (0.0, 1_000_000.0),
    "irs_net_migration_per_1000": (-200.0, 200.0),
    "irs_inflow_agi_per_return": (5_000.0, 5_000_000.0),
    "irs_outflow_agi_per_return": (5_000.0, 5_000_000.0),
    "irs_nonmigrant_agi_per_return": (5_000.0, 5_000_000.0),
    "irs_arrival_income_ratio": (0.1, 10.0),
    # MOD-IV aggregates. An assessment is not a market value, so the floor is well below
    # anything Zillow would report: municipalities that have not revalued in decades
    # carry assessments at a fraction of market.
    "modiv_median_assessed_value": (1_000.0, 100_000_000.0),
    "modiv_residential_parcels": (0.0, 1_000_000.0),
    # New Jersey's oldest housing predates the republic; the ceiling is the near future,
    # because MOD-IV records a year of construction for permitted-but-unbuilt parcels.
    "modiv_median_year_built": (1600.0, 2100.0),
    "modiv_median_lot_acres": (0.0, 10_000.0),
    "modiv_vacant_land_share": (0.0, 1.0),
    "modiv_multifamily_share": (0.0, 1.0),
    # Milestone 17. A median yearly bill: the floor is below any real New Jersey median
    # (Trenton's is about $3,200), the ceiling far above the dearest municipality's.
    "modiv_median_tax_bill": (100.0, 1_000_000.0),
    # Milestone 21. Rates are shares; the FMR floor is below any real two-bedroom rent,
    # and the all-transactions index shares the purchase-only one's bounds.
    "acs_homeownership_rate": (0.0, 1.0),
    "acs_vacancy_rate": (0.0, 1.0),
    "fhfa_hpi_all_transactions": (1.0, 10_000.0),
    "hud_fmr_2br": (100.0, 20_000.0),
    # Milestone 35: every size, county and ZIP, on the two-bedroom bounds.
    "hud_fmr_0br": (100.0, 20_000.0),
    "hud_fmr_1br": (100.0, 20_000.0),
    "hud_fmr_3br": (100.0, 20_000.0),
    "hud_fmr_4br": (100.0, 20_000.0),
    "hud_safmr_0br": (100.0, 20_000.0),
    "hud_safmr_1br": (100.0, 20_000.0),
    "hud_safmr_2br": (100.0, 20_000.0),
    "hud_safmr_3br": (100.0, 20_000.0),
    "hud_safmr_4br": (100.0, 20_000.0),
    "chas_renter_cost_burden": (0.0, 1.0),
    "chas_renter_severe_burden": (0.0, 1.0),
    "chas_owner_cost_burden": (0.0, 1.0),
}

# Below this share of a level's regions, something structural has broken — a renamed
# source column, a changed geography scheme — rather than genuine coverage thinning.
MIN_COVERAGE = {"county": 0.90, "zip": 0.50, "municipality": 0.40}

# Range checks exist to catch a file whose shape changed, not to second-guess a
# publisher's noisy small-area estimates. ACS genuinely reports a $99 median gross rent
# for Alexandria Township, where the renter sample is a handful of households — real,
# published, and useless, but not a parsing bug. Blocking a 330,000-row load over two
# such rows makes the gate an obstacle instead of a safeguard; ignoring a third of a
# metric makes it decoration. So a metric fails only once out-of-range rows exceed both
# an absolute floor and a share of that metric's rows.
OUT_OF_RANGE_ALLOWANCE = 5
OUT_OF_RANGE_SHARE = 0.001


@dataclass
class Check:
    name: str
    passed: bool
    count: int
    detail: str


@dataclass
class Report:
    run_at: str
    passed: bool
    observations: int
    checks: list[Check]

    def failures(self) -> list[Check]:
        return [c for c in self.checks if not c.passed]


def run_checks(
    con: duckdb.DuckDBPyConnection, *, regions_table: str = "stg_regions"
) -> Report:
    """Run every gate check against the staged observations."""
    checks: list[Check] = []

    total = int(
        con.execute(f"SELECT count(*) FROM {OBSERVATION_TABLE}").fetchone()[0]  # type: ignore[index]
    )
    checks.append(
        Check(
            "observations_present",
            total > 0,
            total,
            "staged observations to load" if total else "nothing staged; run `hip stage`",
        )
    )

    duplicates = int(
        con.execute(
            f"""
            SELECT count(*) FROM (
                SELECT geoid, level, metric_id, period_start
                FROM {OBSERVATION_TABLE}
                GROUP BY 1, 2, 3, 4 HAVING count(*) > 1
            )
            """
        ).fetchone()[0]  # type: ignore[index]
    )
    checks.append(
        Check(
            "no_duplicate_observations",
            duplicates == 0,
            duplicates,
            "one value per (region, metric, period)",
        )
    )

    unbounded = ", ".join(f"'{level}'" for level in UNBOUNDED_LEVELS)
    orphans = int(
        con.execute(
            f"""
            SELECT count(*) FROM {OBSERVATION_TABLE} o
            -- The nation, census regions and divisions are created by migrations, not
            -- by the TIGER-derived staging table, so they have no stg_regions row.
            WHERE o.level NOT IN ({unbounded})
              AND NOT EXISTS (
                SELECT 1 FROM {regions_table} r
                WHERE r.geoid = o.geoid AND r.level = o.level
            )
            """
        ).fetchone()[0]  # type: ignore[index]
    )
    checks.append(
        Check(
            "every_observation_has_a_region",
            orphans == 0,
            orphans,
            "observations referencing a region that does not exist",
        )
    )

    for metric_id, (low, high) in VALUE_BOUNDS.items():
        row = con.execute(
            f"""
            SELECT
                count(*) FILTER (WHERE value < ? OR value > ?),
                count(*)
            FROM {OBSERVATION_TABLE} WHERE metric_id = ?
            """,
            [low, high, metric_id],
        ).fetchone()
        out_of_range, present = (int(row[0]), int(row[1])) if row else (0, 0)
        allowed = max(OUT_OF_RANGE_ALLOWANCE, int(present * OUT_OF_RANGE_SHARE))
        checks.append(
            Check(
                f"{metric_id}_within_range",
                out_of_range <= allowed,
                out_of_range,
                f"of {present:,} outside [{low:,.0f}, {high:,.0f}]; "
                f"tolerance {allowed:,}",
            )
        )

    for level, minimum in MIN_COVERAGE.items():
        row = con.execute(
            f"""
            SELECT
                (SELECT count(DISTINCT geoid) FROM {OBSERVATION_TABLE} WHERE level = ?),
                (SELECT count(*) FROM {regions_table} WHERE level = ?)
            """,
            [level, level],
        ).fetchone()
        covered, available = (int(row[0]), int(row[1])) if row else (0, 0)
        share = covered / available if available else 0.0
        checks.append(
            Check(
                f"{level}_coverage",
                share >= minimum,
                covered,
                f"{covered}/{available} regions ({share:.0%}), floor {minimum:.0%}",
            )
        )

    rejected = int(
        con.execute(f"SELECT count(*) FROM {REJECT_TABLE}").fetchone()[0]  # type: ignore[index]
    )
    checks.append(
        Check(
            "unresolved_geographies_recorded",
            True,  # informational: unresolved geographies are expected, not a failure
            rejected,
            "source geographies with no warehouse region; see source_match_reject",
        )
    )

    return Report(
        run_at=datetime.now(UTC).isoformat(),
        passed=all(c.passed for c in checks),
        observations=total,
        checks=checks,
    )


def write_report(report: Report, reports_dir: Path) -> Path:
    """Persist the report. Every run writes one, passing or failing."""
    reports_dir.mkdir(parents=True, exist_ok=True)
    stamp = report.run_at.replace(":", "").replace("-", "")[:15]
    path = reports_dir / f"{stamp}.json"
    path.write_text(json.dumps(asdict(report), indent=2) + "\n")
    return path
