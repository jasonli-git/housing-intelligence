"""Resolve source-native geography keys to warehouse regions.

Sources identify places three different ways, and only one of them is unambiguous:

- **county** — Zillow ships `StateCodeFIPS` and `MunicipalCodeFIPS`, which concatenate
  to the 5-digit county GEOID. Exact, no judgment involved.
- **zip** — the region name *is* the ZIP code, joined to the ZCTA geoid. Exact as a
  string match, but see the caveat below: ZIPs and ZCTAs are different objects.
- **municipality** — Zillow's "City" level carries no FIPS at all, only a name and a
  county name. This is the hard case and the reason this module exists.

The municipality matcher normalizes legal-form suffixes (`Township`, `Borough`, …) and
requires the county to agree. Anything that still resolves to more than one municipality
is **rejected, not guessed**: New Jersey has co-located pairs such as Chatham Borough
and Chatham Township inside one county, and a name+county key genuinely cannot separate
them. Silently picking one would put a real number on the wrong place, which is worse
than having no number — the platform's value is that a figure can be trusted.

Every resolved row records how it was resolved, so a downstream reader can filter to
exact matches without re-deriving this logic.
"""

from __future__ import annotations

from dataclasses import dataclass

import duckdb

# Levels whose regions are made by migration rather than staged from TIGER: the nation
# (0004) and the Census Bureau's regions and divisions (0040, Milestone 67). None has a
# `stg_regions` row, so an observation at one is admitted on its level alone.
UNBOUNDED_LEVELS = ("nation", "census_region", "census_division")
_UNBOUNDED_SQL = ", ".join(f"'{level}'" for level in UNBOUNDED_LEVELS)

OBSERVATION_TABLE = "stg_metric_observation"
REJECT_TABLE = "stg_match_reject"

# Legal forms that appear in one source's name for a place and not the other's.
# Anchored at the end so "Township of Nowhere" is untouched and "City Island" is safe.
SUFFIX_PATTERN = r"\s+(Township|Twp|Borough|Boro|City|Town|Village|CDP)$"


def _norm(column: str) -> str:
    return f"lower(trim(regexp_replace({column}, '{SUFFIX_PATTERN}', '', 'i')))"


@dataclass(frozen=True)
class MatchCounts:
    """Resolution outcome per layer. The numbers a coverage report is built from."""

    matched: dict[str, int]
    rejected: dict[str, int]
    regions_covered: dict[str, int]

    @property
    def total_matched(self) -> int:
        return sum(self.matched.values())

    @property
    def total_rejected(self) -> int:
        return sum(self.rejected.values())


