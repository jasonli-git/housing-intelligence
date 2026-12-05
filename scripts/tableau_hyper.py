"""Prototype: pack the Tableau feed into one extract, `data/tableau/nj_home_sales.hyper`.

Tableau Public only opens workbooks whose data sources are extracts, so the workbook
reads this file rather than the CSVs. Run after `tableau_export.py`:

    uv run --with tableauhyperapi python scripts/tableau_hyper.py

Three tables in schema `Extract`, named and laid out like the Google Sheet's tabs so
the workbook built on them has the Sheet's fields: town_month, towns and boundaries,
each its CSV as written. Also `nj_sheet_extract.hyper`, the three joined into one table
the way Tableau joins them, which the `--sheet` workbook carries as its extract.
"""

from __future__ import annotations

from pathlib import Path

from tableauhyperapi import (
    Connection,
    CreateMode,
    HyperProcess,
    SqlType,
    TableDefinition,
    TableName,
    Telemetry,
    escape_name,
    escape_string_literal,
)

OUT = Path(__file__).resolve().parents[1] / "data" / "tableau"
HYPER = OUT / "nj_home_sales.hyper"
JOINED_HYPER = OUT / "nj_sheet_extract.hyper"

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
        TableDefinition.Column("town_key", SqlType.text()),
        TableDefinition.Column("geoid", SqlType.text()),
        TableDefinition.Column("place", SqlType.text()),
        TableDefinition.Column("name_lsad", SqlType.text()),
        TableDefinition.Column("county", SqlType.text()),
        TableDefinition.Column("population", SqlType.double()),
        TableDefinition.Column("median_tax_bill", SqlType.double()),
        TableDefinition.Column("effective_tax_rate", SqlType.double()),
        TableDefinition.Column("last_revaluation", SqlType.double()),
    ],
)

BOUNDARIES = TableDefinition(
    TableName("Extract", "boundaries"),
    [
        TableDefinition.Column("town_key", SqlType.text()),
        TableDefinition.Column("shape", SqlType.big_int()),
        TableDefinition.Column("point", SqlType.big_int()),
        TableDefinition.Column("longitude", SqlType.double()),
        TableDefinition.Column("latitude", SqlType.double()),
    ],
)

# The joined feed in one table, named as Tableau names the joined fields: the extract a
# workbook reading the Sheet carries (Tableau Public refreshes it from the Sheet).
JOINED = """
CREATE TABLE "nj_sheet_extract"."Extract"."Extract" AS
SELECT m.town_key, m.place, m.county, CAST(m.geoid AS BIGINT) AS geoid, m.level,
       m.month, m.sales_12m, m.sales_month, m.median_price,
       CAST(m.price_q1 AS BIGINT) AS price_q1, CAST(m.price_q3 AS BIGINT) AS price_q3,
       CAST(m.price_per_sqft AS BIGINT) AS price_per_sqft, m.sales_ratio, m.still_filling,
       t.town_key AS "town_key (towns)", CAST(t.geoid AS BIGINT) AS "geoid (towns)",
       t.place AS "place (towns)", t.name_lsad, t.county AS "county (towns)",
       t.population, t.median_tax_bill, t.effective_tax_rate, t.last_revaluation,
       b.town_key AS "town_key (boundaries)", b.shape, b.point, b.longitude, b.latitude
FROM src."Extract".town_month m
LEFT JOIN src."Extract".towns t ON t.town_key = m.town_key
LEFT JOIN src."Extract".boundaries b ON b.town_key = m.town_key
"""


def main() -> None:
    with HyperProcess(
        Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU, parameters={"log_dir": str(OUT)}
    ) as hyper:
        with Connection(hyper.endpoint, HYPER, CreateMode.CREATE_AND_REPLACE) as db:
            db.catalog.create_schema_if_not_exists("Extract")
            for table, csv_name in (
                (TOWN_MONTH, "town_month.csv"),
                (TOWNS, "towns.csv"),
                (BOUNDARIES, "boundaries.csv"),
            ):
                db.catalog.create_table(table)
                db.execute_command(
                    f"COPY {table.table_name} FROM "
                    f"{escape_string_literal(str(OUT / csv_name))} "
                    "WITH (format csv, header, null '')"
                )
                n = db.execute_scalar_query(f"SELECT COUNT(*) FROM {table.table_name}")
                print(f"{table.table_name}: {n} rows")
        print(f"{HYPER} {HYPER.stat().st_size / 1e6:.1f} MB")

        with Connection(
            hyper.endpoint, JOINED_HYPER, CreateMode.CREATE_AND_REPLACE
        ) as db:
            db.execute_command(f"ATTACH DATABASE {escape_name(str(HYPER))} AS src")
            db.execute_command('CREATE SCHEMA "nj_sheet_extract"."Extract"')
            db.execute_command(JOINED)
            n = db.execute_scalar_query(
                'SELECT COUNT(*) FROM "nj_sheet_extract"."Extract"."Extract"'
            )
            print(f"{JOINED_HYPER} {n} rows, {JOINED_HYPER.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
