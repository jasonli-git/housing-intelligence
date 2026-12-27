"""One publisher's bad day must not end an unattended run.

`fetch_all` raises, on purpose: an interactive `hip acquire -s zillow_zhvi` should fail
loudly. A refresh runs against twelve publishers and cannot. On 2026-09-06 a HUD 429
ended a full run partway through, and `census_permits.py` still carries a docstring
promising per-ref isolation that `fetch_all` never provided.
"""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import ClassVar

import pytest
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.pool import StaticPool

from hip import refresh
from hip.sources.base import ReleaseRef, SourceAdapter, SourceError


class Flaky(SourceAdapter):
    """Three refs, of which the middle one fails."""

    source_id: ClassVar[str] = "flaky"
    default_vintage: ClassVar[str] = "2025"

    def __init__(self, *, failing: str = "b", refs_raise: bool = False) -> None:
        self.failing = failing
        self.refs_raise = refs_raise
        self.attempted: list[str] = []

    def refs(self, vintage: str | None = None) -> list[ReleaseRef]:
        if self.refs_raise:
            raise SourceError("flaky: the directory listing itself failed")
        return [
            ReleaseRef(
                source_id=self.source_id,
                layer=layer,
                vintage="2025",
                url=f"https://example.invalid/{layer}.csv",
            )
            for layer in ("a", "b", "c")
        ]

    def _fetch_bytes(self, ref: ReleaseRef, destination: Path) -> None:
        self.attempted.append(ref.layer)
        if ref.layer == self.failing:
            raise SourceError(f"flaky/{ref.layer}: 404 for a year not published yet")
        destination.write_bytes(b"col\n1\n")


def test_a_failing_ref_does_not_stop_the_ones_after_it(tmp_path: Path) -> None:
    adapter = Flaky()
    report = refresh.collect(refresh.acquire([adapter], raw_dir=tmp_path))

    assert [r.ref.layer for r in report.releases] == ["a", "c"]
    assert [f.key for f in report.failures] == ["b@2025"]
    assert adapter.attempted == ["a", "b", "c"], "gave up instead of carrying on"
    assert not report.ok


def test_a_failing_ref_does_not_stop_the_next_source(tmp_path: Path) -> None:
    """The failure that actually happened: one publisher taking out eleven others."""
    first, second = Flaky(failing="a"), Flaky(failing="")
    report = refresh.collect(refresh.acquire([first, second], raw_dir=tmp_path))

    assert len(report.releases) == 5, "the second source did not run"
    assert len(report.failures) == 1


def test_a_source_that_cannot_even_list_its_refs_is_reported(tmp_path: Path) -> None:
    """`refs()` is not always pure — HudChasAdapter fetches to derive municipal refs."""
    report = refresh.collect(
        refresh.acquire([Flaky(refs_raise=True), Flaky(failing="")], raw_dir=tmp_path)
    )

    assert [f.key for f in report.failures] == ["refs()"]
    assert len(report.releases) == 3, "the healthy source did not run"


def test_a_failure_message_never_carries_a_credential(tmp_path: Path) -> None:
    """A keyed source's error text quotes its URL, and that URL quotes the key (#76)."""

    class Keyed(Flaky):
        def _fetch_bytes(self, ref: ReleaseRef, destination: Path) -> None:
            raise SourceError("GET https://api.example.invalid/x?api_key=SECRET failed")

    report = refresh.collect(refresh.acquire([Keyed()], raw_dir=tmp_path))

    assert report.failures, "expected the failures this test is about"
    joined = " ".join(f.error for f in report.failures)
    assert "SECRET" not in joined
    assert "api_key=***" in joined


