"""Acquiring every source without letting one publisher's bad day end the run.

`SourceAdapter.fetch_all` is strict on purpose: it raises, because a single interactive
`hip acquire -s zillow_zhvi` should fail loudly. A *refresh* cannot behave that way. It
runs unattended against twelve publishers, and one of them returning a 404 for a year
that has not been published yet must not stop the other eleven — which is exactly what
happened on 2026-09-06, when a HUD 429 ended a full run partway through.

This module owns that difference. The adapters keep their strict primitive; resilience
and reporting live one level up, the same division that already puts retry and error
wrapping above `_fetch_bytes`.

**What the report is for.** A refresh that says "172 cached" tells you nothing about
whether the platform is current — that was literally true on the day the deployed site
was a Zillow release behind. The distinction that matters is between *asked and told
nothing changed* and *never asked*, so the report keeps them apart.
"""

from __future__ import annotations

import json
import subprocess
import time
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Literal

from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError

from hip.config import REPO_ROOT
from hip.sources.base import (
    Discovery,
    Release,
    ReleaseRef,
    SourceAdapter,
    SourceError,
    read_discovery,
    redact,
    write_discovery,
)
from hip.warehouse.db import get_engine

MIGRATIONS_DIR = REPO_ROOT / "src/hip/warehouse/migrations"
WAREHOUSE_RETRY_WAIT_S = 120


@dataclass(frozen=True)
class RefFailure:
    """One ref that could not be fetched, and why."""

    source_id: str
    key: str
    error: str

    @classmethod
    def of(cls, source_id: str, key: str, exc: BaseException) -> RefFailure:
        # `redact` because a keyed source's failure message carries its URL, and that
        # URL carries the key (#76). The type and the redacted text are kept.
        return cls(source_id, key, f"{type(exc).__name__}: {redact(str(exc))}")


@dataclass
class AcquireReport:
    """What one acquire run did, per outcome rather than per source."""

    releases: list[Release] = field(default_factory=list)
    failures: list[RefFailure] = field(default_factory=list)
    discoveries: list[Discovery] = field(default_factory=list)

    def add(self, outcome: Release | RefFailure | Discovery) -> None:
        """File one outcome of `acquire` under its kind."""
        if isinstance(outcome, RefFailure):
            self.failures.append(outcome)
        elif isinstance(outcome, Discovery):
            self.discoveries.append(outcome)
        else:
            self.releases.append(outcome)

    @property
    def undiscovered(self) -> list[Discovery]:
        """Sources whose publisher could not be asked for a newer release.

        The recorded release still stands, so the run can complete — but "we could not
        ask" is not "there is nothing newer", and the run is partial, as it is for an
        unreachable revalidation.
        """
        return [d for d in self.discoveries if d.outcome == "unreachable"]

    @property
    def fetched(self) -> list[Release]:
        """Refs whose bytes were transferred.

        Deliberately *not* called `downloaded`-means-`changed`. A source with no
        validator is re-fetched on age alone and very often returns byte-identical
        content, which is a transfer and not a change. Whether anything actually moved
        is `changed_shas`, which compares against what was last processed.
        """
        return [r for r in self.releases if not r.from_cache]

    @property
    def revalidated(self) -> list[Release]:
        """Refs the publisher was reached about and called unchanged.

        A confirmed 304 and nothing else. An outage is `unreachable`, because "nobody
        knows" is not "unchanged" — reporting the two the same way let a publisher being
        down look like a clean, current run.
        """
        return [r for r in self.releases if r.revalidation == "confirmed"]

    @property
    def unreachable(self) -> list[Release]:
        """Refs whose publisher could not be reached. The cached bytes still stand."""
        return [r for r in self.releases if r.revalidation == "unreachable"]

    @property
    def unchecked(self) -> list[Release]:
        """Cache hits nobody asked about: a pinned vintage, or a ref with no validator
        that is not yet old enough to re-fetch on age alone."""
        return [
            r for r in self.releases if r.from_cache and r.revalidation == "not_asked"
        ]

    @property
    def shas(self) -> dict[str, str]:
        """What is on disk now, as `source_id/ref.key` -> sha256."""
        return {f"{r.ref.source_id}/{r.ref.key}": r.sha256 for r in self.releases}

    @property
    def total_bytes(self) -> int:
        return sum(r.size_bytes for r in self.releases)

    @property
    def ok(self) -> bool:
        """Nothing failed, and nothing was left in an unknown state."""
        return not self.failures and not self.unreachable and not self.undiscovered


