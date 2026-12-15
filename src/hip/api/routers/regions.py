"""Region endpoints: the geography spine, queryable.

Every response is derived from `regions` and `region_crosswalk`. Levels share one table,
so `level` is a filter rather than a different code path (ARCHITECTURE #7).
"""

from __future__ import annotations

import json
from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import text

from hip.api.deps import SessionDep
from hip.api.params import RegionLevel

router = APIRouter(tags=["regions"])


# Geometry payloads are the one place this API can accidentally return 50MB. Tracts and
# ZIPs are numerous and detailed, so /geo simplifies by default; the tolerance is in
# degrees and 0 disables it.
DEFAULT_SIMPLIFY_DEG = 0.0002


class Region(BaseModel):
    region_id: int
    geoid: str
    level: str
    name: str
    # The name carrying its legal status — "Boonton town" against "Boonton township".
    # `name` is the label to display; this is the one that identifies. Four NJ
    # municipality pairs share a name *and* a county and are otherwise separable only
    # by GEOID, so a search result list needs this to be usable.
    name_lsad: str
    state_code: str
    parent_id: int | None = None


class RegionDetail(Region):
    """A region plus its roll-up chain, outermost last (county → state)."""

    ancestors: list[Region] = Field(default_factory=list)
    child_count: int = 0


