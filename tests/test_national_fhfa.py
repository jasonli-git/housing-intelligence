"""National HPI selectors and source-use metadata, without network or warehouse writes."""

from pathlib import Path

import duckdb
from jinja2 import Environment

from hip.config import REPO_ROOT, load_sources


def test_monthly_national_hpi_does_not_mix_geographies_frequencies_or_flavors(
    tmp_path: Path,
) -> None:
    folder = tmp_path / "fhfa_hpi" / "current"
    folder.mkdir(parents=True)
    con = duckdb.connect()
    con.execute("""create table payload(
        level varchar, frequency varchar, place_id varchar, hpi_flavor varchar,
        yr integer, period integer, index_sa double, index_nsa double)""")
    con.executemany(
        "insert into payload values (?,?,?,?,?,?,?,?)",
        [
            (
                "USA or Census Division",
                "monthly",
                "USA",
                "purchase-only",
                2026,
                12,
                110,
                999,
            ),
            (
                "USA or Census Division",
                "quarterly",
                "USA",
                "purchase-only",
                2026,
                4,
                222,
                999,
            ),
            (
                "USA or Census Division",
                "monthly",
                "DV_MA",
                "purchase-only",
                2026,
                12,
                333,
                999,
            ),
            (
                "USA or Census Division",
                "monthly",
                "USA",
                "all-transactions",
                2026,
                12,
                444,
                999,
            ),
            ("State", "quarterly", "NJ", "purchase-only", 2026, 4, 555, 999),
            (
                "USA or Census Division",
                "monthly",
                "USA",
                "purchase-only",
                2026,
                11,
                None,
                999,
            ),
        ],
    )
    # The statewide index; FHFA's non-metro state index is left out (Milestone 63).
    con.execute("alter table payload add column hpi_type varchar default 'traditional'")
    con.execute(f"copy payload to '{folder / 'master.parquet'}' (format parquet)")
    variables = {
        "parquet_dir": str(tmp_path),
        "states": "'NJ'",
        "state_fips_pairs": [["NJ", "34"]],
        "fifty_state_fips_pairs": [["NJ", "34"]],
    }
    template = (REPO_ROOT / "dbt/models/staging/stg_fhfa_hpi.sql").read_text()
    sql = (
        Environment()
        .from_string(template)
        .render(config=lambda **_: "", var=variables.__getitem__)
    )
    result = con.execute(sql)
    columns = [column[0] for column in result.description]
    rows = [dict(zip(columns, row, strict=True)) for row in result.fetchall()]
    national = [row for row in rows if row["metric_id"] == "fhfa_hpi_us_monthly"]
    assert len(national) == 1
    row = national[0]
    assert (row["geoid"], row["level"], row["value"], row["match_method"]) == (
        "US",
        "nation",
        110,
        "national",
    )
    assert str(row["period_start"]) == "2026-12-01"
    assert str(row["period_end"]) == "2026-12-31"
    assert (row["source_id"], row["release_layer"], row["release_vintage"]) == (
        "fhfa_hpi",
        "master",
        "current",
    )
    assert next(row for row in rows if row["metric_id"] == "fhfa_hpi")["value"] == 555
    con.close()


def test_both_fhfa_sources_carry_the_required_non_endorsement_notice() -> None:
    sources = load_sources()
    notice = "This product uses FHFA data but is neither endorsed nor certified by FHFA."
    for source_id in ("fhfa_hpi", "fhfa_hpi_county"):
        assert notice in sources[source_id].notices
        assert sources[source_id].terms_url.endswith("website-privacy-policy")
    assert sources["fhfa_hpi"].cadence == "monthly"


def _render(template_path: str, variables: dict[str, object]) -> str:
    template = (REPO_ROOT / template_path).read_text()
    return (
        Environment()
        .from_string(template)
        .render(config=lambda **_: "", var=variables.__getitem__)
    )


