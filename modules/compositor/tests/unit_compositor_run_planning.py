"""Unit tests for the run-planning capability that backs scene preparation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from modules.compositor.src.capabilities_compositor_run_planning import (
    CapabilitiesCompositorRunPlanning,
)
from modules.compositor.src.taxonomy_compositor_preparation_vo import (
    SCENE_TEXTURE_DIR,
    CompositorManifestsVO,
    CompositorTimingVO,
)


def _write_manifest(path: Path, payload: dict[str, Any]) -> None:
    """Write one generated manifest the way the planners do."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def _planning() -> CapabilitiesCompositorRunPlanning:
    return CapabilitiesCompositorRunPlanning()


def test_reserve_run_paths_creates_the_work_layout(tmp_path: Path) -> None:
    """The run reserves an exclusive uuid-stamped folder and its texture folder."""
    work_dir = tmp_path / "runs" / "one"

    paths = _planning().reserve_run_paths(Path("sycan.psd"), work_dir)

    # BE-007: each run owns a unique subdirectory under the work dir so two
    # processes never overwrite each other's manifests or textures.
    assert paths.work_dir.parent == work_dir
    assert paths.work_dir.name.startswith("sycan-")
    assert paths.scene_tex_dir == paths.work_dir / SCENE_TEXTURE_DIR
    assert work_dir.is_dir()
    assert paths.scene_tex_dir.is_dir()


def test_reserve_run_paths_names_both_manifests_after_the_source(
    tmp_path: Path,
) -> None:
    """Both planned manifests carry the source stem the archive keys on."""
    source_path = tmp_path / "sycan-front-shirt.psd"

    paths = _planning().reserve_run_paths(source_path, tmp_path / "work")

    assert paths.source_path == source_path
    assert paths.scripting_manifest_path.name == (
        "scripting-manifest-sycan-front-shirt.json"
    )
    assert paths.animator_manifest_path.name == (
        "animator-manifest-sycan-front-shirt.json"
    )


def test_reserve_run_paths_is_idempotent_over_an_existing_work_dir(
    tmp_path: Path,
) -> None:
    """Re-running into the same work directory never trips the folder creation."""
    planning = _planning()
    planning.reserve_run_paths(Path("sycan.psd"), tmp_path)

    paths = planning.reserve_run_paths(Path("sycan.psd"), tmp_path)

    assert paths.scene_tex_dir.is_dir()


def test_read_generated_manifests_returns_layers_and_declared_timeline(
    tmp_path: Path,
) -> None:
    """The read step exposes both layer payloads and the animator timeline."""
    paths = _planning().reserve_run_paths(Path("sycan.psd"), tmp_path)
    scripting_layers = [{"id": "layer-0", "animation_type": "drag"}]
    _write_manifest(paths.scripting_manifest_path, {"layers": scripting_layers})
    _write_manifest(
        paths.animator_manifest_path,
        {
            "layers": {"layer-0": {"visible_range": [0, 9]}},
            "total_frames": 240,
            "fps": 30,
        },
    )

    manifests = _planning().read_generated_manifests(paths)

    assert manifests.scripting_layers == scripting_layers
    assert manifests.animator_layers == {"layer-0": {"visible_range": [0, 9]}}
    assert manifests.declared_total_frames == 240
    assert manifests.declared_fps == 30.0


def test_read_generated_manifests_reports_malformed_json_with_position(
    tmp_path: Path,
) -> None:
    """A truncated manifest fails as invalid JSON, not as a bare traceback."""
    paths = _planning().reserve_run_paths(Path("sycan.psd"), tmp_path)
    paths.animator_manifest_path.write_text('{"layers": ', encoding="utf-8")

    with pytest.raises(ValueError, match=r"not valid JSON \(.*line 1\)"):
        _planning().read_generated_manifests(paths)


def test_read_generated_manifests_rejects_a_missing_manifest(tmp_path: Path) -> None:
    """A planner that wrote nothing stops the run before the archive step."""
    paths = _planning().reserve_run_paths(Path("sycan.psd"), tmp_path)

    with pytest.raises(FileNotFoundError):
        _planning().read_generated_manifests(paths)


@pytest.mark.parametrize(
    "scripting_payload,animator_payload",
    [
        ({"layers": {}}, {"layers": {}, "total_frames": 1, "fps": 30.0}),
        ({"layers": []}, {"layers": [], "total_frames": 1, "fps": 30.0}),
    ],
)
def test_read_generated_manifests_rejects_incompatible_layer_structures(
    tmp_path: Path,
    scripting_payload: dict[str, Any],
    animator_payload: dict[str, Any],
) -> None:
    """Scripting layers must be a list and animator layers a mapping."""
    paths = _planning().reserve_run_paths(Path("sycan.psd"), tmp_path)
    _write_manifest(paths.scripting_manifest_path, scripting_payload)
    _write_manifest(paths.animator_manifest_path, animator_payload)

    with pytest.raises(TypeError, match="incompatible layer structures"):
        _planning().read_generated_manifests(paths)


@pytest.mark.parametrize(
    "missing_key,payload",
    [
        (
            "total_frames",
            {"layers": {}, "fps": 30.0},
        ),
        (
            "fps",
            {"layers": {}, "total_frames": 240},
        ),
    ],
)
def test_read_generated_manifests_rejects_missing_animator_key(
    tmp_path: Path,
    missing_key: str,
    payload: dict[str, Any],
) -> None:
    """A manifest without total_frames or fps raises a structured ValueError."""
    paths = _planning().reserve_run_paths(Path("sycan.psd"), tmp_path)
    _write_manifest(paths.scripting_manifest_path, {"layers": []})
    _write_manifest(paths.animator_manifest_path, payload)

    with pytest.raises(ValueError, match=f"missing required key.*{missing_key}"):
        _planning().read_generated_manifests(paths)


def test_archive_generated_manifests_copies_both_into_the_run_folder(
    tmp_path: Path,
) -> None:
    """Both manifests land in the run's own manifest folder, not the parent."""
    paths = _planning().reserve_run_paths(Path("sycan.psd"), tmp_path)
    _write_manifest(paths.scripting_manifest_path, {"layers": []})
    _write_manifest(
        paths.animator_manifest_path,
        {"layers": {}, "total_frames": 3, "fps": 30.0},
    )

    _planning().archive_generated_manifests(paths)

    archived = paths.work_dir / "manifest"
    assert sorted(path.name for path in archived.iterdir()) == sorted(
        [paths.scripting_manifest_path.name, paths.animator_manifest_path.name]
    )


def test_validate_frame_timing_accepts_a_positive_timeline() -> None:
    """A positive declared timeline becomes the run's timing carrier."""
    manifests = CompositorManifestsVO(
        scripting_layers=[],
        animator_layers={},
        declared_total_frames=120,
        declared_fps=24.0,
    )

    timing = _planning().validate_frame_timing(manifests)

    assert timing == CompositorTimingVO(total_frames=120, fps=24.0)


@pytest.mark.parametrize(
    "total_frames,fps",
    [(0, 30.0), (-3, 30.0), (120, 0.0), (120, -1.0)],
)
def test_validate_frame_timing_rejects_a_non_positive_timeline(
    total_frames: int, fps: float
) -> None:
    """Zero or negative timeline values block the run with the known message."""
    manifests = CompositorManifestsVO(
        scripting_layers=[],
        animator_layers={},
        declared_total_frames=total_frames,
        declared_fps=fps,
    )

    with pytest.raises(ValueError, match="positive frame count and FPS"):
        _planning().validate_frame_timing(manifests)
