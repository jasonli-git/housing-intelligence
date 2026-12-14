"""``hip`` command line entry point.

One command per pipeline stage, in the order they run (see the Pipeline section of
ARCHITECTURE.md). Every write path to the warehouse is here and nowhere else — the API
never triggers a stage (ARCHITECTURE #6).

All eight stages are implemented as of Milestone 6. Until then each unimplemented stage
exited non-zero naming the milestone that would deliver it, so a stub could never be
mistaken for a successful run; `_STAGE_MILESTONE` is the now-empty record of that, and
a test fails if it and the command list disagree.
"""

from __future__ import annotations

import json
import logging
import shutil
import subprocess
import sys
from collections.abc import Sequence
from datetime import date, timedelta
from pathlib import Path
from typing import Annotated

import duckdb
import typer
from sqlalchemy import text
from sqlalchemy.orm import Session

from hip import __version__, archive, datacommons, refresh
from hip.addresses import parse as parse_address
from hip.analytics.compute import rebuild
from hip.analytics.persistence import rebuild_persistence
from hip.analytics.relationships import rebuild_relationships
from hip.analytics.similar import rebuild_similar
from hip.completeness import run as run_completeness
from hip.config import (
    ConfigError,
    check_config,
    get_settings,
    load_env_file,
    load_geography,
    load_metrics,
    load_sources,
)
from hip.duck import connect as duckdb_connect
from hip.duck import duckdb_session
from hip.eval_cli import app as eval_app
from hip.eval_cli import explain_command
from hip.geography.backdrop import load_backdrop
from hip.geography.crosswalk import apply_hud_weights, build_crosswalk
from hip.geography.matching import build_observations
from hip.geography.regions import build_regions
from hip.landing.footprints import land_footprints
from hip.landing.gtfs import land_gtfs
from hip.landing.osm import land_osm
from hip.landing.raster import land_raster
from hip.landing.shapefile import land_shapefile
from hip.landing.tabular import (
    land_csv,
    land_fixed_width,
    land_json,
    land_ndjson,
    land_parquet,
    land_pdf,
    land_xls,
    land_xlsx,
    land_xlsx_records,
    needs_landing,
    parquet_path,
)
from hip.packets import (
    SCHEMA_PATH,
    Packet,
    PacketUnavailable,
    build_packet,
    regions_for_level,
    render_markdown,
    schema_text,
)
from hip.parcels import find_by_address as find_parcels_by_address
from hip.publish import publish as run_publish
from hip.refresh import AcquireReport
from hip.removals import Removal, RemovalListShrank, RemovalListUnavailable
from hip.removals import read as read_removals
from hip.removals import write as write_removals
from hip.rollback import RollbackRefused
from hip.rollback import plan as rollback_plan
from hip.rollback import run as run_rollback
from hip.sources.base import (
    Discovery,
    Release,
    SourceAdapter,
    SourceError,
    local,
    redact,
    scoped_layer,
)
from hip.sources.registry import (
    IMPLEMENTED,
    METRIC_SOURCES,
    SOURCE_CLASSES,
    UnknownSourceError,
    build_adapter,
    uncovered,
)
from hip.sources.tiger import TigerAdapter, shapefile_member
from hip.transform.dbt_runner import (
    CROSSWALK_MODEL,
    KEYED_MODELS,
    STAGING_SCHEMA,
    ZILLOW_MODELS,
    DbtError,
    run_dbt,
)
from hip.validate.gate import run_checks, write_report
from hip.warehouse.community import load_community
from hip.warehouse.db import get_engine
from hip.warehouse.discoveries import load_discoveries
from hip.warehouse.footprint import as_dict, human_bytes, measure
from hip.warehouse.housing_pressure import load_housing_pressure
from hip.warehouse.infrastructure import load_infrastructure
from hip.warehouse.load import (
    ReleaseAttributionError,
    ReleaseProvenance,
    SourceRecord,
    load_affordable_housing,
    load_facts,
    load_income_limits,
    load_migration_flows,
    load_region_identifiers,
    load_story_points,
    load_water_systems,
    load_work_destinations,
    metric_records,
    source_record,
    sync_registry,
)
from hip.warehouse.load import load_geography as load_warehouse_geography

logger = logging.getLogger(__name__)

app = typer.Typer(
    name="hip",
    help="Housing Intelligence Platform — public housing data to curated warehouse.",
    no_args_is_help=True,
    add_completion=False,
)

# `hip eval ...` lives in its own module because it is the only part of the platform
# with optional dependencies (`mlx`, `eval`). Its commands import those lazily, so a
# checkout without them still runs every pipeline stage.
app.add_typer(eval_app, name="eval")

# Stages still to be implemented, and the milestone that delivers each. Implemented
# stages are removed from this map, so it doubles as the list of remaining work — empty
# since Milestone 6, when `pack` landed and the pipeline became complete.
_STAGE_MILESTONE: dict[str, int] = {}


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(__version__)
        raise typer.Exit()


@app.callback()
def main(
    version: Annotated[
        bool,
        typer.Option(
            "--version", callback=_version_callback, is_eager=True, help="Show version."
        ),
    ] = False,
) -> None:
    """Housing Intelligence Platform CLI."""
    # Put `.env` into the environment before anything reads a key. Source adapters and
    # the judge resolve credentials with `os.environ.get()`, and pydantic-settings only
    # exports its own `HIP_`-prefixed fields — so without this, keys placed in `.env`
    # exactly as `.env.example` instructs were invisible to every consumer of them.
    load_env_file()
    # Adapters report long-running progress through `logging` rather than printing,
    # because a source module writing to stdout would couple the pipeline to a
    # particular front end. Without a handler the NJ parcel fetch is silent for half
    # an hour, so the entry point installs one.
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    # httpx logs every request at INFO. For a source that issues 1,741 of them that is
    # 1,741 lines of URL between us and the progress we actually wanted.
    logging.getLogger("httpx").setLevel(logging.WARNING)


@app.command("check-config")
def check_config_command() -> None:
    """Validate config/*.yml and cross-check them against each other."""
    try:
        sources = load_sources()
        metrics = load_metrics()
        geography = load_geography()
        problems = check_config()
    except ConfigError as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    typer.echo(
        f"{len(sources)} sources, {len(metrics)} metrics, "
        f"states={','.join(geography.states)}, "
        f"levels={','.join(geography.levels)}"
    )
    partial = {
        name: missing
        for name in IMPLEMENTED
        if (missing := uncovered(SOURCE_CLASSES[name], geography))
    }
    if partial:
        states = sorted({s for missing in partial.values() for s in missing})
        typer.echo(
            f"{len(partial)} of {len(IMPLEMENTED)} sources do not cover "
            f"{', '.join(states)}: {', '.join(sorted(partial))}"
        )
    # A source's declared coverage (what the freshness page tells readers, Milestone 70)
    # may not claim a state its adapter does not fetch.
    claims = {"nj_pa": {"NJ", "PA"}, "nj": {"NJ"}, "pa": {"PA"}, "national": set()}
    problems = [
        *problems,
        *(
            f"{name}: coverage {sources[name].coverage!r} claims "
            f"{', '.join(sorted(claims[sources[name].coverage] & set(missing)))}, "
            "which its adapter does not fetch"
            for name, missing in sorted(partial.items())
            if name in sources and claims[sources[name].coverage] & set(missing)
        ),
    ]
    if problems:
        typer.secho(f"{len(problems)} problem(s):", fg=typer.colors.YELLOW, err=True)
        for problem in problems:
            typer.secho(f"  - {problem}", fg=typer.colors.YELLOW, err=True)
        raise typer.Exit(code=1)
    typer.secho("config OK", fg=typer.colors.GREEN)


@app.command()
def footprint(
    as_json: Annotated[
        bool, typer.Option("--json", help="Emit JSON instead of a table.")
    ] = False,
) -> None:
    """Report bytes per storage tier and rows per state.

    An inspection command, not a pipeline stage: it reads and reports, and `make
    pipeline` does not call it. The question it answers is what one state costs, which
    is what Milestone 14 multiplies.
    """
    settings = get_settings()
    result = measure(settings)

    if as_json:
        typer.echo(json.dumps(as_dict(result), indent=2))
        return

    for tier in result.tiers:
        note = "" if tier.exists else "  (absent)"
        typer.echo(f"{tier.name:<12} {human_bytes(tier.bytes):>10}{note}")
    typer.echo(f"{'filesystem':<12} {human_bytes(result.filesystem_bytes):>10}")

    if result.database_error:
        # Not an error exit: the filesystem answer is the larger half and is complete.
        typer.secho(
            f"postgres     unavailable ({result.database_error}) — "
            f"start it with `make db-up` for the database half",
            fg=typer.colors.YELLOW,
            err=True,
        )
    else:
        typer.echo(f"{'postgres':<12} {human_bytes(result.database_bytes or 0):>10}")
        typer.echo()
        for table in result.tables:
            rows = "?" if table.rows is None else f"{table.rows:,}"
            typer.echo(
                f"  {table.name:<28} {human_bytes(table.bytes):>10} "
                f"{rows:>12} rows (est.)"
            )
        typer.echo()
        for state in result.states:
            typer.echo(
                f"  {state.state_code:<4} {state.regions:>8,} regions "
                f"{state.observations:>12,} observations"
            )

    typer.secho(f"{human_bytes(result.total_bytes)} total", fg=typer.colors.GREEN)


