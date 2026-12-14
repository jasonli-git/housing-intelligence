"""`Discovery` crossing into the warehouse, and the freshness report built from it.

Milestone 27: the API may import only `warehouse` and `packets` from the pipeline
(ARCHITECTURE #6), so `Discovery` — written to `data/raw/<source>/releases.json` at
acquisition (Milestone 26) — has to be loaded into Postgres before a public freshness
page can read it. `load_discoveries` is that load; `build_report` is the read.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from hip.config import Source
from hip.sources.base import Discovery, read_discovery, write_discovery
from hip.sources.hud import fmr_in_force_from
from hip.warehouse.db import get_engine, probe
from hip.warehouse.discoveries import load_discoveries
from hip.warehouse.freshness import (
    FreshnessReport,
    SourceFreshness,
    _changelog_version,
    _published_date,
    _status,
    build_report,
    page_changes,
)
from tests.warehouse_scratch import shadowed_warehouse

pytestmark = pytest.mark.skipif(not probe().migrated, reason="needs a migrated warehouse")


def _source(**overrides: object) -> Source:
    defaults: dict[str, object] = {
        "name": "Test Source",
        "publisher": "Test Publisher",
        "license": "Public domain",
        "url": "https://example.invalid/",
        "cadence": "annual",
        "coverage": "nj_pa",
        "adapter": "hip.sources.fake:FakeAdapter",
        "fallback": "There is none; this is a test.",
        "licence_class": "public_domain",
        "terms_url": "https://example.invalid/terms",
    }
    return Source(**{**defaults, **overrides})


@pytest.fixture
def clean_test_source() -> str:
    """A source_id no real pipeline uses."""
    return "test_freshness_source"


@pytest.fixture
def discoveries() -> Iterator[Engine]:
    """The warehouse with an empty `source_discoveries` of its own, dropped after."""
    with shadowed_warehouse(get_engine(), ("source_discoveries",)) as engine:
        yield engine


def test_status_reads_outcome_and_pending_before_defaulting_to_current() -> None:
    confirmed = {"outcome": "confirmed", "pending": None}
    pending = {"outcome": "confirmed", "pending": "2027"}
    unreachable = {"outcome": "unreachable", "pending": None}
    # Unreachable wins even if a pending release was also recorded on an earlier check:
    # the platform could not ask this time, so "pending" is not confirmed either.
    both = {"outcome": "unreachable", "pending": "2027"}

    assert _status(None) == "not_tracked"
    assert _status(confirmed) == "current"
    assert _status(pending) == "pending"
    assert _status(unreachable) == "unreachable"
    assert _status(both) == "unreachable"


def test_changelog_version_reads_the_newest_heading(tmp_path: Path) -> None:
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text(
        "# Changelog\n\n## [0.22.0] — 2026-09-23\n\nStuff.\n\n## [0.21.4] — 2026-09-22\n"
    )
    assert _changelog_version(changelog) == "0.22.0"


def test_changelog_version_falls_back_when_the_file_is_missing(tmp_path: Path) -> None:
    from hip import __version__

    assert _changelog_version(tmp_path / "nope.md") == __version__


def test_load_discoveries_round_trips_through_the_warehouse(
    tmp_path: Path, clean_test_source: str, discoveries: Engine
) -> None:
    write_discovery(
        tmp_path,
        Discovery(
            source_id=clean_test_source,
            newest="2026",
            checked_at=datetime(2026, 9, 23, 12, 0, tzinfo=UTC),
            outcome="confirmed",
            published="2026-01-15",
        ),
    )

    written = load_discoveries(discoveries, tmp_path, [clean_test_source])
    assert written == 1

    with discoveries.connect() as conn:
        row = (
            conn.execute(
                text(
                    "SELECT newest, outcome, published, checked_at "
                    "FROM source_discoveries WHERE source_id = :s"
                ),
                {"s": clean_test_source},
            )
            .mappings()
            .one()
        )
    assert (row["newest"], row["outcome"], row["published"]) == (
        "2026",
        "confirmed",
        "2026-01-15",
    )


def test_load_discoveries_skips_a_source_with_no_record(
    tmp_path: Path, clean_test_source: str, discoveries: Engine
) -> None:
    """No `discover()`, no file, no row — never a row of nulls (see this module's own
    header comment in `hip.warehouse.freshness`)."""
    written = load_discoveries(discoveries, tmp_path, [clean_test_source])
    assert written == 0

    with discoveries.connect() as conn:
        exists = conn.execute(
            text("SELECT 1 FROM source_discoveries WHERE source_id = :s"),
            {"s": clean_test_source},
        ).first()
    assert exists is None


def test_load_discoveries_upserts_rather_than_duplicates(
    tmp_path: Path, clean_test_source: str, discoveries: Engine
) -> None:
    write_discovery(
        tmp_path,
        Discovery(
            source_id=clean_test_source,
            newest="2025",
            checked_at=datetime(2026, 1, 1, tzinfo=UTC),
            outcome="confirmed",
        ),
    )
    load_discoveries(discoveries, tmp_path, [clean_test_source])

    write_discovery(
        tmp_path,
        Discovery(
            source_id=clean_test_source,
            newest="2026",
            checked_at=datetime(2026, 9, 23, tzinfo=UTC),
            outcome="confirmed",
        ),
    )
    load_discoveries(discoveries, tmp_path, [clean_test_source])

    with discoveries.connect() as conn:
        rows = conn.execute(
            text("SELECT newest FROM source_discoveries WHERE source_id = :s"),
            {"s": clean_test_source},
        ).fetchall()
    assert [r[0] for r in rows] == ["2026"]


def test_build_report_reads_known_sources_correctly() -> None:
    """Against the real, live-loaded warehouse: today's manual verification, pinned."""
    with Session(get_engine()) as session:
        report = build_report(
            session,
            sources={
                "census_tiger": _source(name="TIGER", fallback="Pinned on purpose."),
                "hud_chas_bulk": _source(name="CHAS bulk", fallback="By hand."),
                "hud_fmr": _source(name="Fair Market Rents", cadence="annual"),
            },
        )

    assert isinstance(report, FreshnessReport)
    by_id = {s.source_id: s for s in report.sources}
    # A hand-imported source has no discovery and records no check: no row exists.
    assert by_id["hud_chas_bulk"].status == "not_tracked"
    assert by_id["hud_chas_bulk"].checked_at is None
    # TIGER is pinned, but since #360 asked about newer years: one found waits as
    # pending, and it is never the edition in use.
    tiger = by_id["census_tiger"]
    assert tiger.checked_at is not None
    assert tiger.status in ("current", "pending", "unreachable")
    if tiger.pending is not None:
        assert tiger.status == "pending" and tiger.pending_from is None
    # HUD FMR: a fiscal year published before it takes effect waits as pending until
    # its 1 October, and is current from then. Pinned to FY2027 pending when written;
    # on 2026-10-01 it took effect, so the check follows the calendar, not one day.
    fmr = by_id["hud_fmr"]
    if fmr.pending is not None:
        assert fmr.status == "pending"
        assert fmr.pending_from == str(fmr_in_force_from(int(fmr.pending)))
        assert fmr_in_force_from(int(fmr.pending)) > date.today()
    else:
        assert fmr.status == "current"


