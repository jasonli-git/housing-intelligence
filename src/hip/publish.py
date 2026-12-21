"""Render the enumerable API surface to a tree of static files.

The platform has no request-time compute: the warehouse changes when the pipeline runs,
every endpoint is a pure function of it, and nothing is personalised. So the API does not
need to be *running* in production — it needs to have *run once*, with its answers saved.
This module is that run.

**Artifacts are produced by replaying the API's own ASGI app** (#67), not by re-querying
the warehouse. Response models, serialisation, float formatting, and null handling are
then the same code that serves `make api`, so a published file cannot drift from the
endpoint it claims to mirror. Re-implementing the queries here would have been a second
definition of every response, and the first one to change would break the promise
silently. This is the only module in `src/hip` permitted to import `hip.api`, and
`tests/test_module_boundaries.py` fails if a second one appears.

**Windows are path segments, not query strings.** A static file cannot vary on
`?window=5y`, so `/regions/11/summary` is published as `regions/11/summary/5y.json`.
Chosen over implying the window in the filename because publishing a second window later
then adds files rather than moving every URL that already exists.

**Not everything can be published, and the gap is deliberate.** `/compare` takes an
arbitrary set of region ids and `/regions?q=` is free-text search; neither enumerates, so
neither is here. `hip.publish` says so in the manifest rather than silently omitting
them. The seam where they would come back is a queryable data layer in the browser —
DuckDB-WASM over published Parquet — which is a different milestone and a different shape
of answer.
"""

from __future__ import annotations

import hashlib
import json
import warnings
from collections.abc import Collection, Iterator, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from pathlib import Path

from sqlalchemy import text

from hip.api.main import app
from hip.config import fips_for, get_settings, load_geography
from hip.packets.download import render_state_csv
from hip.packets.schema import Packet
from hip.parcels import export as export_parcels
from hip.removals import check_not_shrunk as check_removals_not_shrunk
from hip.removals import read as read_removals
from hip.removals import record as record_removals
from hip.removals import require as require_removals
from hip.sources.base import read_discovery
from hip.warehouse.db import get_engine

# The window this milestone publishes. A tuple rather than a constant because the path
# layout was designed for several; adding "10y" here is the whole change.
PUBLISHED_WINDOWS: tuple[str, ...] = ("5y",)

# Endpoints whose parameter space does not enumerate. Recorded in the manifest so a
# consumer of the static tree learns what is missing from the tree itself.
UNPUBLISHABLE: dict[str, str] = {
    "/compare": "takes an arbitrary set of region_ids; combinatorial",
    "/regions?q=": "free-text search over region names",
    "/regions/{id}/metrics?from=&to=": (
        "arbitrary date ranges; the unfiltered full series is published instead"
    ),
}


@dataclass(frozen=True)
class Artifact:
    """One published file and the API path it mirrors."""

    path: str
    source: str
    bytes: int
    sha256: str


@dataclass
class Result:
    """What a publish run produced."""

    root: Path
    artifacts: list[Artifact] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    region_geoids: dict[str, str] = field(default_factory=dict)

    @property
    def total_bytes(self) -> int:
        return sum(a.bytes for a in self.artifacts)


class RegionIdentityChanged(RuntimeError):
    """A region_id now names a different place than the last publish recorded.

    Published URLs key on `region_id`, which is a surrogate key rather than a GEOID
    (Bergen is region 8 and GEOID 34003; the two are unrelated). `warehouse.load`
    upserts on `(level, geoid)` and never reassigns, so ids survive a reload and survive
    new states being added. They do *not* survive a database rebuilt from empty — which
    is precisely what pointing `HIP_PGDATA` at a fresh directory does.

    Left undetected that is the worst kind of failure: every URL still resolves, still
    returns valid JSON, and quietly describes a different county. Bookmarks and inbound
    links rot into wrong answers rather than 404s.
    """


# The API's ceiling for one region's observations (`/regions/{id}/metrics`, #402).
OBSERVATION_LIMIT = 20_000