@app.command()
def completeness(
    write: Annotated[
        bool,
        typer.Option(
            "--write", help="Save to reports/completeness/<date>.md instead of printing."
        ),
    ] = False,
) -> None:
    """Run the completeness standing check: six dimensions, measured the same way.

    An inspection command like `footprint`, run at every milestone's close (ROADMAP.md,
    "The completeness standing check"). Each saved run is kept, so the next can be
    compared with it.
    """
    settings = get_settings()
    with Session(get_engine()) as session:
        sources = load_sources(settings.config_dir)
        report = run_completeness(session, sources, date.today())
    if not write:
        typer.echo(report, nl=False)
        return
    # Never over a run already kept: two milestones can close on one day, and each run
    # is a record the next is compared with.
    folder = settings.reports_dir / "completeness"
    path = folder / f"{date.today().isoformat()}.md"
    n = 2
    while path.exists():
        path = folder / f"{date.today().isoformat()}-{n}.md"
        n += 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(report)
    typer.secho(f"wrote {path}", fg=typer.colors.GREEN)


@app.command("publish")
def publish_command(
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Output directory; defaults to <data_dir>/publish."),
    ] = None,
) -> None:
    """Render the enumerable API surface to static files.

    Not a pipeline stage: `make pipeline` builds the warehouse, this reads it. Run it
    after the pipeline, when the numbers are the ones you mean to publish.
    """
    settings = get_settings()
    root = out or settings.data_dir / "publish"
    root.mkdir(parents=True, exist_ok=True)

    try:
        result = run_publish(root)
    except (RemovalListUnavailable, RemovalListShrank) as error:
        typer.secho(f"Not published: {error}", fg=typer.colors.RED)
        raise typer.Exit(1) from error

    typer.echo(f"{len(result.artifacts):>7,} artifacts")
    typer.echo(f"{human_bytes(result.total_bytes):>7} on disk")
    if result.skipped:
        # Overwhelmingly explanations: only the 21 counties have one.
        typer.echo(f"{len(result.skipped):>7,} skipped (404, mostly explanations)")
    typer.secho(f"published to {root}", fg=typer.colors.GREEN)


@app.command("rollback")
def rollback_command(
    remote: Annotated[str, typer.Option(help="The rclone remote for R2.")] = "r2",
    bucket: Annotated[str, typer.Option(help="The live artifact bucket.")] = (
        "housing-artifacts"
    ),
    backup: Annotated[str, typer.Option(help="The private backup bucket.")] = (
        "housing-artifacts-previous"
    ),
    yes: Annotated[
        bool,
        typer.Option("--yes", help="Restore, rather than only say what would happen."),
    ] = False,
) -> None:
    """Restore the published data to the build before the last deploy (#359).

    Refuses if the Daniel's Law removal list has changed since that build. Restores the
    R2 half only; the pages are rolled back with `wrangler rollback`, as it prints.
    """
    settings = get_settings()
    try:
        planned = rollback_plan(remote, bucket, backup, settings.removals_file)
    except (RollbackRefused, RemovalListUnavailable) as error:
        typer.secho(f"Not rolled back: {error}", fg=typer.colors.RED)
        raise typer.Exit(1) from error
    typer.echo(
        f"restores build {planned.built}: {planned.restore:,} files back from {backup}"
    )
    typer.echo(f"and deletes {len(planned.delete):,} files the last deploy added")
    if not yes:
        typer.echo("Nothing changed. Run again with --yes to restore.")
        return
    run_rollback(remote, bucket, backup, planned)
    typer.secho(f"data restored to build {planned.built}", fg=typer.colors.GREEN)
    typer.echo(
        "Now roll the pages back to match: `wrangler rollback` from the repository root "
        "(or Cloudflare dashboard → Workers & Pages → housing-site → Deployments), "
        f"choosing the version before the last one (built around {planned.built}). "
        "Then `make check-live` against a dist/ of that build, or spot-check the site."
    )


@app.command("remove-address")
def remove_address_command(
    address: Annotated[str, typer.Argument(help='The address, e.g. "12 Elm Ct".')],
    town: Annotated[str, typer.Option("--town", help="The municipality: Montgomery.")],
    county: Annotated[
        str | None, typer.Option("--county", help="Its county, where a name repeats.")
    ] = None,
    received: Annotated[
        str | None,
        typer.Option("--received", help="When the notice arrived, YYYY-MM-DD; today."),
    ] = None,
) -> None:
    """Withdraw an address from the property-tax lookup under Daniel's Law.

    Adds every parcel at the address to the removal list in iCloud Drive. The address
    leaves the live site at the next `make publish deploy`, which must follow within ten
    business days of the notice (ARCHITECTURE #295, #296).
    """
    settings = get_settings()
    engine = get_engine()
    with engine.connect() as conn:
        towns = conn.execute(
            text(
                """
                SELECT m.geoid, m.name, c.name
                FROM regions m JOIN regions c ON c.region_id = m.parent_id
                WHERE m.level = 'municipality' AND lower(m.name) = lower(:town)
                  AND (CAST(:county AS text) IS NULL
                       OR lower(c.name) IN (lower(:county), lower(:county) || ' county'))
                """
            ),
            {"town": town, "county": county},
        ).all()
    if len(towns) != 1:
        found = ", ".join(f"{name}, {c}" for _, name, c in towns) or "none"
        typer.secho(
            f"{len(towns)} towns match {town!r} ({found}); name one, with --county.",
            fg=typer.colors.RED,
        )
        raise typer.Exit(1)
    geoid, name, county_name = towns[0]
    parcels = find_parcels_by_address(settings.parquet_dir, engine, geoid, address)
    if not parcels:
        typer.secho(f"No parcel at {address!r} in {name}, {county_name}.", fg="red")
        raise typer.Exit(1)
    day = date.fromisoformat(received) if received else date.today()
    parsed = parse_address(address)
    try:
        existing = read_removals(settings.removals_file)
    except RemovalListUnavailable as error:
        typer.secho(f"Not recorded: {error}", fg=typer.colors.RED)
        raise typer.Exit(1) from error
    added = [
        Removal(
            geoid=geoid,
            block=block,
            lot=lot,
            qualifier=qualifier,
            number=parsed.number,
            street=parsed.street,
            received=day.isoformat(),
        )
        for block, lot, qualifier, _ in parcels
    ]
    new = [r for r in added if r not in existing]
    write_removals(settings.removals_file, existing + new)
    for block, lot, qualifier, spelled in parcels:
        unit = f", {qualifier}" if qualifier else ""
        typer.echo(f"withdrawn  {spelled} · block {block}, lot {lot}{unit} · {name}")
    deadline = day
    business = 0
    while business < 10:
        deadline += timedelta(days=1)
        if deadline.weekday() < 5:
            business += 1
    typer.secho(
        f"Run `make publish deploy` by {deadline.isoformat()}, ten business days after "
        f"{day.isoformat()} (weekends counted out; check for state holidays).",
        fg=typer.colors.YELLOW,
    )


def _cached_releases(
    adapter: SourceAdapter, raw_dir: Path, vintage: str | None
) -> list[Release]:
    """A source's releases as acquisition left them, or none if it has none.

    Provenance is rebuilt from the cache rather than re-fetched, for the same two
    reasons `land` is: the release set stays pinned for the whole run, and a source that
    could not be acquired does not take the load down with it. A source with nothing
    cached contributes no provenance rows, which is correct — it contributed no facts.
    """
    try:
        return _cached(adapter, raw_dir, vintage)
    except (SourceError, OSError) as exc:
        logger.warning("%s: no cached releases (%s)", adapter.source_id, redact(str(exc)))
        return []


def _cached(adapter: SourceAdapter, raw_dir: Path, vintage: str | None) -> list[Release]:
    """Every release of a source already on disk, for `land` and `load` alike.

    A hand-in source (`manual`) is read file by file: its files arrive a state at a
    time, so a second state's not handed in yet (Pennsylvania's FCC location files,
    Milestone 63) is warned about and the first state's still land and load. Any other
    source stays all or nothing, raising on the first ref missing from the cache.
    """
    if not adapter.manual:
        return list(adapter.fetch_all(raw_dir=raw_dir, vintage=vintage, cached_only=True))
    found: list[Release] = []
    missing: list[str] = []
    for ref in adapter.refs(vintage):
        try:
            release = adapter.fetch(ref, raw_dir=raw_dir, cached_only=True)
        except (SourceError, OSError):
            missing.append(ref.key)
            continue
        found.append(release)
        found += [
            adapter.fetch(child, raw_dir=raw_dir, cached_only=True)
            for child in adapter.child_refs(release, vintage)
        ]
    if not found:
        names = ", ".join(missing)
        raise SourceError(f"{adapter.source_id}: nothing handed in ({names})")
    if missing:
        logger.warning(
            "%s: not handed in yet, skipped: %s", adapter.source_id, ", ".join(missing)
        )
    return found


def _adapters(source: str | None) -> list[SourceAdapter]:
    """Resolve --source to adapters, defaulting to everything implemented."""
    scope = load_geography()
    raw_dir = get_settings().raw_dir
    names = [source] if source else list(IMPLEMENTED)
    adapters: list[SourceAdapter] = []
    for name in names:
        try:
            adapters.append(build_adapter(name, scope, raw_dir=raw_dir))
        except UnknownSourceError as exc:
            typer.secho(str(exc), fg=typer.colors.YELLOW, err=True)
            raise typer.Exit(code=1) from exc
        except ConfigError as exc:
            # BLS and HUD list their counties from the loaded spine, which a new
            # database does not have yet: on an all-sources run, skip them by name and
            # acquire the rest, so the first run can build the spine (2026-10-21).
            if source:
                typer.secho(f"{name}: {exc}", fg=typer.colors.RED, err=True)
                raise typer.Exit(code=1) from exc
            typer.secho(f"{name:<14} skipped: {exc}", fg=typer.colors.YELLOW, err=True)
    # A source declared as one state's runs that state's logic only; a scoped state it
    # does not cover is named, never given it (ARCHITECTURE #406).
    for adapter in adapters:
        if missing := uncovered(adapter, scope):
            typer.secho(
                f"{adapter.source_id:<14} covers {', '.join(adapter.states or ())} only; "
                f"not covered for {', '.join(missing)}",
                fg=typer.colors.YELLOW,
                err=True,
            )
    return adapters


