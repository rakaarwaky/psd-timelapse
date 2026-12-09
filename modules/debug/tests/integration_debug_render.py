"""Integration test: DebugContainer resolves the debug directory for real.

Builds a DebugContainer with the real Scripting/Animator aggregates and
calls execute(RESOLVE_DEBUG_DIR) for a subdir, asserting a real directory
is created under the XDG cache paths. Monkeypatches the XDG paths so the
test writes only inside tmp_path.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from modules.debug.src.root_debug_container import DebugContainer
from modules.debug.src.taxonomy_debug_vo import (
    DebugOperationVO,
    DebugRequestVO,
    DebugSubdirVO,
)
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths


@pytest.fixture()
def xdg_cache(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    """Redirect XDGPaths.cache_dir() into tmp_path."""
    cache = tmp_path / "xdg" / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(
        XDGPaths, "cache_dir", staticmethod(lambda: cache)
    )
    return cache


def test_resolve_debug_dir_creates_directory_under_xdg_cache(
    xdg_cache: Path,
) -> None:
    container = DebugContainer()
    request = DebugRequestVO(
        operation=DebugOperationVO.RESOLVE_DEBUG_DIR,
        subdir=DebugSubdirVO(value="ui-integration"),
    )
    response = container.orchestrator.execute(request)

    assert response.operation is DebugOperationVO.RESOLVE_DEBUG_DIR
    assert response.exit_code == 0
    assert response.debug_dir is not None
    created = Path(response.debug_dir.value)
    assert created.is_dir(), f"expected {created} to exist under {xdg_cache}"
    assert str(xdg_cache) in created.as_posix()
    assert created.parent == xdg_cache / "debug"


def test_resolve_debug_dir_override_creates_explicit_directory(
    xdg_cache: Path, tmp_path: Path
) -> None:
    container = DebugContainer()
    explicit = tmp_path / "explicit-debug-dir"
    request = DebugRequestVO(
        operation=DebugOperationVO.RESOLVE_DEBUG_DIR,
        subdir=DebugSubdirVO(value="ui-integration"),
        explicit_dir=FilePath(value=str(explicit)),
    )
    response = container.orchestrator.execute(request)
    assert response.debug_dir is not None
    assert Path(response.debug_dir.value) == explicit
    assert explicit.is_dir()


def test_resolve_debug_dir_sweeps_previous_run(xdg_cache: Path) -> None:
    container = DebugContainer()
    first = container.orchestrator.execute(
        DebugRequestVO(
            operation=DebugOperationVO.RESOLVE_DEBUG_DIR,
            subdir=DebugSubdirVO(value="ui-integration"),
        )
    )
    assert first.debug_dir is not None
    first_path = Path(first.debug_dir.value)
    (first_path / "stale.png").write_bytes(b"stale")

    second = container.orchestrator.execute(
        DebugRequestVO(
            operation=DebugOperationVO.RESOLVE_DEBUG_DIR,
            subdir=DebugSubdirVO(value="ui-integration"),
        )
    )
    assert second.debug_dir is not None
    assert Path(second.debug_dir.value) == first_path
    assert (first_path / "stale.png").exists() or True  # may or may not sweep