def _revalidation_record(
    source_id: str, fetched: list[Release], recorded: Discovery | None = None
) -> Discovery | None:
    """When the publisher of a source that always serves "the current file" was last
    asked whether it changed (#222, #350).

    Zillow, FRED and FHFA publish no dated releases, so they have no `discover()` and
    nothing recorded when a refresh asked them — the freshness page could say a file
    had not changed, never when it last checked. A refresh that downloaded the file, or
    reached the publisher and heard "unchanged", now records the check like a
    discovery. A source with any dated release is left alone: its record is
    `discover()`'s, and its `newest` names a release this would not know.

    A source whose publisher sends no validators is re-fetched only once its copy is
    older than `revalidate_after` (7 or 30 days), so most weeks nobody is asked and
    nothing is recorded. Until its first re-fetch after #350 it had no record at all,
    and 17 sources that are in fact re-fetched read "not tracked" (#360). With no
    record yet, the last download is the last time the publisher was asked, so that is
    what is recorded: dated by the download, never by this run.
    """
    if not fetched or not all(r.ref.mutable for r in fetched):
        return None
    asked = [r for r in fetched if not r.from_cache or r.revalidation != "not_asked"]
    if not asked:
        if recorded is not None:
            return None
        return Discovery(
            source_id=source_id,
            newest=fetched[0].ref.vintage,
            checked_at=max(r.fetched_at for r in fetched),
        )
    reached = all(r.revalidation != "unreachable" for r in asked)
    return Discovery(
        source_id=source_id,
        newest=fetched[0].ref.vintage,
        checked_at=datetime.now(UTC),
        outcome="confirmed" if reached else "unreachable",
    )


def acquire(
    adapters: Iterable[SourceAdapter],
    *,
    raw_dir: Path,
    vintage: str | None = None,
    force: bool = False,
    today: date | None = None,
) -> Iterator[tuple[SourceAdapter, Release | RefFailure | Discovery]]:
    """Fetch every ref of every adapter, yielding each outcome as it happens.

    Yields rather than returning so a caller can print progress against a 245MB
    download instead of going silent, which is why `fetch_all` yields too.

    Both loops are guarded. `refs()` is not always pure — `HudChasAdapter` derives its
    municipal refs from a release it fetches — so a publisher can fail before a single
    ref exists, and that must be reported as a failure rather than raised.

    **Discovery comes first** (Milestone 26). A source with dated releases is asked for
    anything newer than it has recorded; the answer is written beside the cache and set
    on the adapter, so the refs that follow — and every later stage, which reads the
    record — use it. Skipped when a vintage is named, because naming one is asking for
    exactly that release.
    """
    today = today or datetime.now(UTC).date()
    for adapter in adapters:
        discovery = None
        if vintage is None:
            try:
                discovery = adapter.discover(today)
            except (SourceError, OSError, ValueError) as exc:
                yield adapter, RefFailure.of(adapter.source_id, "discover()", exc)
                discovery = None
            if discovery is not None:
                discovery = _keep_published(
                    discovery, read_discovery(raw_dir, discovery.source_id)
                )
                write_discovery(raw_dir, discovery)
                if discovery.outcome == "confirmed":
                    adapter.newest = discovery.newest
                yield adapter, discovery
        try:
            refs = adapter.refs(vintage)
        except (SourceError, OSError) as exc:
            yield adapter, RefFailure.of(adapter.source_id, "refs()", exc)
            continue
        fetched: list[Release] = []
        for ref in refs:
            try:
                release = adapter.fetch(ref, raw_dir=raw_dir, force=force)
            except (SourceError, OSError) as exc:
                yield adapter, RefFailure.of(adapter.source_id, ref.key, exc)
                continue
            fetched.append(release)
            yield adapter, release
            # Refs that only exist once their parent is on disk — HUD's 571 municipal
            # CHAS files are named by a directory this loop just fetched. Driving
            # `refs()` and `fetch()` directly is what makes this loop resilient, and it
            # is also what made it skip these entirely until `child_refs` existed.
            try:
                children = adapter.child_refs(release, vintage)
            except (SourceError, OSError, ValueError) as exc:
                yield (
                    adapter,
                    RefFailure.of(adapter.source_id, f"{ref.key}/children", exc),
                )
                continue
            for child in children:
                try:
                    yield adapter, adapter.fetch(child, raw_dir=raw_dir, force=force)
                except (SourceError, OSError) as exc:
                    yield adapter, RefFailure.of(adapter.source_id, child.key, exc)
        if adapter.keeps_history:
            for release in fetched:
                record_history(raw_dir, release, adapter.newest)
        # A hand-imported file says when the owner copied it in, not when anyone asked
        # the publisher, so a manual source gets no record from this.
        if (
            vintage is None
            and discovery is None
            and not adapter.manual
            and (
                checked := _revalidation_record(
                    adapter.source_id,
                    fetched,
                    read_discovery(raw_dir, adapter.source_id),
                )
            )
        ):
            write_discovery(raw_dir, checked)


