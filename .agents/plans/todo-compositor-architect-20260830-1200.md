# Plan: compositor — Architect

**Save to:** `.agents/plans/todo-compositor-architect-20260830-1200.md`

## Summary

The `compositor` feature is structurally sound: file naming follows `layer_concern_role.py`, capabilities implement their shared protocols, the agent depends only on contracts + utility, and the root container performs legal composition. The **single 🔴 CRITICAL issue** is an AES205 layer-cycle root cause: taxonomy (`taxonomy_xdg_paths_vo.py`) imports utility (`utility_common_xdg_paths.py`), inverting the mandatory dependency direction and producing both scan violations (the `animator` easing hit is the same cycle observed from the utility side through `shared/common/__init__.py`). Secondary 🟡 issues: renderer-owned constants (GLSL shaders, codecs, a CRF value contradicting PRD) living in compositor taxonomy, business/technical computation leaking into the Agent and into taxonomy VOs, stateful module-global caches in the Utility layer, dead contract surface (`project_frame`, cursor/overlay entity params, six dead camera-projection helpers), and mostly-unused domain error taxonomy.

## Findings

### Layer Boundaries

| # | Severity | Issue | Location | Recommendation |
|---|----------|-------|----------|----------------|
| 1 | 🔴 CRITICAL | **AES205 root cause:** taxonomy imports utility (`APP_NAME`, `resolve_xdg_dir`, `ensure_psd_dirs`). Taxonomy must depend on nothing; this creates the taxonomy↔utility bidirectional layer cycle reported for both `taxonomy_xdg_paths_vo.py` and `utility_animator_easing.py` (which reaches the cycle via `shared/common/__init__.py`). | `modules/shared/src/common/taxonomy_xdg_paths_vo.py:10-14` | Inline stdlib-only env resolution in taxonomy; move `APP_NAME` to `taxonomy_common_constant.py`; utility re-imports from taxonomy (legal direction). Fixed code below. |
| 2 | 🟡 WARNING | Renderer-owned technical constants in compositor taxonomy: `VERTEX_SHADER`, `FRAGMENT_SHADER` (shader compilation is Render Context & Driver ownership per Renderer FRD), `VIDEO_CODEC_H264/H265`, `PIXEL_FORMAT_*`. Also `DEFAULT_CRF = 23` **contradicts PRD/config CRF 18** (`PsdToMp4Config.crf = 18`). Compositor FRD: “no ModernGL/EGL/FFmpeg dependency.” | `modules/shared/src/compositor/taxonomy_compositor_constant.py` | Move shaders/codecs/pixel formats to renderer taxonomy; delete `DEFAULT_CRF` (CRF is owned by `PsdToMp4Config`). |
| 3 | 🟡 WARNING | Agent performs pixel synthesis and plane geometry math: `Image.new(...)` texture creation in `_store_base_planes`, camera-locked rescaling in `_scaled_camera_locked_plane`, parallax positioning in `_make_ui_layer` (`pos = camera.pos * (1 - UI_PARALLAX_FACTOR)`). Agent must coordinate, not compute scene results. | `modules/compositor/src/agent_compositor_orchestrator.py` | Extract plane construction to a new stateless utility (fixed code below); move parallax/camera-locked math into Camera Projection capability. |
| 4 | 🟡 WARNING | Perspective camera optics (FOV trig, `safe_zone_world_scale`, `output_plane_world_scale`, `ui_scale` constructing a default camera) live inside taxonomy VO `CanvasMapping`. Taxonomy must stay free of technical concerns. | `modules/shared/src/compositor/taxonomy_compositor_vo.py` (`CanvasMapping`) | Move scale computations into `utility_camera_framing` as functions taking `(mapping, camera)`; keep `CanvasMapping` pure data. |
| 5 | 🟡 WARNING | Business rule in taxonomy: `is_layer_active_at_frame` encodes animation-window policy (`ANIMATED_TEXTURE_TYPES` gating + visible-range semantics). | `modules/shared/src/compositor/taxonomy_compositor_vo.py` | Relocate to a utility helper consumed by capabilities; taxonomy keeps only `validate_visible_range` data extraction. |
| 6 | 🟡 WARNING | Stateful module-global objects in Utility layer, violating “Utility must use stateless standalone functions only / no stateful objects”: `_texture_store`, `_static_shell_cache`, `_DYNAMIC_SHELL_CACHE`, `_THUMBNAIL_CACHE`, `_SILHOUETTE_CACHE`, plus design-mockup module-global `_REVEAL_CACHE`. | `utility_texture_registry.py`, `utility_photoshop_ui.py`, `utility_brush_reveal.py`, `capabilities_design_mockup.py` | Own caches as capability-instance attributes (state within execution scope) or an explicitly injected registry wired by Root. |
| 7 | 🟡 WARNING | Misplaced responsibility: `archive_manifests` on `DesignMockupProtocol`. Manifest archival is unrelated to plane mapping; orchestrator can call `utility_manifest_archive.archive_run_manifests` directly (Agent→Utility is allowed). | `contract_design_mockup_protocol.py`, `agent_compositor_orchestrator.py::_generate_manifests` | Remove from protocol/capability; call utility from orchestrator. |

