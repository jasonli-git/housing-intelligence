"""Prototype: pack the Tableau feed into one extract, `data/tableau/nj_home_sales.hyper`.

Tableau Public only opens workbooks whose data sources are extracts, so the workbook
reads this file rather than the CSVs. Run after `tableau_export.py`:

    uv run --with tableauhyperapi python scripts/tableau_hyper.py

Two tables in schema `Extract`:
  town_month  town_month.csv as written.
  towns       one row per municipality: `geo_key` (joins to town_month.town_key),
              population, tax bill, tax rate, last revaluation year and the
              boundary as a GEOGRAPHY.
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
from tableauhyperapi import (
    Connection,
    CreateMode,
    HyperProcess,
    Inserter,
    SqlType,
    TableDefinition,
    TableName,
    Telemetry,
    escape_name,
    escape_string_literal,
)

OUT = Path(__file__).resolve().parents[1] / "data" / "tableau"
HYPER = OUT / "nj_home_sales.hyper"

TOWN_MONTH = TableDefinition(
    TableName("Extract", "town_month"),
    [
        TableDefinition.Column("town_key", SqlType.text()),
        TableDefinition.Column("place", SqlType.text()),
        TableDefinition.Column("county", SqlType.text()),
        TableDefinition.Column("geoid", SqlType.text()),
        TableDefinition.Column("level", SqlType.text()),
        TableDefinition.Column("month", SqlType.date()),
        TableDefinition.Column("sales_12m", SqlType.big_int()),
        TableDefinition.Column("sales_month", SqlType.big_int()),
        TableDefinition.Column("median_price", SqlType.double()),
        TableDefinition.Column("price_q1", SqlType.double()),
        TableDefinition.Column("price_q3", SqlType.double()),
        TableDefinition.Column("price_per_sqft", SqlType.double()),
        TableDefinition.Column("sales_ratio", SqlType.double()),
        TableDefinition.Column("still_filling", SqlType.bool()),
    ],
)

TOWNS = TableDefinition(
    TableName("Extract", "towns"),
    [
        TableDefinition.Column("geo_key", SqlType.text()),
        TableDefinition.Column("population", SqlType.double()),
        TableDefinition.Column("median_tax_bill_2024", SqlType.double()),
        TableDefinition.Column("effective_tax_rate_2025", SqlType.double()),
        TableDefinition.Column("last_revaluation", SqlType.double()),
        TableDefinition.Column("Geometry", SqlType.geography()),
    ],
)


def _signed_area(ring: list[list[float]]) -> float:
    return (
        sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(ring, ring[1:], strict=False))
        / 2
    )


def _ring(ring: list[list[float]], ccw: bool) -> str:
    if (_signed_area(ring) > 0) != ccw:
        ring = ring[::-1]
    return "(" + ", ".join(f"{x} {y}" for x, y in ring) + ")"


def wkt_for_geography(geojson: str) -> str:
    """WKT with exterior rings counter-clockwise and holes clockwise.

    Hyper's GEOGRAPHY lives on a sphere, where a ring's direction decides which side is
    inside: a clockwise exterior ring means "everywhere but this town", and Tableau
    draws a sliver. The census boundaries arrive clockwise, so they are turned here.
    """
    g = json.loads(geojson)
    polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    parts = [
        "(" + ", ".join(_ring(r, ccw=(i == 0)) for i, r in enumerate(p)) + ")"
        for p in polys
    ]
    return (
        ("POLYGON" + parts[0])
        if len(parts) == 1
        else ("MULTIPOLYGON(" + ", ".join(parts) + ")")
    )


def main() -> None:
    # Boundaries as WKT, joined to the town attributes, read with DuckDB's spatial
    # extension (already used by the export) so Hyper only has to cast text.
    con = duckdb.connect()
    con.execute("load spatial")
    towns = con.execute(f"""
        select t.town_key, t.population, t.median_tax_bill_2024,
               t.effective_tax_rate_2025, t.last_revaluation,
               st_asgeojson(g.geom) as geojson
        from read_csv('{OUT / "towns.csv"}', types={{'town_key': 'VARCHAR'}}) t
        join st_read('{OUT / "nj_towns.geojson"}') g on g.town_key = t.town_key
    """).fetchall()
    towns = [(*row[:5], wkt_for_geography(row[5])) for row in towns]

    with (
        HyperProcess(
            Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU, parameters={"log_dir": str(OUT)}
        ) as hyper,
        Connection(hyper.endpoint, HYPER, CreateMode.CREATE_AND_REPLACE) as db,
    ):
        db.catalog.create_schema_if_not_exists("Extract")
        db.catalog.create_table(TOWN_MONTH)
        db.execute_command(
            f"COPY {TOWN_MONTH.table_name} FROM "
            f"{escape_string_literal(str(OUT / 'town_month.csv'))} "
            "WITH (format csv, header, null '')"
        )

        db.catalog.create_table(TOWNS)
        staged = [
            TableDefinition.Column(c.name.unescaped, c.type) for c in TOWNS.columns[:5]
        ]
        staged.append(TableDefinition.Column("wkt", SqlType.text()))
        mapping = [Inserter.ColumnMapping(c.name) for c in TOWNS.columns[:5]]
        mapping.append(
            Inserter.ColumnMapping("Geometry", f"CAST({escape_name('wkt')} AS GEOGRAPHY)")
        )
        with Inserter(db, TOWNS, mapping, inserter_definition=staged) as ins:
            ins.add_rows(towns)
            ins.execute()

        for t in (TOWN_MONTH, TOWNS):
            n = db.execute_scalar_query(f"SELECT COUNT(*) FROM {t.table_name}")
            print(f"{t.table_name}: {n} rows")
    print(f"{HYPER} {HYPER.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