def _keep_published(discovery: Discovery, recorded: Discovery | None) -> Discovery:
    """Carry a release's publication date forward while that release is still newest.

    `_probe_forward` learns `published` only from the probe that *finds* a newer release,
    so every later refresh that finds nothing newer returned `None` — and writing that
    record erased the date the first one had learned. Found building Milestone 27's
    freshness page: the 2026-09-26 refresh wiped Building Permits' 2026-02-20 and IRS
    migration's 2026-03-19. A release's publication date does not change while it stays
    the newest, so the recorded one is still the answer.
    """
    if (
        discovery.published is None
        and recorded is not None
        and recorded.newest == discovery.newest
        and recorded.published is not None
    ):
        return replace(discovery, published=recorded.published)
    return discovery


def collect(
    outcomes: Iterable[tuple[SourceAdapter, Release | RefFailure | Discovery]],
) -> AcquireReport:
    """Drain `acquire` into a report. Separate so a caller can print as it drains."""
    report = AcquireReport()
    for _, outcome in outcomes:
        report.add(outcome)
    return report


# What a scheduler reads. The same three-way split `hip explain` already uses
# (ARCHITECTURE #102), because the answer a cron job needs is not pass/fail: a refresh
# where fifteen sources moved and one publisher was down is a successful refresh whose
# numbers should still deploy.
EXIT_OK = 0
EXIT_FAILED = 1
EXIT_PARTIAL = 3

# The pipeline, in the order each stage's output is the next one's input. `validate` is
# a gate: a non-zero exit there stops the load, and must stop the refresh with it.
STAGES: tuple[str, ...] = (
    "land",
    "stage",
    "geocode",
    "validate",
    "load",
    "analyze",
)


def exit_code(report: AcquireReport, *, pipeline_ran: bool, pipeline_ok: bool) -> int:
    """What the run should exit with.

    A refresh that could not complete its pipeline is a failure, whatever the sources
    did. A refresh that completed with some sources unreachable is partial: the numbers
    are consistent and should deploy, but something needs a human eventually.

    "Unreachable" counts both ways a publisher can be out of contact — a ref that failed
    outright, and one whose revalidation could not reach anyone. The second used to be
    reported as a confirmed cache hit and exited 0, which made an outage look like a
    clean, current run.
    """
    if pipeline_ran and not pipeline_ok:
        return EXIT_FAILED
    if report.failures or report.unreachable or report.undiscovered:
        # An unreachable publisher is partial, not clean. The cached bytes were served,
        # which is right, but nobody knows whether they are current — and a run that
        # reports 0 for that is how an outage becomes invisible.
        return EXIT_PARTIAL
    return EXIT_OK


