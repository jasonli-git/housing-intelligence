#!/usr/bin/env python3
"""Regenerate stale readings on demand, approved from the Mac or an iPhone (Milestone 27).

Two ways to reach this script, both landing on the same file:

* the Mac: `hip regenerate-now` touches `RefreshGate`'s trigger file directly.
* the phone: a Shortcut writes the same file through iCloud Drive.

A `launchd` agent with `WatchPaths` on that exact path (`scripts/launchd/*.regenerate-
now.plist`) wakes the instant either happens and runs this script — no polling, and no
difference in effect between the two doors.

This is the *approval* path, not the weekly schedule: it runs the paid step regardless
of `RefreshGate.mode`, because reaching it at all means someone just asked for it.
`ask` mode governs whether the weekly run may do this on its own; it says nothing about
a request made on purpose right now.
"""

from __future__ import annotations

import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

_PRIORITY_URGENT = 1


def _run(cmd: list[str]) -> int:
    print(f"$ {' '.join(cmd)}", flush=True)
    return subprocess.run(cmd, cwd=REPO_ROOT).returncode


# How long to wait before checking the live site a second time. A CDN still
# propagating, or a page-timing race like the one PR #42 fixed, fails the first check
# and passes a minute later; a real mismatch fails both, and only then is it urgent.
CHECK_RETRY_WAIT_S = 120
_sleep = time.sleep


def _check_live() -> int:
    """`make check-live`, run a second time after a wait if the first fails."""
    code = _run(["make", "check-live"])
    if code != 0:
        print(f"check-live failed; checking again in {CHECK_RETRY_WAIT_S}s", flush=True)
        _sleep(CHECK_RETRY_WAIT_S)
        code = _run(["make", "check-live"])
    return code


def _hip(*args: str) -> int:
    return _run(["uv", "run", "hip", *args])


def _notify(title: str, message: str, *, priority: int = 0) -> None:
    _run(["uv", "run", "hip", "notify", "--title", title, "--message", message,
          "--priority", str(priority)])  # fmt: skip


def _ollama():  # type: ignore[no-untyped-def]
    """Ollama up for a regeneration and back as it was after (ARCHITECTURE #230).

    The local model ends both readings' preference lists, so `hip explain` may need it
    when every hosted model fails, and the owner keeps Ollama quit between runs. A seam
    of its own so the tests never start a server.
    """
    from hip.eval.runners.ollama import serving

    logs = REPO_ROOT / "logs"
    logs.mkdir(exist_ok=True)
    return serving(log_path=logs / "ollama.log")


def main() -> int:
    from hip.config import get_settings
    from hip.refresh import (
        checkout_problem,
        handle_regenerate_request,
        regenerate_requested,
        warehouse_problem,
    )

    settings = get_settings()
    print(f"=== {datetime.now(UTC).isoformat()} regenerate-now triggered ===")

    if not regenerate_requested(settings.gate_dir):
        print("no pending request; nothing to do")
        return 0
    handle_regenerate_request(settings.gate_dir)

    problem = checkout_problem(REPO_ROOT)
    if problem:
        print(f"skipped: {problem}")
        _notify(
            "Regenerate now skipped",
            f"{problem}. Nothing was generated or deployed; ask again once main "
            "is checked out and clean.",
        )
        return 2
    problem = warehouse_problem()
    if problem:
        print(f"stopped: {problem}")
        _notify(
            "Regenerate now stopped: warehouse not ready",
            f"{problem}. Nothing was generated or deployed; ask again once that is done.",
            priority=_PRIORITY_URGENT,
        )
        return 2

    dry_run_code = _hip("explain", "--dry-run")
    if dry_run_code == 0:
        _notify(
            "Nothing to regenerate",
            "Regenerate Now was triggered, but every reading is already current. "
            "Nothing was generated.",
        )
        return 0
    if dry_run_code != 3:
        _notify(
            "Regenerate now: the readings check failed",
            f"hip explain --dry-run exited {dry_run_code}, so nothing was "
            "generated. Check the log on the Mac.",
            priority=_PRIORITY_URGENT,
        )
        return 1

    with _ollama() as ollama:
        print(ollama, flush=True)
        explain_code = _hip("explain")
    if explain_code not in (0, 3):
        _notify(
            "Regenerate now: failed",
            f"hip explain exited {explain_code} without finishing. Nothing was "
            "deployed. Check the log on the Mac.",
            priority=_PRIORITY_URGENT,
        )
        return 1

    if _run(["make", "publish"]) != 0:
        _notify(
            "Regenerate now: publish failed",
            "Readings were regenerated, but make publish failed. The site was not "
            "rebuilt. Check the log on the Mac.",
            priority=_PRIORITY_URGENT,
        )
        return 1

    if _run(["make", "deploy"]) != 0:
        _notify(
            "Regenerate now: deploy failed",
            "The rebuilt site was not published. Check the log on the Mac.",
            priority=_PRIORITY_URGENT,
        )
        return 1

    if _check_live() != 0:
        _notify(
            "Regenerate now: check-live failed after deploy",
            "The site deployed, but check-live could not confirm it matches what "
            'was built, twice, two minutes apart. See docs/RUNBOOK.md, "When '
            'check-live fails".',
            priority=_PRIORITY_URGENT,
        )
        return 1

    if explain_code == 3:
        _notify(
            "Readings partly regenerated",
            "The new readings are live, but a region's reading could not be written, "
            "or a model could not be used; any reading not rewritten stays up labelled "
            "stale. Check the log on the Mac.",
        )
    else:
        _notify("Readings regenerated", "New readings are live.")
    print(f"=== {datetime.now(UTC).isoformat()} regenerate-now complete ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
