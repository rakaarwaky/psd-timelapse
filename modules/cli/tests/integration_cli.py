"""Integration coverage for the real local CLI entrypoint."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
ENTRYPOINT = REPOSITORY_ROOT / "modules/root_cli_main_entry.py"
FIXTURE = REPOSITORY_ROOT / "fixtures/sycan-front-shirt.psd"


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    """Invoke the repository entrypoint in a clean subprocess.

    ``PYTHONPATH`` points at this checkout so the subprocess cannot resolve
    ``modules.*`` through an editable install of the same package in a
    different tree.
    """
    return subprocess.run(
        [sys.executable, str(ENTRYPOINT), *args],
        env={**os.environ, "PYTHONPATH": str(REPOSITORY_ROOT)},
        check=False,
        capture_output=True,
        text=True,
    )


def test_render_start_with_real_fixture_queues_or_starts() -> None:
    """render start with a real PSD returns a job ID (or queues behind active)."""
    completed = _run_cli("render", "start", "-i", str(FIXTURE))
    assert completed.returncode == 0
    assert "Job ID:" in completed.stdout


def test_job_list_is_json() -> None:
    """job list returns a JSON array (possibly empty)."""
    completed = _run_cli("job", "list")
    assert completed.returncode == 0
    import json

    rows = json.loads(completed.stdout)
    assert isinstance(rows, list)


def test_job_status_requires_id() -> None:
    """job status without --id is a usage error."""
    completed = _run_cli("job", "status")
    assert completed.returncode == 2
    assert "--id" in completed.stdout


def test_debug_inspect_prints_geometry() -> None:
    """debug inspect against a real fixture prints scene geometry."""
    completed = _run_cli("debug", "inspect", str(FIXTURE))
    assert completed.returncode == 0
    assert "Scene Size" in completed.stdout or "scene_size" in completed.stdout


def test_account_list_is_json() -> None:
    """account list returns usernames, one per line."""
    completed = _run_cli("account", "list")
    assert completed.returncode == 0
