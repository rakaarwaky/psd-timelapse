"""SYSTEM-04 smoke: ``prepare()`` sweeps orphan run folders before a new run.

This file used to be an import-time script with zero ``test_`` functions, so
pytest imported it and collected nothing: the sweep it claimed to prove could
never fail a gate (and every import mutated a real temp XDG tree). It is now a
regular test on ``tmp_path``/``monkeypatch`` with the same folder layout:
legacy and new-format orphans, a completed run holding its MP4, the ``venv``,
and a symlink to the completed run.
"""

from __future__ import annotations

import os
import re
import time
from pathlib import Path

import pytest

from modules.shared.src.common.taxonomy_common_vo import Uuid
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths
from modules.shared.src.system.taxonomy_system_vo import (
    RenderRequestVO,
    SystemConfigVO,
)
from modules.system.src.capabilities_system_workspace import (
    CapabilitiesSystemWorkspace,
)

_BACKDATE_SECONDS = 40 * 3600


def _age(path: Path) -> None:
    """Backdate *path* and all children past the orphan age guard."""
    past = time.time() - _BACKDATE_SECONDS
    entries = list(path.rglob("*"))
    entries.insert(0, path)
    for entry in entries:
        os.utime(entry, (past, past))


def test_prepare_sweeps_orphans_and_preserves_completed_runs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A fresh ``prepare()`` deletes orphans, keeps evidence, and names its run."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg-data"))
    data = XDGPaths.data_dir()
    data.mkdir(parents=True)

    # 1. Orphan with the legacy timestamp (seconds-minutes-hours-day-month-year).
    old_orphan = data / "sycan-old-06-51-10-29-08-2026"
    (old_orphan / "manifest").mkdir(parents=True)
    (old_orphan / "log").mkdir()
    _age(old_orphan)
    # 2. Orphan with the new ISO-like timestamp.
    new_orphan = data / "sycan-new-2026-08-29_10h51m06s"
    (new_orphan / "manifest").mkdir(parents=True)
    (new_orphan / "log").mkdir()
    _age(new_orphan)
    # 3. A completed run that carries its MP4.
    completed = data / "sycan-good-2026-08-29_10h51m06s"
    (completed / "manifest").mkdir(parents=True)
    (completed / "log").mkdir()
    (completed / "sycan-good.mp4").write_text("fake", encoding="utf-8")
    # 4. Non-run entries the sweep must never touch.
    (data / "venv").mkdir()
    (data / "venv" / "pyvenv.cfg").write_text("x", encoding="utf-8")
    linked = data / "linked"
    linked.symlink_to(completed, target_is_directory=True)

    paths = CapabilitiesSystemWorkspace().prepare(
        Uuid(),
        RenderRequestVO(input_path=PsdFilePathVO(value="art/sycan-front-shirt.psd")),
        SystemConfigVO(),
    )

    run_dir = Path(paths.output_path.value).parent
    assert re.fullmatch(
        r"sycan-front-shirt-\d{4}-\d{2}-\d{2}_\d{2}h\d{2}m\d{2}s", run_dir.name
    ), run_dir.name
    assert not old_orphan.exists(), "old-format orphan must be removed"
    assert not new_orphan.exists(), "new-format orphan must be removed"
    assert completed.exists() and (completed / "sycan-good.mp4").exists()
    assert (data / "venv").exists(), "venv must survive"
    assert linked.is_symlink(), "symlink must survive"
    # The new run gets its evidence log folder before the pipeline starts.
    assert (run_dir / "log").is_dir()
    assert Path(paths.log_path.value).parent == run_dir / "log"
