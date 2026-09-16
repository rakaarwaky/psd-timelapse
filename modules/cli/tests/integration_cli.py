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


def test_scripting_validate_dispatches_against_real_fixture() -> None:
    completed = _run_cli("scripting", "validate", str(FIXTURE))
    assert completed.returncode == 0
    assert "1500 x 1500 px" in completed.stdout
    assert "4 top-level" in completed.stdout


def test_scripting_parse_prints_ordered_layer_names() -> None:
    completed = _run_cli("scripting", "parse", str(FIXTURE))
    assert completed.returncode == 0
    assert "mockup only hoodie" in completed.stdout
    assert "design center" in completed.stdout


def test_system_status_is_local_and_json() -> None:
    completed = _run_cli("system", "status")
    assert completed.returncode == 0
    assert '"state": "idle"' in completed.stdout
    assert '"stage": "idle"' in completed.stdout
    assert completed.stderr == ""