def require_complete_list(api_path: str, payload: object) -> None:
    """Refuse truncated/unknown lists before writing their artifact (#402).

    Deliberately fail rather than quietly raising API limits or concatenating pages
    without a stable snapshot. `total` is computed before LIMIT in the same query.
    """
    route = api_path.partition("?")[0]
    if route == "/rankings":
        field = "items"
    elif route.startswith("/regions/") and route.endswith("/metrics"):
        field = "observations"
    else:
        return
    if not isinstance(payload, dict):
        raise RuntimeError(f"{api_path}: missing list completeness metadata")
    total, items = payload.get("total"), payload.get(field)
    if type(total) is not int or not isinstance(items, list) or total != len(items):
        fetched = len(items) if isinstance(items, list) else "unknown"
        raise RuntimeError(
            f"{api_path}: incomplete {field}: fetched {fetched}, total {total}; "
            "refusing publication (fetch all rows before retrying)"
        )


def write_response(root: Path, api_path: str, out_path: str, payload: bytes) -> None:
    """Validate completeness before touching an existing artifact."""
    if out_path.endswith(".json"):
        require_complete_list(api_path, json.loads(payload))
    destination = root / out_path
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(payload)


def _region_geoids(engine_conn) -> dict[str, str]:  # type: ignore[no-untyped-def]
    """region_id -> geoid for every region with data, as the manifest records it."""
    return {
        str(row.region_id): row.geoid
        for row in engine_conn.execute(
            text("""
                SELECT DISTINCT r.region_id, r.geoid
                FROM regions r
                JOIN fact_metric_observation f ON f.region_id = r.region_id
                ORDER BY r.region_id
            """)
        )
    }


# The Census Bureau's regions and divisions (Milestone 67, ARCHITECTURE #539): the home
# page reads their series and nothing else. No page, packet, report or download is made
# for them, so asking the API for those only collects 404s (#555).
SERIES_ONLY_LEVELS = ("census_region", "census_division")


def _series_only_regions(engine_conn) -> set[int]:  # type: ignore[no-untyped-def]
    """Ids of the regions published as a record and a series, nothing more: the Census
    regions and divisions, and the states held only for comparison (Milestone 72)."""
    return {
        row.region_id
        for row in engine_conn.execute(
            text(
                "SELECT region_id FROM regions "
                "WHERE level::text = ANY(:levels) OR NOT covered"
            ),
            {"levels": list(SERIES_ONLY_LEVELS)},
        )
    }


def _check_region_identity(root: Path, current: dict[str, str]) -> None:
    """Refuse to overwrite a tree whose ids meant something else.

    Compared against the previous manifest in the same directory, so the check costs
    nothing and needs no state of its own. A first publish has nothing to compare and
    passes.
    """
    previous_path = root / "manifest.json"
    if not previous_path.exists():
        return
    try:
        previous = json.loads(previous_path.read_text()).get("regions", {})
    except (OSError, json.JSONDecodeError):
        return  # An unreadable manifest is not evidence of a change.

    moved = {
        region_id: (was, current[region_id])
        for region_id, was in previous.items()
        if region_id in current and current[region_id] != was
    }
    if moved:
        detail = ", ".join(
            f"region {rid}: {was} -> {now}" for rid, (was, now) in sorted(moved.items())
        )
        raise RegionIdentityChanged(
            f"{len(moved)} region id(s) now name a different geography than the last "
            f"publish: {detail}. Every published URL for them would silently change "
            f"meaning. This happens when the warehouse is rebuilt from empty rather "
            f"than reloaded. Publish to a clean directory and re-deploy the whole tree, "
            f"or restore the previous database."
        )


def _regions_with_data(engine_conn) -> list[int]:  # type: ignore[no-untyped-def]
    """Region ids carrying at least one observation, in id order.

    The spine holds 3,366 regions but only 1,135 have any observation — every one of the
    2,181 tracts is empty, because no source in the warehouse publishes at tract level.
    Publishing a page per region regardless would put 2,181 blank pages on a public site
    and inflate the file count past the host's per-deployment limit for nothing.
    """
    return [
        row[0]
        for row in engine_conn.execute(
            text("""
                SELECT DISTINCT region_id
                FROM fact_metric_observation
                ORDER BY region_id
            """)
        )
    ]


# The API's ceiling: it holds a whole state's largest level, Pennsylvania's 2,570 towns.
RANKING_LIMIT = 5000


def _ranking_keys(engine_conn) -> list[tuple[str, str, str, str, str]]:  # type: ignore[no-untyped-def]
    """Every (metric, level, window, basis, state) that actually has rows.

    The state is the cohort's (Milestone 63): places rank within their own state.

    Enumerated from the data rather than from the product of the vocabularies: 23 metrics
    × 6 levels × 6 windows × 2 bases is 1,656 combinations, of which 141 exist. Rendering
    the product would mean 1,515 files that are all the same empty list.
    """
    return [
        (row.metric_id, row.level, row.window, row.basis, row.state_code)
        for row in engine_conn.execute(
            text("""
                SELECT DISTINCT k.metric_id, k.level::text AS level, k."window",
                       k.basis, r.state_code
                FROM region_rankings k JOIN regions r ON r.region_id = k.region_id
                ORDER BY 1, 2, 3, 4, 5
            """)
        )
    ]