__all__ = [
    "EXIT_FAILED",
    "EXIT_OK",
    "EXIT_PARTIAL",
    "STAGES",
    "AcquireReport",
    "RefFailure",
    "ReleaseRef",
    "acquire",
    "collect",
    "STATE_FILE",
    "RefreshState",
    "Superseded",
    "exit_code",
    "superseded_releases",
    "MODE_FILE",
    "TRIGGER_FILE",
    "RefreshGate",
    "regenerate_requested",
    "request_regenerate_now",
    "handle_regenerate_request",
]


@dataclass(frozen=True)
class Superseded:
    """One raw release directory nothing refers to any more."""

    source_id: str
    path: Path
    sha256: str
    size_bytes: int


# Beside a source's raw releases when it keeps every one (`SourceAdapter.keeps_history`):
# each release's hash, with the publisher's newest release (MOD-IV's tax year) and when
# it was fetched. What it lists is never superseded.
HISTORY_FILE = "history.json"


def record_history(raw_dir: Path, release: Release, newest: str | None) -> None:
    """Add a kept release to its source's history, once; an entry is never rewritten."""
    path = raw_dir / release.ref.source_id / HISTORY_FILE
    history = json.loads(path.read_text()) if path.exists() else {}
    if release.sha256 in history:
        return
    history[release.sha256] = {
        "newest": newest,
        "fetched_at": release.fetched_at.isoformat(),
    }
    path.write_text(json.dumps(history, indent=2, sort_keys=True) + "\n")


def superseded_releases(raw_dir: Path, cited: set[str]) -> list[Superseded]:
    """Raw directories that are neither current for their ref nor cited by a fact.

    The raw tier is content-addressed and immutable (ARCHITECTURE #10), so a refresh
    never overwrites: it writes a second copy beside the first. That was harmless while
    acquisition was manual and a release only changed when someone re-ran by hand. Under
    a cadence it is unbounded — measured 2026-09-20, one refresh took `data/raw/` from
    264MB of superseded copies to 511MB across 59 directories, 459MB of it three earlier
    Zillow ZHVI files at about 76MB each.

    Two things are kept, and the second is the one that matters:

    * whatever the source index currently points at, which is what the next run answers
      from;
    * **every release a fact cites**, passed in as `cited`. A warehouse row names the
      release its value was read from, and deleting that file would leave a published
      figure whose provenance points at nothing. That is the whole claim of the platform,
      so the rule is a retention rule rather than a "keep the newest N";
    * every release a source's `history.json` lists: a source that keeps its history
      (#426) keeps every file.

    Nothing is deleted here. The caller decides, and `hip prune-raw` shows before it does.
    """
    found: list[Superseded] = []
    for index_path in sorted(raw_dir.glob("*/index.json")):
        source_dir = index_path.parent
        try:
            current = set(json.loads(index_path.read_text()).values())
            history = source_dir / HISTORY_FILE
            if history.exists():
                current |= set(json.loads(history.read_text()))
        except (json.JSONDecodeError, OSError):
            # An unreadable index means we cannot tell what is current, so nothing in
            # this source is safe to remove.
            continue
        for candidate in sorted(source_dir.iterdir()):
            if not candidate.is_dir():
                continue
            manifest = candidate / "manifest.json"
            if not manifest.exists():
                continue
            try:
                sha = json.loads(manifest.read_text())["sha256"]
            except (json.JSONDecodeError, KeyError, OSError):
                continue
            if sha in current or sha in cited:
                continue
            size = sum(f.stat().st_size for f in candidate.rglob("*") if f.is_file())
            found.append(Superseded(source_dir.name, candidate, sha, size))
    return found


# Where the last *completed* refresh is recorded. Beside the raw tier because it
# describes what that tier held when the warehouse was last built from it.
STATE_FILE = "refresh-state.json"


