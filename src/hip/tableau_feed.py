"""The Tableau Public piece's data, written to a Google Sheet each week (2026-12-05).

"What New Jersey homes actually sell for" is a Tableau Public workbook built from public
New Jersey data (the prototype is on `experiment/tableau-prototype`). Tableau Public
cannot refresh from a file on this Mac, but it can keep a workbook in sync with a
Google Sheet, checking about once a day. So the weekly refresh writes the workbook's two
tables into a Sheet the owner set up, and Tableau Public picks them up on its own.

Tabs
----
town_month  One row per place (municipality, county, state) per month: a rolling
            12-month window of usable class-2 SR1A deeds ending that month.
towns       One row per municipality: name, county, population, tax bill, tax rate,
            the last revaluation year.
boundaries  Each municipality's outline as numbered points, for Tableau's polygon mark.
about       When the feed was written, the months it covers, and the sources' notices.

**Why the boundaries are in the Sheet.** Tableau Public offers "Keep data in sync" only
when every data source in the workbook is a Google connection (found 2026-12-05), so a
packaged boundary file would stop the whole workbook refreshing. A Sheet cannot hold a
shape, so each outline is written as points: one `shape` per polygon part, its points in
drawing order. A hole, such as a town another town surrounds, is joined to its outline by
a zero-width seam at their nearest points and drawn the opposite way round, which is
how a single path leaves a hole. Simplified to 0.0003 degrees (about 30 m), the state's
564 towns are about 33,000 points.

**Only redistributable sources.** Everything on Tableau Public is downloadable, so the
feed reads only sources whose `licence_class` allows redistribution, and refuses to run
if one of them is reclassified. Zillow (non_commercial) and Freddie Mac (display_only)
are left out on purpose.

**Writing.** Each tab is resized to the new table and overwritten in place, in chunks.
Tableau Public syncs about daily, so a sync landing in the seconds a write takes is
possible but unlikely, and the next sync corrects it.

Configured by `HIP_TABLEAU_SHEET_ID` and `HIP_GOOGLE_CREDENTIALS` (a service-account
key file kept outside the repository). With either unset, `hip tableau-sheet` says so
and does nothing.
"""

from __future__ import annotations

import json
import math
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import duckdb
import gspread
import yaml

from hip.duck import duckdb_config

# The classes a public, downloadable copy may carry. non_commercial (Zillow) and
# display_only (Freddie Mac) may be shown on the site but not handed out.
REDISTRIBUTABLE = {"public_domain", "public_record", "attribution"}
SOURCES = {
    "nj_sr1a": "sale prices",
    "nj_modiv": "tax bills",
    "nj_tax_rates": "effective tax rates",
    "census_pep": "population",
    "nj_revaluations": "revaluation years",
}
# A 12-month median from fewer sales than this is left blank, not shown as a figure.
MIN_SALES = 20
# The oldest SR1A archive starts with deeds recorded July 2019, so the first complete
# 12-month window ends June 2020.
FIRST_MONTH = date(2020, 6, 1)
# A YYMMDD date with a real month and day.
YYMMDD = "^[0-5][0-9](0[1-9]|1[0-2])(0[1-9]|[12][0-9]|3[01])$"
CHUNK_ROWS = 5000
# How far outlines are simplified, in degrees, and the decimals a point is kept to
# (five is about a metre).
SIMPLIFY = 0.0003
DECIMALS = 5

Point = tuple[float, float]
Ring = Sequence[Sequence[float]]


class FeedError(RuntimeError):
    """A feed that could not be built or written."""


@dataclass(frozen=True)
class Table:
    columns: list[str]
    rows: list[tuple[Any, ...]]