def _plan(
    region_ids: list[int],
    keys: list[tuple[str, str, str, str, str]],
    geoids: Mapping[str, str] | None = None,
    *,
    states: Sequence[str] = (),
    legacy_geo_state: str | None = None,
    series_only: Collection[int] = (),
) -> Iterator[tuple[str, str]]:
    """Yield (api_path, output_path) pairs. Pure, so the layout is testable alone.

    `geoids` (region id as text → geoid) names each region's CSV download: a browser
    ignores a link's `download` name for a file on another origin, which the artifacts
    are, so the saved file keeps the name the path gives it. `states` is explicit scope;
    `legacy_geo_state` pins the owner of old unscoped geometry URLs across expansions.
    `series_only` regions get their record and their series alone (#555).
    """
    yield "/health", "health.json"
    yield "/metrics", "metrics.json"
    # The attribution the site footer renders. Static like everything else, so the terms
    # travel with the artifacts rather than depending on an API being up.
    yield "/sources", "sources.json"
    # The Data Explorer (Milestone 59).
    yield "/catalog", "catalog.json"
    for level in ("county", "tract", "zip"):
        yield f"/community/health/{level}", f"community/health/{level}.json"
    yield "/sources/unresolved", "sources/unresolved.json"
    # Milestone 27's public freshness and what-changed pages.
    yield "/freshness", "freshness.json"
    yield "/revisions", "revisions.json"

    scoped_states = sorted({state.upper() for state in states})
    for state in scoped_states:
        fips_for(state)  # Refuse invalid scope codes before producing paths.
        for level in ("state", "county", "municipality", "zip"):
            yield f"/geo/{level}?state={state}", f"geo/{state}/{level}.json"
    # The compatibility owner is explicit configuration, never the first state or
    # the only state in today's scope. NJ's existing URLs survive expansion unchanged.
    if legacy_geo_state:
        legacy_geo_state = legacy_geo_state.upper()
        if legacy_geo_state not in scoped_states:
            raise ValueError("legacy_geo_state must belong to the published state scope")
        for level in ("state", "county", "municipality", "zip"):
            yield f"/geo/{level}?state={legacy_geo_state}", f"geo/{level}.json"
    # The map's context layer — every state's outline, no data attached. Not a level,
    # so it sits beside them rather than in the loop (migration 0012).
    yield "/geo/backdrop", "geo/backdrop.json"

    for region_id in region_ids:
        yield f"/regions/{region_id}", f"regions/{region_id}.json"
        # The unfiltered series for every metric the region has. The filtered form takes
        # arbitrary dates and is listed in UNPUBLISHABLE instead. Asked for at the API's
        # 20,000 ceiling, not its 5,000 default: the nation's series reach back to 1959
        # and passed 5,000 rows with the scoreboard's (Milestone 57). The completeness
        # check (#402) still refuses the file if the region ever outgrows the ceiling.
        yield (
            f"/regions/{region_id}/metrics?limit={OBSERVATION_LIMIT}",
            f"regions/{region_id}/metrics.json",
        )
        if region_id in series_only:
            continue
        yield (
            f"/regions/{region_id}/housing-pressure",
            f"regions/{region_id}/housing-pressure.json",
        )
        # HUD's income limits for the region's county (Milestone 35). A 404 — the state,
        # or a ZIP the crosswalk does not place — is a skip, as everywhere here.
        yield (
            f"/regions/{region_id}/income-limits",
            f"regions/{region_id}/income-limits.json",
        )
        # The water systems serving a town or ZIP code (Milestone 40). A 404 — a county,
        # the state, or a town all on private wells — is a skip.
        yield (
            f"/regions/{region_id}/water-systems",
            f"regions/{region_id}/water-systems.json",
        )
        # Towns like this one but cheaper (Milestone 46). A 404 — anything but a town
        # priced on 20 or more sales — is a skip.
        yield (
            f"/regions/{region_id}/similar-places",
            f"regions/{region_id}/similar-places.json",
        )
        # Where a place's residents work (Milestone 45). A 404 — a place whose
        # residents hold under 100 jobs — is a skip.
        yield (
            f"/regions/{region_id}/work-destinations",
            f"regions/{region_id}/work-destinations.json",
        )
        # Who moves in and out of the place's county (Milestone 50). A 404 — the state,
        # the nation, or a ZIP the crosswalk does not place — is a skip.
        yield f"/regions/{region_id}/migration", f"regions/{region_id}/migration.json"
        # The long-run price-to-income comparison (Milestone 52): counties and the
        # state; any other region's 404 is a skip.
        yield (
            f"/regions/{region_id}/persistence",
            f"regions/{region_id}/persistence.json",
        )
        yield f"/regions/{region_id}/utilities", f"regions/{region_id}/utilities.json"
        yield f"/regions/{region_id}/community", f"regions/{region_id}/community.json"
        yield (
            f"/regions/{region_id}/affordable-housing",
            f"regions/{region_id}/affordable-housing.json",
        )
        yield (
            f"/regions/{region_id}/affordable-housing?overview=true",
            f"regions/{region_id}/affordable-housing/overview.json",
        )
        for window in PUBLISHED_WINDOWS:
            base = f"/regions/{region_id}"
            out = f"regions/{region_id}"
            yield f"{base}/summary?window={window}", f"{out}/summary/{window}.json"
            yield f"{base}/packet?window={window}", f"{out}/packet/{window}.json"
            # No Markdown report: the report pages and their downloads went in
            # Milestone 64; the API still answers `/regions/{id}/report` for local use.
            # The place's figures as CSV, with their kinds and licences (Milestone 31),
            # named for the region so the file arrives with a useful name.
            name = (geoids or {}).get(str(region_id), f"region-{region_id}")
            yield (
                f"{base}/download?window={window}",
                f"{out}/download/{name}-{window}.csv",
            )
            explain = f"{out}/explanation/{window}.json"
            yield f"{base}/explanation?window={window}", explain
            # Beside the singular file rather than replacing it: the singular path is a
            # published contract with consumers, and the plural is additive
            # (Milestone 19). Since Milestone 30 the singular is the analyst reading and
            # the plural both, analyst then consumer. Both 404 for a region with no
            # reading, and a 404 is a skip, so this adds one file per explained region
            # and none elsewhere.
            yield (
                f"{base}/explanations?window={window}",
                f"{out}/explanations/{window}.json",
            )

    legacy = legacy_geo_state.upper() if legacy_geo_state else None
    for metric_id, level, window, basis, state in keys:
        # `window` here comes out of `region_rankings`, where a value ranking is stored
        # under the sentinel "latest". That is storage vocabulary, not API vocabulary:
        # the endpoint's `Window` literal has no "latest", and `basis=value` ignores the
        # parameter entirely because a level has no span. So the request omits the
        # window for value rankings, while the output path keeps it — the path mirrors
        # how the data is keyed, and dropping it would collide every value ranking for a
        # metric into one file per level.
        query = (
            f"/rankings?metric_id={metric_id}&level={level}&basis={basis}"
            f"&state={state}&limit={RANKING_LIMIT}"
        )
        if basis != "value":
            query += f"&window={window}"
        # One state's list each (Milestone 63), under the state like geometry (#401);
        # the compatibility owner's list also keeps the unscoped path it always had.
        tail = f"{metric_id}/{level}/{window}/{basis}.json"
        yield query, f"rankings/{state}/{tail}"
        if state == legacy:
            yield query, f"rankings/{tail}"


