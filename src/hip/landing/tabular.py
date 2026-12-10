"""CSV → Parquet. Pure transcoding, like the shapefile lander.

Column names are preserved verbatim, including Zillow's ~318 date columns. Reshaping is
dbt's job at the `stage` stage; keeping landing dumb is what makes it re-runnable from
`data/raw/` when a modelling bug is found, without re-downloading 245MB.
"""

from __future__ import annotations

import functools
import hashlib
import inspect
import json
import sys
import tempfile
import zipfile
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

from hip.duck import duckdb_session
from hip.landing.shapefile import LandedTable
from hip.sources.base import Release, SourceAdapter

# How much of a worksheet to ask for. Wider and taller than any sheet these sources
# publish, because `read_xlsx` silently under-reads when left to infer the range.
XLSX_RANGE = "A1:BZ900"


def land_xlsx_records(
    release: Release,
    adapter: type[SourceAdapter],
    *,
    parquet_dir: Path,
    overwrite: bool = False,
) -> LandedTable:
    """Read the publisher's sparse workbook without the generic 900-row range."""
    return _land_records(
        release,
        lambda: adapter.xlsx_records(release.path, release.ref),
        parquet_dir=parquet_dir,
        overwrite=overwrite,
    )


def parquet_path(release: Release, parquet_dir: Path) -> Path:
    ref = release.ref
    name = f"{ref.layer}_{ref.scope}" if ref.scope else ref.layer
    return parquet_dir / ref.source_id / ref.vintage / f"{name}.parquet"


def _stamp_path(out: Path) -> Path:
    """Where the sha256 of the release that produced `out` is recorded."""
    return out.with_suffix(".parquet.src")


@functools.cache
def _adapter_code(source_id: str) -> str:
    """A hash of the code that turns a source's files into rows, for the stamp.

    The release's sha256 alone says nothing of the adapter reading it. Milestone 63
    taught EIA-861's records to carry the counties each utility serves; the raw file was
    unchanged, so every run skipped it and Pennsylvania's utilities never landed, here
    or on any machine after the merge. The adapter's own classes (not `SourceAdapter`,
    whose fetching shapes no row) are hashed, so any edit to them lands once more.

    Their whole modules, not the classes alone: on 2026-12-10 a fix to the dates in
    `nj_civil_boundaries`' module-level tables changed no class, so `hip land` kept the
    old Parquet and the warehouse kept the old dates until it was re-landed by hand.
    """
    from hip.sources.registry import SOURCE_CLASSES

    cls = SOURCE_CLASSES.get(source_id)
    if cls is None:
        return ""
    code = hashlib.sha256()
    modules = dict.fromkeys(
        klass.__module__
        for klass in cls.__mro__
        if klass is not SourceAdapter and klass.__module__.startswith("hip.sources")
    )
    for name in modules:
        code.update(inspect.getsource(sys.modules[name]).encode())
    return code.hexdigest()[:16]


def _code_path(out: Path) -> Path:
    """Where `_adapter_code` is recorded. Beside `.parquet.src`, never in it: staging
    models and `hip archive` read that file as the release's sha256 alone."""
    return out.with_suffix(".parquet.code")


def needs_landing(release: Release, out: Path, overwrite: bool) -> bool:
    """Whether `out` must be rebuilt from `release`.

    The existence check alone was wrong, and silently. `parquet_path` keys on the
    release's *vintage*, and for every source whose vintage is the literal string
    `current` — Zillow, FHFA, FRED, BLS, MOD-IV — successive releases map to one path.
    So a genuinely new release landed on top of an existing file, found it present, and
    was skipped: `hip land` registered the new release in `source_releases` while the
    Parquet behind it stayed whatever it was the first time.

    Measured on 2026-09-06: Zillow's August release carried a `2026-07-31` column that
    the raw tier had correctly stored and the warehouse never saw, because
    `data/parquet/zillow_zhvi/current/county.parquet` still had the mtime of the
    previous month's run. The raw tier is content-addressed and got this right; the
    landing tier keyed on a mutable string and did not.

    Fixed by recording the producing release's sha256 beside the Parquet and comparing
    against it, which keeps the skip — transcoding 1.1GB of MOD-IV on every run is a
    real cost — while making it answer the right question. Since Milestone 63 the
    adapter's code hash sits beside it (`_adapter_code`, `.parquet.code`), so a file
    whose records are now read differently lands again; one with no hash lands once.
    """
    if overwrite or not out.exists():
        return True
    stamp = _stamp_path(out)
    if not stamp.exists():
        # Landed before stamps existed. Rebuild once, so the stamp is written and
        # every later run can trust it.
        return True
    if stamp.read_text().strip() != release.sha256:
        return True
    code = _code_path(out)
    return not code.exists() or code.read_text().strip() != _adapter_code(
        release.ref.source_id
    )