def _echo_discovery(discovery: Discovery) -> None:
    """One line per source that was asked for a newer release."""
    if discovery.outcome == "unreachable":
        typer.secho(
            f"{discovery.source_id:<14} {'newest':<18} unreachable  could not ask; "
            f"keeping {discovery.newest}",
            fg=typer.colors.YELLOW,
            err=True,
        )
        return
    line = f"{discovery.source_id:<14} {'newest':<18} {discovery.newest}"
    if discovery.pending:
        when = (
            f"from {discovery.pending_from.isoformat()}"
            if discovery.pending_from
            else f"until {discovery.pending_reason}"
        )
        line += f"; {discovery.pending} waits {when}"
    typer.echo(line)


@app.command()
def acquire(
    source: Annotated[
        str | None, typer.Option("--source", "-s", help="Source id; default all.")
    ] = None,
    vintage: Annotated[
        str | None, typer.Option("--vintage", help="Source vintage; defaults per source.")
    ] = None,
    force: Annotated[
        bool, typer.Option("--force", help="Re-download even if cached.")
    ] = False,
) -> None:
    """Download source releases to data/raw/, content-addressed and immutable.

    One publisher's bad day no longer ends the run: a ref that fails is reported and the
    rest continue, and the command exits 1 if anything failed. Before this a single
    `SourceError` propagated out of `fetch_all` and took every remaining source with it,
    which is what a HUD 429 did to a full run on 2026-09-06.
    """
    settings = get_settings()
    report = AcquireReport()
    for adapter, outcome in refresh.acquire(
        _adapters(source), raw_dir=settings.raw_dir, vintage=vintage, force=force
    ):
        if isinstance(outcome, Discovery):
            report.discoveries.append(outcome)
            _echo_discovery(outcome)
            continue
        if isinstance(outcome, refresh.RefFailure):
            report.failures.append(outcome)
            typer.secho(
                f"{outcome.source_id:<14} {outcome.key:<18} failed     {outcome.error}",
                fg=typer.colors.YELLOW,
                err=True,
            )
            continue
        release = outcome
        report.releases.append(release)
        if not release.from_cache:
            origin = "downloaded"
        elif release.revalidation == "confirmed":
            # Asked, and told nothing changed. Kept distinct from a cache hit nobody
            # checked, because only one of the two is evidence the platform is current.
            origin = "unchanged"
        elif release.revalidation == "unreachable":
            origin = "unreachable"
        else:
            origin = "cached"
        typer.echo(
            f"{adapter.source_id:<14} {release.ref.key:<18} {origin:<10} "
            f"{release.size_bytes / 1e6:>8.1f} MB  {release.sha256[:12]}"
        )

    typer.echo(
        f"{len(report.revalidated):>4} unchanged   {len(report.fetched):>4} fetched   "
        f"{len(report.unchecked):>4} not checked   "
        f"{len(report.unreachable) + len(report.undiscovered):>4} unreachable"
    )
    typer.secho(f"{report.total_bytes / 1e6:.1f} MB in data/raw/", fg=typer.colors.GREEN)
    _push_archive(settings.raw_dir)
    if report.failures:
        typer.secho(
            f"{len(report.failures)} ref(s) failed; the rest completed",
            fg=typer.colors.RED,
            err=True,
        )
        raise typer.Exit(code=1)


@app.command(name="prune-raw")
def prune_raw(
    apply: Annotated[
        bool,
        typer.Option("--apply", help="Actually delete. Shows what it would do first."),
    ] = False,
) -> None:
    """Remove raw releases nothing points at any more.

    Shows what it would delete and stops, unless `--apply` is given: this removes files
    the platform cannot re-derive, and a content-addressed tier is only safe to prune
    against a list of what is still referenced.

    Keeps whatever each source index currently points at, and **every release a fact
    cites** — a warehouse row names the release its value came from, and deleting that
    file would leave a published figure whose provenance points at nothing.
    """
    settings = get_settings()
    with Session(get_engine()) as session:
        cited = {
            row[0]
            for row in session.execute(
                text(
                    # Both sides of a revision, not only current observations. A
                    # revision names the release a figure moved *from*, and that
                    # release is by definition no longer cited by any observation —
                    # so citing observations alone offered four Zillow files totalling
                    # 232MB for deletion while `fact_revision` still pointed at them.
                    "SELECT DISTINCT sr.file_sha256 FROM source_releases sr "
                    "WHERE EXISTS (SELECT 1 FROM fact_metric_observation f "
                    "              WHERE f.release_id = sr.release_id) "
                    "   OR EXISTS (SELECT 1 FROM fact_revision r "
                    "              WHERE r.old_release_id = sr.release_id "
                    "                 OR r.new_release_id = sr.release_id) "
                    "   OR EXISTS (SELECT 1 FROM affordable_housing_records a "
                    "              WHERE a.release_id = sr.release_id) "
                    "   OR EXISTS (SELECT 1 FROM community_records c "
                    "              WHERE c.release_id = sr.release_id) "
                    "   OR EXISTS (SELECT 1 FROM infrastructure_records i "
                    "              WHERE i.release_id = sr.release_id) "
                    "   OR EXISTS (SELECT 1 FROM water_systems w "
                    "              WHERE w.release_id = sr.release_id) "
                    "   OR EXISTS (SELECT 1 FROM work_destinations d "
                    "              WHERE d.release_id = sr.release_id) "
                    "   OR EXISTS (SELECT 1 FROM migration_flows f "
                    "              WHERE f.release_id = sr.release_id) "
                    "   OR EXISTS (SELECT 1 FROM story_points p "
                    "              WHERE p.release_id = sr.release_id)"
                )
            ).all()
            if row[0]
        }
    typer.echo(
        f"{len(cited):,} release(s) cited by facts or inventory records — never removed"
    )

    found = refresh.superseded_releases(settings.raw_dir, cited)
    if not found:
        typer.secho(
            "nothing superseded; data/raw/ holds only what is referenced",
            fg=typer.colors.GREEN,
        )
        return

    by_source: dict[str, list[refresh.Superseded]] = {}
    for item in found:
        by_source.setdefault(item.source_id, []).append(item)
    for source_id, items in sorted(by_source.items()):
        size = sum(i.size_bytes for i in items)
        typer.echo(f"  {source_id:<16}{len(items):>3} dir(s)  {size / 1e6:>9,.1f} MB")
    total = sum(i.size_bytes for i in found)

    if not apply:
        typer.secho(
            f"would remove {len(found)} director(ies), {total / 1e6:,.1f} MB — "
            f"re-run with --apply",
            fg=typer.colors.YELLOW,
        )
        return

    for item in found:
        shutil.rmtree(item.path)
    typer.secho(
        f"removed {len(found)} director(ies), {total / 1e6:,.1f} MB",
        fg=typer.colors.GREEN,
    )


def _push_archive(raw_dir: Path) -> None:
    """Copy what acquisition just wrote up to the archive, when one is configured.

    A failure warns rather than failing the run: the files are still on the Mac, the
    next push sends them, and `hip archive trim` removes nothing the bucket does not
    already hold, so a push that did not happen can never cost a file.
    """
    store = archive.configured()
    if store is None:
        return
    try:
        considered = store.push(raw_dir)
    except archive.ArchiveError as exc:
        typer.secho(
            f"archive: push to {store.remote} failed; the next run retries ({exc})",
            fg=typer.colors.YELLOW,
            err=True,
        )
        return
    typer.echo(f"archive: {considered:,} file(s) in step with {store.remote}")


def _reads_file(
    adapter: SourceAdapter, release: Release, parquet_dir: Path, overwrite: bool
) -> bool:
    """Whether landing `release` will read its file, which `hip archive trim` may have
    left only in the bucket. The landing functions' own skip tests, asked first, so a
    release already in Parquet is never fetched back just to be skipped (Milestone 56).
    """
    if release.path.exists():
        return False
    out = parquet_path(release, parquet_dir)
    if adapter.landing_format == "shapefile":
        return overwrite or not out.exists()
    return needs_landing(release, out, overwrite)


archive_app = typer.Typer(
    help="The raw archive's copy in object storage (HIP_ARCHIVE_REMOTE).",
    no_args_is_help=True,
)
app.add_typer(archive_app, name="archive")


def _archive_or_exit() -> archive.Archive:
    store = archive.configured()
    if store is None:
        typer.secho(
            "HIP_ARCHIVE_REMOTE is not set, so data/raw/ is the whole archive. Set it to "
            "an rclone remote and bucket, e.g. r2-raw:housing-raw.",
            fg=typer.colors.RED,
            err=True,
        )
        raise typer.Exit(code=1)
    return store


@archive_app.command(name="push")
def archive_push() -> None:
    """Copy every raw file the bucket lacks up to it. Never deletes from the bucket."""
    store = _archive_or_exit()
    considered = store.push(get_settings().raw_dir)
    typer.secho(
        f"{considered:,} file(s) in step with {store.remote}", fg=typer.colors.GREEN
    )


@archive_app.command(name="pull")
def archive_pull() -> None:
    """Copy every manifest and index down, and no release file: a new Mac's first step.

    Each stage then restores the release files it reads, as it reads them.
    """
    store = _archive_or_exit()
    store.pull_index(get_settings().raw_dir)
    typer.secho("manifests and indexes copied down", fg=typer.colors.GREEN)


