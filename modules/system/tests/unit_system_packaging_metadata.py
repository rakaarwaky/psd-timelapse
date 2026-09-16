"""Packaging metadata for the whole workspace, guarded from the system suite.

The repo root is the only distribution anyone builds: every import reads
`modules.<name>.src.*`, so the per-feature pyprojects carry metadata and no
packaging config. Version bump automation (setuptools-scm or bump-my-version)
is deferred by the consolidated plan of 2026-09-15, so the versions stay
literal and this file is what keeps them from drifting again.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]


def _document(path: Path) -> dict[str, object]:
    with path.open("rb") as handle:
        return dict(tomllib.load(handle))


def _project_version(document: dict[str, object]) -> object:
    project = document.get("project")
    assert isinstance(project, dict), "pyproject declares no [project] table"
    return project.get("version")


def _module_pyprojects() -> list[Path]:
    paths = sorted((_REPO_ROOT / "modules").glob("*/pyproject.toml"))
    assert len(paths) == 8, f"expected 8 module pyprojects, found {len(paths)}"
    return paths


def test_every_pyproject_declares_the_root_version() -> None:
    """One release, one version: a module file that drifts fails the gate."""
    root_version = _project_version(_document(_REPO_ROOT / "pyproject.toml"))
    drifted = {
        path.relative_to(_REPO_ROOT).as_posix(): _project_version(_document(path))
        for path in _module_pyprojects()
        if _project_version(_document(path)) != root_version
    }
    assert not drifted, f"versions differ from the root {root_version!r}: {drifted}"


def test_module_pyprojects_declare_no_packaging_layout() -> None:
    """Root `include = ["modules*"]` is the layout; a per-module block would fight it."""
    configured = [
        path.relative_to(_REPO_ROOT).as_posix()
        for path in _module_pyprojects()
        if "tool" in _document(path)
    ]
    assert not configured, f"per-module [tool.*] config returned: {configured}"
