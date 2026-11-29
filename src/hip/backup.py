"""Copies of the warehouse in iCloud Drive, and a check that one restores (2026-11-29).

Everything else the site is built from survives this Mac: the code in git, every
download in the R2 archive (#437), the steering files in iCloud Drive. The warehouse did
not: until now its only copy was the Docker volume. `hip backup` writes a `pg_dump` of it
(custom format, compressed, 217 MB on 2026-11-29) into `backups/` under `gate_dir`, so it
syncs to iCloud with the files beside it. iCloud rather than
R2 by the owner's choice (2026-11-29): R2 is already past its free 10 GB, and the copies
cost nothing on the iCloud plan. The weekly refresh runs it after every successful
check (`scripts/scheduled_refresh.py`).

**Cloud-only copies.** The owner keeps this folder out of "Keep Downloaded"
(2026-11-29), so iCloud may hold a dump only in the cloud, a "dataless" file with its
real name and size. Handing such a file to `docker exec` as stdin read 0 bytes, so
`restore_check` asks iCloud for it first (`brctl download`) and waits until it is whole.
After each dump the older ones are offered back to the cloud (`brctl evict`), so this
Mac holds only the newest, about 217 MB; an eviction iCloud declines, such as a file
not yet uploaded, is left for the next week. Eight are kept, two months, about 1.7 GB of
the owner's iCloud plan.

**What is kept** (owner, 2026-11-29): the newest `KEEP` dumps, eight weeks, and the first
dump of each of the newest `MONTHLY` months, a year, about 20 files and 4 GB. The weeks
cover a bad refresh noticed within two months; the months, one noticed late. Restoring
an old one means replaying every refresh since from the R2 archive, so the months are
for a serious problem, not a routine one.

A dump is written under a hidden partial name and renamed only once `pg_dump` has
exited 0 and `pg_restore --list` has read the whole file back, so a half-written file
never sits where a restore would pick it up, and iCloud never syncs one.

`restore_check` is the drill `docs/RUNBOOK.md` asks for: restore a dump into a scratch
database beside the warehouse, compare every table's row count with the live one, and
drop it. Rows added since the dump make a difference; that is expected and reported,
not an error, which is why it returns the comparison rather than judging it. It counts
the `public` schema, which holds all of the project's tables (28 on 2026-11-29); the
other 36 in the database belong to PostGIS's `tiger` and `topology` extensions, which
the restore recreates. First run, 2026-11-29: the dump took 14 s, the restore 17 s, and
all 6,185,848 rows matched.

The Postgres client tools run inside the warehouse's container, where they match the
server's version exactly; this Mac has none installed.
"""

from __future__ import annotations

import os
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from sqlalchemy.engine import make_url

CONTAINER = "hip-postgres"
BACKUP_DIR = "backups"
KEEP = 8
MONTHLY = 12
# `st_flags` bit macOS sets on a file iCloud holds only in the cloud (`SF_DATALESS`).
DATALESS = 0x40000000
SCRATCH_DB = "hip_restore_check"
PREFIX = "hip-"
SUFFIX = ".dump"

Runner = Callable[..., subprocess.CompletedProcess[bytes]]


class BackupError(RuntimeError):
    """A dump or a restore check that did not complete."""


def _identity(database_url: str) -> tuple[str, str]:
    url = make_url(database_url)
    if not url.username or not url.database:
        raise BackupError(f"the database URL names no user or database: {url!r}")
    return url.username, url.database


