"""The warehouse's iCloud copies (`hip.backup`), with Docker replaced by a fake."""

from __future__ import annotations

import subprocess
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from hip.backup import (
    DATALESS,
    BackupError,
    backups,
    dump,
    ensure_local,
    kept,
    prune,
    restore_check,
)

URL = "postgresql+psycopg://hip:hip@localhost:5432/hip"


def fake_docker(
    *, dump_bytes: bytes = b"PGDMP rest", dump_code: int = 0, list_code: int = 0
):
    calls: list[list[str]] = []

    def run(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[bytes]:
        calls.append(cmd)
        if "pg_dump" in cmd:
            kwargs["stdout"].write(dump_bytes)
            return subprocess.CompletedProcess(cmd, dump_code, b"", b"dump broke")
        if "--list" in cmd:
            return subprocess.CompletedProcess(cmd, list_code, b"", b"unreadable")
        return subprocess.CompletedProcess(cmd, 0, b"", b"")

    return run, calls


def test_a_dump_is_named_by_date_and_verified(tmp_path: Path) -> None:
    run, calls = fake_docker()
    written = dump(tmp_path, URL, today=date(2026, 11, 29), run=run)
    assert written == tmp_path / "hip-2026-11-29.dump"
    assert written.read_bytes() == b"PGDMP rest"
    assert calls[0][-4:] == ["-U", "hip", "-Fc", "hip"]
    assert "--list" in calls[1]


def test_only_the_newest_two_are_kept(tmp_path: Path) -> None:
    for day in ("2026-11-13", "2026-11-20", "2026-11-27"):
        (tmp_path / f"hip-{day}.dump").write_bytes(b"PGDMP")
    (tmp_path / "notes.txt").write_text("not a dump")
    run, _ = fake_docker()
    dump(tmp_path, URL, today=date(2026, 12, 4), keep=2, monthly=0, run=run)
    assert [p.name for p in backups(tmp_path)] == [
        "hip-2026-11-27.dump",
        "hip-2026-12-04.dump",
    ]
    assert (tmp_path / "notes.txt").exists()


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"dump_code": 1}, "pg_dump exited 1"),
        ({"dump_bytes": b"<html>"}, "not a custom-format dump"),
        ({"list_code": 1}, "could not read the dump"),
    ],
)
def test_a_failed_dump_leaves_the_older_copies_and_no_partial_file(
    tmp_path: Path, kwargs: dict[str, Any], message: str
) -> None:
    for day in ("2026-11-20", "2026-11-27"):
        (tmp_path / f"hip-{day}.dump").write_bytes(b"PGDMP")
    run, _ = fake_docker(**kwargs)
    with pytest.raises(BackupError, match=message):
        dump(tmp_path, URL, today=date(2026, 12, 4), run=run)
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "hip-2026-11-20.dump",
        "hip-2026-11-27.dump",
    ]


def test_prune_with_fewer_than_keep_deletes_nothing(tmp_path: Path) -> None:
    (tmp_path / "hip-2026-11-29.dump").write_bytes(b"PGDMP")
    assert prune(tmp_path, keep=2) == []