def test_division_hpi_lands_on_census_divisions_only(tmp_path: Path) -> None:
    """Milestone 67: FHFA's nine divisions, monthly purchase-only, as a metric of their
    own at the `census_division` level, keyed by the Census Bureau's division code."""
    folder = tmp_path / "fhfa_hpi" / "current"
    folder.mkdir(parents=True)
    con = duckdb.connect()
    con.execute("""create table payload(
        level varchar, frequency varchar, place_id varchar, hpi_flavor varchar,
        yr integer, period integer, index_sa double, index_nsa double,
        hpi_type varchar default 'traditional')""")
    division = "USA or Census Division"
    con.executemany(
        "insert into payload (level, frequency, place_id, hpi_flavor, yr, period,"
        " index_sa, index_nsa) values (?,?,?,?,?,?,?,?)",
        [
            (division, "monthly", "DV_MA", "purchase-only", 2026, 8, 333, 999),
            (division, "monthly", "DV_PAC", "purchase-only", 2026, 8, 444, 999),
            # Not admitted: a quarterly row, another flavour, an unadjusted gap, the US.
            (division, "quarterly", "DV_MA", "purchase-only", 2026, 2, 1, 999),
            (division, "monthly", "DV_MA", "all-transactions", 2026, 8, 2, 999),
            (division, "monthly", "DV_SA", "purchase-only", 2026, 8, None, 999),
            (division, "monthly", "USA", "purchase-only", 2026, 8, 110, 999),
        ],
    )
    con.execute(f"copy payload to '{folder / 'master.parquet'}' (format parquet)")
    sql = _render(
        "dbt/models/staging/stg_fhfa_hpi.sql",
        {
            "parquet_dir": str(tmp_path),
            "states": "'NJ'",
            "state_fips_pairs": [["NJ", "34"]],
            "fifty_state_fips_pairs": [["NJ", "34"]],
        },
    )
    result = con.execute(sql)
    columns = [column[0] for column in result.description]
    rows = [dict(zip(columns, row, strict=True)) for row in result.fetchall()]
    divisions = sorted(
        (row["geoid"], row["level"], row["value"], str(row["period_end"]))
        for row in rows
        if row["metric_id"] == "fhfa_hpi_division_monthly"
    )
    assert divisions == [
        ("2", "census_division", 333, "2026-08-31"),
        ("9", "census_division", 444, "2026-08-31"),
    ]
    national = [row for row in rows if row["metric_id"] == "fhfa_hpi_us_monthly"]
    assert [row["value"] for row in national] == [110]
    con.close()


def test_regional_fred_series_land_on_census_regions(tmp_path: Path) -> None:
    """Milestone 67: the Census Bureau's regional starts, sales and new-house prices
    share the national metric ids and units, at the `census_region` level."""
    folder = tmp_path / "fred" / "current"
    folder.mkdir(parents=True)
    con = duckdb.connect()
    con.execute("create table payload(series_id varchar, date date, value varchar)")
    con.executemany(
        "insert into payload values (?, ?, ?)",
        [
            ("HOUSTNE", "2026-10-01", "95"),
            ("HSN1FS", "2026-10-01", "515"),
            ("MSPW", "2026-07-01", "532000"),
            ("MSPMW", "2026-07-01", "."),
            ("HOUST", "2026-10-01", "1309"),
        ],
    )
    con.execute(f"copy payload to '{folder / 'all.parquet'}' (format parquet)")
    sql = _render("dbt/models/staging/stg_fred.sql", {"parquet_dir": str(tmp_path)})
    result = con.execute(sql)
    columns = [column[0] for column in result.description]
    rows = [dict(zip(columns, row, strict=True)) for row in result.fetchall()]
    regional = sorted(
        (
            row["metric_id"],
            row["geoid"],
            row["value"],
            str(row["period_end"]),
            row["release_layer"],
        )
        for row in rows
        if row["level"] == "census_region"
    )
    assert regional == [
        ("housing_starts_saar", "1", 95_000, "2026-10-31", "HOUSTNE"),
        ("new_home_median_sale_price", "4", 532_000, "2026-09-30", "MSPW"),
        ("new_home_sales_saar", "3", 515_000, "2026-10-31", "HSN1FS"),
    ]
    national = [
        row
        for row in rows
        if row["level"] == "nation" and row["metric_id"] == "housing_starts_saar"
    ]
    assert [row["value"] for row in national] == [1_309_000]
    con.close()