def dump(
    target_dir: Path,
    database_url: str,
    *,
    today: date | None = None,
    keep: int = KEEP,
    monthly: int = MONTHLY,
    run: Runner = subprocess.run,
) -> Path:
    """Write today's dump into `target_dir`, verify it, and prune to the schedule."""
    user, db = _identity(database_url)
    target_dir.mkdir(parents=True, exist_ok=True)
    final = target_dir / f"{PREFIX}{(today or date.today()).isoformat()}{SUFFIX}"
    partial = target_dir / f".{final.name}.partial"
    try:
        with partial.open("wb") as out:
            done = run(
                ["docker", "exec", CONTAINER, "pg_dump", "-U", user, "-Fc", db],
                stdout=out,
                stderr=subprocess.PIPE,
            )
        if done.returncode != 0:
            raise BackupError(f"pg_dump exited {done.returncode}: {done.stderr.decode()}")
        with partial.open("rb") as head:
            if head.read(5) != b"PGDMP":
                raise BackupError(
                    "pg_dump wrote something that is not a custom-format dump"
                )
        with partial.open("rb") as whole:
            listed = run(
                ["docker", "exec", "-i", CONTAINER, "pg_restore", "--list"],
                stdin=whole,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        if listed.returncode != 0:
            raise BackupError(
                f"pg_restore could not read the dump: {listed.stderr.decode()}"
            )
        partial.replace(final)
    finally:
        partial.unlink(missing_ok=True)
    prune(target_dir, keep=keep, monthly=monthly)
    for older in backups(target_dir)[:-1]:
        run(
            ["brctl", "evict", str(older)], stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
    return final


def ensure_local(
    path: Path,
    *,
    run: Runner = subprocess.run,
    stat: Callable[[Path], os.stat_result] = os.stat,
    wait_s: float = 900,
    poll_s: float = 2,
) -> None:
    """Bring a cloud-only iCloud file down before it is read, or fail saying so."""
    if not getattr(stat(path), "st_flags", 0) & DATALESS:
        return
    asked = run(
        ["brctl", "download", str(path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )
    if asked.returncode != 0:
        raise BackupError(
            f"iCloud would not download {path.name}: {asked.stderr.decode()}"
        )
    deadline = time.monotonic() + wait_s
    while getattr(stat(path), "st_flags", 0) & DATALESS:
        if time.monotonic() > deadline:
            raise BackupError(
                f"{path.name} did not download from iCloud in {wait_s:.0f}s"
            )
        time.sleep(poll_s)


def backups(target_dir: Path) -> list[Path]:
    """This directory's dumps, oldest first (the date in the name sorts them)."""
    if not target_dir.is_dir():
        return []
    return sorted(p for p in target_dir.glob(f"{PREFIX}*{SUFFIX}") if p.is_file())


def kept(dumps: list[Path], *, keep: int = KEEP, monthly: int = MONTHLY) -> set[Path]:
    """The newest `keep`, plus the first of each of the newest `monthly` months."""
    weekly = set(dumps[-keep:]) if keep > 0 else set()
    first_of_month: dict[str, Path] = {}
    for path in dumps:  # oldest first, so the first seen in a month is its first
        month = path.name.removeprefix(PREFIX)[:7]
        first_of_month.setdefault(month, path)
    months = sorted(first_of_month)[-monthly:] if monthly > 0 else []
    return weekly | {first_of_month[m] for m in months}


def prune(target_dir: Path, *, keep: int = KEEP, monthly: int = MONTHLY) -> list[Path]:
    """Delete every dump the schedule does not keep; return what went."""
    every = backups(target_dir)
    keep_these = kept(every, keep=keep, monthly=monthly)
    gone = [p for p in every if p not in keep_these]
    for path in gone:
        path.unlink()
    return gone


@dataclass(frozen=True)
class TableCount:
    table: str
    live: int
    restored: int


def _counts(run: Runner, user: str, db: str) -> dict[str, int]:
    sql = (
        "select format('%s|%s', c.relname, "
        "(xpath('/row/n/text()', query_to_xml(format('select count(*) as n from %I.%I', "
        "n.nspname, c.relname), false, true, '')))[1]::text) "
        "from pg_class c join pg_namespace n on n.oid = c.relnamespace "
        "where c.relkind = 'r' and n.nspname = 'public' order by 1"
    )
    done = run(
        ["docker", "exec", CONTAINER, "psql", "-U", user, "-d", db, "-At", "-c", sql],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if done.returncode != 0:
        raise BackupError(f"counting rows in {db} failed: {done.stderr.decode()}")
    rows = (line.split("|") for line in done.stdout.decode().splitlines() if line)
    return {table: int(n) for table, n in rows}


def restore_check(
    dump_path: Path, database_url: str, *, run: Runner = subprocess.run
) -> list[TableCount]:
    """Restore `dump_path` into a scratch database, count its rows, and drop it."""
    user, db = _identity(database_url)
    ensure_local(dump_path, run=run)

    def psql(command: str) -> None:
        done = run(
            ["docker", "exec", CONTAINER, "psql", "-U", user, "-d", db, "-c", command],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        if done.returncode != 0:
            raise BackupError(f"{command!r} failed: {done.stderr.decode()}")

    psql(f"drop database if exists {SCRATCH_DB}")
    psql(f"create database {SCRATCH_DB}")
    try:
        with dump_path.open("rb") as source:
            restored = run(
                [
                    "docker",
                    "exec",
                    "-i",
                    CONTAINER,
                    "pg_restore",
                    "-U",
                    user,
                    "-d",
                    SCRATCH_DB,
                    "--no-owner",
                    "--exit-on-error",
                ],
                stdin=source,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        if restored.returncode != 0:
            raise BackupError(f"pg_restore failed: {restored.stderr.decode()}")
        live, scratch = _counts(run, user, db), _counts(run, user, SCRATCH_DB)
    finally:
        psql(f"drop database if exists {SCRATCH_DB}")
    return [
        TableCount(table, live.get(table, 0), scratch.get(table, 0))
        for table in sorted(live.keys() | scratch.keys())
    ]