def build_observations(
    con: duckdb.DuckDBPyConnection,
    *,
    staged_models: dict[str, str],
    staging_schema: str,
    regions_table: str = "stg_regions",
    keyed_models: tuple[str, ...] = (),
) -> MatchCounts:
    """Resolve every staged observation to a region, or record why it could not be.

    ``staged_models`` maps a dbt model name to the ``metric_id`` its values represent.
    """
    con.execute(
        f"""
        CREATE OR REPLACE TEMP TABLE muni_lookup AS
        -- The state is part of the key (Milestone 63): New Jersey's Union township is in
        -- Union County, and so is a Union township in Pennsylvania's.
        SELECT m.geoid,
               m.state_code,
               {_norm("m.name")}  AS name_key,
               {_norm("c.name")}  AS county_key
        FROM {regions_table} m
        JOIN {regions_table} c
          ON c.level = 'county' AND c.geoid = m.parent_geoid
        WHERE m.level = 'municipality'
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TEMP TABLE county_lookup AS
        SELECT geoid FROM {regions_table} WHERE level = 'county'
        """
    )
    # States by name (Milestone 72): Zillow's state file carries no FIPS code. Every
    # one of the 50 is a region, covered or held only for comparison.
    con.execute(
        f"""
        CREATE OR REPLACE TEMP TABLE state_lookup AS
        SELECT geoid, lower(name) AS name_key FROM {regions_table} WHERE level = 'state'
        """
    )
    con.execute(
        f"""
        CREATE OR REPLACE TEMP TABLE zip_lookup AS
        SELECT geoid FROM {regions_table} WHERE level = 'zip'
        """
    )

    union = "\nUNION ALL\n".join(
        f"""
        SELECT '{metric_id}' AS metric_id, source_id, layer, region_name,
               county_name, state_code, fips_key, period_start, value
        FROM {staging_schema}.{model}
        """
        for model, metric_id in staged_models.items()
    )
    con.execute(f"CREATE OR REPLACE TEMP TABLE staged AS {union}")

    # Ambiguity has two sides, and both are fatal.
    #
    # Lookup side: two municipalities share a normalized name within one county —
    # Chatham Borough and Chatham Township in Morris.
    con.execute(
        """
        CREATE OR REPLACE TEMP TABLE muni_ambiguous AS
        SELECT state_code, name_key, county_key
        FROM muni_lookup
        GROUP BY 1, 2, 3 HAVING count(*) > 1
        """
    )
    # Source side: two distinct source geographies normalize onto one key. Stripping
    # legal-form suffixes merges genuinely different places — Boonton Town and Boonton
    # Township, Egg Harbor City and Egg Harbor Township — which are separate
    # municipalities with different home values. Without this the loader produced two
    # conflicting values for the same (region, metric, month) and the gate blocked it.
    con.execute(
        f"""
        CREATE OR REPLACE TEMP TABLE source_ambiguous AS
        SELECT state_code, name_key, county_key FROM (
            SELECT DISTINCT
                   state_code,
                   {_norm("region_name")} AS name_key,
                   {_norm("replace(county_name, ' County', '')")} AS county_key,
                   region_name
            FROM staged WHERE layer = 'city'
        )
        GROUP BY 1, 2, 3 HAVING count(*) > 1
        """
    )

    con.execute(f"DROP TABLE IF EXISTS {OBSERVATION_TABLE}")
    con.execute(
        f"""
        CREATE TABLE {OBSERVATION_TABLE} AS
        -- `margin_of_error` is last and NULL here: a margin is a survey's, and no
        -- name-matched source publishes one (Milestone 28).
        -- County: exact FIPS.
        SELECT s.metric_id, c.geoid, 'county' AS level,
               date_trunc('month', s.period_start)::date AS period_start,
               (date_trunc('month', s.period_start) + INTERVAL 1 MONTH
                    - INTERVAL 1 DAY)::date AS period_end,
               s.value, s.source_id, s.layer, 'fips' AS match_method,
               'current' AS release_vintage,
               NULL::DOUBLE AS margin_of_error
        FROM staged s
        JOIN county_lookup c ON c.geoid = s.fips_key
        WHERE s.layer = 'county'

        UNION ALL

        -- State: its name.
        SELECT s.metric_id, t.geoid, 'state',
               date_trunc('month', s.period_start)::date,
               (date_trunc('month', s.period_start) + INTERVAL 1 MONTH
                    - INTERVAL 1 DAY)::date,
               s.value, s.source_id, s.layer, 'state_name' AS match_method,
               'current' AS release_vintage,
               NULL::DOUBLE AS margin_of_error
        FROM staged s
        JOIN state_lookup t ON t.name_key = lower(s.region_name)
        WHERE s.layer = 'state'

        UNION ALL

        -- ZIP: the region name is the code itself.
        SELECT s.metric_id, z.geoid, 'zip',
               date_trunc('month', s.period_start)::date,
               (date_trunc('month', s.period_start) + INTERVAL 1 MONTH
                    - INTERVAL 1 DAY)::date,
               s.value, s.source_id, s.layer, 'zip_code' AS match_method,
               'current' AS release_vintage,
               NULL::DOUBLE AS margin_of_error
        FROM staged s
        JOIN zip_lookup z ON z.geoid = s.region_name
        WHERE s.layer = 'zip'

        UNION ALL

        -- Municipality: normalized name plus county, unambiguous only.
        SELECT s.metric_id, m.geoid, 'municipality',
               date_trunc('month', s.period_start)::date,
               (date_trunc('month', s.period_start) + INTERVAL 1 MONTH
                    - INTERVAL 1 DAY)::date,
               s.value, s.source_id, s.layer, 'name_county' AS match_method,
               'current' AS release_vintage,
               NULL::DOUBLE AS margin_of_error
        FROM staged s
        JOIN muni_lookup m
          ON m.state_code = s.state_code
         AND m.name_key = {_norm("s.region_name")}
         AND m.county_key = {_norm("replace(s.county_name, ' County', '')")}
        WHERE s.layer = 'city'
          AND NOT EXISTS (
              SELECT 1 FROM muni_ambiguous a
              WHERE a.state_code = m.state_code
                AND a.name_key = m.name_key AND a.county_key = m.county_key
          )
          AND NOT EXISTS (
              SELECT 1 FROM source_ambiguous sa
              WHERE sa.state_code = m.state_code
                AND sa.name_key = m.name_key AND sa.county_key = m.county_key
          )
        """
    )

    if keyed_models:
        _append_keyed(con, keyed_models, staging_schema)

    _round_values(con)
    _build_rejects(con)
    return _count(con)


