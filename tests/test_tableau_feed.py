"""`hip.tableau_feed`: licence guard, outlines as paths, cells, the write, the CLI."""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import gspread
import pytest
import yaml
from typer.testing import CliRunner

from hip import tableau_feed
from hip.cli import app
from hip.config import REPO_ROOT, Settings
from hip.tableau_feed import (
    Feed,
    FeedError,
    Table,
    check_licences,
    path,
    paths,
    values,
    write,
)

runner = CliRunner()


def test_every_feed_source_is_cleared_for_redistribution() -> None:
    """Tableau Public hands out every workbook's data, so the real registry must pass."""
    notices = check_licences(REPO_ROOT / "config")

    assert len(notices) >= len(tableau_feed.SOURCES)


def test_a_source_reclassified_as_non_commercial_stops_the_feed(tmp_path: Path) -> None:
    registry = yaml.safe_load((REPO_ROOT / "config" / "sources.yml").read_text())
    registry["sources"]["nj_sr1a"]["licence_class"] = "non_commercial"
    (tmp_path / "sources.yml").write_text(yaml.safe_dump(registry))

    with pytest.raises(FeedError, match="nj_sr1a"):
        check_licences(tmp_path)


def _area(ring: list[tuple[float, float]]) -> float:
    return sum(
        x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:], strict=False)
    )


def test_an_outline_is_closed_and_runs_anticlockwise() -> None:
    clockwise = [[0, 0], [0, 1], [1, 1], [1, 0]]

    ring = path([clockwise])

    assert ring[0] == ring[-1]
    assert len(ring) == 5
    assert _area(ring) > 0


def test_a_hole_is_walked_the_other_way_and_joined_by_a_seam() -> None:
    outline = [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]]
    hole = [[6, 6], [8, 6], [8, 8], [6, 8], [6, 6]]  # anticlockwise, like the outline

    ring = path([outline, hole])

    # The outline's corner nearest the hole, (10, 10), leads into the hole's nearest
    # corner, (8, 8); the hole is walked round clockwise and the path comes back.
    at = ring.index((10, 10))
    assert ring[at : at + 7] == [
        (10, 10),
        (8, 8),
        (8, 6),
        (6, 6),
        (6, 8),
        (8, 8),
        (10, 10),
    ]
    assert len(ring) == 5 + 6  # the outline, plus the hole's 4 corners and 2 returns
    assert _area(ring) == 2 * (100 - 4)  # twice the area, the hole taken out


def test_a_multipolygon_is_one_path_per_part_and_points_are_rounded() -> None:
    square = [[[0.123456789, 0], [1, 0], [1, 1], [0, 1]]]

    parts = paths({"type": "MultiPolygon", "coordinates": [square, square]})

    assert len(parts) == 2
    assert parts[0][0] == (0.12346, 0)


def test_a_shape_that_is_not_a_polygon_draws_nothing() -> None:
    assert paths({"type": "Point", "coordinates": [0, 0]}) == []


def test_cells_are_what_the_sheets_api_takes() -> None:
    table = Table(
        ["month", "median", "ratio", "filling", "note"],
        [(date(2026, 5, 1), 532000, Decimal("0.5312"), False, None)],
    )

    assert values(table) == [
        ["month", "median", "ratio", "filling", "note"],
        ["2026-05-01", 532000, 0.5312, "FALSE", ""],
    ]


class FakeSheet:
    def __init__(self) -> None:
        self.size: tuple[int, int] | None = None
        self.updates: list[tuple[str, int]] = []

    def resize(self, rows: int, cols: int) -> None:
        self.size = (rows, cols)

    def update(self, values: list[list[Any]], range_name: str, **kw: Any) -> None:
        assert kw == {"value_input_option": "USER_ENTERED"}
        self.updates.append((range_name, len(values)))


class FakeSpreadsheet:
    def __init__(self, existing: list[str]) -> None:
        self.sheets = {title: FakeSheet() for title in existing}
        self.added: list[str] = []

    def worksheet(self, title: str) -> FakeSheet:
        if title not in self.sheets:
            raise gspread.WorksheetNotFound(title)
        return self.sheets[title]

    def add_worksheet(self, title: str, rows: int, cols: int) -> FakeSheet:
        self.added.append(title)
        self.sheets[title] = FakeSheet()
        return self.sheets[title]


def _feed(rows: int) -> Feed:
    return Feed(
        town_month=Table(["a", "b"], [(i, i) for i in range(rows)]),
        towns=Table(["a"], [(1,)]),
        boundaries=Table(["town_key"], [("NJ1",), ("NJ1",)]),
        first_month=date(2020, 6, 1),
        last_month=date(2026, 8, 1),
        notices=["SR1A — NJ Treasury."],
    )


def test_each_tab_is_resized_to_its_table_and_written_in_chunks() -> None:
    book = FakeSpreadsheet(existing=["town_month"])
    tabs = _feed(rows=11).tabs(datetime(2026, 12, 5, 6, 0, tzinfo=UTC))

    written = write(book, tabs, chunk=5)  # type: ignore[arg-type]

    assert written == {"town_month": 11, "towns": 1, "boundaries": 2, "about": 5}
    assert book.added == ["towns", "boundaries", "about"]
    month = book.sheets["town_month"]
    # 12 rows with the header, so a shrinking table leaves no stale rows below it.
    assert month.size == (12, 2)
    assert month.updates == [("A1", 5), ("A6", 5), ("A11", 2)]


def test_the_about_tab_says_when_and_which_months() -> None:
    about = _feed(rows=1).tabs(datetime(2026, 12, 5, 6, 0, tzinfo=UTC))["about"]

    assert about.rows[:3] == [
        ("written", "2026-12-05 06:00 UTC"),
        ("first_month", "2020-06-01"),
        ("last_month", "2026-08-01"),
    ]
    assert ("source", "SR1A — NJ Treasury.") in about.rows


def test_an_unconfigured_sheet_is_skipped_not_failed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The weekly refresh runs this on every Mac, configured or not."""
    # Not from `.env` or the environment, which on the owner's Mac name a real Sheet.
    monkeypatch.delenv("HIP_TABLEAU_SHEET_ID", raising=False)
    monkeypatch.delenv("HIP_GOOGLE_CREDENTIALS", raising=False)
    settings = Settings(_env_file=None, gate_dir=tmp_path)  # type: ignore[call-arg]
    monkeypatch.setattr("hip.cli.get_settings", lambda: settings)
    monkeypatch.setattr(
        tableau_feed, "build", lambda *a: pytest.fail("built when unconfigured")
    )

    result = runner.invoke(app, ["tableau-sheet"])

    assert result.exit_code == 0
    assert "skipped" in result.output


def test_a_missing_key_file_fails_the_command(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = Settings(
        gate_dir=tmp_path,
        tableau_sheet_id="abc",
        google_credentials=tmp_path / "absent.json",
    )
    monkeypatch.setattr("hip.cli.get_settings", lambda: settings)
    monkeypatch.setattr(tableau_feed, "build", lambda *a: _feed(rows=1))

    result = runner.invoke(app, ["tableau-sheet"])

    assert result.exit_code == 1
    assert "no service-account key" in result.output
