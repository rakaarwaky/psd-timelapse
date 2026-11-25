"""Golden-frame pixel-diff visual-regression gate.

Renders ``fixtures/sycan-front-shirt.psd`` through the Compositor scene graph
and the renderer's backend-selected rasterizer (CPU software by default, GPU
when ``PSD_RASTER_BACKEND`` resolves to GPU), then diffs a bounded sample of
frames against the committed golden baseline
(``.github/benchmarks/golden_frames.npz``).

A frame fails the gate when the share of pixels whose any RGBA channel differs
from the golden frame exceeds ``per_frame_pixel_diff_budget_percent`` (2.0%
by default, stored in ``.github/benchmarks/golden-frame-tolerance.json``).

Usage:
    PSD_RASTER_BACKEND=cpu pytest modules/renderer/tests/regression_renderer_golden_frame_pixel_diff.py
    PSD_RASTER_BACKEND=cpu pytest ... --baseline-recapture   # recapture baseline
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pytest

from modules.compositor.src.root_compositor_container import CompositorContainer
from modules.renderer.src.root_renderer_container import RendererContainer
from modules.shared.src.common.taxonomy_pipeline_state_vo import PsdToMp4Config
from modules.shared.src.renderer.taxonomy_renderer_vo import RenderDeviceConfigVO

_REPO_ROOT = Path(__file__).resolve().parents[3]
_FIXTURE_PSD = _REPO_ROOT / "fixtures" / "sycan-front-shirt.psd"
_BENCH_DIR = _REPO_ROOT / ".github" / "benchmarks"
_TOLERANCE_PATH = _BENCH_DIR / "golden-frame-tolerance.json"
_GOLDEN_PATH = _BENCH_DIR / "golden_frames.npz"

_CHANNEL_EPSILON = 0  # exact-channel match required; any change counts


def _load_tolerance() -> dict:
    return json.loads(_TOLERANCE_PATH.read_text(encoding="utf-8"))


def _render_sample_frames(
    sample_indices: list[int],
    workspace: Path,
    output_size: tuple[int, int],
) -> dict[int, np.ndarray]:
    """Rasterize the sampled frames of the fixture through the selected backend.

    Uses ``RendererContainer().frame_rasterizer`` so the render honors
    ``PSD_RASTER_BACKEND``: the CPU software rasterizer on CI/PR, the GPU
    rasterizer when a nightly runner resolves one.
    """
    renderer = RendererContainer()
    compositor = CompositorContainer(
        config=PsdToMp4Config(width=output_size[0], height=output_size[1])
    )
    scene = compositor.orchestrator.prepare_scene(_FIXTURE_PSD, workspace)
    # Acquire a render session at the output size so the process-global GPU
    # pipeline is initialized at exactly these dimensions. This matches the
    # P0-7 invariant enforced by render_frame: pipeline size must equal frame
    # size. Acquisition, not per-frame re-init, owns realignment (PR #61).
    # Guard behind PSD_RASTER_BACKEND so the CPU-forced CI path never probes
    # the GPU pipeline (acquire_session calls _probe_gpu_pipeline which does
    # not consult the env var).
    render_context = renderer.render_context
    _cpu_forced = os.environ.get("PSD_RASTER_BACKEND", "").strip().lower() == "cpu"
    if not _cpu_forced:
        render_context.acquire_session(
            RenderDeviceConfigVO(width=output_size[0], height=output_size[1])
        )
    # Keep this a streaming read: materializing every interpolated scene frame
    # makes the golden gate's memory scale with the entire animation duration.
    rasterizer = renderer.frame_rasterizer
    by_index: dict[int, np.ndarray] = {}
    wanted = set(sample_indices)
    try:
        for frame in compositor.orchestrator.iter_frames(scene):
            if frame.frame_index in wanted:
                buffer = rasterizer.rasterize(frame)
                by_index[frame.frame_index] = np.frombuffer(
                    buffer.data, dtype=np.uint8
                ).reshape(buffer.height, buffer.width, 4)
            if len(by_index) == len(wanted):
                break
    finally:
        if not _cpu_forced:
            render_context.release_session()
    missing = sorted(wanted - set(by_index))
    if missing:
        raise AssertionError(f"sample frames not produced: {missing}")
    return by_index


def _pixel_diff_percent(a: np.ndarray, b: np.ndarray) -> float:
    """Share of pixels where any RGBA channel differs by more than epsilon."""
    if a.shape != b.shape:
        return 100.0
    diff = np.abs(a.astype(np.int16) - b.astype(np.int16))
    changed = (diff > _CHANNEL_EPSILON).any(axis=-1)
    return float(changed.mean() * 100.0)


def _sha256_concat(frames: dict[int, np.ndarray]) -> str:
    digest = hashlib.sha256()
    for index in sorted(frames):
        digest.update(frames[index].tobytes())
    return digest.hexdigest()


def _recapture_baseline(
    sample_indices: list[int],
    tolerance: dict,
    workspace: Path,
    output_size: tuple[int, int],
) -> None:
    """Rewrite the golden NPZ and tolerance JSON from a fresh render."""
    frames = _render_sample_frames(sample_indices, workspace, output_size)

    arrays = {f"frame_{index:04d}": frames[index] for index in sorted(frames)}
    np.savez_compressed(_GOLDEN_PATH, **arrays)

    payload = json.loads(json.dumps(tolerance))
    payload["golden"]["sha256_of_concatenated_sample_rgba"] = _sha256_concat(frames)
    _TOLERANCE_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(
        f"[baseline-recapture] wrote {_GOLDEN_PATH} and {_TOLERANCE_PATH} "
        f"({len(frames)} frames, sha256={_sha256_concat(frames)})"
    )


def _gate_against_baseline(
    sample_indices: list[int],
    tolerance: dict,
    workspace: Path,
    output_size: tuple[int, int],
) -> None:
    """Diff freshly rendered samples against the committed golden baseline."""
    budget = float(tolerance["thresholds"]["per_frame_pixel_diff_budget_percent"])
    max_over = int(tolerance["thresholds"]["max_frames_allowed_over_budget"])

    golden: dict[int, np.ndarray] = {}
    with np.load(_GOLDEN_PATH) as archive:
        for index in sample_indices:
            key = f"frame_{index:04d}"
            if key not in archive:
                raise AssertionError(f"golden baseline missing {key}")
            golden[index] = archive[key]

    fresh = _render_sample_frames(sample_indices, workspace, output_size)

    over_budget: list[tuple[int, float]] = []
    lines = [
        "| frame | golden px | diff percent | budget percent | status |",
        "| --- | ---: | ---: | ---: | --- |",
    ]
    for index in sorted(fresh):
        diff_pct = _pixel_diff_percent(fresh[index], golden[index])
        status = "PASS" if diff_pct <= budget else "FAIL"
        if diff_pct > budget:
            over_budget.append((index, diff_pct))
        lines.append(
            f"| {index} | {golden[index].size} | {diff_pct:.4f}% | {budget}% | {status} |"
        )

    print("\n".join(lines))
    if len(over_budget) > max_over:
        detail = ", ".join(f"frame {i} ({p:.4f}%)" for i, p in over_budget)
        raise AssertionError(
            f"golden-frame pixel-diff gate failed: {len(over_budget)} frame(s) "
            f"exceed the {budget}% budget ({detail}); allowed {max_over}"
        )


def _recapture_requested(config: pytest.Config) -> bool:
    return bool(config.getoption("--baseline-recapture"))


@pytest.mark.skipif(not _FIXTURE_PSD.is_file(), reason="fixture PSD not present")
def test_golden_frame_pixel_diff_gate(
    pytestconfig: pytest.Config, tmp_path: Path
) -> None:
    """RENDER golden frame: sampled frames stay within the pixel-diff budget."""
    tolerance = _load_tolerance()
    sample_indices = list(tolerance["golden"]["sample_frame_indices"])
    output_size = tuple(tolerance["generated"]["output_size"])

    if _recapture_requested(pytestconfig):
        _recapture_baseline(
            sample_indices, tolerance, tmp_path / "workspace", output_size
        )
        return

    if not _GOLDEN_PATH.is_file():
        raise AssertionError(
            f"golden baseline {_GOLDEN_PATH} is missing; run with "
            "--baseline-recapture to create it"
        )
    _gate_against_baseline(
        sample_indices, tolerance, tmp_path / "workspace", output_size
    )


__all__ = ["test_golden_frame_pixel_diff_gate"]