class RegionPage(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[Region]


@router.get("/regions", response_model=RegionPage, summary="List regions")
def list_regions(
    session: SessionDep,
    level: Annotated[RegionLevel | None, Query()] = None,
    state: Annotated[str | None, Query(max_length=2)] = None,
    parent_id: Annotated[int | None, Query()] = None,
    q: Annotated[str | None, Query(description="Case-insensitive name match.")] = None,
    has_data: Annotated[
        bool | None,
        Query(description="Restrict to regions that carry at least one observation."),
    ] = None,
    covered: Annotated[
        bool | None,
        Query(
            description="Covered places by default; false lists the states held "
            "only to rank the covered ones among the 50."
        ),
    ] = True,
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> RegionPage:
    """Regions filtered by level, state, parent, name, and whether they hold data.

    `has_data` exists because the spine and the data do not have the same shape: of
    3,366 NJ regions, 1,135 carry an observation and every one of the 2,181 tracts is
    empty, since no loaded source publishes at tract level. Without this filter a
    consumer listing regions has no way to tell which ones would render a blank page,
    and the static build had no way to decide which pages to generate at all.
    """
    filters = ["TRUE"]
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if level:
        filters.append("level = CAST(:level AS region_level)")
        params["level"] = level
    if state:
        filters.append("state_code = :state")
        params["state"] = state.upper()
    if covered is not None:
        filters.append("covered" if covered else "NOT covered")
    if parent_id is not None:
        filters.append("parent_id = :parent_id")
        params["parent_id"] = parent_id
    if q:
        # The search is a substring, never a pattern: `%`, `_` and the escape itself are
        # escaped: searching for `%` finds names containing it, not every region.
        filters.append("name ILIKE :q ESCAPE '\\'")
        escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        params["q"] = f"%{escaped}%"
    if has_data is not None:
        # EXISTS rather than a join: a region is wanted once, not once per observation,
        # and the planner stops at the first matching row instead of counting 335,927.
        clause = "EXISTS" if has_data else "NOT EXISTS"
        filters.append(
            f"{clause} (SELECT 1 FROM fact_metric_observation f "
            f"WHERE f.region_id = regions.region_id)"
        )
    where = " AND ".join(filters)

    total = session.execute(
        text(f"SELECT count(*) FROM regions WHERE {where}"), params
    ).scalar_one()
    rows = session.execute(
        text(
            f"""
            SELECT region_id, geoid, level::text, name, name_lsad, state_code, parent_id
            FROM regions WHERE {where}
            ORDER BY level, geoid
            LIMIT :limit OFFSET :offset
            """
        ),
        params,
    ).mappings()

    return RegionPage(
        total=int(total), limit=limit, offset=offset, items=[Region(**r) for r in rows]
    )


@router.get(
    "/regions/{region_id}", response_model=RegionDetail, summary="One region in context"
)
def get_region(region_id: int, session: SessionDep) -> RegionDetail:
    row = (
        session.execute(
            text(
                """
            SELECT region_id, geoid, level::text, name, name_lsad, state_code, parent_id
            FROM regions WHERE region_id = :region_id
            """
            ),
            {"region_id": region_id},
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        raise HTTPException(status_code=404, detail=f"No region {region_id}")

    # Recursive walk up parent_id. Depth is 3 at most today, but writing it recursively
    # means adding a level later needs no change here.
    ancestors = session.execute(
        text(
            """
            WITH RECURSIVE chain AS (
                SELECT region_id, geoid, level, name, name_lsad, state_code,
                       parent_id, 0 AS depth
                FROM regions WHERE region_id = :region_id
                UNION ALL
                SELECT p.region_id, p.geoid, p.level, p.name, p.name_lsad, p.state_code,
                       p.parent_id, c.depth + 1
                FROM regions p JOIN chain c ON p.region_id = c.parent_id
            )
            SELECT region_id, geoid, level::text, name, name_lsad, state_code, parent_id
            FROM chain WHERE depth > 0 ORDER BY depth
            """
        ),
        {"region_id": region_id},
    ).mappings()

    child_count = session.execute(
        text("SELECT count(*) FROM regions WHERE parent_id = :region_id"),
        {"region_id": region_id},
    ).scalar_one()

    return RegionDetail(
        **row, ancestors=[Region(**a) for a in ancestors], child_count=int(child_count)
    )


# Declared before `/geo/{level}`: FastAPI matches routes in declaration order, and
# "backdrop" would otherwise be tried as a RegionLevel and 422.
@router.get("/geo/backdrop", summary="State outlines drawn as map context")
def get_backdrop(session: SessionDep) -> dict[str, Any]:
    """Every state's outline, for a map that shows more ground than the warehouse holds.

    These are not regions and carry no data (`map_backdrop`, migration 0012). The
    platform covers New Jersey; a map of New Jersey alone cannot be panned, so the other
    51 outlines are here as context and nothing else. Each feature is keyed by its USPS
    code rather than a region_id, because no region answers to it.
    """
    rows = session.execute(
        text(
            """
            SELECT code, name, ST_AsGeoJSON(geom) AS geojson
            FROM map_backdrop WHERE level = 'state' ORDER BY code
            """
        )
    ).mappings()
    features = [
        {
            "type": "Feature",
            "id": row["code"],
            "geometry": json.loads(row["geojson"]),
            "properties": {"code": row["code"], "name": row["name"], "level": "state"},
        }
        for row in rows
    ]
    return {"type": "FeatureCollection", "features": features}


@router.get("/geo/{level}", summary="GeoJSON boundaries for a level")
def get_geometry(
    level: RegionLevel,
    session: SessionDep,
    state: Annotated[str | None, Query(max_length=2)] = None,
    simplify: Annotated[
        float, Query(ge=0, le=0.05, description="Douglas-Peucker tolerance in degrees.")
    ] = DEFAULT_SIMPLIFY_DEG,
) -> dict[str, Any]:
    """A FeatureCollection, ready to hand to a map library."""
    params: dict[str, Any] = {"level": level, "simplify": simplify}
    # Covered places only: the states held for comparison have no page to draw.
    where = "level = CAST(:level AS region_level) AND covered"
    if state:
        where += " AND state_code = :state"
        params["state"] = state.upper()

    # ST_SimplifyPreserveTopology rather than ST_Simplify: the latter can produce
    # self-intersecting rings, which some map libraries render as holes.
    geometry = "geom" if simplify == 0 else "ST_SimplifyPreserveTopology(geom, :simplify)"
    rows = session.execute(
        text(
            f"""
            SELECT region_id, geoid, name, name_lsad, state_code,
                   ST_AsGeoJSON({geometry}) AS geojson
            FROM regions WHERE {where}
            ORDER BY geoid
            """
        ),
        params,
    ).mappings()

    features = [
        {
            "type": "Feature",
            "id": row["region_id"],
            "geometry": json.loads(row["geojson"]),
            "properties": {
                "region_id": row["region_id"],
                "geoid": row["geoid"],
                "name": row["name"],
                # The name carrying its legal status. Six New Jersey municipalities are
                # called Washington, and a list of 564 of them needs to tell them apart
                # (#70); a map's readout is better off with the bare name, so both ride.
                "name_lsad": row["name_lsad"],
                "state_code": row["state_code"],
                "level": level,
            },
        }
        for row in rows
    ]
    return {"type": "FeatureCollection", "features": features}