def _unlicensed(engine_conn) -> list[str]:  # type: ignore[no-untyped-def]
    """Metrics with data, and sources behind them, missing a kind or a licence class.

    Migration 0020 adds those columns empty, and `hip sync-registry` (or `hip analyze`)
    fills them. A tree published in between would ship CSVs with no restriction line and
    no notices, carrying the display-only mortgage rate — so publishing refuses instead.
    """
    rows = engine_conn.execute(
        text("""
            SELECT 'metric ' || m.metric_id
            FROM metrics m
            WHERE (m.record_type IS NULL OR m.licence_class IS NULL)
              AND EXISTS (SELECT 1 FROM fact_metric_observation f
                          WHERE f.metric_id = m.metric_id)
            UNION ALL
            SELECT 'source ' || s.source_id
            FROM sources s
            WHERE s.licence_class IS NULL
              AND EXISTS (SELECT 1 FROM source_releases r
                          WHERE r.source_id = s.source_id)
            ORDER BY 1
        """)
    )
    return [row[0] for row in rows]


# Requests rendered at once. Well inside the API engine's pool of 20 connections, and
# about the cores Postgres can use; more queues at the database rather than finishing
# sooner.
# A state's file (Milestone 64, ARCHITECTURE #558): its counties, towns and ZIP codes.
STATE_FILE_LEVELS = ("county", "municipality", "zip")