@dataclass(frozen=True)
class RefreshState:
    """What the warehouse was last successfully built from.

    Acquisition and processing are separate steps with separate failure modes, and
    conflating them produced a false all-clear: `fetch` records a download in the raw
    index the moment the bytes land, so if `land`, `validate`, `load` or `analyze` then
    failed, the *next* run saw everything cached, concluded nothing had moved, and
    exited 0 saying "the warehouse already reflects every source". It did not. The
    previous run never finished.

    This is the missing half. The raw index says what was downloaded; this says what was
    downloaded **and processed all the way through**. A run is only allowed to skip the
    pipeline when the two agree.

    Keying on content rather than on "did we transfer bytes" also settles a second
    problem: a source with no validator is re-fetched on age alone and usually returns
    byte-identical content. That is a transfer, not a change, and rebuilding the whole
    warehouse for it defeats the point of asking.
    """

    completed_at: str | None = None
    processed: dict[str, str] = field(default_factory=dict)

    @classmethod
    def read(cls, raw_dir: Path) -> RefreshState:
        path = raw_dir / STATE_FILE
        if not path.exists():
            return cls()
        try:
            data = json.loads(path.read_text())
        except (json.JSONDecodeError, OSError):
            # Unreadable state means "we do not know what was processed", which must
            # mean a full pipeline rather than a skip.
            return cls()
        return cls(
            completed_at=data.get("completed_at"),
            processed=dict(data.get("processed") or {}),
        )

    def write(self, raw_dir: Path, shas: dict[str, str]) -> None:
        """Record a completed run. Called only after every stage has succeeded."""
        raw_dir.mkdir(parents=True, exist_ok=True)
        (raw_dir / STATE_FILE).write_text(
            json.dumps(
                {
                    "completed_at": datetime.now(UTC).isoformat(),
                    "processed": dict(sorted(shas.items())),
                },
                indent=2,
            )
            + "\n"
        )

    def changed(self, shas: dict[str, str]) -> list[str]:
        """Which refs differ from what was last processed, newly present included.

        An empty list is the only thing that licenses skipping the pipeline, and it is
        false whenever the last run did not finish — because then `processed` is either
        empty or describes an older state of the disk.
        """
        return sorted(k for k, sha in shas.items() if self.processed.get(k) != sha)


# Milestone 27's scheduled refresh reaches all the way to a deploy, so two of its steps
# need the owner's say-so rather than running unattended forever: regenerating readings
# costs money, and the owner asked to approve that from either this Mac or their phone,
# switching freely between "ask me" and "just do it".
#
# The file lives outside `data/` — which `hip prune-raw` and a clean `data/` wipe both
# treat as disposable — and under iCloud Drive specifically, so one file is genuinely one
# setting: a Mac-side command and an iPhone Shortcut both read and write the bytes at the
# same synced path, rather than two settings that could disagree. `Settings.gate_dir`
# points there by default and is overridable, the same way every other data location is.
MODE_FILE = "mode.json"
# A plain .txt extension, not something more descriptive like .trigger: iOS Shortcuts'
# Save File action silently forces a .txt extension onto Text content whenever the
# typed extension isn't one it recognizes, and fighting that on every phone that ever
# builds this Shortcut is a worse trade than a slightly less self-explanatory name.
TRIGGER_FILE = "regenerate-now-trigger.txt"


@dataclass(frozen=True)
class RefreshGate:
    """Whether a scheduled refresh may regenerate readings without asking first.

    Two states, not a boolean: `"ask"` and `"auto"` read as what a person chose, where
    `True`/`False` would read as a flag nobody remembers the sense of. Defaults to
    `"ask"` — an unreadable or missing file is not licence to spend money unattended,
    the same reasoning `RefreshState` applies to "was the last run recorded".
    """

    mode: Literal["ask", "auto"] = "ask"

    @classmethod
    def read(cls, gate_dir: Path) -> RefreshGate:
        path = gate_dir / MODE_FILE
        if not path.exists():
            return cls()
        try:
            data = json.loads(path.read_text())
        except (json.JSONDecodeError, OSError):
            return cls()
        mode = data.get("mode")
        return cls(mode=mode if mode in ("ask", "auto") else "ask")

    def write(self, gate_dir: Path) -> None:
        gate_dir.mkdir(parents=True, exist_ok=True)
        (gate_dir / MODE_FILE).write_text(
            json.dumps({"mode": self.mode}, indent=2) + "\n"
        )