def record_landed(release: Release, out: Path) -> None:
    """Note which release produced `out`, for `needs_landing` to compare against."""
    _stamp_path(out).write_text(release.sha256 + "\n")
    _code_path(out).write_text(_adapter_code(release.ref.source_id) + "\n")


# A UTF-8 byte-order mark, as the first column's name reads once a file is decoded as
# latin-1 (or as UTF-8 that keeps it). IRS SOI's 2023-24 migration files open with one,
# which named their first column "\u00ef\u00bb\u00bfy1_statefips" and broke the staging
# models that read every year together (2026-11-20).
_BOMS = ("\u00ef\u00bb\u00bf", "\ufeff")


def _without_bom(name: str) -> str:
    for bom in _BOMS:
        if name.startswith(bom):
            return name[len(bom) :]
    return name


def land_csv(
    release: Release,
    *,
    parquet_dir: Path,
    overwrite: bool = False,
    csv_options: str = "",
    encoding: str = "latin-1",
    required_columns: tuple[str, ...] = (),
) -> LandedTable:
    """Transcode one CSV to Parquet, letting DuckDB infer types over the whole file.

    `required_columns` (the adapter's) must all be in the header, or nothing is landed.
    """
    out = parquet_path(release, parquet_dir)
    out.parent.mkdir(parents=True, exist_ok=True)

    with duckdb_session() as con:
        if needs_landing(release, out, overwrite):
            if required_columns:
                header = {
                    _without_bom(row[0])
                    for row in con.execute(
                        f"DESCRIBE SELECT * FROM read_csv('{release.path}', header=true, "
                        f"encoding='{encoding}'{csv_options})"
                    ).fetchall()
                }
                missing = [c for c in required_columns if c not in header]
                if missing:
                    raise ValueError(
                        f"{release.ref.source_id}/{release.ref.key}: the file has no "
                        f"{', '.join(missing)} column; its layout changed or it is an "
                        f"error page, so it is refused rather than landed "
                        f"(columns: {', '.join(sorted(header))})"
                    )
            # sample_size=-1: Zillow's leading rows are frequently empty for newer
            # geographies, and a sampled inference reads those columns as VARCHAR and
            # then silently drops every value that will not cast.
            # encoding: latin-1 unless the adapter says otherwise. IRS SOI files carry
            # non-UTF-8 bytes in county names (line 2333 of countyinflow2122.csv), which
            # aborts a UTF-8 read outright; latin-1 decodes every byte, so no row is
            # dropped. Wikidata's names are UTF-8 and would land garbled (2026-10-23).
            read = (
                f"read_csv('{release.path}', header=true, sample_size=-1, "
                f"encoding='{encoding}'{csv_options})"
            )
            # A byte-order mark is not part of the first column's name: it is dropped.
            described = con.execute(f"DESCRIBE SELECT * FROM {read}").fetchall()
            names = [row[0] for row in described]

            def quote(name: str) -> str:
                return '"' + name.replace('"', '""') + '"'

            def select(name: str) -> str:
                clean = _without_bom(name)
                if clean == name:
                    return quote(name)
                return f"{quote(name)} AS {quote(clean)}"

            columns = ", ".join(select(n) for n in names)
            con.execute(
                f"COPY (SELECT {columns} FROM {read}) "
                f"TO '{out}' (FORMAT PARQUET, COMPRESSION ZSTD)"
            )
            record_landed(release, out)
        result = con.execute(
            "SELECT count(*) FROM read_parquet(?)", [str(out)]
        ).fetchone()

    return LandedTable(
        source_id=release.ref.source_id,
        layer=release.ref.layer,
        vintage=release.ref.vintage,
        scope=release.ref.scope,
        path=out,
        row_count=int(result[0]) if result else 0,
    )


