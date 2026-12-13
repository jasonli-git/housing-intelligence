"""The guard hooks: no secrets file committed, no hand edit to a generated file (#574)."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PRE_COMMIT = ROOT / ".githooks" / "pre-commit"
GUARD = ROOT / ".claude" / "hooks" / "guard-generated.sh"


def _commit_check(tmp_path: Path, name: str) -> subprocess.CompletedProcess[str]:
    """Run the pre-commit hook in a scratch repository with `name` staged."""
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / name).write_text("HIP_TOKEN=x\n")
    subprocess.run(["git", "add", "-f", name], cwd=tmp_path, check=True)
    return subprocess.run(
        ["sh", str(PRE_COMMIT)], cwd=tmp_path, capture_output=True, text=True
    )


@pytest.mark.parametrize("name", [".env", ".env.local"])
def test_a_staged_secrets_file_stops_the_commit(tmp_path: Path, name: str) -> None:
    result = _commit_check(tmp_path, name)
    assert result.returncode == 1
    assert "refusing to commit a secrets file" in result.stdout
    assert name in result.stdout


def test_the_example_env_file_may_be_committed(tmp_path: Path) -> None:
    assert _commit_check(tmp_path, ".env.example").returncode == 0


def _guard(path: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(GUARD)],
        input=json.dumps({"tool_input": {"file_path": path}}),
        capture_output=True,
        text=True,
    )


@pytest.mark.skipif(shutil.which("jq") is None, reason="the Claude hook reads with jq")
def test_claude_may_not_edit_the_generated_stories_register() -> None:
    result = _guard(str(ROOT / "docs" / "STORIES.md"))
    assert result.returncode == 2
    assert "web/lib/storyRegister.ts" in result.stderr


@pytest.mark.skipif(shutil.which("jq") is None, reason="the Claude hook reads with jq")
def test_claude_may_edit_other_files() -> None:
    assert _guard(str(ROOT / "docs" / "TODO.md")).returncode == 0
    assert _guard(str(ROOT / "web" / "lib" / "storyRegister.ts")).returncode == 0


def test_the_project_settings_run_the_guard_before_edits() -> None:
    settings = json.loads((ROOT / ".claude" / "settings.json").read_text())
    entry = settings["hooks"]["PreToolUse"][0]
    assert entry["matcher"] == "Edit|Write"
    assert entry["hooks"][0]["command"].endswith("/.claude/hooks/guard-generated.sh")