### Naming

| # | Severity | Issue | Location | Recommendation |
|---|----------|-------|----------|----------------|
| 1 | 🟢 INFO | `utility_manifest_ui.py` concern name is misleading — it draws brush rings and mouse pointers, not manifest UI. | `modules/compositor/src/utility_manifest_ui.py` | Rename to `utility_interaction_cursor.py` (layer_concern_role). |
| 2 | 🟢 INFO | `taxonomy_compositor_vo.py` hosts free functions beyond VOs (`as_float`, `lru_lookup/lru_store`, keyframe selection). | `modules/shared/src/compositor/taxonomy_compositor_vo.py` | Keep pure data helpers temporarily; move technical LRU mechanics out once utility ownership (Boundary #6) is resolved. |

### Orphan

| # | Severity | Issue | Location | Recommendation |
|---|----------|-------|----------|----------------|
| 1 | 🟡 WARNING | Dead private cluster in `CapabilitiesCameraProjection`: `_build_camera_basis`, `_ray_direction`, `_unit_vector`, `_validate_output_point`, `_validate_ray_direction`, `_validate_plane_distance` — zero call sites (`world_anchor_for_output_point` delegates to utility). | `capabilities_camera_projection.py` | Delete all six methods (fixed code below). |
| 2 | 🟡 WARNING | Contract path unused by the pipeline: `CameraProjectionProtocol.project_frame` and `camera_state(action_state)` are implemented but never called; orchestrator assembles `SceneFrame` itself. `project_frame` also ignores its `mapping` parameter. FRD assigns frame assembly to Camera Projection. | `capabilities_camera_projection.py`, `agent_compositor_orchestrator.py::_build_scene_frame` | Route final assembly through `project_frame`, or shrink the protocol to the methods the pipeline actually uses. |
| 3 | 🟡 WARNING | `CursorEntity` / `UIOverlayEntity` params are declared in `InteractionUIProtocol.generate_interaction_ui` and immediately `del`-ed; no implementation consumes them. | `contract_interaction_ui_protocol.py`, `capabilities_interaction_ui.py` | Remove both parameters from protocol + implementation (fixed code below). |
| 4 | 🟡 WARNING | Domain error taxonomy mostly orphaned: `SceneAssemblyError`, `CameraProjectionError`, `MockupLayerError`, `PhotoshopUiAssetError`, `FrameCompositionError` never raised; `utility_photoshop_ui.py` raises raw `FileNotFoundError` for missing assets despite `PhotoshopUiAssetError` existing for exactly that case. | `taxonomy_compositor_error.py`, `utility_photoshop_ui.py` | Raise domain errors (fixed code below); improves FRD “capability-owned error” traceability. |
| 5 | 🟢 INFO | `utility_debug_visualizer.py` has no importers inside the compositor module. | `modules/compositor/src/utility_debug_visualizer.py` | Confirm CLI debug commands consume it; remove if unused. |
| 6 | 🟢 INFO | `infer_scene_bounds` duplicates `CapabilitiesDesignMockup.infer_scene_space` (same union-bounds math). | `utility_debug_visualizer.py` vs `capabilities_design_mockup.py` | Consolidate into one utility function. |
| 7 | 🟢 INFO | `shared/common/__init__.py` exports `APP_NAME` in `__all__` but never imports it (latent broken export; currently masked by `taxonomy_xdg_paths_vo` re-importing it from utility). | `modules/shared/src/common/__init__.py` | Import `APP_NAME` from `taxonomy_common_constant` (fixed code below). |
| 8 | 🟢 INFO | `DesignMockupFrameRequest.camera_state` is passed by the orchestrator but never read (design planes intentionally anchor to the canonical camera). | `taxonomy_design_mockup_vo.py`, `capabilities_design_mockup.py` | Document intent or drop the field. |

### Scalability

| # | Severity | Issue | Location | Recommendation |
|---|----------|-------|----------|----------------|
| 1 | 🟡 WARNING | Orchestrator SRP bloat (~600 LOC): manifest planning, layout math, plane construction, per-frame transform computation, progress emission. | `agent_compositor_orchestrator.py` | Keep sequencing/progress; delegate geometry to capabilities/utility (see Boundary #3 fix). |
| 2 | 🟡 WARNING | `DesignMockupProtocol` is overly wide (6 methods incl. PSD I/O and archival) — ISP pressure, hard to substitute implementations. | `contract_design_mockup_protocol.py` | Split: plane mapping protocol vs. extraction utility calls; drop `archive_manifests`. |
| 3 | 🟢 INFO | `utility_photoshop_ui.py` monolith (~700 lines) mixes geometry, static shell drawing, dynamic panel drawing, caching. | `utility_photoshop_ui.py` | Split geometry (`photoshop_document_rect`, `photoshop_safe_area_geometry`) from rendering. |
| 4 | 🟢 INFO | Per-frame per-animated-layer PNG writes (`{layer_id}-{frame:06d}.png`) create O(frames) disk churn even though `SceneLayer.image_data` already carries inline pixels. | `capabilities_design_mockup.py::_render_layer_texture` | Prefer in-memory handoff; persist only textures the Renderer GPU cache requires. |

### Data Flow

| # | Severity | Issue | Location | Recommendation |
|---|----------|-------|----------|----------------|
| 1 | 🔴 CRITICAL | Layer import cycle taxonomy → utility (same root cause as Boundary #1); unidirectional flow breaks at the shared layer. | `shared/src/common/` | Fixed code below; re-run `lint-arwaky-cli scan modules/`. |
| 2 | 🟢 INFO | Run reservation is released after `prepare_scene`; `iter_frames` streaming does not hold `_active`, leaving a window where a second `prepare_scene` is accepted mid-stream (FRD QA: “one orchestrator run rejects a concurrent second video”). | `agent_compositor_orchestrator.py` | Hold the run reservation across frame consumption, or document the System controller as the single-job guard. |
| 3 | 🟢 INFO | `SceneFrame` assembly bypasses the Camera Projection contract path (Orphan #2) — flow stays unidirectional, but contract and runtime data flow disagree. | `agent_compositor_orchestrator.py::_build_scene_frame` | Align flow with contract. |

## Violations

- **AES205 CIRCULAR_IMPORT** — `modules/shared/src/common/taxonomy_xdg_paths_vo.py:1` (taxonomy → utility edge).
- **AES205 CIRCULAR_IMPORT** — `modules/animator/src/utility_animator_easing.py:1` (same cycle observed from utility side through `modules/shared/src/common/__init__.py`; verify resolution after the shared fix — file not present in this module bundle).

No naming-convention violations detected (all files match `layer_concern_role.py`; exceptions `__init__.py` allowed).

## Action Items

- [ ] **P0** Break the taxonomy→utility cycle: rewrite `taxonomy_xdg_paths_vo.py`, move `APP_NAME` to taxonomy constants, update `utility_common_xdg_paths.py` (fixed code below).
- [ ] **P0** Re-run `lint-arwaky-cli scan modules/`; confirm both AES205 violations clear (incl. animator easing).
- [ ] **P1** Delete the six dead private methods in `capabilities_camera_projection.py`.
- [ ] **P1** Move shaders/codec/pixel-format constants to renderer taxonomy; delete `DEFAULT_CRF` (PRD CRF 18 is canonical).
- [ ] **P1** Extract base-plane synthesis from orchestrator into `utility_scene_planes.py`; relocate parallax/camera-locked math to Camera Projection.
- [ ] **P1** Raise `PhotoshopUiAssetError` / `MockupLayerError` / `CameraProjectionError` instead of raw built-ins.
- [ ] **P2** Protocol cleanup: drop `cursor`/`overlay_entity` params, drop `archive_manifests` from `DesignMockupProtocol`, reconcile `project_frame` usage.
- [ ] **P2** Move module-global caches into capability-instance state (or injected registry).
- [ ] **P3** Rename `utility_manifest_ui.py`; split `utility_photoshop_ui.py`; consolidate `infer_scene_bounds`.

## Fixed Code

### `modules/shared/src/common/taxonomy_common_constant.py`

```python
# Add application identity so taxonomy stays self-contained (moved from utility layer).
APP_NAME: Final = "psd-timelapse"
# ... add "APP_NAME" to __all__
```

### `modules/shared/src/common/taxonomy_xdg_paths_vo.py`

```python
"""XDG Base Directory paths (taxonomy layer).

Linux XDG standard paths for PSD Timelapse.

Layer rule: Taxonomy depends on nothing. This module uses stdlib only and
never imports Utility/Capability/Contract layers. Environment lookup is
inlined as ambient configuration data so the previous Taxonomy -> Utility
edge (AES205) is eliminated.
"""

import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Final

from modules.shared.src.common.taxonomy_common_constant import APP_NAME

# Run-folder timestamp format (ISO-like readable): 2026-08-29_10h51m06s
RUN_FOLDER_TIMESTAMP_FORMAT: Final = "%Y-%m-%d_%Hh%Mm%Ss"

_XDG_DEFAULT_SUBDIRS: Final = {
    "XDG_CONFIG_HOME": ".config",
    "XDG_DATA_HOME": ".local/share",
    "XDG_CACHE_HOME": ".cache",
    "XDG_STATE_HOME": ".local/state",
    "XDG_RUNTIME_DIR": ".local/run",
    "XDG_VIDEOS_DIR": "Videos",
}


def _xdg_base(env_key: str) -> Path:
    """Resolve one XDG base directory from environment or home default."""
    env_value = os.environ.get(env_key)
    if env_value:
        return Path(env_value)
    return Path.home() / _XDG_DEFAULT_SUBDIRS[env_key]


class XDGPaths:
    """Linux XDG Base Directory specification paths."""

    @staticmethod
    def config_dir() -> Path:
        """~/.config/psd-timelapse/ - Configuration files."""
        return _xdg_base("XDG_CONFIG_HOME") / APP_NAME

    @staticmethod
    def data_dir() -> Path:
        """~/.local/share/psd-timelapse/ - User data (manifests, outputs)."""
        return _xdg_base("XDG_DATA_HOME") / APP_NAME

    @staticmethod
    def venv_dir() -> Path:
        """~/.local/share/psd-timelapse/venv/ - Isolated Python virtual environment."""
        return XDGPaths.data_dir() / "venv"

    @staticmethod
    def cache_dir() -> Path:
        """~/.cache/psd-timelapse/ - Temporary rendered frames, intermediate files."""
        return _xdg_base("XDG_CACHE_HOME") / APP_NAME

    @staticmethod
    def state_dir() -> Path:
        """~/.local/state/psd-timelapse/ - Logs, history."""
        return _xdg_base("XDG_STATE_HOME") / APP_NAME

    @staticmethod
    def runtime_dir() -> Path:
        """$XDG_RUNTIME_DIR/psd-timelapse/ - Sockets, PID files."""
        return _xdg_base("XDG_RUNTIME_DIR") / APP_NAME

    @staticmethod
    def videos_dir() -> Path:
        """~/Videos/psd-timelapse/ - Default output directory for rendered MP4s."""
        return _xdg_base("XDG_VIDEOS_DIR") / APP_NAME

    @staticmethod
    def psd_output_dir(psd_stem: str, timestamp: str | None = None) -> Path:
        """<data_dir>/<psd-stem>-<timestamp>/ - Per-PSD output root."""
        ts = timestamp or datetime.now(UTC).astimezone().strftime(
            RUN_FOLDER_TIMESTAMP_FORMAT
        )
        return XDGPaths.data_dir() / f"{psd_stem}-{ts}"


__all__ = [
    "APP_NAME",
    "RUN_FOLDER_TIMESTAMP_FORMAT",
    "XDGPaths",
]
```

> Note: `XDGPaths.ensure_dirs()` is removed from taxonomy (directory creation is a technical operation). It reappears in utility as `ensure_xdg_dirs()` below.

### `modules/shared/src/common/utility_common_xdg_paths.py`

```python
"""Stateless XDG environment resolution (utility layer).

Dependency direction restored: Utility -> Taxonomy (legal).
"""

import os
from collections.abc import Iterable
from pathlib import Path

from modules.shared.src.common.taxonomy_common_constant import APP_NAME
from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths


def resolve_xdg_dir(env_var: str, default_subdir: str) -> Path:
    """Resolve an XDG directory from environment variable or default fallback."""
    env_value = os.environ.get(env_var)
    if env_value:
        return Path(env_value)
    return Path.home() / default_subdir


def ensure_psd_dirs(*dirs: Path | Iterable[Path]) -> None:
    """Ensure directory paths exist on disk."""
    for item in dirs:
        if isinstance(item, (Path, str)):
            Path(item).mkdir(parents=True, exist_ok=True)
        elif isinstance(item, Iterable):
            for path in item:
                Path(path).mkdir(parents=True, exist_ok=True)


def ensure_xdg_dirs() -> None:
    """Create all required XDG directories (relocated from XDGPaths.ensure_dirs)."""
    ensure_psd_dirs(
        XDGPaths.config_dir(),
        XDGPaths.data_dir(),
        XDGPaths.cache_dir(),
        XDGPaths.state_dir(),
        XDGPaths.videos_dir(),
    )


__all__ = [
    "APP_NAME",
    "ensure_psd_dirs",
    "ensure_xdg_dirs",
    "resolve_xdg_dir",
]
```

### `modules/shared/src/common/__init__.py`

```python
# Fix broken export: APP_NAME was listed in __all__ but never imported.
from .taxonomy_common_constant import APP_NAME, DEFAULT_FPS, DEFAULT_HEIGHT, DEFAULT_WIDTH
```

### `modules/compositor/src/utility_scene_planes.py` (new file)

```python
"""Stateless construction of static workspace background and document canvas planes."""

from pathlib import Path

from PIL import Image

from modules.compositor.src.utility_texture_registry import store_texture
from modules.shared.src.compositor.taxonomy_compositor_constant import (
    CANVAS_COLOR,
    PANEL_COLOR,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    Scale3,
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
    Vector3,
)


def build_workspace_background_plane(
    texture_dir: Path, output_size: tuple[int, int]
) -> SceneLayer:
    """Build the opaque workspace background plane at z=-200."""
    image = Image.new("RGBA", output_size, PANEL_COLOR)
    texture_path = texture_dir / "photoshop-background.png"
    store_texture(str(texture_path), image)
    return SceneLayer(
        layer_id="photoshop-workspace-background",
        name="Photoshop Workspace Background",
        kind=SceneLayerKind.CANVAS,
        texture_path=str(texture_path),
        image_data=image,
        transform=SceneTransform(
            position=Vector3(0.0, 0.0, -200.0), scale=Scale3(1.0, 1.0, 1.0)
        ),
        visible=True,
    )


def build_document_canvas_plane(
    texture_dir: Path, output_size: tuple[int, int], canvas_scale: float
) -> SceneLayer:
    """Build the document canvas plane at z=-100."""
    image = Image.new("RGBA", output_size, CANVAS_COLOR)
    texture_path = texture_dir / "photoshop-canvas.png"
    store_texture(str(texture_path), image)
    return SceneLayer(
        layer_id="document-canvas",
        name="Photoshop Document Canvas",
        kind=SceneLayerKind.CANVAS,
        texture_path=str(texture_path),
        image_data=image,
        transform=SceneTransform(
            position=Vector3(0.0, 0.0, -100.0),
            scale=Scale3(canvas_scale, canvas_scale, 1.0),
        ),
        visible=True,
    )


__all__ = ["build_document_canvas_plane", "build_workspace_background_plane"]
```

### `modules/compositor/src/agent_compositor_orchestrator.py`

```python
# Replace pixel synthesis with utility delegation (Agent no longer touches PIL):
from modules.compositor.src.utility_scene_planes import (
    build_document_canvas_plane,
    build_workspace_background_plane,
)

def _store_base_planes(
    self, work_dir: Path, canvas_scale: float
) -> tuple[SceneLayer, SceneLayer]:
    """Persist and wrap the static background and document-canvas planes."""
    texture_dir = work_dir / _SCENE_TEXTURE_DIR
    output_size = (self._config.width, self._config.height)
    background_plane = build_workspace_background_plane(texture_dir, output_size)
    canvas_plane = build_document_canvas_plane(texture_dir, output_size, canvas_scale)
    return background_plane, canvas_plane

# Also replace the direct utility call in _generate_manifests:
from modules.compositor.src.utility_manifest_archive import archive_run_manifests
archive_run_manifests(
    source_path, scripting_manifest_path, animator_manifest_path, target_dir=work_dir
)
# ... and drop self._design_mockup.archive_manifests(...)
```

### `modules/compositor/src/capabilities_camera_projection.py`

```python
# Delete the dead cluster (zero call sites; ray math is owned by utility_camera_framing):
#   _build_camera_basis, _ray_direction, _unit_vector,
#   _validate_output_point, _validate_ray_direction, _validate_plane_distance
```

### `modules/shared/src/compositor/contract_interaction_ui_protocol.py` + `capabilities_interaction_ui.py`

```python
# Protocol — remove never-consumed entity parameters:
class InteractionUIProtocol(ABC):
    @abstractmethod
    def generate_interaction_ui(
        self, context: InteractionFrameContext, frame_index: int
    ) -> Path:
        """Render one transparent cursor/brush overlay into ``context.texture_dir``."""

# Implementation — drop `del cursor, overlay_entity` and the two params.
```

### `modules/compositor/src/utility_photoshop_ui.py`

```python
from modules.shared.src.compositor.taxonomy_compositor_error import (
    PhotoshopUiAssetError,
)

@functools.lru_cache(maxsize=128)
def _load_icon(category: str, name: str, size: tuple[int, int]) -> Image.Image:
    path = _asset_path("ui_icons", category, name)
    if not path.is_file():
        raise PhotoshopUiAssetError(f"Photoshop UI icon is missing: {path}")
    return Image.open(path).convert("RGBA").resize(size, Image.Resampling.BILINEAR)

# Same replacement in _paste_header_logo for the missing Ps_logo.png case.
```

## Checklist

- [x] Prerequisites read (ARCHITECTURE.md, PRD.md, FRD, AGENTS.md from bundle; RULES_AES.md referenced via scan report)
- [x] Feature identified (`modules/compositor/` + `modules/shared/` counterparts)
- [x] All 7 dimensions analyzed (naming, boundaries, capabilities, agent, orphan, scalability, data flow)
- [x] Severity categorized (1🔴 root cause / 12🟡 / 10🟢)
- [x] Plan written (NEW issues + fixed code)
- [x] Saved to correct path (`.agents/plans/todo-compositor-architect-20260830-1200.md`)