@archive_app.command(name="status")
def archive_status() -> None:
    """How much of data/raw/ the bucket holds, and what is local only."""
    store = _archive_or_exit()
    raw_dir = get_settings().raw_dir
    held = store.listing()
    local = archive.archive_files(raw_dir)
    missing = [k for k in local if held.get(k) != (raw_dir / k).stat().st_size]
    typer.echo(
        f"{len(held):,} file(s), {sum(held.values()) / 1e9:,.2f} GB in {store.remote}"
    )
    typer.echo(f"{len(local):,} file(s) on this Mac")
    if missing:
        typer.secho(
            f"{len(missing):,} not yet in the bucket — run `hip archive push`",
            fg=typer.colors.YELLOW,
        )
    else:
        typer.secho("every local file is in the bucket", fg=typer.colors.GREEN)


@archive_app.command(name="trim")
def archive_trim(
    apply: Annotated[
        bool,
        typer.Option("--apply", help="Actually delete. Shows what it would do first."),
    ] = False,
) -> None:
    """Remove local release files the bucket holds that no stage will read again.

    Superseded releases, and current ones already landed in Parquet. Manifests and
    indexes always stay; a stage that reads a trimmed file restores it from the bucket
    and checks its hash first. Unlike `hip prune-raw`, nothing is lost:
    each file removed here is checked to be in the bucket, at its size, first.
    """
    store = _archive_or_exit()
    raw_dir = get_settings().raw_dir
    found = archive.trimmable(
        raw_dir, store.listing(), parquet_dir=get_settings().parquet_dir
    )
    total = sum(t.size_bytes for t in found)
    if not found:
        typer.secho("nothing to trim", fg=typer.colors.GREEN)
        return
    if not apply:
        typer.secho(
            f"would remove {len(found):,} file(s), {total / 1e9:,.2f} GB, all held in "
            f"{store.remote} — re-run with --apply",
            fg=typer.colors.YELLOW,
        )
        return
    for item in found:
        item.path.unlink()
    typer.secho(
        f"removed {len(found):,} file(s), {total / 1e9:,.2f} GB from this Mac",
        fg=typer.colors.GREEN,
    )


@app.command(name="refresh")
def refresh_command(
    source: Annotated[
        str | None, typer.Option("--source", "-s", help="Source id; default all.")
    ] = None,
    force: Annotated[
        bool,
        typer.Option("--force", help="Re-download and rebuild even if nothing moved."),
    ] = False,
) -> None:
    """Acquire every source and rebuild the warehouse, for a scheduler to run.

    Exits 0 when everything is current, 3 when the pipeline completed with some source
    unreachable, and 1 when the pipeline itself failed — the same three-way split
    `hip explain` uses, because the answer a cron job needs is not pass/fail. Fifteen
    sources moving while one publisher is down is a successful refresh whose numbers
    should still deploy (ARCHITECTURE #102).

    **Stops early when nothing moved**, which is the common case and the point: if no
    publisher has anything new, rebuilding the warehouse and re-rendering 13,659 pages
    produces byte-identical output at the cost of several minutes. A run that only
    revalidates costs sixteen conditional requests.
    """
    settings = get_settings()
    adapters = _adapters(source)

    report = AcquireReport()
    for _, outcome in refresh.acquire(adapters, raw_dir=settings.raw_dir, force=force):
        report.add(outcome)
        if isinstance(outcome, refresh.RefFailure):
            typer.secho(
                f"  failed   {outcome.source_id}/{outcome.key}: {outcome.error}",
                fg=typer.colors.YELLOW,
                err=True,
            )
        elif isinstance(outcome, Discovery):
            _echo_discovery(outcome)

    typer.echo(
        f"{len(report.fetched):>4} fetched   {len(report.revalidated):>4} unchanged   "
        f"{len(report.unchecked):>4} not checked   "
        f"{len(report.unreachable) + len(report.undiscovered):>4} unreachable   "
        f"{len(report.failures):>4} failed"
    )
    _push_archive(settings.raw_dir)

    # What is on disk now, against what the warehouse was last built from. Not "did we
    # transfer bytes": a source with no validator is re-fetched on age alone and usually
    # returns identical content, and a run whose pipeline failed leaves the raw index
    # updated and the state file untouched — so this is also what stops a failed run
    # from reporting a clean skip on its next attempt.
    state = refresh.RefreshState.read(settings.raw_dir)
    changed = state.changed(report.shas)

    if not changed and not force:
        # The figures stand, but what this run learned about each publisher does not:
        # a source out of reach this week, or back, or a release now waiting. `hip load`
        # is what records that, and it is skipped here, so the discoveries go in on
        # their own — a few rows, not a pipeline — and the freshness report stays true
        # of this week's checks (ARCHITECTURE #232).
        load_discoveries(get_engine(), settings.raw_dir, load_sources().keys())
        typer.secho(
            f"nothing changed since the last completed refresh "
            f"({state.completed_at or 'never'}); the warehouse already reflects it",
            fg=typer.colors.GREEN,
        )
        raise typer.Exit(
            code=refresh.exit_code(report, pipeline_ran=False, pipeline_ok=True)
        )

    typer.echo(f"{len(changed)} ref(s) differ from the last completed refresh")
    for name in refresh.STAGES:
        typer.secho(f"-- {name}", fg=typer.colors.BLUE)
        result = subprocess.run([sys.executable, "-m", "hip.cli", name], check=False)
        if result.returncode != 0:
            typer.secho(
                f"{name} failed ({result.returncode}); refresh stopped. The next run "
                f"will not skip: nothing has been recorded as processed.",
                fg=typer.colors.RED,
                err=True,
            )
            raise typer.Exit(
                code=refresh.exit_code(report, pipeline_ran=True, pipeline_ok=False)
            )

    # Only now. Every stage succeeded, so what is on disk is what the warehouse holds.
    state.write(settings.raw_dir, report.shas)

    code = refresh.exit_code(report, pipeline_ran=True, pipeline_ok=True)
    notes = []
    if report.failures:
        notes.append(f"{len(report.failures)} ref(s) failed")
    if report.unreachable:
        notes.append(f"{len(report.unreachable)} publisher(s) unreachable")
    typer.secho(
        f"refresh complete ({len(changed)} ref(s) changed)"
        + ("; " + ", ".join(notes) if notes else ""),
        fg=typer.colors.GREEN if code == 0 else typer.colors.YELLOW,
    )
    raise typer.Exit(code=code)


@app.command(name="refresh-mode")
def refresh_mode_command(
    mode: Annotated[
        str | None,
        typer.Argument(help='"ask" or "auto". Omit to print the current setting.'),
    ] = None,
) -> None:
    """Show or set whether a scheduled refresh may regenerate readings unasked.

    Reads and writes the one file `scripts/scheduled_refresh.py` gates on
    (`Settings.gate_dir`, under iCloud Drive by default) — the same file an iPhone
    Shortcut writes, so this command and a Shortcut's "Set Auto"/"Set Ask" button are
    two doors onto one setting rather than two that could disagree (Milestone 27).
    """
    settings = get_settings()
    if mode is None:
        typer.echo(refresh.RefreshGate.read(settings.gate_dir).mode)
        return
    if mode not in ("ask", "auto"):
        typer.secho(f'mode must be "ask" or "auto", not {mode!r}', fg=typer.colors.RED)
        raise typer.Exit(code=1)
    refresh.RefreshGate(mode=mode).write(settings.gate_dir)  # type: ignore[arg-type]
    typer.secho(f"refresh mode set to {mode}", fg=typer.colors.GREEN)


@app.command(name="regenerate-now")
def regenerate_now_command() -> None:
    """Ask for a reading regeneration outside the weekly schedule.

    Touches the same trigger file an iPhone Shortcut writes, so running this from the
    Mac has exactly the effect tapping the Shortcut does: the `launchd` agent watching
    it (`WatchPaths`) wakes immediately and runs `scripts/regenerate_now.py`
    (Milestone 27). This command only asks; it does not generate anything itself.
    """
    settings = get_settings()
    refresh.request_regenerate_now(settings.gate_dir)
    typer.secho(
        f"requested — {settings.gate_dir / refresh.TRIGGER_FILE}", fg=typer.colors.GREEN
    )


@app.command(name="backup")
def backup_command(
    keep: Annotated[int, typer.Option("--keep", help="Newest dumps to keep.")] = 8,
    monthly: Annotated[
        int, typer.Option("--monthly", help="Months to keep the first dump of.")
    ] = 12,
) -> None:
    """Dump the warehouse into iCloud Drive's backups folder: 8 weeks and 12 months.

    `Settings.gate_dir`/backups, beside the refresh's steering files (`hip.backup`).
    The weekly refresh runs this after each successful check; `make backup` runs it by
    hand. Exits 1 if the dump fails or cannot be read back, leaving older dumps alone.
    """
    from hip.backup import BACKUP_DIR, BackupError, backups, dump

    settings = get_settings()
    target = settings.gate_dir / BACKUP_DIR
    try:
        written = dump(target, settings.database_url, keep=keep, monthly=monthly)
    except BackupError as exc:
        typer.secho(f"backup failed: {exc}", fg=typer.colors.RED)
        raise typer.Exit(code=1) from exc
    size = written.stat().st_size / 1e6
    kept = ", ".join(p.name for p in backups(target))
    typer.secho(f"{written} ({size:,.0f} MB); kept: {kept}", fg=typer.colors.GREEN)


