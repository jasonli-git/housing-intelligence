"""Copies of the warehouse in iCloud Drive, and a check that one restores (2026-11-29).

Everything else the site is built from survives this Mac: the code in git, every
download in the R2 archive (#437), the steering files in iCloud Drive. The warehouse did
not: until now its only copy was the Docker volume. `hip backup` writes a `pg_dump` of it
(custom format, compressed, 207 MB on 2026-11-29) into `backups/` under `gate_dir`, so it
syncs to iCloud with the files beside it, and keeps the newest `KEEP`. iCloud rather than
R2 by the owner's choice (2026-11-29): R2 is already past its free 10 GB, and two copies
cost nothing on the iCloud plan. The weekly refresh runs it after every successful
check (`scripts/scheduled_refresh.py`).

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

import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from sqlalchemy.engine import make_url

CONTAINER = "hip-postgres"
BACKUP_DIR = "backups"
KEEP = 2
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
    run: Runner = subprocess.run,
) -> Path:
    """Write today's dump into `target_dir`, verify it, and keep the newest `keep`."""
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
    prune(target_dir, keep=keep)
    return final


def backups(target_dir: Path) -> list[Path]:
    """This directory's dumps, oldest first (the date in the name sorts them)."""
    if not target_dir.is_dir():
        return []
    return sorted(p for p in target_dir.glob(f"{PREFIX}*{SUFFIX}") if p.is_file())


def prune(target_dir: Path, *, keep: int = KEEP) -> list[Path]:
    """Delete all but the newest `keep` dumps; return what went."""
    every = backups(target_dir)
    gone = every[:-keep] if keep > 0 else every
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
