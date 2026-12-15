"""Resolving source geography keys to regions.

The fixture encodes the four cases that actually occur in New Jersey, three of which
were found the hard way:

- a plain municipality that matches once normalization strips the legal form
- **Chatham Borough / Chatham Township** — two municipalities sharing a name inside one
  county, which no name+county key can separate
- **Florence / Florence Township** — two *source* rows collapsing onto one key once the
  legal form is stripped. Matching them produced two conflicting values for the same
  month, which the validation gate caught. Real NJ examples of the same shape include
  Boonton vs Boonton Township and Egg Harbor City vs Egg Harbor Township, where the two
  source rows are genuinely different municipalities.
- a census-designated place that is not a municipality at all
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import pytest

from hip.geography.matching import (
    OBSERVATION_TABLE,
    REJECT_TABLE,
    _round_values,
    build_observations,
)

STAGING = "main_staging"
MODELS = {"stg_zillow_zhvi": "zhvi_sfr"}


@pytest.fixture
def con() -> duckdb.DuckDBPyConnection:
    c = duckdb.connect()
    c.execute("""
        CREATE TABLE stg_regions (
            geoid VARCHAR, level VARCHAR, name VARCHAR, state_code VARCHAR,
            parent_geoid VARCHAR, parent_level VARCHAR
        )""")
    c.execute("""
        INSERT INTO stg_regions VALUES
          ('34',         'state',        'New Jersey', 'NJ', NULL, NULL),
          ('34021',      'county',       'Mercer',     'NJ', '34', 'state'),
          ('34027',      'county',       'Morris',     'NJ', '34', 'state'),
          ('34005',      'county',       'Burlington', 'NJ', '34', 'state'),
          ('3402119780', 'municipality', 'East Windsor','NJ','34021','county'),
          ('3402712345', 'municipality', 'Chatham',    'NJ', '34027', 'county'),
          ('3402767890', 'municipality', 'Chatham',    'NJ', '34027', 'county'),
          ('3400523400', 'municipality', 'Florence',   'NJ', '34005', 'county'),
          ('08520',      'zip',          '08520',      'NJ', NULL, NULL),
          -- Pennsylvania has a Mercer County too (Milestone 63); its namesake town
          -- must not make New Jersey's ambiguous.
          ('42',         'state',        'Pennsylvania','PA', NULL, NULL),
          ('42085',      'county',       'Mercer',     'PA', '42', 'state'),
          ('4208519780', 'municipality', 'East Windsor','PA','42085','county')
    """)
    c.execute(f"CREATE SCHEMA {STAGING}")
    c.execute(f"""
        CREATE TABLE {STAGING}.stg_zillow_zhvi (
            source_id VARCHAR, layer VARCHAR, region_name VARCHAR,
            fips_key VARCHAR, county_name VARCHAR, state_code VARCHAR,
            period_start DATE, value DOUBLE
        )""")
    jan = "DATE '2025-01-31'"
    rows = [
        ("county", "Mercer County", "'34021'", "NULL", 400000),
        ("county", "Nowhere County", "'99999'", "NULL", 1),
        ("city", "East Windsor", "NULL", "'Mercer County'", 450000),
        ("city", "Chatham", "NULL", "'Morris County'", 900000),
        ("city", "Florence", "NULL", "'Burlington County'", 500000),
        ("city", "Florence Township", "NULL", "'Burlington County'", 800000),
        ("city", "Iselin", "NULL", "'Middlesex County'", 600000),
        ("zip", "08520", "NULL", "'Mercer County'", 470000),
        ("zip", "99999", "NULL", "'Nowhere County'", 1),
    ]
    values = ",\n".join(
        f"('zillow_zhvi','{layer}','{name}',{fips},{county},'NJ',{jan},{value})"
        for layer, name, fips, county, value in rows
    )
    pa = "'zillow_zhvi','city','East Windsor',NULL,'Mercer County','PA'"
    values += f",\n({pa},{jan},210000)"
    values += f",\n('zillow_zhvi','city','Iselin',NULL,'Middlesex County','PA',{jan},1)"
    # Zillow's state file (Milestone 72): a name, no FIPS and no state code.
    values += f",\n('zillow_zhvi','state','Pennsylvania',NULL,NULL,NULL,{jan},280000)"
    values += f",\n('zillow_zhvi','state','District of Columbia',NULL,NULL,NULL,{jan},1)"
    c.execute(f"INSERT INTO main_staging.stg_zillow_zhvi VALUES {values}")
    build_observations(c, staged_models=MODELS, staging_schema=STAGING)
    return c


def _geoids(con: duckdb.DuckDBPyConnection, level: str) -> set[str]:
    return {
        row[0]
        for row in con.execute(
            f"SELECT geoid FROM {OBSERVATION_TABLE} WHERE level = ?", [level]
        ).fetchall()
    }


def _reasons(con: duckdb.DuckDBPyConnection, name: str) -> str:
    row = con.execute(
        f"SELECT reason FROM {REJECT_TABLE} WHERE region_name = ?", [name]
    ).fetchone()
    return str(row[0]) if row else ""


def test_county_matches_on_fips(con: duckdb.DuckDBPyConnection) -> None:
    assert _geoids(con, "county") == {"34021"}


def test_zip_matches_on_code(con: duckdb.DuckDBPyConnection) -> None:
    assert _geoids(con, "zip") == {"08520"}


def test_municipality_matches_after_normalizing(con: duckdb.DuckDBPyConnection) -> None:
    assert "3402119780" in _geoids(con, "municipality")


def test_match_method_is_recorded_per_level(con: duckdb.DuckDBPyConnection) -> None:
    """A consumer must be able to exclude name-matched rows without redoing the join."""
    methods = dict(
        con.execute(
            f"SELECT level, any_value(match_method) FROM {OBSERVATION_TABLE} GROUP BY 1"
        ).fetchall()
    )

    assert methods == {
        "state": "state_name",
        "county": "fips",
        "zip": "zip_code",
        "municipality": "name_county",
    }


def test_a_state_matches_on_its_name_and_dc_is_rejected(
    con: duckdb.DuckDBPyConnection,
) -> None:
    assert _geoids(con, "state") == {"42"}
    assert "50 states" in _reasons(con, "District of Columbia")


def test_two_municipalities_sharing_a_name_are_rejected(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Chatham Borough and Chatham Township — unresolvable, so neither is guessed."""
    assert "3402712345" not in _geoids(con, "municipality")
    assert "3402767890" not in _geoids(con, "municipality")
    assert "multiple municipalities" in _reasons(con, "Chatham")