# Significant digits every observation keeps (ARCHITECTURE #473). DuckDB sums a model's
# doubles in whatever order its threads finish, so a rebuild of unchanged data moved
# values in their last one or two digits (0.9341356040137812 to ...807, 2026-11-03), and
# every published file holding one changed: about 4,600 re-sent to R2 per deploy.
VALUE_DIGITS = 12


def _round_values(con: duckdb.DuckDBPyConnection) -> None:
    """Cut every observation to VALUE_DIGITS significant digits, as #88 did for ratios."""
    con.execute(
        f"""
        UPDATE {OBSERVATION_TABLE}
        SET value = round(value, {VALUE_DIGITS - 1} - floor(log10(abs(value)))::INTEGER)
        WHERE value IS NOT NULL AND value <> 0 AND isfinite(value)
        """
    )


def _append_keyed(
    con: duckdb.DuckDBPyConnection, models: tuple[str, ...], staging_schema: str
) -> None:
    """Append models that already carry an exact (geoid, level).

    ACS, permits, BLS, IRS, FHFA, and FRED all publish a real identifier — FIPS, a
    state code, or nothing at all in FRED's case — so there is no matching to do and
    nothing to reject. They are unioned in with the `match_method` their own model
    declares, which is what keeps `fips` distinguishable from Zillow's `name_county`.

    `layer` carries the model's `release_layer`, which is the layer of the *file* the
    row arrived in — not the region level it describes. The two coincide for Zillow,
    whose files are named by level, and diverge for every keyed source: BLS ships one
    file per county series, HUD one per county-year, ACS one per (level, year) under
    Census's own name for the level. Naming the region level here meant the loader's
    exact `(source, layer, vintage)` lookup never matched, so it fell back to the first
    release of that vintage and every BLS observation in the warehouse cited Atlantic
    County's file, all 107 HUD releases collapsed onto five, and every ACS municipal row
    cited the county file (#75, and the residue of #47 and #53 that vintage alone could
    not fix).

    Rows whose geography is not in scope are dropped by the join to `stg_regions`.
    The levels in `UNBOUNDED_LEVELS` are exempt: their regions are created by
    migrations (0004, 0040) and never appear in the TIGER-derived staging table.
    """
    for model in models:
        # A margin of error is carried where the model has one — ACS since Milestone
        # 28 — and NULL everywhere else, so a source gains margins by adding the
        # column to its own model and nothing here changes.
        columns = {
            row[0]
            for row in con.execute(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_schema = ? AND table_name = ?",
                [staging_schema, model],
            ).fetchall()
        }
        margin = "s.margin_of_error" if "margin_of_error" in columns else "NULL"
        con.execute(
            f"""
            INSERT INTO {OBSERVATION_TABLE}
            SELECT s.metric_id, s.geoid, s.level, s.period_start, s.period_end,
                   s.value, s.source_id, s.release_layer AS layer, s.match_method,
                   s.release_vintage, {margin}
            FROM {staging_schema}.{model} s
            WHERE s.level IN ({_UNBOUNDED_SQL})
               OR EXISTS (
                    SELECT 1 FROM stg_regions r
                    WHERE r.geoid = s.geoid AND r.level = s.level
               )
            """
        )


