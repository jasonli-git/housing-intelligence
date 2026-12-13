"""DuckDB is capped below its own default of 80% of the machine's memory."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from hip.config import get_settings
from hip.duck import duckdb_session

PROFILE = Path(__file__).resolve().parents[1] / "dbt" / "profiles.yml"


@pytest.fixture
def capped(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setenv("HIP_DUCKDB_MEMORY_LIMIT", "1GiB")
    monkeypatch.setenv("HIP_DATA_DIR", str(tmp_path))
    get_settings.cache_clear()
    yield tmp_path
    get_settings.cache_clear()


def test_a_session_opens_with_the_cap_and_spill_folder(capped: Path) -> None:
    with duckdb_session() as con:
        limit, spill = con.execute(
            "select current_setting('memory_limit'), current_setting('temp_directory')"
        ).fetchone()
    assert limit == "1.0 GiB"
    assert spill == str(capped / "duckdb" / "spill")


def test_the_default_cap_leaves_room_on_a_16_gb_mac(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("HIP_DUCKDB_MEMORY_LIMIT", raising=False)
    get_settings.cache_clear()
    try:
        assert get_settings().duckdb_memory_limit == "6GB"
    finally:
        get_settings.cache_clear()


def test_dbt_reads_the_same_cap_and_spill_folder() -> None:
    settings = yaml.safe_load(PROFILE.read_text())["hip"]["outputs"]["duckdb"]["settings"]
    assert "HIP_DUCKDB_MEMORY_LIMIT" in settings["memory_limit"]
    assert "'6GB'" in settings["memory_limit"]
    assert "HIP_DUCKDB_SPILL_DIR" in settings["temp_directory"]