def state_file_path(state_code: str) -> str:
    """Where a state's file is published; the site's download button links here."""
    return f"downloads/housing-{state_code.lower()}.csv"


def _place_counties(engine_conn) -> dict[int, str]:  # type: ignore[no-untyped-def]
    """Each town's and ZIP code's county, by name, for a state file's `county` column.

    A town's is its parent. A ZIP code has none, because ZIP areas cross county lines:
    it is given the county holding the largest share of it (the crosswalk's weight),
    the county the site names on the ZIP's own page.
    """
    towns = engine_conn.execute(
        text("""
            SELECT r.region_id, c.name
            FROM regions r
            JOIN regions c ON c.region_id = r.parent_id AND c.level = 'county'
            WHERE r.level = 'municipality'
        """)
    )
    zips = engine_conn.execute(
        text("""
            SELECT DISTINCT ON (x.from_region_id) x.from_region_id AS region_id, c.name
            FROM region_crosswalk x
            JOIN regions z ON z.region_id = x.from_region_id AND z.level = 'zip'
            JOIN regions c ON c.region_id = x.to_region_id AND c.level = 'county'
            ORDER BY x.from_region_id, x.weight DESC
        """)
    )
    return {int(row.region_id): row.name for row in [*towns, *zips]}


def _state_names(engine_conn) -> dict[str, str]:  # type: ignore[no-untyped-def]
    return {
        row.state_code: row.name
        for row in engine_conn.execute(
            text("SELECT state_code, name FROM regions WHERE level = 'state' AND covered")
        )
    }


def write_state_files(
    root: Path,
    states: Sequence[str],
    state_names: Mapping[str, str],
    counties: Mapping[int, str],
    released: date,
) -> list[Artifact]:
    """One CSV per state, from the packets this publish has just written.

    Read back from disk rather than held from the render, so a state's few thousand
    packets are never all in memory at once beside every other artifact.
    """
    window = PUBLISHED_WINDOWS[0]
    by_state: dict[str, list[tuple[Packet, str | None]]] = {code: [] for code in states}
    for packet_file in sorted((root / "regions").glob(f"*/packet/{window}.json")):
        packet = Packet.model_validate_json(packet_file.read_bytes())
        region = packet.region
        if region.state_code in by_state and region.level in STATE_FILE_LEVELS:
            by_state[region.state_code].append((packet, counties.get(region.region_id)))
    artifacts = []
    for code, places in by_state.items():
        if not places:
            continue
        body = render_state_csv(
            code, state_names.get(code, code), released, places
        ).encode("utf-8")
        path = state_file_path(code)
        destination = root / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(body)
        artifacts.append(
            Artifact(
                path=path,
                source="state-files",
                bytes=len(body),
                sha256=hashlib.sha256(body).hexdigest(),
            )
        )
    return artifacts


PUBLISH_WORKERS = 8