def _build_rejects(con: duckdb.DuckDBPyConnection) -> None:
    """One row per unresolved source *geography*, with the reason it went unresolved.

    Collapsing to distinct geographies first is what makes this cheap: New Jersey has
    roughly 2,500 source geographies across both indexes but 333,000 observations, and
    resolution is a property of the geography, not of the month. Testing each
    observation against the resolved table instead was quadratic and exhausted memory.

    It is also the more useful report — 300 unmatched months for one township is one
    problem to fix, not 300.
    """
    name_key = _norm("region_name")
    county_key = _norm("replace(county_name, ' County', '')")

    con.execute(f"DROP TABLE IF EXISTS {REJECT_TABLE}")
    con.execute(
        f"""
        CREATE TABLE {REJECT_TABLE} AS
        WITH geo AS (
            SELECT source_id, layer, region_name, county_name, state_code, fips_key,
                   {name_key}   AS name_key,
                   {county_key} AS county_key,
                   count(*)     AS observations
            FROM staged
            GROUP BY 1, 2, 3, 4, 5, 6, 7, 8
        ),
        flagged AS (
            SELECT g.*,
                   EXISTS (SELECT 1 FROM county_lookup c WHERE c.geoid = g.fips_key)
                       AS county_hit,
                   EXISTS (SELECT 1 FROM zip_lookup z WHERE z.geoid = g.region_name)
                       AS zip_hit,
                   EXISTS (SELECT 1 FROM state_lookup t
                           WHERE t.name_key = lower(g.region_name)) AS state_hit,
                   EXISTS (SELECT 1 FROM muni_lookup m
                           WHERE m.state_code = g.state_code
                             AND m.name_key = g.name_key
                             AND m.county_key = g.county_key) AS muni_hit,
                   EXISTS (SELECT 1 FROM muni_ambiguous a
                           WHERE a.state_code = g.state_code
                             AND a.name_key = g.name_key
                             AND a.county_key = g.county_key) AS muni_ambiguous,
                   EXISTS (SELECT 1 FROM source_ambiguous sa
                           WHERE sa.state_code = g.state_code
                             AND sa.name_key = g.name_key
                             AND sa.county_key = g.county_key) AS source_ambiguous
            FROM geo g
        )
        SELECT source_id, layer, region_name, county_name, state_code, observations,
               CASE
                 WHEN layer = 'county' THEN 'county fips not in scope'
                 WHEN layer = 'zip'    THEN 'zip code has no ZCTA in scope'
                 WHEN layer = 'state'
                   THEN 'not one of the 50 states (DC is left out, #587)'
                 WHEN muni_ambiguous
                   THEN 'ambiguous: name and county match multiple municipalities'
                 WHEN source_ambiguous
                   THEN 'ambiguous: several source geographies share this name after'
                        || ' dropping the legal form (e.g. Town vs Township)'
                 ELSE 'no municipality with this name in this county'
                      || ' (usually a census-designated place inside a township)'
               END AS reason
        FROM flagged
        WHERE (layer = 'county' AND NOT county_hit)
           OR (layer = 'zip'    AND NOT zip_hit)
           OR (layer = 'state'  AND NOT state_hit)
           OR (layer = 'city'   AND (NOT muni_hit OR muni_ambiguous OR source_ambiguous))
        """
    )


def _count(con: duckdb.DuckDBPyConnection) -> MatchCounts:
    matched = {
        str(level): int(n)
        for level, n in con.execute(
            f"SELECT level, count(*) FROM {OBSERVATION_TABLE} GROUP BY 1"
        ).fetchall()
    }
    covered = {
        str(level): int(n)
        for level, n in con.execute(
            f"SELECT level, count(DISTINCT geoid) FROM {OBSERVATION_TABLE} GROUP BY 1"
        ).fetchall()
    }
    rejected = {
        str(layer): int(n)
        for layer, n in con.execute(
            f"SELECT layer, count(*) FROM {REJECT_TABLE} GROUP BY 1"
        ).fetchall()
    }
    return MatchCounts(matched=matched, rejected=rejected, regions_covered=covered)
