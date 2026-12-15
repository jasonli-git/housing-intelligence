"""Run the dbt project against the DuckDB transform tier.

dbt is invoked through its Python entry point rather than a subprocess so failures come
back as structured results instead of parsed stdout. It lives in its own dependency
group (ARCHITECTURE #19), so the import is deferred: a missing dbt should say so, not
raise ImportError from module import.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from hip.config import REPO_ROOT, GeographyScope, Settings

DBT_DIR = REPO_ROOT / "dbt"

# dbt-duckdb prefixes the configured `+schema` with the target schema, so models
# configured as `staging` land in `main_staging`. Downstream SQL must qualify them.
STAGING_SCHEMA = "main_staging"

# The staged models the rest of the pipeline reads.
ZILLOW_MODELS = ("stg_zillow_zhvi", "stg_zillow_zhvi_bottom", "stg_zillow_zori")

# Models that already carry an exact (geoid, level); they need no name matching and are
# unioned straight into the observation table.
KEYED_MODELS = (
    "stg_census_acs",
    "stg_census_acs_housing",
    "stg_census_acs_costs",
    "stg_census_acs_homes",
    "stg_census_acs_people",
    "stg_census_pep",
    "stg_fhfa_hpi",
    "stg_census_permits",
    "stg_census_permits_place",
    "stg_irs_migration",
    "stg_fred",
    "stg_bls",
    "stg_hud_income_limits",
    "stg_hud_fmr",
    "stg_hud_safmr",
    "stg_hud_chas",
    "stg_nj_modiv",
    "stg_nj_sr1a",
    "stg_nj_tax_rates",
    "stg_nj_revaluations",
    "stg_nj_county_tax_rates",
    "stg_nj_construction",
    # Milestone 40.
    "stg_flood_exposure",
    "stg_fema_claims",
    "stg_njdep_sites",
    "stg_water_quality",
    "stg_nj_affordable",
    # Milestone 45.
    "stg_work_flows",
    "stg_transit_access",
    # Milestone 48.
    "stg_hmda_lending",
    "stg_hud_fha_limits",
    # Milestone 52.
    "stg_fhfa_hpi_county",
    "stg_census_saipe",
    # The visual stories (2026-10-22): measures kept `shown: false`.
    "stg_story_raster",
    "stg_story_osm",
    # Milestone 60: the Starbucks index and the pizza–bagel line.
    "stg_story_overture",
    "stg_story_streets",
    # Each built only once its hand-downloaded raster has landed.
    "stg_story_noise",
    "stg_story_lights",
    # The third batch (2026-10-23); each but the first two waits for its source.
    "stg_story_market",
    "stg_story_wikidata",
    # Boroughitis's incorporation dates (review of 2026-11-06).
    "stg_story_civil_boundaries",
    "stg_story_heat",
    "stg_story_impervious",
    "stg_story_footprints",
    "stg_story_transit",
)

# Not a metric model: it feeds region_crosswalk, not fact_metric_observation.
CROSSWALK_MODEL = "stg_hud_crosswalk"

# Also not a metric model: it feeds region_identifiers (ARCHITECTURE #21).
IDENTIFIER_MODEL = "stg_nj_municipal_codes"


class DbtError(Exception):
    """dbt is missing, or a dbt invocation failed."""


@dataclass(frozen=True)
class DbtResult:
    command: str
    success: bool
    messages: list[str]


def _runner() -> Any:
    try:
        from dbt.cli.main import dbtRunner
    except ImportError as exc:  # pragma: no cover - depends on install profile
        raise DbtError(
            "dbt is not installed. It lives in the 'dbt' dependency group: "
            "run `uv sync --group dbt`, or `make setup`."
        ) from exc
    return dbtRunner()


def dbt_vars(
    settings: Settings, scope: GeographyScope, vintage: str
) -> dict[str, object]:
    """Everything the models need that is not knowable from the dbt project alone."""
    from hip.config import FIFTY_STATES, fips_for

    return {
        "parquet_dir": str(settings.parquet_dir),
        # Rendered straight into an IN (...) clause, so they must arrive pre-quoted.
        "states": ", ".join(f"'{s}'" for s in scope.states),
        "state_fips": ", ".join(f"'{fips_for(s)}'" for s in scope.states),
        # Sources that identify states by postal code need a mapping to the FIPS code
        # `regions` keys on. FHFA is the only one today.
        "state_fips_pairs": [[s, fips_for(s)] for s in scope.states],
        # The 50 states a covered state is ranked among (Milestone 72), for the
        # sources that publish every state at once; and the other 48 alone, for the
        # sources whose covered states' rows come from a file of their own.
        "fifty_state_fips_pairs": [[s, fips_for(s)] for s in FIFTY_STATES],
        "fifty_state_fips": ", ".join(f"'{fips_for(s)}'" for s in FIFTY_STATES),
        "other_state_fips": ", ".join(
            f"'{fips_for(s)}'" for s in FIFTY_STATES if s not in scope.states
        ),
        "zillow_vintage": vintage,
        # The MOD-IV tax year acquisition read from NJOGIS's metadata (Milestone 26).
        # None before discovery has run, when staging keeps the parcel-publication date.
        "modiv_tax_year": _modiv_tax_year(settings.raw_dir),
        # The year each layer republished in place was read (Milestone 40, #301): a
        # flood map or a site list has no period of its own, so its figures are dated
        # by the year the platform read the copy they came from.
        # The noise map and night lights are downloaded by hand; each one's model waits
        # for its file, so the pipeline runs before they are handed in.
        # EPA's water areas, read only for a state without a map of its own (#63).
        "epa_water_areas_landed": any(
            (settings.parquet_dir / "epa_water_areas").glob("*/areas_*.parquet")
        ),
        "story_noise_landed": any(
            (settings.parquet_dir / "bts_noise").glob("*/noise.parquet")
        ),
        "story_lights_landed": any(
            (settings.parquet_dir / "eog_vnl").glob("*/lights.parquet")
        ),
        # The third batch's sources (2026-10-23): each model waits for its file.
        "story_wikidata_landed": any(
            (settings.parquet_dir / "wikidata").glob("*/births.parquet")
        ),
        "story_boundaries_landed": any(
            (settings.parquet_dir / "nj_civil_boundaries").glob(
                "*/municipalities.parquet"
            )
        ),
        "story_heat_landed": any(
            (settings.parquet_dir / "noaa_nclimgrid").glob("*/tmax.parquet")
        ),
        "story_impervious_landed": any(
            (settings.parquet_dir / "mrlc_nlcd").glob("*/impervious.parquet")
        ),
        "story_footprints_landed": any(
            (settings.parquet_dir / "msft_buildings").glob("*/buildings.parquet")
        ),
        "story_transit_landed": all(
            (settings.parquet_dir / "njt_gtfs" / "current" / f"{feed}.parquet").exists()
            for feed in ("rail", "bus")
        ),
        # TIGER's road files, read for one story, take the boundary files' vintage.
        "tiger_roads_year": _tiger_roads_year(),
        # A source never read is left out rather than sent as None: dbt reads its vars as
        # YAML, where Python's None arrives as the string "None" (Milestone 63).
        "read_years": {
            source_id: year
            for source_id in READ_DATED
            if (year := _read_year(settings.raw_dir, source_id)) is not None
        },
    }


# Sources republished in place whose figures are dated by the year they were read.
READ_DATED = (
    "fema_nfhl",
    "njdep_cafe",
    "njdep_kcsl",
    "njdep_water_areas",
    "epa_water_areas",
    "epa_sdwis",
    # The visual stories' extracts republished in place (2026-10-22).
    "osm_nj",
    "overture_places",
    # A book read for its dates: the year it was read, as the other stories' extracts.
    "nj_civil_boundaries",
    "usgs_3dep",
    "wikidata",
    "msft_buildings",
    "njt_gtfs",
)


def _tiger_roads_year() -> str:
    from hip.sources.tiger import TigerRoadsAdapter

    return TigerRoadsAdapter.default_vintage


def _read_year(raw_dir: Path, source_id: str) -> int | None:
    """The year the newest cached release of a source was fetched, or None."""
    import json

    index = raw_dir / source_id / "index.json"
    if not index.exists():
        return None
    years = []
    for sha in json.loads(index.read_text()).values():
        manifest = raw_dir / source_id / sha[:16] / "manifest.json"
        if manifest.exists():
            years.append(int(json.loads(manifest.read_text())["fetched_at"][:4]))
    return max(years) if years else None


def _modiv_tax_year(raw_dir: Path) -> int | None:
    from hip.sources.base import read_discovery

    recorded = read_discovery(raw_dir, "nj_modiv")
    if recorded is None or not recorded.newest.isdigit():
        return None
    return int(recorded.newest)


def run_dbt(
    command: str,
    *,
    settings: Settings,
    scope: GeographyScope,
    vintage: str,
    select: str | None = None,
    duckdb_path: Path | None = None,
) -> DbtResult:
    """Run one dbt command. Raises DbtError on failure, with dbt's own messages."""
    import os

    # dbt-duckdb resolves a relative profile path against the working directory, and
    # hip commands can be run from anywhere.
    os.environ.setdefault("HIP_DUCKDB_PATH", str(duckdb_path or settings.duckdb_path))
    # The profile's memory cap, the same as `hip.duck.connect`'s.
    os.environ.setdefault("HIP_DUCKDB_MEMORY_LIMIT", settings.duckdb_memory_limit)

    args = [
        command,
        "--project-dir",
        str(DBT_DIR),
        "--profiles-dir",
        str(DBT_DIR),
        "--target",
        "duckdb",
        "--vars",
        str(dbt_vars(settings, scope, vintage)),
    ]
    if select:
        args += ["--select", select]

    result = _runner().invoke(args)

    # dbt's RunResult objects repr to several kilobytes of node metadata each. Only the
    # node name and its message are useful, and dumping the rest buries the actual error.
    failures = [
        f"{getattr(node.node, 'name', '?')}: {node.message}"
        for node in getattr(result.result, "results", [])
        if str(getattr(node, "status", "")).endswith(("error", "fail"))
    ]

    if not result.success:
        detail = "; ".join(failures) or str(result.exception) or "see dbt output above"
        raise DbtError(f"dbt {command} failed — {detail}")
    return DbtResult(command=command, success=True, messages=failures)