@app.command(name="tableau-sheet")
def tableau_sheet_command() -> None:
    """Write the Tableau Public piece's data into its Google Sheet (`hip.tableau_feed`).

    Reads the warehouse and the SR1A parquet; writes the `town_month`, `towns` and
    `about` tabs. Does nothing, and says so, when HIP_TABLEAU_SHEET_ID or
    HIP_GOOGLE_CREDENTIALS is unset. The weekly refresh runs it after the backup.
    Exits 1 if the feed cannot be built or written.
    """
    from hip.tableau_feed import FeedError, build, now, open_sheet, write

    settings = get_settings()
    if not settings.tableau_sheet_id or settings.google_credentials is None:
        typer.echo(
            "Tableau sheet not configured (HIP_TABLEAU_SHEET_ID, "
            "HIP_GOOGLE_CREDENTIALS); skipped"
        )
        return
    try:
        feed = build(settings.duckdb_path, settings.parquet_dir, settings.config_dir)
        sheet = open_sheet(
            settings.tableau_sheet_id, settings.google_credentials.expanduser()
        )
        written = write(sheet, feed.tabs(now()))
    except Exception as exc:  # FeedError, or the Sheets API: quota, network, access
        shown = str(exc) if isinstance(exc, FeedError) else repr(exc)
        typer.secho(f"tableau sheet failed: {shown}", fg=typer.colors.RED)
        raise typer.Exit(code=1) from exc
    rows = ", ".join(f"{tab} {n:,}" for tab, n in written.items())
    typer.secho(
        f"wrote {rows} rows; months to {feed.last_month:%Y-%m}", fg=typer.colors.GREEN
    )


@app.command(name="restore-check")
def restore_check_command(
    dump_path: Annotated[
        Path | None,
        typer.Argument(help="A dump to check; default the newest in the backups folder."),
    ] = None,
) -> None:
    """Restore a dump into a scratch database; compare its row counts with the live one.

    The drill in docs/RUNBOOK.md: proves a backup actually restores, without touching
    the warehouse. The scratch database is dropped afterwards. Tables whose counts
    differ are listed; rows added since the dump was taken are expected to.
    """
    import time

    from hip.backup import BACKUP_DIR, BackupError, backups, restore_check

    settings = get_settings()
    if dump_path is None:
        found = backups(settings.gate_dir / BACKUP_DIR)
        if not found:
            typer.secho(
                "no dump in the backups folder; run `hip backup`", fg=typer.colors.RED
            )
            raise typer.Exit(code=1)
        dump_path = found[-1]
    started = time.monotonic()
    try:
        counts = restore_check(dump_path, settings.database_url)
    except BackupError as exc:
        typer.secho(f"restore check failed: {exc}", fg=typer.colors.RED)
        raise typer.Exit(code=1) from exc
    differ = [c for c in counts if c.live != c.restored]
    typer.echo(
        f"{dump_path.name}: {len(counts)} tables, "
        f"{sum(c.restored for c in counts):,} rows restored in "
        f"{time.monotonic() - started:,.0f}s"
    )
    for c in differ:
        typer.echo(f"  {c.table}: live {c.live:,}, restored {c.restored:,}")
    typer.secho(
        "every table matches" if not differ else f"{len(differ)} table(s) differ",
        fg=typer.colors.GREEN if not differ else typer.colors.YELLOW,
    )


@app.command()
def notify(
    title: Annotated[str, typer.Option("--title")],
    message: Annotated[str, typer.Option("--message")],
    priority: Annotated[int, typer.Option("--priority")] = 0,
) -> None:
    """Send one Pushover notification (Milestone 27's scheduled scripts use this).

    Exits 0 whether or not the notification actually reached Pushover — a missing key
    or an offline Mac must not turn "the notification failed" into "the calling script
    failed", when the calling script's own job (a refresh, a regeneration) may have
    succeeded. `hip.notify.send` logs the reason; nothing here escalates it.
    """
    from hip.notify import send

    send(title, message, priority=priority)


@app.command()
def land(
    source: Annotated[
        str | None, typer.Option("--source", "-s", help="Source id; default all.")
    ] = None,
    vintage: Annotated[str | None, typer.Option("--vintage")] = None,
    overwrite: Annotated[
        bool, typer.Option("--overwrite", help="Re-transcode even if Parquet exists.")
    ] = False,
) -> None:
    """Transcode raw downloads to typed Parquet under data/parquet/.

    Reads only what `hip acquire` already put on disk — no network, and no second round
    of conditional requests. That pins the run's release set: a mutable publisher
    republishing between this stage and `load` would otherwise stage values read from
    one release and cite another.

    A source with nothing in the cache is reported and skipped rather than ending the
    run, so a refresh in which one publisher was unreachable still lands the other
    fifteen. Before this it re-fetched strictly and the advertised partial refresh
    exited 1 instead.
    """
    settings = get_settings()
    skipped: list[str] = []
    for adapter in _adapters(source):
        try:
            staged = _cached(adapter, settings.raw_dir, vintage)
        except (SourceError, OSError) as exc:
            skipped.append(adapter.source_id)
            typer.secho(
                f"{adapter.source_id:<14} skipped    {redact(str(exc))}",
                fg=typer.colors.YELLOW,
                err=True,
            )
            continue
        for release in staged:
            if _reads_file(adapter, release, settings.parquet_dir, overwrite):
                release = local(release)
            if adapter.landing_format == "shapefile":
                table = land_shapefile(
                    release,
                    shapefile_member(release.ref),
                    parquet_dir=settings.parquet_dir,
                    overwrite=overwrite,
                )
            elif adapter.landing_format == "ndjson":
                table = land_ndjson(
                    release,
                    parquet_dir=settings.parquet_dir,
                    overwrite=overwrite,
                    row_group_size=adapter.row_group_size,
                )
            elif adapter.landing_format == "fixed_width":
                table = land_fixed_width(
                    release,
                    type(adapter),
                    parquet_dir=settings.parquet_dir,
                    overwrite=overwrite,
                )
            elif adapter.landing_format == "xlsx_records":
                table = land_xlsx_records(
                    release,
                    type(adapter),
                    parquet_dir=settings.parquet_dir,
                    overwrite=overwrite,
                )
            elif adapter.landing_format == "xlsx":
                table = land_xlsx(
                    release,
                    adapter.landing_sheet(release.ref),
                    parquet_dir=settings.parquet_dir,
                    overwrite=overwrite,
                )
            elif adapter.landing_format == "xls":
                table = land_xls(
                    release,
                    type(adapter),
                    parquet_dir=settings.parquet_dir,
                    overwrite=overwrite,
                )
            elif adapter.landing_format == "pdf":
                table = land_pdf(
                    release,
                    type(adapter),
                    parquet_dir=settings.parquet_dir,
                    overwrite=overwrite,
                )
            elif adapter.landing_format == "raster":
                table = land_raster(
                    release, parquet_dir=settings.parquet_dir, overwrite=overwrite
                )
            elif adapter.landing_format == "gtfs":
                table = land_gtfs(
                    release, parquet_dir=settings.parquet_dir, overwrite=overwrite
                )
            elif adapter.landing_format == "footprints":
                table = land_footprints(
                    release, parquet_dir=settings.parquet_dir, overwrite=overwrite
                )
            elif adapter.landing_format == "osm":
                table = land_osm(
                    release, parquet_dir=settings.parquet_dir, overwrite=overwrite
                )
            elif adapter.landing_format == "parquet":
                table = land_parquet(
                    release, parquet_dir=settings.parquet_dir, overwrite=overwrite
                )
            elif adapter.landing_format == "json":
                table = land_json(
                    release,
                    type(adapter),
                    parquet_dir=settings.parquet_dir,
                    overwrite=overwrite,
                )
            else:
                table = land_csv(
                    release,
                    parquet_dir=settings.parquet_dir,
                    overwrite=overwrite,
                    csv_options=adapter.csv_read_options,
                    encoding=adapter.csv_encoding,
                    required_columns=adapter.required_columns,
                )
            typer.echo(
                f"{adapter.source_id:<14} {release.ref.key:<18} "
                f"{table.row_count:>8,} rows  {table.path.name}"
            )
    if skipped:
        typer.secho(
            f"{len(skipped)} source(s) not in the cache and skipped: "
            f"{', '.join(skipped)}",
            fg=typer.colors.YELLOW,
            err=True,
        )


@app.command()
def geocode(
    vintage: Annotated[str | None, typer.Option("--vintage")] = None,
) -> None:
    """Resolve source geographies to region rows and build allocation crosswalks."""
    settings = get_settings()
    scope = load_geography()
    with duckdb_session(settings.duckdb_path, spatial=True) as con:
        counts = build_regions(
            con,
            parquet_dir=settings.parquet_dir,
            vintage=vintage or TigerAdapter.default_vintage,
            scope=scope,
        )
        crosswalk = build_crosswalk(con)
        hud_rows, crosswalk_total = (
            apply_hud_weights(con, staging_schema=STAGING_SCHEMA)
            if CROSSWALK_MODEL
            in {
                r[0]
                for r in con.execute(
                    "SELECT table_name FROM information_schema.tables "
                    "WHERE table_schema = ?",
                    [STAGING_SCHEMA],
                ).fetchall()
            }
            else (0, crosswalk.rows)
        )

        # Observations can only be resolved once `hip stage` has produced the models.
        # A geography-only run is legitimate, so absence is a notice, not an error.
        staged = _staged_models()
        present = {
            row[0]
            for row in con.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = ?",
                [STAGING_SCHEMA],
            ).fetchall()
        }
        # Match whatever has actually been staged, rather than requiring every
        # metric source to have a model. A source whose dbt model does not exist yet
        # (its adapter landed before its staging model) must not silently stop the
        # sources that do have one from being resolved.
        staged_present = {m: mid for m, mid in staged.items() if m in present}
        matches = (
            build_observations(
                con,
                staged_models=staged_present,
                staging_schema=STAGING_SCHEMA,
                keyed_models=tuple(m for m in KEYED_MODELS if m in present),
            )
            if staged_present
            else None
        )
        if missing := sorted(set(staged) - set(staged_present)):
            typer.secho(
                f"no staging model yet for: {', '.join(missing)} — "
                f"their observations are not resolved",
                fg=typer.colors.YELLOW,
            )

    for level in scope.levels:
        typer.echo(f"{level:<14} {counts.by_level.get(level, 0):>8,}")
    typer.echo(
        f"crosswalk      {crosswalk_total:>8,} rows from {crosswalk.sources:,} ZIPs"
    )
    if hud_rows:
        typer.echo(
            f"  of which      {hud_rows:>8,} use HUD residential-address weights, "
            f"{crosswalk_total - hud_rows:,} area"
        )
    typer.secho(f"{counts.total:,} regions staged", fg=typer.colors.GREEN)

    if matches is None:
        typer.secho(
            "no staged metric models found — run `hip stage` to resolve observations",
            fg=typer.colors.YELLOW,
        )
        return

    typer.echo("")
    for level in ("county", "municipality", "zip"):
        available = counts.by_level.get(level, 0)
        covered = matches.regions_covered.get(level, 0)
        share = f"{100 * covered / available:.0f}%" if available else "n/a"
        typer.echo(
            f"{level:<14} {matches.matched.get(level, 0):>9,} observations   "
            f"{covered:>4,}/{available:<4,} regions ({share})"
        )
    typer.secho(
        f"{matches.total_matched:,} observations resolved; "
        f"{matches.total_rejected:,} source geographies unresolved "
        f"(see `hip validate`)",
        fg=typer.colors.GREEN,
    )


