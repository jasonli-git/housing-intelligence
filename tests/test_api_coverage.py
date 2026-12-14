"""`GET /coverage/{level}`: each place of a level and the values it holds (M71)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from hip.api.main import app
from hip.warehouse.db import probe

client = TestClient(app)

pytestmark = pytest.mark.skipif(
    not probe().migrated,
    reason="needs a migrated warehouse; run `make db-up && make migrate`",
)


def test_lists_every_town_of_a_state_with_its_count() -> None:
    towns = client.get("/coverage/municipality", params={"state": "nj"})
    assert towns.status_code == 200
    rows = towns.json()
    assert rows, "no towns: is the warehouse loaded?"
    assert {row["state_code"] for row in rows} == {"NJ"}
    assert all(row["values"] >= 0 and isinstance(row["zillow"], bool) for row in rows)
    assert len({row["region_id"] for row in rows}) == len(rows)


def test_a_place_s_count_is_the_one_its_own_page_reports() -> None:
    town = client.get("/coverage/municipality", params={"state": "NJ"}).json()[0]
    own = client.get(f"/regions/{town['region_id']}/metrics", params={"limit": 1}).json()
    assert town["values"] == own["total"]


def test_refuses_a_level_it_does_not_map() -> None:
    assert client.get("/coverage/nation").status_code == 422
