"""DuckDB session helper.

An infrastructure leaf like ``hip.config``: importable from anywhere, holds no pipeline
logic (ARCHITECTURE #23). It lives here rather than in ``hip.transform`` because
``hip.landing`` needs DuckDB to read shapefiles, and landing importing transform would
run backward along the pipeline.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import duckdb

from hip.config import get_settings


def connect(
    target: str = ":memory:", *, read_only: bool = False
) -> duckdb.DuckDBPyConnection:
    """A DuckDB connection under the project's memory cap.

    DuckDB would otherwise take 80% of the machine's memory; capped, a large join
    spills to disk rather than pushing the Mac into swap (`Settings.duckdb_memory_limit`,
    ARCHITECTURE #573). The cap is SET after connecting, never passed as `config`:
    DuckDB refuses a second connection to a file one process already holds with other
    settings, which is what `hip stage` does after dbt has run in-process (#575). An
    in-memory database is new each time, so it is also given the warehouse's spill
    folder; a file connection spills there by DuckDB's own default.
    """
    settings = get_settings()
    con = duckdb.connect(target, read_only=read_only)
    limit = settings.duckdb_memory_limit.replace("'", "''")
    con.execute(f"SET memory_limit = '{limit}'")
    if target == ":memory:":
        spill = str(settings.duckdb_spill_dir).replace("'", "''")
        con.execute(f"SET temp_directory = '{spill}'")
    return con


@contextmanager
def duckdb_session(
    path: Path | None = None, *, spatial: bool = False
) -> Iterator[duckdb.DuckDBPyConnection]:
    """Open DuckDB, optionally with the spatial extension loaded.

    ``path=None`` opens an in-memory database, which is what transient work (reading a
    shapefile, computing an intersection) wants — the persistent file is for staged
    tables that later stages read.
    """
    target = ":memory:" if path is None else str(path)
    if path is not None:
        path.parent.mkdir(parents=True, exist_ok=True)

    con = connect(target)
    try:
        if spatial:
            # INSTALL is a no-op once the extension is in the local cache; the first
            # call on a clean machine needs network access.
            con.execute("INSTALL spatial")
            con.execute("LOAD spatial")
        yield con
    finally:
        con.close()


def vsizip(archive: Path, member: str) -> str:
    """GDAL virtual path for a file inside a zip, for use with ``ST_Read``.

    Avoids unzipping 500MB of shapefile to disk just to read it once.
    """
    return f"/vsizip/{archive}/{member}"