def _zillow_metric_sources() -> tuple[str, ...]:
    """Sources needing name matching. Everything else publishes an exact identifier."""
    return ("zillow_zhvi", "zillow_zhvi_bottom", "zillow_zori")


def _staged_models() -> dict[str, str]:
    """dbt model name -> the metric_id its values represent, derived from config.

    Fails loudly rather than guessing when a source declares several metrics: that is
    true of ACS at Milestone 3 and will need a per-column mapping, not a default.
    """
    metrics = load_metrics()
    models: dict[str, str] = {}
    for source_id in _zillow_metric_sources():
        ids = [mid for mid, m in metrics.items() if m.source_id == source_id]
        if len(ids) != 1:
            raise typer.BadParameter(
                f"metrics.yml: source '{source_id}' maps to {len(ids)} metrics "
                f"({', '.join(ids) or 'none'}); staging needs exactly one."
            )
        models[f"stg_{source_id}"] = ids[0]
    return models


@app.command()
def stage(
    vintage: Annotated[str, typer.Option("--vintage")] = "current",
    select: Annotated[str | None, typer.Option("--select", help="dbt selector.")] = None,
    skip_tests: Annotated[bool, typer.Option("--skip-tests")] = False,
) -> None:
    """Run dbt staging models over the Parquet tier in DuckDB."""
    settings = get_settings()
    scope = load_geography()
    try:
        run_dbt("run", settings=settings, scope=scope, vintage=vintage, select=select)
        typer.secho("dbt run complete", fg=typer.colors.GREEN)
        if not skip_tests:
            run_dbt(
                "test", settings=settings, scope=scope, vintage=vintage, select=select
            )
            typer.secho("dbt tests passed", fg=typer.colors.GREEN)
    except DbtError as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    with duckdb_session(settings.duckdb_path) as con:
        for model in ZILLOW_MODELS:
            rows = con.execute(
                f"SELECT layer, count(*) FROM {STAGING_SCHEMA}.{model} "
                f"GROUP BY 1 ORDER BY 1"
            ).fetchall()
            total = sum(int(n) for _, n in rows)
            detail = "  ".join(f"{layer}={n:,}" for layer, n in rows)
            typer.echo(f"{model:<18} {total:>9,} observations   {detail}")


@app.command()
def validate() -> None:
    """Gate stage: block the load if a release fails its checks."""
    settings = get_settings()
    with duckdb_session(settings.duckdb_path) as con:
        report = run_checks(con)
    path = write_report(report, settings.reports_dir / "validation")

    for check in report.checks:
        mark = "ok  " if check.passed else "FAIL"
        colour = typer.colors.GREEN if check.passed else typer.colors.RED
        typer.secho(
            f"{mark} {check.name:<34} {check.count:>9,}  {check.detail}", fg=colour
        )
    typer.echo(f"\nreport: {path}")

    if not report.passed:
        typer.secho(
            f"{len(report.failures())} check(s) failed — load blocked",
            fg=typer.colors.RED,
            err=True,
        )
        raise typer.Exit(code=1)
    typer.secho(
        f"{report.observations:,} observations cleared to load", fg=typer.colors.GREEN
    )


def _landed_rows(
    con: duckdb.DuckDBPyConnection, release: Release, parquet_dir: Path
) -> int:
    """Rows in the Parquet this release landed as; 0 when it has not been landed.

    `source_releases.row_count` means rows, which is what `GET /sources` tells a
    reader it means. Both call sites below passed `release.size_bytes` into it until
    2026-09-06, so the published registry reported the national ZCTA shapefile as
    529,118,424 rows and every BLS county series as roughly 28,000 (#74). Bytes were
    never lost by the change: the raw manifest records them per release and
    `hip footprint` reports them per tier.

    DuckDB answers `count(*)` from the Parquet footer, so this is a metadata read per
    file rather than a scan.
    """
    path = parquet_path(release, parquet_dir)
    if not path.exists():
        return 0
    row = con.execute("SELECT count(*) FROM read_parquet(?)", [str(path)]).fetchone()
    return int(row[0]) if row else 0


def _fact_layer(release: Release, states: Sequence[str]) -> str:
    """The layer a fact's release is recorded under.

    A source read once per state lands one file per state under the same layer, so
    from Milestone 63 each state's file is recorded as `scoped_layer` names it: New
    Jersey's keeps the bare layer it always had, Pennsylvania's is `county_pa`. Staging
    names the same layer on each row, so a value cites its own state's file.
    """
    ref = release.ref
    if ref.scope is not None and ref.scope in states:
        return scoped_layer(ref.layer, ref.scope)
    return ref.layer


@app.command()
def load(
    vintage: Annotated[str | None, typer.Option("--vintage")] = None,
) -> None:
    """Load the staged geography spine into PostgreSQL in one transaction."""
    settings = get_settings()
    scope = load_geography()
    configured = load_sources()
    adapter = TigerAdapter(states=scope.states)

    source = configured[TigerAdapter.source_id]
    with duckdb_session() as con:
        provenance = [
            ReleaseProvenance(
                source_id=release.ref.source_id,
                layer=release.ref.key,
                vintage=release.ref.vintage,
                fetched_at=release.fetched_at,
                file_sha256=release.sha256,
                row_count=_landed_rows(con, release, settings.parquet_dir),
            )
            for release in _cached_releases(adapter, settings.raw_dir, vintage)
        ]

    result = load_warehouse_geography(
        get_engine(),
        settings.duckdb_path,
        sources=[source_record(TigerAdapter.source_id, source)],
        releases=provenance,
    )

    for level, count in result.regions_by_level.items():
        typer.echo(f"{level:<14} {count:>8,}")
    typer.echo(f"crosswalk      {result.crosswalk_rows:>8,}")
    typer.secho(
        f"{result.total_regions:,} regions loaded from {result.releases} releases",
        fg=typer.colors.GREEN,
    )

    # NJ municipal codes, if a source has staged them. Delivers the column
    # region_identifiers has held open since Milestone 1 (ARCHITECTURE #21).
    identifiers = load_region_identifiers(get_engine(), settings.duckdb_path)
    if identifiers:
        typer.echo(f"identifiers   {identifiers:>8,} nj_cd_code")

    # The map's context layer: every state's outline, from the same landed TIGER file
    # the spine came from. Here rather than in a command of its own because it is the
    # same stage — geometry from Parquet into Postgres — and loading it beside the
    # regions keeps the two from drifting to different TIGER vintages (migration 0012).
    with duckdb_session(spatial=True) as con:
        backdrop = load_backdrop(
            get_engine(),
            con,
            parquet_dir=settings.parquet_dir,
            vintage=vintage or TigerAdapter.default_vintage,
        )
    typer.echo(f"backdrop      {backdrop.total:>8,} state outlines (map context only)")

    # Facts, if any have been staged. A geography-only load stays valid.
    with duckdb_session(settings.duckdb_path) as con:
        staged = {
            row[0]
            for row in con.execute(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema = 'main'"
            ).fetchall()
        }
    if "stg_metric_observation" not in staged:
        return

    metric_config = load_metrics()
    metric_sources = {m.source_id for m in metric_config.values()}
    fact_provenance: list[ReleaseProvenance] = []
    fact_sources: list[SourceRecord] = []
    for source_id in METRIC_SOURCES:
        definition = configured[source_id]
        fact_sources.append(source_record(source_id, definition))
        metric_adapter: SourceAdapter = build_adapter(
            source_id, scope, raw_dir=settings.raw_dir
        )
        with duckdb_session() as con:
            fact_provenance += [
                ReleaseProvenance(
                    source_id=release.ref.source_id,
                    layer=_fact_layer(release, scope.states),
                    vintage=release.ref.vintage,
                    fetched_at=release.fetched_at,
                    file_sha256=release.sha256,
                    row_count=_landed_rows(con, release, settings.parquet_dir),
                )
                for release in _cached_releases(metric_adapter, settings.raw_dir, None)
            ]

    try:
        facts = load_facts(
            get_engine(),
            settings.duckdb_path,
            metrics=metric_records(
                metric_config,
                configured,
                only={
                    mid
                    for mid, m in metric_config.items()
                    if m.source_id in metric_sources & set(METRIC_SOURCES)
                },
            ),
            sources=fact_sources,
            releases=fact_provenance,
        )
    except ReleaseAttributionError as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc
    # HUD's income limits in full, for the income check (Milestone 35). After the facts,
    # whose load records the releases each line cites.
    income_lines = load_income_limits(get_engine(), settings.duckdb_path)
    pressure_rows = load_housing_pressure(
        get_engine(), settings.duckdb_path, releases=fact_provenance
    )
    typer.echo(f"housing pressure cohorts: {pressure_rows:,}")
    # The water systems serving each town and ZIP code (Milestone 40), after the facts
    # for the same reason: each row cites the SDWIS release the load recorded.
    water_rows = load_water_systems(
        get_engine(), settings.duckdb_path, releases=fact_provenance
    )
    # Where each place's residents work (Milestone 45), citing the LODES release.
    destination_rows = load_work_destinations(
        get_engine(), settings.duckdb_path, releases=fact_provenance
    )
    typer.echo(f"work destinations: {destination_rows:,}")
    # Where each county's movers came from and went to (Milestone 50), citing the IRS
    # inflow or outflow file each row was read from.
    flow_rows = load_migration_flows(
        get_engine(), settings.duckdb_path, releases=fact_provenance
    )
    typer.echo(f"migration flows: {flow_rows:,}")
    # What the visual stories draw beyond the measures (#438), each row citing a release.
    story_rows = load_story_points(
        get_engine(), settings.duckdb_path, releases=fact_provenance
    )
    typer.echo(f"story points: {story_rows:,}")
    assistance_rows = load_affordable_housing(
        get_engine(), settings.duckdb_path, releases=fact_provenance
    )
    typer.echo(f"affordable housing records: {assistance_rows:,}")
    infrastructure_rows = load_infrastructure(
        get_engine(), settings.duckdb_path, releases=fact_provenance
    )
    typer.echo(f"infrastructure records: {infrastructure_rows:,}")
    community_rows = load_community(
        get_engine(), settings.duckdb_path, releases=fact_provenance
    )
    typer.echo(f"community records: {community_rows:,}")
    typer.echo("")
    for metric_id, count in sorted(facts.by_metric.items()):
        typer.echo(f"{metric_id:<14} {count:>9,} observations")
    typer.secho(
        f"{facts.observations:,} observations loaded; "
        f"{facts.withdrawn:,} withdrawn; "
        f"{income_lines:,} income limit lines; "
        f"{water_rows:,} water system rows; "
        f"{facts.rejects} unresolved geographies recorded",
        fg=typer.colors.GREEN,
    )

    # `Discovery` (Milestone 26) into the warehouse, so the API's freshness page
    # (Milestone 27) can read it without importing `hip.sources` (ARCHITECTURE #6).
    # Every configured source, not only METRIC_SOURCES: a source with no row in
    # `metrics.yml` still has a freshness status worth showing.
    discovered = load_discoveries(get_engine(), settings.raw_dir, configured.keys())
    typer.echo(f"discoveries   {discovered:>8,} sources' release status recorded")