def test_build_report_never_reads_a_sources_notes_field() -> None:
    """MOD-IV's real next-publication date is known only from a private email and must
    stay off every public page — never even reach `Source.notes` in the first place."""
    modiv = _source(
        name="MOD-IV",
        notes="Next publication expected February 2027, per a private email.",
    )
    with Session(get_engine()) as session:
        report = build_report(session, sources={"nj_modiv": modiv})
    body = report.model_dump_json()
    assert "February" not in body
    assert "private email" not in body


def test_build_report_never_publishes_a_sources_fallback() -> None:
    """ARCHITECTURE #211: the plan for the day a source stops answering is internal."""
    with Session(get_engine()) as session:
        report = build_report(
            session, sources={"hud_fmr": _source(fallback="Secret internal route.")}
        )
    assert "Secret internal route" not in report.model_dump_json()


def test_report_carries_the_changelog_version_not_the_package_metadata(
    tmp_path: Path,
) -> None:
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text("## [9.9.9] — 2026-01-01\n")
    with Session(get_engine()) as session:
        report = build_report(session, sources={}, changelog_path=changelog)
    assert report.site_version == "9.9.9"


def test_build_report_lists_only_sources_actually_downloaded() -> None:
    """The footer's set: a configured source never fetched, and the platform's own
    computed layer, have no publisher freshness to report."""
    with Session(get_engine()) as session:
        report = build_report(
            session,
            sources={
                "test_never_fetched": _source(name="Never fetched"),
                "hip_derived": _source(name="Computed by the platform"),
                "hud_fmr": _source(name="Fair Market Rents"),
            },
        )
    assert [s.source_id for s in report.sources] == ["hud_fmr"]