def test_a_restore_check_compares_counts_and_always_drops_the_scratch_database(
    tmp_path: Path,
) -> None:
    source = tmp_path / "hip-2026-11-29.dump"
    source.write_bytes(b"PGDMP")
    commands: list[str] = []

    def run(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[bytes]:
        if "-c" in cmd:
            commands.append(cmd[cmd.index("-c") + 1])
        if "-At" in cmd:
            db = cmd[cmd.index("-d") + 1]
            out = b"regions|10\nmetrics|5\n" if db == "hip" else b"regions|9\nmetrics|5\n"
            return subprocess.CompletedProcess(cmd, 0, out, b"")
        return subprocess.CompletedProcess(cmd, 0, b"", b"")

    counts = restore_check(source, URL, run=run)
    assert {(c.table, c.live, c.restored) for c in counts} == {
        ("metrics", 5, 5),
        ("regions", 10, 9),
    }
    assert commands[-1] == "drop database if exists hip_restore_check"


def test_a_failed_restore_still_drops_the_scratch_database(tmp_path: Path) -> None:
    source = tmp_path / "hip-2026-11-29.dump"
    source.write_bytes(b"PGDMP")
    commands: list[str] = []

    def run(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[bytes]:
        if "-c" in cmd:
            commands.append(cmd[cmd.index("-c") + 1])
        code = 1 if "pg_restore" in cmd else 0
        return subprocess.CompletedProcess(cmd, code, b"", b"bad archive")

    with pytest.raises(BackupError, match="pg_restore failed"):
        restore_check(source, URL, run=run)
    assert commands[-1] == "drop database if exists hip_restore_check"


def test_older_dumps_are_offered_back_to_the_cloud_and_the_newest_stays(
    tmp_path: Path,
) -> None:
    for day in ("2026-11-20", "2026-11-27"):
        (tmp_path / f"hip-{day}.dump").write_bytes(b"PGDMP")
    run, calls = fake_docker()
    dump(tmp_path, URL, today=date(2026, 12, 4), run=run)
    evicted = [c[-1] for c in calls if c[:2] == ["brctl", "evict"]]
    assert [Path(e).name for e in evicted] == [
        "hip-2026-11-20.dump",
        "hip-2026-11-27.dump",
    ]


class _Stat:
    def __init__(self, flags: int) -> None:
        self.st_flags = flags


def test_a_cloud_only_dump_is_downloaded_before_it_is_read(tmp_path: Path) -> None:
    """2026-11-29: a dataless file handed to `docker exec` as stdin read 0 bytes."""
    states = iter([DATALESS, DATALESS, DATALESS, 0])
    calls: list[list[str]] = []

    def run(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[bytes]:
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, b"", b"")

    ensure_local(
        tmp_path / "hip-2026-11-29.dump",
        run=run,
        stat=lambda _: _Stat(next(states)),  # type: ignore[arg-type,return-value]
        poll_s=0,
    )
    assert calls == [["brctl", "download", str(tmp_path / "hip-2026-11-29.dump")]]


def test_a_local_dump_is_read_as_it_is(tmp_path: Path) -> None:
    def run(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[bytes]:
        raise AssertionError("nothing to download")

    ensure_local(tmp_path / "x.dump", run=run, stat=lambda _: _Stat(0))  # type: ignore[arg-type,return-value]


def test_a_dump_that_never_arrives_fails_saying_so(tmp_path: Path) -> None:
    def run(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[bytes]:
        return subprocess.CompletedProcess(cmd, 0, b"", b"")

    with pytest.raises(BackupError, match="did not download"):
        ensure_local(
            tmp_path / "x.dump",
            run=run,
            stat=lambda _: _Stat(DATALESS),  # type: ignore[arg-type,return-value]
            wait_s=0,
            poll_s=0,
        )


def test_eight_weeks_and_the_first_of_twelve_months_are_kept() -> None:
    """Owner, 2026-11-29: a year of Fridays, 2026-01-02 to 2026-12-25."""
    start = date(2026, 1, 2).toordinal()
    dumps = [
        Path(f"hip-{date.fromordinal(start + 7 * i).isoformat()}.dump") for i in range(52)
    ]
    names = {p.name for p in kept(dumps)}
    weekly = {p.name for p in dumps[-8:]}
    # November's and December's first Fridays are already among the eight weeks.
    assert len(names) == 18
    assert weekly <= names
    assert sorted(names - weekly) == [
        f"hip-2026-{m:02d}-{d:02d}.dump"
        for m, d in [
            (1, 2),
            (2, 6),
            (3, 6),
            (4, 3),
            (5, 1),
            (6, 5),
            (7, 3),
            (8, 7),
            (9, 4),
            (10, 2),
        ]
    ]


def test_a_thirteenth_month_ages_out(tmp_path: Path) -> None:
    for month in range(1, 13):
        (tmp_path / f"hip-2025-{month:02d}-05.dump").write_bytes(b"PGDMP")
    (tmp_path / "hip-2026-01-02.dump").write_bytes(b"PGDMP")
    gone = prune(tmp_path, keep=1, monthly=12)
    assert [p.name for p in gone] == ["hip-2025-01-05.dump"]
