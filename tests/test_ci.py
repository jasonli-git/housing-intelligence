from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from hip.config import REPO_ROOT, get_settings, load_geography
from hip.transform.dbt_runner import DBT_DIR, _runner, dbt_vars


def test_ci_migrates_the_same_database_image_the_project_runs() -> None:
    compose = yaml.safe_load((REPO_ROOT / "docker-compose.yml").read_text())
    workflow = yaml.safe_load((REPO_ROOT / ".github/workflows/ci.yml").read_text())
    service = workflow["jobs"]["migrations"]["services"]["postgres"]
    assert service["image"] == compose["services"]["postgres"]["image"]


@pytest.mark.parametrize("landed", [False, True])
def test_every_dbt_model_parses(tmp_path: Path, landed: bool) -> None:
    variables = {
        name: landed if name.endswith("_landed") else value
        for name, value in dbt_vars(get_settings(), load_geography(), "current").items()
    }
    result = _runner().invoke(
        [
            "--quiet",
            "parse",
            "--project-dir",
            str(DBT_DIR),
            "--profiles-dir",
            str(DBT_DIR),
            "--target",
            "duckdb",
            "--target-path",
            str(tmp_path / "target"),
            "--log-path",
            str(tmp_path / "logs"),
            "--vars",
            json.dumps(variables),
        ]
    )
    assert result.success, result.exception