@app.command("notice")
def notice_command(
    check: bool = typer.Option(False, "--check", help="Fail if NOTICE is out of date."),
) -> None:
    """Regenerate NOTICE's list of sources from config/sources.yml."""
    from hip.config import REPO_ROOT
    from hip.notice import render
    from hip.sources.registry import PLANNED

    path = REPO_ROOT / "NOTICE"
    current = path.read_text()
    wanted = render(current, load_sources(), set(PLANNED))
    if check:
        if wanted != current:
            typer.secho("NOTICE is out of date: run `hip notice`", fg=typer.colors.RED)
            raise typer.Exit(code=1)
        typer.echo("NOTICE is current")
        return
    path.write_text(wanted)
    listed = wanted.partition("## Sources")[2].count("\n### ")
    typer.echo(f"NOTICE written: {listed} sources")


@app.command("chores")
def chores_command(
    check: bool = typer.Option(
        False, "--check", help="Fail if TODO.md's Calendar is out of date."
    ),
    due: bool = typer.Option(False, "--due", help="List the chores due today."),
    notify: bool = typer.Option(
        False, "--notify", help="Send the Thursday reminder of chores newly due."
    ),
) -> None:
    """Write TODO.md's Calendar table from config/calendar.yml, or list what is due."""
    import json
    from datetime import date

    from hip.chores import SENT, load, reminder, todo_is_current, write_todo
    from hip.chores import due as due_on

    chores = load()
    if notify:
        from hip.notify import send

        sent = json.loads(SENT.read_text()) if SENT.exists() else {}
        message, record = reminder(chores, date.today(), sent)
        if message is None:
            typer.echo("No chores newly due.")
        else:
            typer.echo(f"{message[0]}\n{message[1]}")
            if not send(*message):
                # Not recorded as sent, so next Thursday tries again.
                typer.secho("Pushover did not take it; see the log.", fg="red")
                raise typer.Exit(code=1)
        SENT.parent.mkdir(exist_ok=True)
        SENT.write_text(json.dumps(record, indent=2) + "\n")
        return
    if due:
        found = due_on(chores, date.today())
        for chore in found:
            typer.echo(f"- {chore.when}: {chore.chore}")
        if not found:
            typer.echo("No chores due.")
        return
    if check:
        if not todo_is_current(chores):
            typer.secho(
                "TODO.md's Calendar differs from config/calendar.yml: run `hip chores`",
                fg=typer.colors.RED,
            )
            raise typer.Exit(code=1)
        typer.echo("TODO.md's Calendar is current")
        return
    changed = write_todo(chores)
    typer.echo("TODO.md's Calendar written" if changed else "TODO.md's Calendar current")


@app.command("readme")
def readme_command(
    check: bool = typer.Option(False, "--check", help="Fail if README is out of date."),
) -> None:
    """Rewrite README's marked figures; check what is written by hand."""
    from hip.config import REPO_ROOT
    from hip.readme import fill, writing_problems

    path = REPO_ROOT / "README.md"
    current = path.read_text()
    wanted = fill(current, REPO_ROOT)
    problems = writing_problems(wanted, REPO_ROOT)
    if check:
        if wanted != current:
            problems.insert(0, "a marked figure is out of date: run `hip readme`")
    else:
        path.write_text(wanted)
        changed = wanted != current
        typer.echo("README figures written" if changed else "README figures current")
    for problem in problems:
        typer.secho(f"README: {problem}", fg=typer.colors.RED)
    if problems:
        raise typer.Exit(code=1)


@app.command("sync-registry")
def sync_registry_command() -> None:
    """Write every source's licence, terms and notices and every metric's kind and
    licence from the config to the warehouse, without reloading anything.

    `hip analyze` does the same on every refresh; this is for a change to
    `config/sources.yml` or `config/metrics.yml` alone, and for the first run after
    migration 0020, which adds the columns but leaves them empty (Milestone 31).
    """
    with get_engine().begin() as conn:
        sync_registry(conn, load_sources(), load_metrics())
    typer.secho("registry synced from config", fg=typer.colors.GREEN)


@app.command()
def analyze() -> None:
    """Rebuild derived change metrics, affordability ratios, and rankings."""
    metric_config = load_metrics()
    engine = get_engine()

    # Derived metrics must exist in `metrics` before facts can reference them. Every
    # source and metric is written as the config now states it, so a licence, a kind or
    # a notice changed there reaches the site on the next refresh (Milestone 31).
    with engine.begin() as conn:
        sync_registry(conn, load_sources(), metric_config)

    result = rebuild(engine)
    # Towns like each one but cheaper (Milestone 46), from the figures just rebuilt.
    similar = rebuild_similar(engine)
    # The relationships a reading may narrate (Milestone 51), from the changes just built.
    relationships = rebuild_relationships(engine)
    # Where each county's price-to-income sits in its own history (Milestone 52).
    persistence = rebuild_persistence(engine)

    for metric_id, count in sorted(result.derived_observations.items()):
        typer.echo(f"{metric_id:<20} {count:>9,} observations")
    typer.echo(f"{'change rows':<20} {result.changes:>9,}")
    typer.echo(f"{'change rankings':<20} {result.rankings:>9,}")
    typer.echo(f"{'value rankings':<20} {result.value_rankings:>9,}")
    typer.echo(f"{'with rank ranges':<20} {result.rank_ranges:>9,}")
    typer.echo(f"{'similar places':<20} {similar:>9,}")
    typer.echo(f"{'relationships':<20} {relationships:>9,}")
    typer.echo(f"{'persistence facts':<20} {persistence:>9,}")
    if result.pruned_releases:
        # Derived releases left behind by runs before #73, which minted one per run.
        typer.echo(
            f"{'pruned releases':<20} {result.pruned_releases:>9,} "
            f"unreferenced hip_derived"
        )
    typer.secho("analytics rebuilt", fg=typer.colors.GREEN)


