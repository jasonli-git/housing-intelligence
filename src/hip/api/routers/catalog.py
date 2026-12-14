"""The Data Explorer's catalog (Milestone 59): metadata about the pipeline, never rows."""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import text

from hip.api.deps import SessionDep
from hip.config import REPO_ROOT, get_settings, load_metrics, load_sources
from hip.warehouse.catalog import build_catalog
from hip.warehouse.footprint import measure

router = APIRouter(tags=["meta"])


@router.get("/catalog", summary="How the data is organized and joined")
def catalog(session: SessionDep) -> dict[str, Any]:
    """Sources, models, tables and metrics, from the pipeline's own records."""
    settings = get_settings()
    footprint = measure(settings)
    tiers = [{"name": tier.name, "bytes": tier.bytes} for tier in footprint.tiers]
    if footprint.database_bytes is not None:
        tiers.append({"name": "postgres", "bytes": footprint.database_bytes})
    return {
        **build_catalog(
            session.connection(),
            target=REPO_ROOT / "dbt" / "target",
            duckdb_path=settings.duckdb_path,
            sources=load_sources(),
            metrics=load_metrics(),
        ),
        "storage": tiers,
    }


class PlaceCoverage(BaseModel):
    region_id: int
    state_code: str
    values: int
    zillow: bool


@router.get(
    "/coverage/{level}",
    response_model=list[PlaceCoverage],
    summary="How many values each place of a level holds",
)
def coverage(
    level: Literal["municipality", "county", "zip"],
    session: SessionDep,
    state: str | None = None,
) -> list[PlaceCoverage]:
    """Every place of a level with the values the site holds for it, and whether Zillow
    tracks it (its monthly history is most of the difference between places).

    For /data's coverage map (Milestone 71), which until then asked once per town: 564
    calls for New Jersey, and 2,571 more were Pennsylvania drawn too. Places holding no
    value are listed with 0, so the map can draw them.
    """
    rows = session.execute(
        text(
            """
            SELECT r.region_id, r.state_code,
                   COALESCE(c.n, 0) AS values, COALESCE(c.z, false) AS zillow
            FROM regions r
            LEFT JOIN (
                SELECT region_id, count(*) AS n, bool_or(metric_id = 'zhvi_sfr') AS z
                FROM fact_metric_observation
                GROUP BY region_id
            ) c USING (region_id)
            WHERE r.level = CAST(:level AS region_level)
              AND (CAST(:state AS text) IS NULL OR r.state_code = upper(:state))
            ORDER BY r.region_id
            """
        ),
        {"level": level, "state": state},
    ).mappings()
    return [PlaceCoverage(**row) for row in rows]