def land_parquet(
    release: Release, *, parquet_dir: Path, overwrite: bool = False
) -> LandedTable:
    """A source that is Parquet already (Overture, Milestone 60): copied as it is, so
    staging reads every source from the same place."""
    out = parquet_path(release, parquet_dir)
    out.parent.mkdir(parents=True, exist_ok=True)
    with duckdb_session() as con:
        if needs_landing(release, out, overwrite):
            con.execute(
                f"COPY (SELECT * FROM read_parquet('{release.path}')) "
                f"TO '{out}' (FORMAT PARQUET, COMPRESSION ZSTD)"
            )
            record_landed(release, out)
        result = con.execute(
            "SELECT count(*) FROM read_parquet(?)", [str(out)]
        ).fetchone()
    return LandedTable(
        source_id=release.ref.source_id,
        layer=release.ref.layer,
        vintage=release.ref.vintage,
        scope=release.ref.scope,
        path=out,
        row_count=int(result[0]) if result else 0,
    )


def land_ndjson(
    release: Release,
    *,
    parquet_dir: Path,
    overwrite: bool = False,
    row_group_size: int | None = None,
) -> LandedTable:
    """Transcode newline-delimited JSON to Parquet without going through Python.

    `land_json` parses the whole payload into Python objects, which is fine for the
    hundred-row responses HUD and FRED return and impossible for 3.48M parcels. DuckDB
    streams NDJSON straight to Parquet, so peak memory is a scan buffer rather than the
    file. The adapter has already flattened each line to one object, so there is no
    `to_records` step to run.
    """
    out = parquet_path(release, parquet_dir)
    out.parent.mkdir(parents=True, exist_ok=True)

    with duckdb_session() as con:
        # A layer of polygons lands in small row groups (`row_group_size`): DuckDB
        # spreads a scan over row groups, and a 58,000-row layer in one group repaired
        # its invalid polygons on one core for twelve minutes, against 13.5 seconds on
        # ten (Milestone 40).
        groups = f", ROW_GROUP_SIZE {row_group_size}" if row_group_size else ""
        if needs_landing(release, out, overwrite):
            # sample_size=-1 for the same reason as the CSV lander: MOD-IV leaves
            # numeric columns null for long runs of unmatched parcels, and a sampled
            # inference types them as VARCHAR and then drops every value that will
            # not cast.
            con.execute(
                f"""
                COPY (
                    SELECT * FROM read_json_auto('{release.path}',
                                                 format='newline_delimited',
                                                 sample_size=-1)
                ) TO '{out}' (FORMAT PARQUET, COMPRESSION ZSTD{groups})
                """
            )
            record_landed(release, out)
        result = con.execute(
            "SELECT count(*) FROM read_parquet(?)", [str(out)]
        ).fetchone()

    return LandedTable(
        source_id=release.ref.source_id,
        layer=release.ref.layer,
        vintage=release.ref.vintage,
        scope=release.ref.scope,
        path=out,
        row_count=int(result[0]) if result else 0,
    )


def land_json(
    release: Release,
    adapter: type[SourceAdapter],
    *,
    parquet_dir: Path,
    overwrite: bool = False,
) -> LandedTable:
    """Transcode a JSON API response to Parquet via the adapter's row shape.

    The adapter owns the flattening (`to_records`), because every JSON API nests its
    data differently and that is publisher knowledge. Landing still adds no business
    logic: it writes exactly the rows the adapter reports, with the keys it reports.
    """
    return _land_records(
        release,
        lambda: adapter.to_records(json.loads(release.path.read_text()), release.ref),
        parquet_dir=parquet_dir,
        overwrite=overwrite,
    )


def land_pdf(
    release: Release,
    adapter: type[SourceAdapter],
    *,
    parquet_dir: Path,
    overwrite: bool = False,
) -> LandedTable:
    """Transcode a published PDF's text to Parquet via the adapter's reading of it
    (Milestones 36 and 37).

    Landing extracts the text with Poppler's `pdftotext -layout`; what the lines mean is
    the adapter's (`pdf_records`), as `to_records` is for JSON. Not pypdf, which M36
    first used: on the Table of Equalized Valuations its default mode cut 2022's Rocky
    Hill line off mid-number and its layout mode scrambled 2024's Bernardsville, while
    `pdftotext` read every line of every table and list (ARCHITECTURE #290).
    """
    return _land_records(
        release,
        lambda: adapter.pdf_records(pdf_text(release.path), release.ref),
        parquet_dir=parquet_dir,
        overwrite=overwrite,
    )


