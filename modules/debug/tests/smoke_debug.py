"""Smoke test: Debug container starts and resolves its aggregate entry point."""

from __future__ import annotations

import time
from pathlib import Path

from modules.debug.src.root_debug_container import DebugContainer
from modules.debug.src.taxonomy_debug_vo import (
    DebugOperationVO,
    DebugRequestVO,
    DebugSubdirVO,
)
from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths


def test_debug_container_boots_and_resolves_output_dir(
    tmp_path: Path, monkeypatch
) -> None:
    cache = tmp_path / "cache"
    monkeypatch.setattr(XDGPaths, "cache_dir", staticmethod(lambda: cache))
    started = time.perf_counter()

    container = DebugContainer()
    response = container.orchestrator.execute(
        DebugRequestVO(
            operation=DebugOperationVO.RESOLVE_DEBUG_DIR,
            subdir=DebugSubdirVO(value="smoke-debug"),
        )
    )

    elapsed = time.perf_counter() - started
    assert response.exit_code == 0
    assert response.debug_dir is not None
    assert Path(response.debug_dir.value).is_dir()
    assert elapsed < 5.0, f"Debug boot and resolve took {elapsed:.2f}s"
