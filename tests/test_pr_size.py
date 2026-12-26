import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check-pr-size.sh"
ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


def git(repo: Path, *args: str) -> None:
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
    subprocess.run(
        ["git", *identity, *args], cwd=repo, env=ENV, check=True, capture_output=True
    )


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-q", "-b", "main")
    git(tmp_path, "commit", "-q", "--allow-empty", "-m", "start")
    git(tmp_path, "checkout", "-q", "-b", "task")
    return tmp_path


def check(
    repo: Path, files: dict[str, int], *limit: str
) -> subprocess.CompletedProcess[str]:
    for name, lines in files.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x\n" * lines)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "work")
    return subprocess.run(
        [str(SCRIPT), "main", *limit],
        cwd=repo,
        env=ENV,
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize(("lines", "code"), [(400, 0), (401, 1)])
def test_the_limit_is_400_changed_lines(repo: Path, lines: int, code: int) -> None:
    assert check(repo, {"src/a.py": lines}).returncode == code


def test_markdown_lock_files_and_generated_routes_do_not_count(repo: Path) -> None:
    generated = [
        "docs/TODO.md",
        "uv.lock",
        "web/package-lock.json",
        "web/lib/placeRoutes.json",
    ]
    result = check(repo, {**dict.fromkeys(generated, 900), "src/a.py": 3})
    assert result.returncode == 0
    assert ": 3 (limit 400)" in result.stdout


def test_a_limit_that_is_not_a_number_is_refused(repo: Path) -> None:
    assert check(repo, {"a.py": 1}, "many").returncode == 2