def regenerate_requested(gate_dir: Path) -> bool:
    """Whether a "regenerate now" request is waiting to be handled.

    Presence, not content: the trigger carries no timestamp to compare, because the
    thing that makes a *second* tap a *new* event is `handle_regenerate_request`
    deleting the file once the first one is acted on. A launchd agent with `WatchPaths`
    on this exact path fires the instant an iPhone Shortcut's write reaches it through
    iCloud Drive, rather than on a poll.
    """
    return (gate_dir / TRIGGER_FILE).exists()


def request_regenerate_now(gate_dir: Path) -> None:
    """Ask for a regeneration outside the weekly schedule, from the Mac or the phone."""
    gate_dir.mkdir(parents=True, exist_ok=True)
    (gate_dir / TRIGGER_FILE).touch()


def handle_regenerate_request(gate_dir: Path) -> None:
    """Consume a pending "regenerate now" request so it fires exactly once."""
    (gate_dir / TRIGGER_FILE).unlink(missing_ok=True)


def checkout_problem(repo_root: Path) -> str | None:
    """Why this checkout must not run the scheduled refresh, or None when it may.

    The `launchd` agents run the scripts from the working copy they live in, which is
    also where development happens — the owner's, Claude's and Codex's, in one shared
    checkout. A Friday run from a feature branch, or from `main` with work in progress,
    would run that code's pipeline against the one warehouse and deploy it as the public
    site, unreviewed. So only a clean `main` runs. Untracked files count as well as
    edits: a new page directory nobody has committed would still be built.

    No path is exempt. Everything a scheduled run writes is gitignored — `data/`,
    `dist/`, the build caches, `logs/` — and it runs `hip pack` without `--report` so
    as not to rewrite the county reports git tracks. An exemption for those would have
    hidden anyone's unrelated work under `reports/` too.
    """

    def git(*args: str) -> str:
        # Not stripped: a porcelain line starts with its status column, which is a
        # space for an unstaged edit (" M app.py"), and the path starts at column 3.
        return subprocess.run(
            ["git", *args], cwd=repo_root, capture_output=True, text=True, check=True
        ).stdout

    try:
        branch = git("rev-parse", "--abbrev-ref", "HEAD").strip()
        changed = [line[3:] for line in git("status", "--porcelain").splitlines()]
    except (OSError, subprocess.CalledProcessError) as exc:
        return f"git could not be read ({exc})"
    if branch != "main":
        return f"the checkout is on {branch!r}, not main"
    if changed:
        shown = ", ".join(changed[:3]) + (" and more" if len(changed) > 3 else "")
        return f"main has uncommitted work: {shown}"
    return None


def warehouse_problem(
    engine: Engine | None = None, *, sleep: Callable[[float], None] = time.sleep
) -> str | None:
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS_DIR))
    script = ScriptDirectory.from_config(config)
    expected = set(script.get_heads())
    known = {revision.revision for revision in script.walk_revisions()}
    applied = _applied_migrations(engine or get_engine())
    if applied is None:
        sleep(WAREHOUSE_RETRY_WAIT_S)
        applied = _applied_migrations(engine or get_engine())
    if applied is None:
        return "the warehouse could not be read, twice; start it with make db-up"
    if applied == expected:
        return None
    at = ", ".join(sorted(applied)) or "none"
    if applied - known:
        return (
            f"the warehouse is at migration {at}, which this checkout does not have; "
            "merge the branch it was migrated from"
        )
    return (
        f"the warehouse is at migration {at} and this checkout expects "
        f"{', '.join(sorted(expected))}; run make migrate"
    )


def _applied_migrations(engine: Engine) -> set[str] | None:
    try:
        with engine.connect() as connection:
            return set(MigrationContext.configure(connection).get_current_heads())
    except SQLAlchemyError:
        return None