@dataclass(frozen=True)
class Feed:
    town_month: Table
    towns: Table
    boundaries: Table
    first_month: date
    last_month: date
    notices: list[str]

    def tabs(self, written_at: datetime) -> dict[str, Table]:
        about = [
            ("written", written_at.strftime("%Y-%m-%d %H:%M UTC")),
            ("first_month", self.first_month.isoformat()),
            ("last_month", self.last_month.isoformat()),
            ("min_sales", MIN_SALES),
            *(("source", n) for n in self.notices),
        ]
        return {
            "town_month": self.town_month,
            "towns": self.towns,
            "boundaries": self.boundaries,
            "about": Table(["key", "value"], about),
        }


def check_licences(config_dir: Path) -> list[str]:
    """The sources' notices; raises if any source is not cleared for redistribution."""
    registry = yaml.safe_load((config_dir / "sources.yml").read_text())["sources"]
    notices, refused = [], []
    for source_id in SOURCES:
        entry = registry[source_id]
        if entry.get("licence_class") not in REDISTRIBUTABLE:
            refused.append(f"{source_id} ({entry.get('licence_class')})")
        notices.append(
            f"{entry['name']} — {entry['publisher']}. {entry.get('license', '')}".strip()
        )
        notices.extend(entry.get("notices") or [])
    if refused:
        raise FeedError(f"sources not cleared for redistribution: {', '.join(refused)}")
    return notices


def _table(con: duckdb.DuckDBPyConnection, sql: str) -> Table:
    cursor = con.execute(sql)
    columns = [d[0] for d in cursor.description]
    return Table(columns, cursor.fetchall())