def test_the_report_separates_being_told_unchanged_from_never_asking(
    tmp_path: Path,
) -> None:
    """The distinction the old "172 cached" hid, and the reason it hid the defect.

    A pinned vintage is a cache hit nobody asked about, which is correct and is not
    evidence of anything. Only a ref the publisher was asked about and called unchanged
    says the platform is current.
    """
    adapter = Flaky(failing="")
    first = refresh.collect(refresh.acquire([adapter], raw_dir=tmp_path))
    assert len(first.fetched) == 3
    assert first.revalidated == [] and first.unchecked == []

    second = refresh.collect(refresh.acquire([adapter], raw_dir=tmp_path))
    assert second.fetched == []
    assert len(second.unchecked) == 3, "a dated vintage should not be revalidated"
    assert second.revalidated == []
    assert second.total_bytes == first.total_bytes
    assert second.ok


def test_force_is_still_force(tmp_path: Path) -> None:
    adapter = Flaky(failing="")
    refresh.collect(refresh.acquire([adapter], raw_dir=tmp_path))
    again = refresh.collect(refresh.acquire([adapter], raw_dir=tmp_path, force=True))

    assert len(again.fetched) == 3


@pytest.mark.parametrize("failing", ["a", "b", "c"])
def test_whichever_ref_fails_the_others_still_land(tmp_path: Path, failing: str) -> None:
    report = refresh.collect(refresh.acquire([Flaky(failing=failing)], raw_dir=tmp_path))

    assert len(report.releases) == 2
    assert len(report.failures) == 1


def test_exit_codes_tell_a_scheduler_what_to_do() -> None:
    """Pass/fail is the wrong shape for the question a cron job asks.

    Fifteen sources moving while one publisher is down is a *successful* refresh whose
    numbers should still deploy — the same three-way split `hip explain` already uses
    for prose (ARCHITECTURE #102). Only a pipeline that could not complete is a failure,
    because then the warehouse is not consistent and nothing should ship from it.
    """
    clean = refresh.AcquireReport()
    partial = refresh.AcquireReport(
        failures=[refresh.RefFailure("hud", "county_34021@current", "429")]
    )

    assert (
        refresh.exit_code(clean, pipeline_ran=True, pipeline_ok=True) == refresh.EXIT_OK
    )
    assert (
        refresh.exit_code(partial, pipeline_ran=True, pipeline_ok=True)
        == refresh.EXIT_PARTIAL
    )
    # A broken pipeline outranks healthy sources: the warehouse is the thing that failed.
    assert (
        refresh.exit_code(clean, pipeline_ran=True, pipeline_ok=False)
        == refresh.EXIT_FAILED
    )
    assert (
        refresh.exit_code(partial, pipeline_ran=True, pipeline_ok=False)
        == refresh.EXIT_FAILED
    )
    # Nothing moved, so nothing ran, and that is a clean result rather than a skip.
    assert (
        refresh.exit_code(clean, pipeline_ran=False, pipeline_ok=True) == refresh.EXIT_OK
    )


def test_the_pipeline_order_is_the_one_make_documents() -> None:
    """`validate` gates the load, so it comes before it and after what it reads."""
    assert refresh.STAGES.index("validate") < refresh.STAGES.index("load")
    assert refresh.STAGES.index("stage") < refresh.STAGES.index("geocode")
    assert refresh.STAGES[0] == "land" and refresh.STAGES[-1] == "analyze"


def _raw_release(raw: Path, source: str, sha: str, *, size: int = 32) -> Path:
    d = raw / source / sha[:16]
    d.mkdir(parents=True, exist_ok=True)
    (d / "data.csv").write_bytes(b"x" * size)
    (d / "manifest.json").write_text(json.dumps({"sha256": sha, "filename": "data.csv"}))
    return d


def _index(raw: Path, source: str, mapping: dict[str, str]) -> None:
    (raw / source).mkdir(parents=True, exist_ok=True)
    (raw / source / "index.json").write_text(json.dumps(mapping))


def test_a_release_a_fact_cites_is_never_superseded(tmp_path: Path) -> None:
    """The rule that makes this a retention policy rather than "keep the newest".

    A warehouse row names the release its value was read from. Deleting that file would
    leave a published figure whose provenance points at nothing, which is the one thing
    the platform claims never happens.
    """
    old, new = "a" * 64, "b" * 64
    _raw_release(tmp_path, "zillow_zhvi", old)
    _raw_release(tmp_path, "zillow_zhvi", new)
    _index(tmp_path, "zillow_zhvi", {"county@current": new})

    assert refresh.superseded_releases(tmp_path, cited={old}) == []
    assert [s.sha256 for s in refresh.superseded_releases(tmp_path, cited=set())] == [old]