def test_published_dates_come_out_iso_whatever_form_the_publisher_used() -> None:
    assert _published_date("2025-09-11") == "2025-09-11"
    # A Last-Modified header, as NJ's tax-rate workbook answers it.
    assert _published_date("Wed, 11 Mar 2026 18:40:37 GMT") == "2026-03-11"
    assert _published_date(None) is None
    # Unreadable is absent, never printed as it came.
    assert _published_date("sometime last spring") is None


def test_an_outage_reaches_the_page_through_the_normal_acquisition_path(
    tmp_path: Path, clean_test_source: str, discoveries: Engine
) -> None:
    """Acquisition, then the warehouse, then the status the page shows.

    Found in Codex's Milestone 27 review: `write_discovery` used to skip an unreachable
    probe, so the record kept the last success and "Could not reach" was unreachable
    by any real path — `_status` was only ever tested with a hand-made row.
    """
    from datetime import date

    import httpx

    from hip.refresh import acquire
    from hip.sources.census_permits import PermitsAdapter

    class Permits(PermitsAdapter):
        source_id = clean_test_source

        def __init__(self, transport: httpx.MockTransport) -> None:
            super().__init__(states=["NJ"])
            self.probe_transport = transport

        def refs(self, vintage: str | None = None):  # type: ignore[no-untyped-def]
            return []

    def publisher(answer: httpx.Response | Exception) -> httpx.MockTransport:
        def handle(request: httpx.Request) -> httpx.Response:
            if isinstance(answer, Exception):
                raise answer
            return answer

        return httpx.MockTransport(handle)

    stamped = httpx.Response(
        200, headers={"last-modified": "Fri, 20 Feb 2026 12:45:25 GMT"}
    )
    list(
        acquire([Permits(publisher(stamped))], raw_dir=tmp_path, today=date(2026, 9, 23))
    )
    reached = read_discovery(tmp_path, clean_test_source)
    assert reached is not None and reached.outcome == "confirmed"

    # A week later the publisher is down, and this adapter's own idea of the newest
    # release is older than the record's — the record must not fall back to it.
    down = Permits(publisher(httpx.ConnectError("no route")))
    down.newest = "2020"
    list(acquire([down], raw_dir=tmp_path, today=date(2026, 9, 30)))

    load_discoveries(discoveries, tmp_path, [clean_test_source])
    with Session(discoveries) as session:
        row = (
            session.execute(
                text("SELECT * FROM source_discoveries WHERE source_id = :s"),
                {"s": clean_test_source},
            )
            .mappings()
            .one()
        )

    assert _status(dict(row)) == "unreachable"
    # The release it last reached is kept; only the outcome and the check are new.
    assert (row["newest"], row["published"]) == (reached.newest, reached.published)
    assert row["checked_at"] > reached.checked_at


def _report(*lines: tuple[str, str, str | None]) -> FreshnessReport:
    return FreshnessReport(
        site_version="0.23.0",
        generated_at=datetime(2026, 10, 2, tzinfo=UTC),
        sources=[
            SourceFreshness(
                source_id=source_id,
                name=source_id,
                publisher="p",
                cadence="annual",
                coverage="nj_pa",
                status=status,  # type: ignore[arg-type]
                pending=pending,
            )
            for source_id, status, pending in lines
        ],
    )


