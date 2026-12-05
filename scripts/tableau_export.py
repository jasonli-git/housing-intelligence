"""Prototype: a local copy of the feed for "What New Jersey homes actually sell for".

Writes to `data/tableau/` (gitignored) exactly what `hip tableau-sheet` writes to the
Google Sheet the published workbook syncs from (`hip.tableau_feed`). `tableau_hyper.py`
packs them into the extracts the generated workbook opens, so the workbook built here
has the same fields as the Sheet.

    uv run python scripts/tableau_export.py

Files
-----
town_month.csv   The Sheet's `town_month` tab.
towns.csv        The Sheet's `towns` tab.
boundaries.csv   The Sheet's `boundaries` tab: town outlines as numbered points.
CREDITS.txt      The notices the sources' terms ask for.
"""

from __future__ import annotations

import csv
from pathlib import Path

from hip.config import get_settings
from hip.tableau_feed import Table, build, values

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "tableau"


def _write(table: Table, path: Path) -> None:
    with path.open("w", newline="") as f:
        csv.writer(f).writerows(values(table))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    settings = get_settings()
    feed = build(settings.duckdb_path, settings.parquet_dir, settings.config_dir)
    print(f"months {feed.first_month:%Y-%m} to {feed.last_month:%Y-%m}")
    _write(feed.town_month, OUT / "town_month.csv")
    _write(feed.towns, OUT / "towns.csv")
    _write(feed.boundaries, OUT / "boundaries.csv")
    (OUT / "nj_towns.geojson").unlink(missing_ok=True)  # the earlier packaged shapes

    (OUT / "CREDITS.txt").write_text(
        "Sources (all cleared for redistribution in config/sources.yml):\n\n"
        + "\n".join(f"- {n}" for n in feed.notices)
        + "\n"
    )

    for name in ("town_month.csv", "towns.csv", "boundaries.csv"):
        size = (OUT / name).stat().st_size / 1e6
        print(f"{name}: {size:.1f} MB")


if __name__ == "__main__":
    main()