def test_the_current_release_is_never_superseded(tmp_path: Path) -> None:
    sha = "c" * 64
    _raw_release(tmp_path, "fred", sha)
    _index(tmp_path, "fred", {"MORTGAGE30US@current": sha})

    assert refresh.superseded_releases(tmp_path, cited=set()) == []


def test_an_unreadable_index_removes_nothing_from_that_source(tmp_path: Path) -> None:
    """Not knowing what is current is a reason to keep everything, not to guess."""
    _raw_release(tmp_path, "bls", "d" * 64)
    (tmp_path / "bls" / "index.json").write_text("{ truncated")

    assert refresh.superseded_releases(tmp_path, cited=set()) == []


def test_it_reports_size_so_a_caller_can_show_the_cost(tmp_path: Path) -> None:
    _raw_release(tmp_path, "zillow_zori", "e" * 64, size=1024)
    _index(tmp_path, "zillow_zori", {"county@current": "f" * 64})

    found = refresh.superseded_releases(tmp_path, cited=set())
    assert len(found) == 1 and found[0].size_bytes >= 1024
    assert found[0].path.exists(), "superseded_releases must not delete anything itself"


# --- Regressions for the review of PR #27 (2026-09-20) -----------------------------
#
# Acquisition was tested; the end-to-end guarantees around it were not, and five of
# them did not hold. Each test below is named for the false claim it stops.


def test_an_unreachable_publisher_is_not_reported_as_unchanged(tmp_path: Path) -> None:
    """The first version merged "told unchanged" with "could not ask", so an outage
    counted as a confirmed cache hit, recorded no failure, and exited 0."""

    class Flaps(Flaky):
        def __init__(self) -> None:
            super().__init__(failing="")
            self.reachable = True

        def refs(self, vintage: str | None = None) -> list[ReleaseRef]:
            return [
                ReleaseRef(
                    source_id=self.source_id,
                    layer="a",
                    vintage="current",
                    url="https://example.invalid/a.csv",
                )
            ]

        def _fetch_bytes(self, ref: ReleaseRef, destination: Path) -> None:
            destination.write_bytes(b"col\n1\n")
            self._last_validators = {"etag": '"v1"'}

        def _revalidate(self, release):  # type: ignore[no-untyped-def]
            return None if not self.reachable else True

    adapter = Flaps()
    refresh.collect(refresh.acquire([adapter], raw_dir=tmp_path))

    adapter.reachable = False
    report = refresh.collect(refresh.acquire([adapter], raw_dir=tmp_path))

    assert len(report.unreachable) == 1
    assert report.revalidated == [], "an outage counted as confirmed unchanged"
    assert not report.ok
    assert (
        refresh.exit_code(report, pipeline_ran=True, pipeline_ok=True)
        == refresh.EXIT_PARTIAL
    ), "an outage exited 0"


def test_child_refs_are_acquired_by_the_resilient_path(tmp_path: Path) -> None:
    """Expansion lived in an overridden `fetch_all`, which this loop bypasses — so it
    silently stopped acquiring HUD's 571 municipal CHAS files, and the acquire log said
    22 hud_chas refs where there should have been 593."""

    class Directory(Flaky):
        def refs(self, vintage: str | None = None) -> list[ReleaseRef]:
            return [
                ReleaseRef(
                    source_id=self.source_id,
                    layer="mcds",
                    vintage="2025",
                    url="https://example.invalid/mcds.json",
                )
            ]

        def child_refs(self, release, vintage=None):  # type: ignore[no-untyped-def]
            if release.ref.layer != "mcds":
                return []
            return [
                ReleaseRef(
                    source_id=self.source_id,
                    layer=f"mcd_{n}",
                    vintage="2025",
                    url=f"https://example.invalid/{n}.json",
                )
                for n in (1, 2)
            ]

    report = refresh.collect(refresh.acquire([Directory(failing="")], raw_dir=tmp_path))

    assert [r.ref.layer for r in report.releases] == ["mcds", "mcd_1", "mcd_2"]


