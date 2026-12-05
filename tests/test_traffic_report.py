"""`scripts/traffic_report.py`: the parts that run without Cloudflare.

The queries themselves need the live API and a token, so these pin what a wrong change
would silently break: every query counts only outside requests (Cloudflare's Early Hints
cache fill otherwise reads as tens of thousands of 504s), the window stays inside the
free plan's 30 days, and the token is found without being printed.
"""

from __future__ import annotations

import importlib.util
from datetime import UTC, datetime
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "traffic_report.py"
spec = importlib.util.spec_from_file_location("traffic_report", SCRIPT)
assert spec and spec.loader
traffic = importlib.util.module_from_spec(spec)
spec.loader.exec_module(traffic)


def test_every_query_counts_only_outside_requests() -> None:
    query = traffic.groups_query(
        "zone", "a", "b", "clientRequestPath", {"edgeResponseStatus": 404}
    )
    assert 'requestSource: "eyeball"' in query
    assert "edgeResponseStatus: 404" in query
    assert "clientRequestHTTPHost" not in query  # only what was asked for


def test_string_filters_are_quoted() -> None:
    query = traffic.groups_query(
        "zone", "a", "b", "date", {"clientRequestHTTPHost": "housing.jasonli.app"}
    )
    assert 'clientRequestHTTPHost: "housing.jasonli.app"' in query


@pytest.mark.parametrize("days", [0, 7, 30, 90])
def test_window_stays_inside_the_plan(days: int) -> None:
    now = datetime(2026, 12, 4, 12, tzinfo=UTC)
    start, end = traffic.window(days, now)
    span = datetime.fromisoformat(end) - datetime.fromisoformat(start)
    assert end == "2026-12-04T12:00:00Z"
    assert 0 < span.total_seconds() <= traffic.MAX_DAYS * 86400


def test_token_from_env_file_without_printing(tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.delenv(traffic.TOKEN_VAR, raising=False)
    env = tmp_path / ".env"
    env.write_text(f"OTHER=1\n{traffic.TOKEN_VAR}=abc123\n")
    assert traffic.load_token(env) == "abc123"
    assert "abc123" not in capsys.readouterr().out


def test_missing_token_names_the_variable(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv(traffic.TOKEN_VAR, raising=False)
    with pytest.raises(SystemExit, match=traffic.TOKEN_VAR):
        traffic.load_token(tmp_path / ".env")