@app.command()
def pack(
    region: Annotated[
        int | None, typer.Option("--region", "-r", help="One region id; default all.")
    ] = None,
    level: Annotated[
        str, typer.Option("--level", help="Level to pack when --region is absent.")
    ] = "county",
    window: Annotated[str, typer.Option("--window", help="Change window label.")] = "5y",
    report: Annotated[
        bool, typer.Option("--report", help="Also write a Markdown report per region.")
    ] = False,
) -> None:
    """Emit analysis packets as JSON under data/packets/<window>/.

    Each packet is re-parsed from the exact bytes about to be written before the file
    is created, so a packet on disk has always satisfied the model that generated
    `config/packet-v1.json`. The published schema file itself is exercised against
    real packets in `tests/test_packets.py`, which keeps `jsonschema` out of the
    runtime dependencies.
    """
    settings = get_settings()
    out_dir = settings.packets_dir / window
    report_dir = settings.reports_dir / "regions" / window
    out_dir.mkdir(parents=True, exist_ok=True)
    if report:
        report_dir.mkdir(parents=True, exist_ok=True)

    with Session(get_engine()) as session:
        region_ids = (
            [region] if region is not None else regions_for_level(session, level, window)
        )
        if not region_ids:
            typer.secho(
                f"no {level} regions have analytics for window '{window}' — "
                f"run `hip analyze`",
                fg=typer.colors.YELLOW,
                err=True,
            )
            raise typer.Exit(code=1)

        # Per-region lines are useful for a county run and noise for 564 municipalities.
        verbose = len(region_ids) <= 30
        written = 0
        skipped: list[str] = []
        for region_id in region_ids:
            try:
                packet = build_packet(session, region_id, window)
            except PacketUnavailable as exc:
                # An explicit --region that cannot be packed is an error; one bad
                # region in a bulk run is a gap to report, not a reason to stop.
                if region is not None:
                    typer.secho(str(exc), fg=typer.colors.RED, err=True)
                    raise typer.Exit(code=1) from exc
                skipped.append(str(exc))
                continue

            payload = packet.model_dump_json(indent=2) + "\n"
            Packet.model_validate_json(payload)
            (out_dir / f"{region_id}.json").write_text(payload)
            if report:
                (report_dir / f"{packet.region.geoid}.md").write_text(
                    render_markdown(packet)
                )
            written += 1
            if verbose:
                typer.echo(
                    f"{packet.region.label:<28} {len(packet.metrics):>3} metrics  "
                    f"{len(packet.sources):>2} sources  "
                    f"{len(packet.caveats):>2} caveats  {len(payload) / 1024:>5.1f} KB"
                )

    for problem in skipped:
        typer.secho(f"skipped: {problem}", fg=typer.colors.YELLOW, err=True)
    typer.secho(
        f"{written:,} packets written to {out_dir}"
        + (f"; {written:,} reports to {report_dir}" if report else ""),
        fg=typer.colors.GREEN,
    )


@app.command()
def explain(
    region: Annotated[
        int | None, typer.Option("--region", "-r", help="One region id; default all.")
    ] = None,
    model: Annotated[
        list[str] | None,
        typer.Option(
            "--model",
            help="Try these models, in the order given, instead of each audience's "
            "preference list. Repeat to name several.",
        ),
    ] = None,
    window: Annotated[str, typer.Option("--window")] = "5y",
    level: Annotated[str, typer.Option("--level")] = "county",
    payload_format: Annotated[
        str, typer.Option("--format", help="Packet payload: markdown | json.")
    ] = "markdown",
    limit: Annotated[
        int | None, typer.Option("--limit", help="Stop after this many regions.")
    ] = None,
    force: Annotated[
        bool,
        typer.Option(
            "--force", help="Regenerate regions whose stored prose is still current."
        ),
    ] = False,
    unbenchmarked: Annotated[
        bool,
        typer.Option(
            "--unbenchmarked",
            help="Allow a candidate that has not passed the evaluation. Bootstrap "
            "only: it publishes prose from an unmeasured model.",
        ),
    ] = False,
    audience: Annotated[
        list[str] | None,
        typer.Option(
            "--audience",
            help="analyst | consumer. Default: every audience not retired in "
            "generation.retired.",
        ),
    ] = None,
    dry_run: Annotated[
        bool,
        typer.Option(
            "--dry-run",
            help="Report how many readings are stale and would be generated, "
            "without calling a model, spending anything, or retiring any. Exit 3 if "
            "anything would be generated, 0 if nothing would (Milestone 27's gate).",
        ),
    ] = False,
) -> None:
    """Write each region's readings, one per audience not retired, for the API to serve.

    A write path, and therefore a CLI command rather than an API call (ARCHITECTURE #6):
    a reading costs a model call and seconds of inference, which does not belong in a
    page view. Each audience has its own ordered preference list in
    `config/evaluation.yml` (Milestone 30), ending at a local model so that no vendor
    decision can stop this command (Milestone 12). For each region the first model on
    the list writes, and a model that cannot be reached, or whose reading a gate refuses,
    passes the region to the next. The gates: every figure bound to the packet field
    that licenses it (Milestone 13); every survey figure with its margin and every
    uncertain rank as its range (SPEC principle 12); and for the consumer reading, its
    fixed headings, no source names or jargon, and at most three figures an answer.

    A region whose stored reading still describes these figures is skipped — re-bound
    for free first if only provenance moved — and `--force` regenerates it anyway.
    Which model wrote a reading does not make it stale, except a model that has left
    the audience's list: its readings are rewritten, and any no model could rewrite are
    retired (#213). An audience listed under `generation.retired` is not written, and its
    stored readings are removed after a copy is kept under `data/retired/` (#275).
    Nothing else in the platform deletes a reading.

    Every path publishes only from a model that passed the latest judged run, as it is
    configured now; `--unbenchmarked` is the only way past that (ARCHITECTURE #102).
    Gemini is asked for its Flex tier, billed at the Batch API's half price, and the
    run ends with what it cost, per model and how each was billed. Exit status: 0 when
    every reading is current and every model could be used, 3 when some reading is but
    a region went unwritten or a model could not be used, 1 when none is.

    `--dry-run` answers "would this cost anything" without spending: it classifies
    every region and audience exactly as a real run would, but stops short of the one
    step that reaches a model. Free re-citation still happens, since it costs nothing;
    retirement does not, since a cost report should not itself change the database.
    """
    explain_command(
        region,
        model,
        window,
        level,
        payload_format,
        limit,
        force,
        unbenchmarked,
        audiences=audience,
        dry_run=dry_run,
    )


@app.command()
def schema(
    write: Annotated[
        bool, typer.Option("--write", help="Update config/packet-v1.json in place.")
    ] = False,
) -> None:
    """Print the published analysis-packet JSON Schema (ARCHITECTURE #12)."""
    text = schema_text()
    if not write:
        typer.echo(text, nl=False)
        return
    SCHEMA_PATH.parent.mkdir(parents=True, exist_ok=True)
    SCHEMA_PATH.write_text(text)
    typer.secho(f"wrote {SCHEMA_PATH}", fg=typer.colors.GREEN)


@app.command("datacommons-discover")
def datacommons_discover_command(
    geoid: Annotated[
        str, typer.Option("--geoid", help="The place to ask about; Princeton by default.")
    ] = "3402160900",
    metric: Annotated[
        list[str] | None,
        typer.Option("--metric", help="Ask about only these metric ids; repeatable."),
    ] = None,
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Where to write; <data_dir>/datacommons by default."),
    ] = None,
) -> None:
    """Ask Google Data Commons which of our measures it has, and how current it is.

    A survey to check by hand; nothing it finds reaches the site (hip.datacommons).
    """
    try:
        key = datacommons.key_from_env()
    except RuntimeError as error:
        typer.secho(str(error), fg=typer.colors.RED, err=True)
        raise typer.Exit(1) from error
    metrics = load_metrics()
    if metric:
        unknown = sorted(set(metric) - set(metrics))
        if unknown:
            typer.secho(f"unknown metric ids: {', '.join(unknown)}", fg=typer.colors.RED)
            raise typer.Exit(1)
        metrics = {m: metrics[m] for m in metric}
    settings = get_settings()

    def progress(i: int, total: int, finding: datacommons.Finding) -> None:
        typer.echo(f"[{i:>3}/{total}] {finding.verdict:<34} {finding.metric_id}")

    con = duckdb_connect(str(settings.duckdb_path), read_only=True)
    try:
        findings = datacommons.survey(
            metrics, datacommons.DataCommons(key), con, geoid, progress=progress
        )
    except ValueError as error:
        typer.secho(str(error), fg=typer.colors.RED, err=True)
        raise typer.Exit(1) from error
    finally:
        con.close()
    json_path, csv_path = datacommons.write(
        findings, out or settings.data_dir / "datacommons", geoid, date.today()
    )
    typer.echo()
    for verdict in datacommons.VERDICTS:
        count = sum(f.verdict == verdict for f in findings)
        if count:
            typer.echo(f"{count:>5}  {verdict}")
    typer.secho(f"wrote {csv_path}", fg=typer.colors.GREEN)
    typer.echo(f"      {json_path}")


@app.command("datacommons-catalogue")
def datacommons_catalogue_command(
    geoid: Annotated[
        list[str] | None,
        typer.Option(
            "--geoid",
            help="Places to list; repeatable. Princeton and Mercer County by default. "
            "A Census place code (3460900) or a full id (country/USA) works too.",
        ),
    ] = None,
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Where to write; <data_dir>/datacommons by default."),
    ] = None,
) -> None:
    """List everything Google Data Commons holds for a place, grouped by source.

    The other direction from datacommons-discover: what they have, not what we have.
    """
    try:
        key = datacommons.key_from_env()
    except RuntimeError as error:
        typer.secho(str(error), fg=typer.colors.RED, err=True)
        raise typer.Exit(1) from error
    geoids = geoid or ["3402160900", "34021"]
    dc = datacommons.DataCommons(key, pause=0.2)
    holdings: list[datacommons.Holding] = []
    for place in geoids:
        variables = dc.variables(place)
        typer.echo(f"{datacommons.dcid(place)}: {len(variables):,} variables")
        holdings += dc.newest_by_source(place, variables)
    ours = datacommons.our_domains(
        {k: [s.url, s.homepage or ""] for k, s in load_sources().items()}
    )
    summaries = datacommons.catalogue(holdings, ours)
    settings = get_settings()
    json_path, csv_path = datacommons.write_catalogue(
        summaries, out or settings.data_dir / "datacommons", geoids, date.today()
    )
    unmatched = sum(not s.same_publisher for s in summaries)
    typer.echo(
        f"{len(summaries)} sources, {unmatched} from publishers we take nothing from"
    )
    typer.secho(f"wrote {csv_path}", fg=typer.colors.GREEN)
    typer.echo(f"      {json_path}")


if __name__ == "__main__":  # pragma: no cover
    app()