def test_a_child_that_fails_does_not_take_its_siblings(tmp_path: Path) -> None:
    class Directory(Flaky):
        def refs(self, vintage: str | None = None) -> list[ReleaseRef]:
            return [
                ReleaseRef(
                    source_id=self.source_id,
                    layer="mcds",
                    vintage="2025",
                    url="https://example.invalid/mcds.json",
                )
            ]

        def child_refs(self, release, vintage=None):  # type: ignore[no-untyped-def]
            if release.ref.layer != "mcds":
                return []
            return [
                ReleaseRef(
                    source_id=self.source_id,
                    layer=f"mcd_{n}",
                    vintage="2025",
                    url=f"https://example.invalid/{n}.json",
                )
                for n in (1, 2, 3)
            ]

    report = refresh.collect(
        refresh.acquire([Directory(failing="mcd_2")], raw_dir=tmp_path)
    )

    assert [r.ref.layer for r in report.releases] == ["mcds", "mcd_1", "mcd_3"]
    assert [f.key for f in report.failures] == ["mcd_2@2025"]


def test_identical_bytes_are_not_a_change(tmp_path: Path) -> None:
    """A source with no validator is re-fetched on age alone and usually returns exactly
    what it returned last time. That is a transfer, not a reason to rebuild everything."""
    adapter = Flaky(failing="")
    first = refresh.collect(refresh.acquire([adapter], raw_dir=tmp_path))
    state = refresh.RefreshState()
    state.write(tmp_path, first.shas)

    again = refresh.collect(refresh.acquire([adapter], raw_dir=tmp_path, force=True))

    assert len(again.fetched) == 3, "expected a re-transfer, which is the premise"
    assert refresh.RefreshState.read(tmp_path).changed(again.shas) == [], (
        "identical bytes reported as an upstream change"
    )


def test_a_failed_pipeline_is_not_recorded_as_processed(tmp_path: Path) -> None:
    """The false all-clear. `fetch` records a download the moment the bytes land, so a
    run whose pipeline then failed left everything looking cached — and the next run
    exited 0 saying the warehouse already reflected every source. It did not."""
    adapter = Flaky(failing="")
    report = refresh.collect(refresh.acquire([adapter], raw_dir=tmp_path))

    # The pipeline failed, so nothing is written. This is the whole fix.
    state = refresh.RefreshState.read(tmp_path)
    assert state.completed_at is None
    assert state.changed(report.shas) == sorted(report.shas), (
        "a run that never completed looked already-processed"
    )

    # The retry sees the same cached bytes and must still rebuild.
    retry = refresh.collect(refresh.acquire([adapter], raw_dir=tmp_path))
    assert retry.fetched == [], "the premise: nothing to re-download"
    assert refresh.RefreshState.read(tmp_path).changed(retry.shas) != []

    # Only a completed run licenses the skip.
    refresh.RefreshState().write(tmp_path, retry.shas)
    assert refresh.RefreshState.read(tmp_path).changed(retry.shas) == []


def test_unreadable_state_forces_a_rebuild(tmp_path: Path) -> None:
    """Not knowing what was processed has to mean "process it", never "skip it"."""
    adapter = Flaky(failing="")
    report = refresh.collect(refresh.acquire([adapter], raw_dir=tmp_path))
    (tmp_path / refresh.STATE_FILE).write_text("{ truncated")

    assert refresh.RefreshState.read(tmp_path).changed(report.shas) != []


def test_a_missing_gate_defaults_to_asking(tmp_path: Path) -> None:
    """An unwritten or unreadable setting must never read as licence to spend money."""
    assert refresh.RefreshGate.read(tmp_path).mode == "ask"

    (tmp_path / refresh.MODE_FILE).write_text("{ truncated")
    assert refresh.RefreshGate.read(tmp_path).mode == "ask"

    (tmp_path / refresh.MODE_FILE).write_text(json.dumps({"mode": "orbital"}))
    assert refresh.RefreshGate.read(tmp_path).mode == "ask"


