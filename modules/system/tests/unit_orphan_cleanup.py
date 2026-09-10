"""Unit coverage for orphan run-folder cleanup (no .mp4) under the data dir."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from modules.system.src.utility_orphan_cleanup import (
    is_orphan_run_dir,
    prune_orphan_runs,
)

RUN_TS = "2026-08-29_10h51m06s"


def _make_run_dir(base: Path, stem: str, *, with_mp4: bool = False) -> Path:
    """Create <base>/<stem>-<RUN_TS> with manifest/ + log/; optionally an mp4."""
    run = base / f"{stem}-{RUN_TS}"
    (run / "manifest").mkdir(parents=True)
    (run / "log").mkdir(parents=True)
    if with_mp4:
        (run / f"{stem}.mp4").write_text("fake")
    return run


def test_orphan_without_mp4_is_removed(tmp_path: Path, monkeypatch) -> None:
    """A run folder containing only manifest/ + log/ (no mp4) is removed."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    orphan = _make_run_dir(tmp_path / "data" / "psd-timelapse", "sycan-pants")
    removed = prune_orphan_runs()
    assert removed == 1
    assert not orphan.exists()


def test_legacy_old_format_orphan_is_removed(tmp_path: Path, monkeypatch) -> None:
    """Orphans from pre-ISO runs (old %S-%M-%H-%d-%m-%Y names) are removed too."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    old = tmp_path / "data" / "psd-timelapse" / "sycan-old-06-51-10-29-08-2026"
    (old / "manifest").mkdir(parents=True)
    (old / "log").mkdir()
    removed = prune_orphan_runs()
    assert removed == 1
    assert not old.exists()


def test_non_orphan_with_mp4_preserved(tmp_path: Path, monkeypatch) -> None:
    """A run folder that contains an .mp4 at its root is preserved."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    kept = _make_run_dir(
        tmp_path / "data" / "psd-timelapse", "sycan-front", with_mp4=True
    )
    removed = prune_orphan_runs()
    assert removed == 0
    assert kept.is_dir()
    assert (kept / "sycan-front.mp4").is_file()


def test_nested_mp4_marks_non_orphan(tmp_path: Path, monkeypatch) -> None:
    """An .mp4 nested in a subfolder still counts as (non-orphan) output."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    run = _make_run_dir(tmp_path / "data" / "psd-timelapse", "sycan-skirt")
    (run / "frames").mkdir()
    (run / "frames" / "out.mp4").write_text("fake")
    assert prune_orphan_runs() == 0
    assert run.is_dir()


def test_venv_untouched(tmp_path: Path, monkeypatch) -> None:
    """The venv directory is never touched even when data dir is otherwise empty."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    venv = tmp_path / "data" / "psd-timelapse" / "venv"
    venv.mkdir(parents=True)
    (venv / "pyvenv.cfg").write_text("fake")
    removed = prune_orphan_runs()
    assert removed == 0
    assert venv.is_dir()
    assert (venv / "pyvenv.cfg").is_file()


def test_symlink_dir_untouched(tmp_path: Path, monkeypatch) -> None:
    """A symlinked directory under data dir is never removed."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    data = tmp_path / "data" / "psd-timelapse"
    data.mkdir(parents=True)
    target = tmp_path / "real"
    target.mkdir()
    link = data / "linked"
    os.symlink(target, link)
    assert prune_orphan_runs() == 0
    assert link.is_symlink()


def test_empty_data_dir_no_crash(tmp_path: Path, monkeypatch) -> None:
    """Pruning an empty (or non-existent) data dir returns 0 with no error."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    assert prune_orphan_runs() == 0
    # Real but empty data dir.
    (tmp_path / "data" / "psd-timelapse").mkdir(parents=True)
    assert prune_orphan_runs() == 0


def test_explicit_data_dir_override(tmp_path: Path) -> None:
    """prune_orphan_runs accepts an explicit data_dir, independent of XDG."""
    orphan = _make_run_dir(tmp_path, "sycan-pants")
    assert prune_orphan_runs(tmp_path) == 1
    assert not orphan.exists()


def test_is_orphan_run_dir_detects_pattern_and_mp4(tmp_path: Path) -> None:
    """is_orphan_run_dir matches the timestamp pattern and mp4 presence."""
    orphan = _make_run_dir(tmp_path, "sycan-pants")
    kept = _make_run_dir(tmp_path, "sycan-front", with_mp4=True)
    # A directory that matches the stem-timestamp pattern but is a symlink.
    target = tmp_path / "real"
    target.mkdir()
    link = tmp_path / f"sycan-link-{RUN_TS}"
    os.symlink(target, link)
    # Non-matching name (e.g. a plain config dir) should never be orphan.
    plain = tmp_path / "config"
    plain.mkdir()

    assert is_orphan_run_dir(orphan) is True
    assert is_orphan_run_dir(kept) is False
    assert is_orphan_run_dir(link) is False
    assert is_orphan_run_dir(plain) is False


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