def land_xls(
    release: Release,
    adapter: type[SourceAdapter],
    *,
    parquet_dir: Path,
    overwrite: bool = False,
) -> LandedTable:
    """Transcode a legacy `.xls` workbook via the adapter's reading of its first sheet
    (Milestone 39). DuckDB's excel extension reads only `.xlsx`, so `xlrd` reads the grid,
    every cell as text, and `xls_records` says what the rows mean."""
    return _land_records(
        release,
        lambda: adapter.xls_records(xls_cells(release.path), release.ref),
        parquet_dir=parquet_dir,
        overwrite=overwrite,
    )


def xls_cells(path: Path) -> list[list[str]]:
    """A legacy workbook's first sheet as rows of text: a whole number without its
    `.0`, an empty cell as an empty string."""
    import xlrd

    sheet = xlrd.open_workbook(str(path)).sheet_by_index(0)

    def text(value: object) -> str:
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        return str(value)

    return [[text(cell.value) for cell in sheet.row(r)] for r in range(sheet.nrows)]


def pdf_text(path: Path) -> str:
    """A PDF's text, laid out as printed, from Poppler's `pdftotext`."""
    import shutil
    import subprocess

    tool = shutil.which("pdftotext")
    if tool is None:
        raise RuntimeError(
            "PDF sources need Poppler's pdftotext: `brew install poppler` on macOS, "
            "`apt install poppler-utils` on Debian or Ubuntu."
        )
    result = subprocess.run(
        [tool, "-layout", "-enc", "UTF-8", str(path), "-"],
        capture_output=True,
        check=True,
        text=True,
    )
    return result.stdout


def _land_records(
    release: Release,
    records: Callable[[], list[dict[str, object]]],
    *,
    parquet_dir: Path,
    overwrite: bool,
) -> LandedTable:
    """Write the rows an adapter reports to Parquet, unless already landed."""
    out = parquet_path(release, parquet_dir)
    out.parent.mkdir(parents=True, exist_ok=True)

    with duckdb_session() as con:
        if needs_landing(release, out, overwrite):
            rows = records()
            if not rows:
                raise ValueError(f"{release.ref.source_id}/{release.ref.key}: no rows")
            # Register the records as a DuckDB relation via a temporary JSON file
            # rather than building a giant INSERT: types are inferred once, and the
            # column set follows the adapter without being declared twice.
            staging = out.with_suffix(".ndjson")
            staging.write_text("\n".join(json.dumps(r) for r in rows))
            con.execute(
                f"COPY (SELECT * FROM read_json_auto('{staging}')) "
                f"TO '{out}' (FORMAT PARQUET, COMPRESSION ZSTD)"
            )
            staging.unlink()
            record_landed(release, out)
        result = con.execute(
            "SELECT count(*) FROM read_parquet(?)", [str(out)]
        ).fetchone()

    return LandedTable(
        source_id=release.ref.source_id,
        layer=release.ref.layer,
        vintage=release.ref.vintage,
        scope=release.ref.scope,
        path=out,
        row_count=int(result[0]) if result else 0,
    )


def _sql_literal(value: str) -> str:
    """Quote a string for interpolation into SQL, doubling embedded apostrophes.

    DuckDB's table functions take their arguments positionally rather than as bound
    parameters, so a sheet name has to be interpolated. One of the three sheets this
    is used for is literally named `Director's Ratio History`, which terminates the
    string mid-name and produces a parser error at `s`.
    """
    return "'" + value.replace("'", "''") + "'"