def test_the_gate_round_trips_through_the_same_file_either_side_writes(
    tmp_path: Path,
) -> None:
    """One file, one setting: a Mac command and an iPhone Shortcut both write it whole."""
    refresh.RefreshGate(mode="auto").write(tmp_path)
    assert refresh.RefreshGate.read(tmp_path).mode == "auto"

    # The Shortcut side: overwriting the whole file, not patching a field.
    (tmp_path / refresh.MODE_FILE).write_text(json.dumps({"mode": "ask"}) + "\n")
    assert refresh.RefreshGate.read(tmp_path).mode == "ask"


def test_a_regenerate_request_is_presence_not_content(tmp_path: Path) -> None:
    """No timestamp to compare: a second tap has to be a new event some other way."""
    assert refresh.regenerate_requested(tmp_path) is False

    refresh.request_regenerate_now(tmp_path)
    assert refresh.regenerate_requested(tmp_path) is True

    refresh.handle_regenerate_request(tmp_path)
    assert refresh.regenerate_requested(tmp_path) is False


def test_handling_an_absent_request_does_not_raise(tmp_path: Path) -> None:
    """A launchd agent firing twice for one write must not crash the second time."""
    refresh.handle_regenerate_request(tmp_path)  # nothing to consume; must not raise
    assert refresh.regenerate_requested(tmp_path) is False


def _repo(tmp_path: Path) -> Path:
    """A throwaway git repository on a clean `main`, with one tracked file."""
    import subprocess

    def git(*args: str) -> None:
        subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
            cwd=tmp_path,
            check=True,
            capture_output=True,
        )

    git("init", "-q", "-b", "main")
    (tmp_path / "app.py").write_text("x = 1\n")
    (tmp_path / "reports").mkdir()
    (tmp_path / "reports" / "county.md").write_text("old\n")
    git("add", ".")
    git("commit", "-q", "-m", "start")
    return tmp_path


def test_only_a_clean_main_may_run_the_schedule(tmp_path: Path) -> None:
    """The scheduled scripts run from the checkout development happens in."""
    import subprocess

    repo = _repo(tmp_path)
    assert refresh.checkout_problem(repo) is None

    # No path is exempt: the schedule writes nothing git tracks, so a change even to a
    # generated report is someone's work.
    (repo / "reports" / "county.md").write_text("new\n")
    assert "reports/county.md" in (refresh.checkout_problem(repo) or "")
    subprocess.run(["git", "checkout", "-q", "reports"], cwd=repo, check=True)

    (repo / "app.py").write_text("x = 2\n")
    assert "uncommitted work: app.py" in (refresh.checkout_problem(repo) or "")
    subprocess.run(["git", "checkout", "-q", "app.py"], cwd=repo, check=True)

    # An untracked page would be built into the site just the same.
    (repo / "page.tsx").write_text("export {}\n")
    assert "page.tsx" in (refresh.checkout_problem(repo) or "")
    (repo / "page.tsx").unlink()

    subprocess.run(["git", "checkout", "-q", "-b", "feature"], cwd=repo, check=True)
    assert refresh.checkout_problem(repo) == "the checkout is on 'feature', not main"


def test_a_directory_that_is_not_a_repository_may_not_run(tmp_path: Path) -> None:
    assert (refresh.checkout_problem(tmp_path) or "").startswith("git could not be read")