def build(duckdb_path: Path, parquet_dir: Path, config_dir: Path) -> Feed:
    """Read the warehouse and the SR1A parquet into the feed's tables."""
    notices = check_licences(config_dir)
    sr1a = parquet_dir / "nj_sr1a" / "*" / "sales.parquet"
    con = duckdb.connect(config=duckdb_config())
    con.execute(f"attach '{duckdb_path}' as wh (read_only)")

    # Usable (`un_type = 'U'`) one-to-four-family (class 2) deeds, the same filter as
    # `stg_nj_sr1a`. Two differences: a deed is counted once even when two archives carry
    # it (`2026` and `2026ytd` are both the fiscal year to June 2026), and every deed is
    # kept, not only those a three-year window closes on.
    con.execute(f"""
        create temp table deeds as
        with raw as (
            select distinct
                lpad(county_code, 2, '0') || lpad(district_code, 2, '0') as cd_code,
                '34' || lpad((2 * county_code::int - 1)::varchar, 3, '0') as county_geoid,
                serial_number, deed_date,
                verified_sales_price::bigint as price,
                case when try_cast(living_space as int) > 0
                     then try_cast(living_space as int) end as living_area,
                case when try_cast(sales_ratio as double) > 0
                     then try_cast(sales_ratio as double) / 10000 end as sales_ratio,
                make_date(2000 + substr(deed_date, 1, 2)::int,
                          substr(deed_date, 3, 2)::int,
                          substr(deed_date, 5, 2)::int) as deed_on,
                make_date(2000 + substr(date_recorded, 1, 2)::int,
                          substr(date_recorded, 3, 2)::int,
                          substr(date_recorded, 5, 2)::int) as recorded_on
            from read_parquet('{sr1a}')
            where un_type = 'U' and property_class = '2'
              and regexp_matches(verified_sales_price, '^[0-9]+$')
              and verified_sales_price::bigint > 0
              and regexp_matches(deed_date, '{YYMMDD}')
              and regexp_matches(date_recorded, '{YYMMDD}')
        )
        select r.*, m.geoid as town_geoid
        from raw r
        left join wh.main_staging.stg_nj_municipal_codes m on m.identifier = r.cd_code
        where r.deed_on <= r.recorded_on
    """)

    # The newest deeds lag their signing by weeks, so the last full month before the
    # newest recording is the last month shown, and the three before it are flagged as
    # still filling in.
    row = con.execute(
        "select date_trunc('month', max(recorded_on)) - interval 2 month from deeds"
    ).fetchone()
    if row is None or row[0] is None:
        raise FeedError(f"no usable SR1A deeds under {sr1a}")
    last_month = row[0].date() if isinstance(row[0], datetime) else row[0]

    con.execute("""
        create temp table places as
        select r.geoid, r.level, r.name, r.name_lsad,
               case r.level when 'municipality' then c.name
                            when 'county' then r.name end as county
        from wh.main.stg_regions r
        left join wh.main.stg_regions c on c.geoid = r.parent_geoid and c.level = 'county'
        where r.state_code = 'NJ' and r.level in ('state', 'county', 'municipality')
    """)

    town_month = _table(
        con,
        f"""
        with months as (
            select unnest(generate_series(date '{FIRST_MONTH}', date '{last_month}',
                                          interval 1 month))::date as month
        ), levelled as (
            select town_geoid as geoid, 'municipality' as level, * exclude (town_geoid)
            from deeds where town_geoid is not null
            union all select county_geoid, 'county', * exclude (town_geoid) from deeds
            union all select '34', 'state', * exclude (town_geoid) from deeds
        ), windowed as (
            select m.month, l.*
            from months m
            join levelled l
              on l.deed_on >= m.month - interval 11 month
             and l.deed_on < m.month + interval 1 month
        ), stats as (
            select geoid, level, month,
                   count(*) as sales_12m,
                   count(*) filter (where date_trunc('month', deed_on) = month)
                       as sales_month,
                   case when count(*) >= {MIN_SALES} then median(price) end
                       as median_price,
                   case when count(*) >= {MIN_SALES} then quantile_disc(price, 0.25) end
                       as price_q1,
                   case when count(*) >= {MIN_SALES} then quantile_disc(price, 0.75) end
                       as price_q3,
                   case when count(living_area) >= {MIN_SALES}
                        then round(median(price::double / living_area)) end
                       as price_per_sqft,
                   case when count(sales_ratio) >= {MIN_SALES}
                        then round(median(sales_ratio), 4) end as sales_ratio,
                   month > date '{last_month}' - interval 3 month as still_filling
            from windowed
            group by geoid, level, month
        )
        select 'NJ' || s.geoid as town_key, p.name as place, p.county, s.*
        from stats s join places p using (geoid, level)
        order by level, place, month
        """,
    )

    towns = _table(
        con,
        """
        with latest as (
            select geoid, metric_id, arg_max(value, period_end) as value
            from wh.main.stg_metric_observation
            where geoid like '34%' and level = 'municipality'
              and metric_id in ('pep_population', 'modiv_median_tax_bill',
                                'nj_effective_tax_rate', 'nj_revaluation_year')
            group by all
        )
        select 'NJ' || p.geoid as town_key, p.geoid, p.name as place,
               p.name_lsad, p.county,
               max(value) filter (where metric_id = 'pep_population') as population,
               max(value) filter (where metric_id = 'modiv_median_tax_bill')
                   as median_tax_bill,
               max(value) filter (where metric_id = 'nj_effective_tax_rate')
                   as effective_tax_rate,
               -- The latest tax year a revaluation or reassessment took effect. The
               -- state's lists start in 2017, so a blank means before 2017.
               max(value) filter (where metric_id = 'nj_revaluation_year')
                   as last_revaluation
        from places p left join latest l using (geoid)
        where p.level = 'municipality'
        group by all
        order by place
        """,
    )
    con.execute("load spatial")
    outlines = con.execute(f"""
        select 'NJ' || geoid as town_key,
               st_asgeojson(st_simplifypreservetopology(st_geomfromwkb(geom_wkb),
                                                        {SIMPLIFY})) as outline
        from wh.main.stg_regions
        where state_code = 'NJ' and level = 'municipality'
        order by town_key
    """).fetchall()
    con.close()
    boundaries = Table(
        ["town_key", "shape", "point", "longitude", "latitude"],
        [
            (key, shape, point, lon, lat)
            for key, outline in outlines
            if outline
            for shape, ring in enumerate(paths(json.loads(outline)), start=1)
            for point, (lon, lat) in enumerate(ring, start=1)
        ],
    )
    return Feed(town_month, towns, boundaries, FIRST_MONTH, last_month, notices)