def land_fixed_width(
    release: Release,
    adapter: type[SourceAdapter],
    *,
    parquet_dir: Path,
    overwrite: bool = False,
) -> LandedTable:
    """Slice a fixed-width file into columns, unzipping it first if it is archived.

    The adapter owns the layout — `fixed_width_fields` gives (name, start, length) —
    exactly as it owns `to_records` for JSON. Landing stays dumb: it reads each record
    as one string and takes substrings at the offsets it is given, with no idea what
    any of them mean.

    Only the declared fields are sliced, and that is a privacy boundary rather than an
    optimisation. NJ's SR1A record devotes 178 of its 663 bytes to the names, street
    addresses and ZIP codes of both parties to every transaction, and no aggregate needs
    them. What the adapter does not declare never reaches Parquet.

    The record is read whole because DuckDB has no fixed-width reader: `read_csv` with a
    delimiter that cannot occur in the data yields one VARCHAR column per line, which is
    what `substr` then cuts up. `\\x1f` is the ASCII unit separator, which a file of
    printable fixed-width records does not contain.
    """
    fields = adapter.fixed_width_fields
    if not fields:
        raise ValueError(
            f"{adapter.__name__} lands fixed-width but declares no fixed_width_fields"
        )

    out = parquet_path(release, parquet_dir)
    out.parent.mkdir(parents=True, exist_ok=True)

    with duckdb_session() as con:
        if needs_landing(release, out, overwrite):
            columns = ",\n                    ".join(
                f"trim(substr(line, {start}, {length})) AS {name}"
                for name, start, length in fields
            )
            with _unzipped(release.path) as source:
                con.execute(
                    f"""
                    COPY (
                        SELECT {columns}
                        FROM read_csv('{source}', columns={{'line': 'VARCHAR'}},
                                      delim='\x1f', header=false,
                                      quote='', escape='', encoding='latin-1')
                    ) TO '{out}' (FORMAT PARQUET, COMPRESSION ZSTD)
                    """
                )
            record_landed(release, out)
        result = con.execute(
            "SELECT count(*) FROM read_parquet(?)", [str(out)]
        ).fetchone()

    return LandedTable(
        source_id=release.ref.source_id,
        layer=release.ref.layer,
        vintage=release.ref.vintage,
        scope=release.ref.scope,
        path=out,
        row_count=int(result[0]) if result else 0,
    )


@contextmanager
def _unzipped(path: Path) -> Iterator[Path]:
    """The file itself, or its single member extracted to a temporary directory.

    Extracted rather than streamed because DuckDB reads a path, and decompressed to
    disk rather than memory because one SR1A year is 113MB. The temporary copy is
    removed on the way out; `data/raw/` keeps the archive as published.
    """
    if not zipfile.is_zipfile(path):
        yield path
        return
    with zipfile.ZipFile(path) as archive:
        members = [m for m in archive.namelist() if not m.endswith("/")]
        if len(members) != 1:
            raise ValueError(f"{path.name}: expected one member, found {len(members)}")
        with tempfile.TemporaryDirectory(prefix="hip-land-") as tmp:
            yield Path(archive.extract(members[0], path=tmp))


def land_xlsx(
    release: Release,
    sheet: str,
    *,
    parquet_dir: Path,
    overwrite: bool = False,
) -> LandedTable:
    """Transcode one worksheet to Parquet, every cell as text.

    `all_varchar=true` because these workbooks put four header rows above the data and
    a typed read would have to reconcile them with the values below; the staging model
    finds its own header row and casts there. Landing preserves the grid.

    `range` is not optional. Without it `read_xlsx` inferred a used-range that dropped
    the three identifier columns and all 567 data rows from NJ's effective-rate sheet,
    returning 3 rows by 29 columns and no error (measured 2026-09-19). An over-wide
    range is padded with nulls, which the staging model filters, so asking for more
    than exists is the safe direction to be wrong in.
    """
    out = parquet_path(release, parquet_dir)
    out.parent.mkdir(parents=True, exist_ok=True)

    with duckdb_session() as con:
        if needs_landing(release, out, overwrite):
            con.execute("INSTALL excel; LOAD excel;")
            con.execute(
                f"""
                COPY (
                    SELECT * FROM read_xlsx('{release.path}',
                                            sheet={_sql_literal(sheet)},
                                            range='{XLSX_RANGE}',
                                            header=false, all_varchar=true)
                ) TO '{out}' (FORMAT PARQUET, COMPRESSION ZSTD)
                """
            )
            record_landed(release, out)
        result = con.execute(
            "SELECT count(*) FROM read_parquet(?)", [str(out)]
        ).fetchone()

    return LandedTable(
        source_id=release.ref.source_id,
        layer=release.ref.layer,
        vintage=release.ref.vintage,
        scope=release.ref.scope,
        path=out,
        row_count=int(result[0]) if result else 0,
    )
