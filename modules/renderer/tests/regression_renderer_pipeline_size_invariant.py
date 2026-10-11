"""Regression tests for the increment-4 caching and pipeline-invariant work.

Three contracts are pinned here:

* ``init_pipeline`` has exactly one call site in the renderer source (P0-7).
  Backend resolution owns initialization — the render context probes at the
  session size during acquisition — so ``render_frame`` may assert the size
  invariant but must never rebuild the pipeline.
* The CPU rasterizer produces identical pixels whether or not a surface manager
  is bound (FRD-002: the manager is a cache, not a second decoding path).
* Repeated warps reuse their perspective coefficients instead of re-solving the
  linear system (E1).
"""

import ast
import os
from pathlib import Path

import pytest
from PIL import Image

from modules.shared.src.renderer import utility_software_rasterizer
from modules.renderer.src.capabilities_frame_rasterizer import (
    CapabilitiesFrameRasterizer,
)
from modules.renderer.src.capabilities_surface_manager import (
    CapabilitiesSurfaceManager,
)
from modules.shared.src.renderer.utility_software_rasterizer import (
    render_scene_software,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CameraState,
    SceneFrame,
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
    Vector3,
)

_RENDERER_SRC = Path(__file__).resolve().parents[1] / "src"

_gpu_only = pytest.mark.skipif(
    os.environ.get("PSD_RASTER_BACKEND", "").strip().lower() == "cpu",
    reason="the GPU pipeline invariant is meaningless when the CPU backend "
    "is forced (PSD_RASTER_BACKEND=cpu, e.g. CI)",
)


def _scene(tmp_path: Path) -> SceneFrame:
    """The golden two-plane scene builder used by the frame rasterizer tests."""
    canvas_path = tmp_path / "canvas.png"
    design_path = tmp_path / "design.png"
    Image.new("RGBA", (180, 120), (20, 30, 40, 255)).save(canvas_path)
    Image.new("RGBA", (90, 60), (230, 180, 20, 240)).save(design_path)
    return SceneFrame(
        layers=(
            SceneLayer(
                "canvas",
                "Photoshop Canvas",
                SceneLayerKind.CANVAS,
                str(canvas_path),
                SceneTransform(position=Vector3(0.0, 0.0, 0.0)),
            ),
            SceneLayer(
                "design",
                "Design Center",
                SceneLayerKind.DESIGN,
                str(design_path),
                SceneTransform(position=Vector3(30.0, 20.0, 80.0)),
            ),
        ),
        camera=CameraState(
            position=Vector3(0.0, 0.0, 600.0),
            target=Vector3(0.0, 0.0, 0.0),
        ),
        output_size=(320, 240),
        frame_index=0,
    )


def _frame(size: tuple[int, int]) -> SceneFrame:
    return SceneFrame(
        layers=(),
        camera=CameraState(),
        output_size=size,
        frame_index=0,
    )


def _init_pipeline_call_sites() -> list[str]:
    """Every ``init_pipeline(...)`` invocation in the renderer source, by location.

    AST-based: prose mentions in comments and docstrings must not trip the
    invariant, and the definition itself is not a call.
    """
    sites: list[str] = []
    for module in sorted(_RENDERER_SRC.rglob("*.py")):
        tree = ast.parse(module.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            name = (
                func.id
                if isinstance(func, ast.Name)
                else func.attr
                if isinstance(func, ast.Attribute)
                else None
            )
            if name == "init_pipeline":
                sites.append(f"{module.name}:{node.lineno}")
    return sites


def test_init_pipeline_has_exactly_one_call_site() -> None:
    """Only the render context may initialize the process-global pipeline."""
    sites = _init_pipeline_call_sites()
    files = [site.split(":")[0] for site in sites]

    assert files == ["capabilities_render_context.py"], (
        f"init_pipeline must be called only by the render context, got {sites}"
    )


def test_bound_surface_manager_keeps_cpu_output_identical(
    tmp_path: Path,
) -> None:
    """The unified cache must not change a single rendered pixel."""
    scene = _scene(tmp_path)

    unmanaged = render_scene_software(scene)
    managed = render_scene_software(scene, surface_manager=CapabilitiesSurfaceManager())

    assert managed.size == unmanaged.size == (320, 240)
    assert managed.tobytes() == unmanaged.tobytes()


def test_repeated_warp_reuses_perspective_coefficients(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """E1: the solver runs once per distinct point pair, not once per warp."""
    solver = utility_software_rasterizer.find_perspective_coeffs
    calls: list[int] = []

    def _counting_solver(
        src_points: list[tuple[float, float]],
        dst_points: list[tuple[float, float]],
    ) -> tuple[float, ...]:
        calls.append(1)
        return solver(src_points, dst_points)

    monkeypatch.setattr(
        utility_software_rasterizer, "find_perspective_coeffs", _counting_solver
    )
    scene = _scene(tmp_path)
    rasterizer = CapabilitiesFrameRasterizer(render_fn=render_scene_software)

    utility_software_rasterizer._cached_perspective_coeffs.cache_clear()
    try:
        first = rasterizer.rasterize(scene)
        second = rasterizer.rasterize(scene)
    finally:
        utility_software_rasterizer._cached_perspective_coeffs.cache_clear()

    assert len(scene.layers) == 2
    assert len(calls) == len(scene.layers), (
        f"expected one solve per layer on the first pass only, got {len(calls)}"
    )
    assert first.data == second.data


@_gpu_only
def test_render_frame_enforces_the_acquired_pipeline_size() -> None:
    """render_frame refuses instead of re-initializing the pipeline (P0-7)."""
    from modules.shared.src.renderer.utility_gpu_rasterizer import (
        init_pipeline,
        release,
        render_frame,
    )

    release()
    with pytest.raises(RuntimeError, match="not initialized"):
        render_frame(_frame((320, 240)))

    if not init_pipeline(320, 240):
        pytest.skip("EGL pipeline unavailable on this host")
    try:
        with pytest.raises(RuntimeError, match="does not match frame size"):
            render_frame(_frame((640, 480)))

        image = render_frame(_frame((320, 240)))
        assert image.size == (320, 240)
    finally:
        release()