def _area(ring: list[Point]) -> float:
    """Twice the signed area of a ring; positive when it runs anticlockwise."""
    return sum(
        x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:], strict=False)
    )


def _closed(coordinates: Ring, anticlockwise: bool) -> list[Point]:
    ring = [(round(x, DECIMALS), round(y, DECIMALS)) for x, y in coordinates]
    if ring[0] != ring[-1]:
        ring.append(ring[0])
    return ring if (_area(ring) > 0) == anticlockwise else ring[::-1]


def path(rings: Sequence[Ring]) -> list[Point]:
    """One polygon (outline, then holes) as a single closed path a fill leaves holes in.

    The outline runs anticlockwise and each hole clockwise. Each hole is entered from
    the outline's point nearest to it, walked round, and left the way it came, so the
    seam has no width.
    """
    outline = _closed(rings[0], anticlockwise=True)
    holes_at: dict[int, list[list[Point]]] = {}
    for coordinates in rings[1:]:
        hole = _closed(coordinates, anticlockwise=False)[:-1]
        i, j = min(
            ((i, j) for i in range(len(outline) - 1) for j in range(len(hole))),
            key=lambda ij: math.dist(outline[ij[0]], hole[ij[1]]),
        )
        holes_at.setdefault(i, []).append(hole[j:] + hole[: j + 1])
    out: list[Point] = []
    for i, point in enumerate(outline):
        out.append(point)
        for hole in holes_at.get(i, []):
            out.extend(hole)
            out.append(point)
    return out


def paths(geometry: dict[str, Any]) -> list[list[Point]]:
    """A GeoJSON polygon or multipolygon as one path per part."""
    if geometry["type"] == "Polygon":
        return [path(geometry["coordinates"])]
    if geometry["type"] == "MultiPolygon":
        return [path(polygon) for polygon in geometry["coordinates"]]
    return []


def _cell(value: Any) -> Any:
    """A value as the Sheets API takes it: blanks empty, dates ISO, numbers as numbers."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, date | datetime):
        return value.isoformat()
    if isinstance(value, int | float | str):
        return value
    return float(value)  # Decimal


def values(table: Table) -> list[list[Any]]:
    """The header and rows of `table`, ready for the Sheets API."""
    return [list(table.columns)] + [[_cell(v) for v in row] for row in table.rows]


def write(
    spreadsheet: gspread.Spreadsheet, tabs: dict[str, Table], *, chunk: int = CHUNK_ROWS
) -> dict[str, int]:
    """Overwrite each tab with its table; return the rows written per tab."""
    written: dict[str, int] = {}
    for title, table in tabs.items():
        grid = values(table)
        rows, cols = len(grid), len(table.columns)
        try:
            sheet = spreadsheet.worksheet(title)
        except gspread.WorksheetNotFound:
            sheet = spreadsheet.add_worksheet(title, rows=rows, cols=cols)
        sheet.resize(rows=rows, cols=cols)
        for start in range(0, rows, chunk):
            sheet.update(
                grid[start : start + chunk],
                f"A{start + 1}",
                value_input_option=gspread.utils.ValueInputOption.user_entered,
            )
        written[title] = rows - 1
    return written


def open_sheet(sheet_id: str, credentials: Path) -> gspread.Spreadsheet:
    """The owner's Sheet, opened as the service account it is shared with."""
    if not credentials.is_file():
        raise FeedError(f"no service-account key at {credentials}")
    try:
        return gspread.service_account(filename=str(credentials)).open_by_key(sheet_id)
    except gspread.SpreadsheetNotFound as exc:
        raise FeedError(
            f"sheet {sheet_id} not found, or not shared with the service account"
        ) from exc


def now() -> datetime:
    return datetime.now(UTC)