def publish(root: Path) -> Result:
    """Render every enumerable endpoint under ``root``.

    A 404 is a skip, not a failure. Most regions have no explanation — only the 21
    counties `hip explain` was run for do — and asking for one is the cheapest way to
    find out. Any other non-200 raises, because it means an endpoint that should have
    answered did not, and publishing a tree with a silent hole in it is worse than
    failing the run.
    """
    # Before anything renders: a publish that cannot read the Daniel's Law removal list
    # would put withdrawn addresses back, so it stops here rather than an hour in (#296).
    removals_file = get_settings().removals_file
    require_removals(removals_file)
    # Nor if the list has lost an entry an earlier publish honoured (#359).
    removals = read_removals(removals_file)
    check_removals_not_shrunk(removals_file, removals)
    with get_engine().connect() as conn:
        region_ids = _regions_with_data(conn)
        keys = _ranking_keys(conn)
        geoids = _region_geoids(conn)
        series_only = _series_only_regions(conn)
        unlicensed = _unlicensed(conn)
        counties = _place_counties(conn)
        state_names = _state_names(conn)

    if unlicensed:
        raise RuntimeError(
            f"{len(unlicensed)} metric(s) or source(s) have no kind or licence recorded "
            f"({', '.join(unlicensed[:5])}{', …' if len(unlicensed) > 5 else ''}). "
            f"Run `hip sync-registry` first (Milestone 31)."
        )
    _check_region_identity(root, geoids)

    result = Result(root=root, region_geoids=geoids)
    scope = load_geography()
    # Imported here, not at the top: every `hip` command loads this module, and
    # Starlette's TestClient warns on import that it wants `httpx2`. Only publishing
    # uses it, so only publishing sees the warning, and it is silenced (TODO, M0).
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore", message="Using `httpx` with `starlette.testclient`"
        )
        from fastapi.testclient import TestClient
    with TestClient(app) as client:

        def render(planned: tuple[str, str]) -> tuple[str, str, bytes | None]:
            api_path, out_path = planned
            response = client.get(api_path)
            if response.status_code == 404:
                return api_path, out_path, None
            if response.status_code != 200:
                raise RuntimeError(
                    f"{api_path} returned {response.status_code}; refusing to publish "
                    f"a tree with a hole in it"
                )
            write_response(root, api_path, out_path, response.content)
            return api_path, out_path, response.content

        # Several requests at once: each is a few database queries, and one at a time
        # left the machine 70% idle for ten minutes (measured 2026-10-07). The bytes are
        # the API's either way, and `map` returns in plan order, so the manifest is the
        # same as a serial run's. An error in any request is raised here, at its turn.
        with ThreadPoolExecutor(max_workers=PUBLISH_WORKERS) as pool:
            for api_path, out_path, payload in pool.map(
                render,
                _plan(
                    region_ids,
                    keys,
                    geoids,
                    states=scope.states,
                    legacy_geo_state=scope.legacy_geo_state,
                    series_only=series_only,
                ),
            ):
                if payload is None:
                    result.skipped.append(api_path)
                    continue
                result.artifacts.append(
                    Artifact(
                        path=out_path,
                        source=api_path,
                        bytes=len(payload),
                        sha256=hashlib.sha256(payload).hexdigest(),
                    )
                )

    # Each state's whole file (Milestone 64), from the packets just written.
    result.artifacts += write_state_files(
        root, scope.states, state_names, counties, datetime.now(UTC).date()
    )

    # The property-tax lookup's files (Milestone 37): one per town, rendered from the
    # landed parcels rather than through the API, which has no parcel endpoint and
    # should not — 3 million rows are a download, not a query (ARCHITECTURE #289).
    settings = get_settings()
    discovery = read_discovery(settings.raw_dir, "nj_modiv")
    if discovery is not None and discovery.newest.isdigit():
        for parcel_file in export_parcels(
            root,
            parquet_dir=settings.parquet_dir,
            engine=get_engine(),
            tax_year=int(discovery.newest),
            # Daniel's Law withdrawals (Milestone 38): left out of the town files and
            # the street index alike.
            removals=removals,
        ):
            result.artifacts.append(
                Artifact(
                    path=parcel_file.path,
                    source="parcels",
                    bytes=parcel_file.bytes,
                    sha256=parcel_file.sha256,
                )
            )

    built = _write_manifest(result)
    # What this build honoured, so the next publish can tell if the list shrinks and a
    # rollback can tell whether restoring it would bring an address back (#359).
    record_removals(removals_file, removals, built)
    return result


def _write_manifest(result: Result) -> str:
    """Record what was published, with hashes, and what deliberately was not.

    Hashes are for verification and drift detection, not for cache-busting: the artifact
    URLs stay clean, because the point of the tree is that `/regions/11/packet/5y.json`
    is reachable at the path its endpoint implies. A content-addressed URL would defeat
    that.
    """
    built = datetime.now(UTC).isoformat(timespec="seconds")
    manifest = {
        "generated_at": built,
        "windows": list(PUBLISHED_WINDOWS),
        "artifact_count": len(result.artifacts),
        "total_bytes": result.total_bytes,
        "unpublishable": UNPUBLISHABLE,
        # region_id -> geoid. Published URLs key on the surrogate id, so this is what
        # lets the next publish prove the ids still mean the same places.
        "regions": result.region_geoids,
        "skipped_404": sorted(result.skipped),
        "artifacts": [
            {"path": a.path, "source": a.source, "bytes": a.bytes, "sha256": a.sha256}
            for a in result.artifacts
        ],
    }
    (result.root / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return built