def test_two_source_rows_collapsing_onto_one_key_are_rejected(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Only one Florence municipality exists, but Zillow ships two rows for it.

    Without this rejection the loader wrote two different values for the same
    (region, metric, month) and the validation gate blocked the whole release.
    """
    assert "3400523400" not in _geoids(con, "municipality")
    assert "legal form" in _reasons(con, "Florence Township")
    assert "legal form" in _reasons(con, "Florence")


def test_census_designated_places_are_rejected_with_an_explanation(
    con: duckdb.DuckDBPyConnection,
) -> None:
    assert "census-designated place" in _reasons(con, "Iselin")


def test_out_of_scope_geographies_are_rejected(con: duckdb.DuckDBPyConnection) -> None:
    assert "not in scope" in _reasons(con, "Nowhere County")
    assert "no ZCTA in scope" in _reasons(con, "99999")


def test_no_duplicate_observations_are_produced(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """The invariant the warehouse primary key depends on."""
    duplicates = con.execute(
        f"""
        SELECT count(*) FROM (
            SELECT geoid, level, metric_id, period_start
            FROM {OBSERVATION_TABLE} GROUP BY 1,2,3,4 HAVING count(*) > 1
        )
        """
    ).fetchone()

    assert duplicates == (0,)


def test_period_covers_the_whole_month(con: duckdb.DuckDBPyConnection) -> None:
    """Zillow labels a month by its last day; the warehouse stores the span."""
    row = con.execute(
        f"SELECT period_start, period_end FROM {OBSERVATION_TABLE} LIMIT 1"
    ).fetchone()

    assert row is not None
    assert str(row[0]) == "2025-01-01"
    assert str(row[1]) == "2025-01-31"


# --- release provenance (#75) -------------------------------------------------------


def test_every_keyed_model_declares_its_release_layer() -> None:
    """`_append_keyed` reads `release_layer`, so a model without one is a hard error.

    Structural rather than behavioural on purpose: the failure it guards against is a
    new keyed source naming its region level as the release layer, which does not
    break anything loudly — it silently attributes every fact to the first release of
    that vintage. That is exactly how every BLS observation came to cite Atlantic
    County's file.
    """
    from hip.transform.dbt_runner import KEYED_MODELS

    dbt = Path(__file__).resolve().parents[1] / "dbt"
    root = dbt / "models" / "staging"
    # The ACS models read their layers through `acs_layers` (Milestone 34), which names
    # each row's file as its release layer, so a model using it declares one.
    macro = (dbt / "macros" / "acs_layers.sql").read_text()
    assert "file_scoped_layer(prefix ~ 'zcta', 'filename') }} as release_layer" in macro

    def declares(sql: str) -> bool:
        return "as release_layer" in sql or "acs_layers(" in sql

    missing = [
        model
        for model in KEYED_MODELS
        if not declares((root / f"{model}.sql").read_text())
    ]

    assert not missing, f"keyed models with no release_layer: {missing}"


def test_keyed_observations_carry_the_release_layer_not_the_region_level() -> None:
    """The column `_append_keyed` selects into `layer`."""
    import inspect

    from hip.geography import matching

    source = inspect.getsource(matching._append_keyed)

    assert "s.release_layer AS layer" in source
    assert "s.level AS layer" not in source


def test_values_are_cut_to_twelve_significant_digits() -> None:
    """Rebuilds differing only past the twelfth digit store one value (#473)."""
    c = duckdb.connect()
    c.execute(f"CREATE TABLE {OBSERVATION_TABLE} (value DOUBLE)")
    c.execute(
        f"INSERT INTO {OBSERVATION_TABLE} VALUES (0.9341356040137812), "
        "(0.9341356040137807), (1234567.891234567), (-0.000123456789012345), "
        "(0), (NULL), (12.5)"
    )
    _round_values(c)
    got = [
        row[0] for row in c.execute(f"SELECT value FROM {OBSERVATION_TABLE}").fetchall()
    ]
    assert got[0] == got[1] == 0.934135604014
    assert got[2] == 1234567.89123
    assert got[3] == -0.000123456789012
    assert got[4:] == [0, None, 12.5]


def test_a_town_matches_within_its_own_state(con: duckdb.DuckDBPyConnection) -> None:
    """Milestone 63: name and county alone made New Jersey's Union township ambiguous
    with Pennsylvania's, and it lost its Zillow figures. Each state's row finds its
    own."""
    rows = dict(
        con.execute(
            f"SELECT geoid, value FROM {OBSERVATION_TABLE} WHERE level = 'municipality'"
            " AND geoid LIKE '%19780'"
        ).fetchall()
    )
    assert rows == {"3402119780": 450000, "4208519780": 210000}


def test_a_reject_names_its_state(con: duckdb.DuckDBPyConnection) -> None:
    """Milestone 63: one unmatched name in a same-named county of each state is two
    rejects, which the warehouse's unique key now tells apart by state."""
    rows = con.execute(
        f"SELECT state_code FROM {REJECT_TABLE} WHERE region_name = 'Iselin' ORDER BY 1"
    ).fetchall()
    assert rows == [("NJ",), ("PA",)]