def test_a_current_file_source_records_when_its_publisher_was_last_asked(
    tmp_path: Path,
) -> None:
    """Zillow, FRED and FHFA have no `discover()`, so a refresh that asked them whether
    their file changed recorded nothing the freshness page could date (#222, #350)."""
    from hip.sources.base import read_discovery

    class Current(Flaky):
        def __init__(self) -> None:
            super().__init__(failing="")
            self.reachable = True

        def refs(self, vintage: str | None = None) -> list[ReleaseRef]:
            return [
                ReleaseRef(
                    source_id=self.source_id,
                    layer="a",
                    vintage="current",
                    url="https://example.invalid/a.csv",
                )
            ]

        def _fetch_bytes(self, ref: ReleaseRef, destination: Path) -> None:
            destination.write_bytes(b"col\n1\n")
            self._last_validators = {"etag": '"v1"'}

        def _revalidate(self, release):  # type: ignore[no-untyped-def]
            return None if not self.reachable else True

    adapter = Current()
    refresh.collect(refresh.acquire([adapter], raw_dir=tmp_path))
    first = read_discovery(tmp_path, adapter.source_id)
    assert first is not None
    assert (first.newest, first.outcome) == ("current", "confirmed")

    adapter.reachable = False
    refresh.collect(refresh.acquire([adapter], raw_dir=tmp_path))
    second = read_discovery(tmp_path, adapter.source_id)
    assert second is not None and second.outcome == "unreachable"


def test_a_source_refetched_on_age_is_dated_by_its_last_download(tmp_path: Path) -> None:
    """A publisher that sends no validators is asked only when the copy ages out, so a
    week that asks nobody still has a last check to show: the download (#360)."""
    from datetime import timedelta

    from hip.sources.base import read_discovery, write_discovery

    class Aging(Flaky):
        revalidate_after = timedelta(days=30)

        def __init__(self) -> None:
            super().__init__(failing="")

        def refs(self, vintage: str | None = None) -> list[ReleaseRef]:
            return [
                ReleaseRef(
                    source_id=self.source_id,
                    layer="a",
                    vintage="current",
                    url="https://example.invalid/a.csv",
                )
            ]

        def _fetch_bytes(self, ref: ReleaseRef, destination: Path) -> None:
            destination.write_bytes(b"col\n1\n")
            self._last_validators = {}

    adapter = Aging()
    refresh.collect(refresh.acquire([adapter], raw_dir=tmp_path))
    downloaded = read_discovery(tmp_path, adapter.source_id)
    assert downloaded is not None

    # The record is lost (or predates #350); the next run asks nobody, and still
    # records the download rather than claiming a check today.
    (tmp_path / adapter.source_id / "releases.json").unlink()
    refresh.collect(refresh.acquire([adapter], raw_dir=tmp_path))
    seeded = read_discovery(tmp_path, adapter.source_id)
    assert seeded is not None and seeded.checked_at <= downloaded.checked_at

    # A real check already recorded is never replaced by an older download.
    later = replace(seeded, checked_at=seeded.checked_at + timedelta(days=3))
    write_discovery(tmp_path, later)
    refresh.collect(refresh.acquire([adapter], raw_dir=tmp_path))
    kept = read_discovery(tmp_path, adapter.source_id)
    assert kept is not None and kept.checked_at == later.checked_at


def test_a_hand_imported_source_records_no_check(tmp_path: Path) -> None:
    """Copying in the owner's file is not asking the publisher anything."""
    from hip.sources.base import read_discovery

    class Manual(Flaky):
        manual = True

        def __init__(self) -> None:
            super().__init__(failing="")

        def refs(self, vintage: str | None = None) -> list[ReleaseRef]:
            return [
                ReleaseRef(
                    source_id=self.source_id,
                    layer="a",
                    vintage="current",
                    url="https://example.invalid/a.csv",
                )
            ]

        def fetch(self, ref, *, raw_dir, force=False):  # type: ignore[no-untyped-def]
            from hip.sources.base import Release

            return Release(
                ref=ref,
                path=raw_dir / "a.csv",
                sha256="0" * 64,
                size_bytes=1,
                fetched_at=datetime.now(UTC),
            )

    adapter = Manual()
    refresh.collect(refresh.acquire([adapter], raw_dir=tmp_path))
    assert read_discovery(tmp_path, adapter.source_id) is None