def test_page_changes_compares_what_a_reader_sees_not_dates() -> None:
    """Whether a quiet week rebuilds the site (ARCHITECTURE #232)."""
    last_week = _report(("bls", "current", None), ("hud_fmr", "pending", "2027"))
    published = last_week.model_dump(mode="json")

    # A week later, every check has a new date and nothing a reader sees has moved.
    later = last_week.model_copy(
        update={"generated_at": datetime(2026, 10, 9, tzinfo=UTC)}
    )
    assert page_changes(published, later) == []

    # Out of reach, and back again, both change the page.
    down = _report(("bls", "unreachable", None), ("hud_fmr", "pending", "2027"))
    assert page_changes(published, down) == ["bls"]
    assert page_changes(down.model_dump(mode="json"), last_week) == ["bls"]

    # So does a release that starts waiting, and a source new to the page.
    waiting = _report(("bls", "pending", "2026"), ("hud_fmr", "pending", "2027"))
    assert page_changes(published, waiting) == ["bls"]
    more = _report(
        *[(s.source_id, s.status, s.pending) for s in last_week.sources],
        ("fred", "not_tracked", None),
    )
    assert page_changes(published, more) == ["fred"]

    # Never published: every line is new.
    assert page_changes(None, last_week) == ["bls", "hud_fmr"]


# --- The publisher's own calendar (#298). ----------------------------------------------


def test_a_release_calendar_is_weekly_or_dated_and_in_order() -> None:
    from pydantic import ValidationError

    from hip.config import ReleaseCalendar

    ReleaseCalendar(url="u", checked=date(2026, 10, 2), weekly="thursday")
    with pytest.raises(ValidationError, match="either weekly or a list"):
        ReleaseCalendar(url="u", checked=date(2026, 10, 2))
    with pytest.raises(ValidationError, match="in order"):
        ReleaseCalendar(
            url="u",
            checked=date(2026, 10, 2),
            dates=[
                {"day": date(2026, 12, 1), "covers": "b"},
                {"day": date(2026, 11, 1), "covers": "a"},
            ],
        )


def test_a_month_precise_release_counts_until_its_month_ends() -> None:
    from hip.config import ReleaseDate
    from hip.warehouse.freshness import _not_yet_past

    march = ReleaseDate(day=date(2027, 3, 1), precision="month", covers="counties")
    assert _not_yet_past(march, date(2027, 3, 20))
    assert not _not_yet_past(march, date(2027, 4, 1))
    day = ReleaseDate(day=date(2026, 10, 28), covers="September 2026")
    assert _not_yet_past(day, date(2026, 10, 28))
    assert not _not_yet_past(day, date(2026, 10, 29))


def test_modiv_never_carries_a_release_calendar() -> None:
    """NJOGIS publishes no schedule; its next date came by email, an inquiry (#370)."""
    from hip.config import load_sources

    sources = load_sources()
    assert sources["nj_modiv"].release_calendar is None
    told = sources["nj_modiv"].inquiries[-1]
    assert told.office == "NJOGIS" and told.via == "email"
    assert told.expected and told.expected.precision == "month"
    assert sources["njgin_parcels"].release_calendar is None
    # Every calendar names where it was read and when.
    for source in sources.values():
        if source.release_calendar:
            assert source.release_calendar.url.startswith("https://")


def test_each_sources_declared_coverage_matches_the_states_its_figures_cover() -> None:
    """Milestone 70: the freshness page tells a Pennsylvania reader which sources serve
    their town from `coverage`, so it may claim no state the loaded figures lack, nor
    leave out one they hold. Read from `fact_metric_observation` only: record tables
    name many of their places without a state."""
    from hip.config import load_sources

    claims = {"nj_pa": {"NJ", "PA"}, "nj": {"NJ"}, "pa": {"PA"}, "national": set()}
    sources = load_sources()
    with Session(get_engine()) as session:
        held = {
            row.source_id: set(row.states)
            for row in session.execute(
                text(
                    """
                    SELECT m.source_id,
                           array_agg(DISTINCT r.state_code) FILTER (
                               WHERE r.state_code IN ('NJ', 'PA')
                           ) AS states
                    FROM fact_metric_observation f
                    JOIN metrics m USING (metric_id)
                    JOIN regions r USING (region_id)
                    GROUP BY m.source_id
                    """
                )
            )
            if row.states
        }
    if not held:
        pytest.skip("no figures loaded")
    wrong = {
        source_id: (sources[source_id].coverage, sorted(states))
        for source_id, states in held.items()
        if source_id in sources
        and source_id != "hip_derived"
        and claims[sources[source_id].coverage] != states
        # National figures may carry a state series too (FRED's days on market).
        and sources[source_id].coverage != "national"
        # Homes on public water is one metric, credited to NJDEP's map, whose
        # Pennsylvania figures come from EPA's (`epa_water_areas`, stg_water_quality).
        and source_id != "njdep_water_areas"
    }
    assert wrong == {}