def test_a_dated_source_is_left_to_its_own_discovery(tmp_path: Path) -> None:
    """A release with a year in it is `discover()`'s to record: this would not know
    which release is newest."""
    from hip.sources.base import read_discovery

    class Dated(Flaky):
        def __init__(self) -> None:
            super().__init__(failing="")

        def refs(self, vintage: str | None = None) -> list[ReleaseRef]:
            return [
                ReleaseRef(
                    source_id=self.source_id,
                    layer="a",
                    vintage="2025",
                    url="https://example.invalid/a.csv",
                )
            ]

        def _fetch_bytes(self, ref: ReleaseRef, destination: Path) -> None:
            destination.write_bytes(b"col\n1\n")

    adapter = Dated()
    refresh.collect(refresh.acquire([adapter], raw_dir=tmp_path))
    assert read_discovery(tmp_path, adapter.source_id) is None


def test_a_source_that_keeps_its_history_keeps_every_release_it_lists(
    tmp_path: Path,
) -> None:
    """MOD-IV's tax years are replaced in place by the publisher, so each file kept here
    is the only copy of that year (ARCHITECTURE #426)."""
    year_2024, year_2025, stray = "a" * 64, "b" * 64, "c" * 64
    for sha in (year_2024, year_2025, stray):
        _raw_release(tmp_path, "nj_modiv", sha)
    _index(tmp_path, "nj_modiv", {"statewide@current": year_2025})
    (tmp_path / "nj_modiv" / refresh.HISTORY_FILE).write_text(
        json.dumps({year_2024: {"newest": "2024"}, year_2025: {"newest": "2025"}})
    )
    assert [s.sha256 for s in refresh.superseded_releases(tmp_path, cited=set())] == [
        stray
    ]


def test_a_kept_release_is_recorded_once_with_its_year(tmp_path: Path) -> None:
    from datetime import UTC, datetime

    from hip.sources.base import Release, ReleaseRef

    ref = ReleaseRef(source_id="nj_modiv", layer="statewide", vintage="current", url="u")
    first = Release(
        ref=ref,
        path=tmp_path,
        sha256="a" * 64,
        size_bytes=1,
        fetched_at=datetime(2026, 10, 1, tzinfo=UTC),
    )
    (tmp_path / "nj_modiv").mkdir()
    refresh.record_history(tmp_path, first, "2024")
    refresh.record_history(tmp_path, first, "2025")  # a later run never rewrites it
    history = json.loads((tmp_path / "nj_modiv" / refresh.HISTORY_FILE).read_text())
    assert history == {
        "a" * 64: {"newest": "2024", "fetched_at": "2026-10-01T00:00:00+00:00"}
    }


def _database_at(revision: str | None) -> Engine:
    engine = create_engine("sqlite://", poolclass=StaticPool)
    if revision is not None:
        with engine.begin() as connection:
            connection.execute(text("CREATE TABLE alembic_version (version_num TEXT)"))
            connection.execute(
                text("INSERT INTO alembic_version VALUES (:r)"), {"r": revision}
            )
    return engine


def test_a_warehouse_at_the_newest_migration_may_refresh() -> None:
    newest = max(
        path.name[:4] for path in (refresh.MIGRATIONS_DIR / "versions").glob("0*.py")
    )
    assert refresh.warehouse_problem(_database_at(newest)) is None
    assert refresh.warehouse_problem(_database_at("0040")) == (
        f"the warehouse is at migration 0040 and this checkout expects {newest}; "
        "run make migrate"
    )
    never = refresh.warehouse_problem(_database_at(None)) or ""
    assert "at migration none" in never and "run make migrate" in never


def test_a_warehouse_ahead_of_the_checkout_is_not_told_to_migrate() -> None:
    ahead = refresh.warehouse_problem(_database_at("9999")) or ""
    assert "merge the branch it was migrated from" in ahead
    assert "make migrate" not in ahead


def test_a_warehouse_that_cannot_be_read_is_tried_twice() -> None:
    down = create_engine("postgresql+psycopg://hip:hip@127.0.0.1:1/hip")
    waits: list[float] = []
    problem = refresh.warehouse_problem(down, sleep=waits.append) or ""
    assert "could not be read, twice" in problem
    assert waits == [refresh.WAREHOUSE_RETRY_WAIT_S]
