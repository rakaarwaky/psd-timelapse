"""Debug capability: stage, render, and report the visual-debug frames.

Owns the debug aggregate: manifest staging under an XDG debug dir,
texture extraction, mockup and cursor frame rasterization, contact
sheets, and the scene-geometry report. The file carries the debug I/O
(``json``, ``shutil``, ``Path``, ``Image``, console output) that
AES405 forbids in the agent, so the agent coordinates the run and this
capability performs the work.
"""

from __future__ import annotations

import json
import shutil
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar, cast

from PIL import Image

from modules.animator.src.contract_animator_protocol import (
    IAnimatorProtocol,
)
from modules.animator.src.utility_animator_silk_easing import silk_ease
from modules.compositor.src.contract_compositor_protocol import (
    IDesignMockupProtocol,
    IInteractionUIProtocol,
    IPhotoshopUIProtocol,
)
from modules.compositor.src.taxonomy_compositor_constant import (
    DOCUMENT_SAFE_INSET_PX,
)
from modules.compositor.src.taxonomy_compositor_error import CompositorError
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    CameraState,
    Scale3,
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    DEFAULT_CAMERA_DISTANCE,
    CameraTimeline,
    CanvasMapping,
    CanvasRect,
    CompositedSceneVO,
    InteractionFrameContext,
    ScreenSpaceTransform,
)
from modules.compositor.src.taxonomy_design_mockup_vo import (
    DesignMockupFrameRequest,
)
from modules.compositor.src.utility_camera_framing import (
    compute_frame_camera_state,
    world_anchor_for_output_point,
)
from modules.compositor.src.utility_photoshop_geometry import (
    photoshop_document_rect,
)
from modules.compositor.src.utility_psd_loader import load_psd_root_layers
from modules.debug.src.contract_debug_aggregate import DebugAggregate
from modules.debug.src.contract_debug_protocol import (
    IDebugInspectionProtocol,
)
from modules.debug.src.taxonomy_debug_vo import (
    DEBUG_OUTPUT_SIZE,
    DebugCursorFrameRequestVO,
    DebugFrameRequestVO,
    DebugOperationVO,
    DebugRequestVO,
    DebugResponseVO,
    DebugSubdirVO,
)
from modules.debug.src.utility_debug_visualizer import (
    infer_scene_bounds,
    render_debug_contact_sheet,
)
from modules.renderer.src.taxonomy_renderer_vo import InteractionSpriteVO
from modules.scripting.src.contract_scripting_protocol import (
    IScriptingProtocol,
)
from modules.shared.src.taxonomy_common_constant import DEFAULT_FPS
from modules.shared.src.taxonomy_common_error import DomainValidationError
from modules.shared.src.taxonomy_common_vo import FilePath
from modules.shared.src.taxonomy_path_vo import (
    ManifestPathVO,
    PsdFilePathVO,
)
from modules.shared.src.taxonomy_xdg_paths_vo import XDGPaths


@dataclass(frozen=True)
class DebugAssetBundle:
    """Pre-built assets one debug subcommand can consume without re-running stages.

    The CLI surface previously built these inside ``_build_mockup_assets`` and
    ``_build_cursor_assets``, which duplicated roughly 80% of their body and ran
    Scripting + Animator end to end per debug subcommand. The aggregate now owns
    that preparation and hands the surface a typed carrier instead of a bare
    tuple.
    """

    psd_path: Path
    layer_images: dict[str, tuple[tuple[int, int, int, int], object]]
    scene_size: tuple[int, int]
    scene_origin: tuple[int, int]
    document_rect: tuple[int, int, int, int]
    mapping: CanvasMapping
    screen_transform: ScreenSpaceTransform
    manifest_layers: list[dict[str, object]]
    animator_layers: dict[str, object]
    tex_dir: Path
    total_frames: int
    fps: float
    base_layers: Sequence[SceneLayer] | None


# ─── Block 1: Module Declaration ───
class DebugAggregateImpl(DebugAggregate, IDebugInspectionProtocol):
    """Debug-owned aggregate wiring the four debug protocols together.

    This is the only aggregate that re-exposes all four debug
    contracts through one interface, so the CLI surface no longer
    imports them individually and the AES201 row 9 breach is closed
    at the source.
    """

    def __init__(
        self,
        scripting: IScriptingProtocol,
        animator: IAnimatorProtocol,
        design_mockup: IDesignMockupProtocol,
        photoshop_ui: IPhotoshopUIProtocol,
        interaction_ui: IInteractionUIProtocol,
        debug_inspection: IDebugInspectionProtocol,
    ) -> None:
        self._scripting = scripting
        self._animator = animator
        self._design_mockup = design_mockup
        self._photoshop_ui = photoshop_ui
        self._interaction_ui = interaction_ui
        self._debug_inspection = debug_inspection

    # ─── Block 2: Module Contract ───
    def execute(
        self,
        request: DebugRequestVO,
    ) -> DebugResponseVO:
        """Dispatch one requested compositor debug verb and return its response."""
        handler = self._EXECUTORS.get(request.operation)
        if handler is None:
            raise ValueError(f"Unknown Debug operation: {request.operation}")
        return handler(self, request)

    def _exec_resolve_debug_dir(self, req: DebugRequestVO) -> DebugResponseVO:
        if req.subdir is None:
            raise ValueError("RESOLVE_DEBUG_DIR requires a subdir on the request")
        path = self.debug_dir(req.subdir, req.explicit_dir)
        return DebugResponseVO(
            operation=req.operation, debug_dir=FilePath(value=str(path))
        )

    def _exec_run_ui(self, req: DebugRequestVO) -> DebugResponseVO:
        if req.file_path is None:
            raise ValueError("RUN_UI requires a file_path on the request")
        code = self.run_ui(req.file_path, req.frame_index or 0, req.output_path)
        return DebugResponseVO(operation=req.operation, exit_code=code)

    def _exec_run_mockup(self, req: DebugRequestVO) -> DebugResponseVO:
        if req.file_path is None:
            raise ValueError("RUN_MOCKUP requires a file_path on the request")
        code = self.run_mockup(
            req.file_path, req.frame_index, req.output_dir, req.contact_sheet
        )
        return DebugResponseVO(operation=req.operation, exit_code=code)

    def _exec_run_mockup_from_scene(self, req: DebugRequestVO) -> DebugResponseVO:
        if req.scene is None:
            raise ValueError("RUN_MOCKUP_FROM_SCENE requires a scene on the request")
        frames = self.run_mockup_from_scene(req.scene, req.frame_index, req.output_dir)
        return DebugResponseVO(operation=req.operation, rendered_frames=frames)

    def _exec_run_cursor(self, req: DebugRequestVO) -> DebugResponseVO:
        if req.file_path is None:
            raise ValueError("RUN_CURSOR requires a file_path on the request")
        code = self.run_cursor(req.file_path, req.frame_index, req.output_dir)
        return DebugResponseVO(operation=req.operation, exit_code=code)

    def _exec_run_cursor_from_scene(self, req: DebugRequestVO) -> DebugResponseVO:
        if req.scene is None:
            raise ValueError("RUN_CURSOR_FROM_SCENE requires a scene on the request")
        self.run_cursor_from_scene(req.scene, req.frame_index, req.output_dir)
        return DebugResponseVO(operation=req.operation)

    def _exec_run_inspect(self, req: DebugRequestVO) -> DebugResponseVO:
        if req.file_path is None:
            raise ValueError("RUN_INSPECT requires a file_path on the request")
        code = self.run_inspect(req.file_path, req.as_json)
        return DebugResponseVO(operation=req.operation, exit_code=code)

    _EXECUTORS: ClassVar[
        dict[
            DebugOperationVO,
            Callable[[DebugAggregateImpl, DebugRequestVO], DebugResponseVO],
        ]
    ] = {
        DebugOperationVO.RESOLVE_DEBUG_DIR: _exec_resolve_debug_dir,
        DebugOperationVO.RUN_UI: _exec_run_ui,
        DebugOperationVO.RUN_MOCKUP: _exec_run_mockup,
        DebugOperationVO.RUN_MOCKUP_FROM_SCENE: _exec_run_mockup_from_scene,
        DebugOperationVO.RUN_CURSOR: _exec_run_cursor,
        DebugOperationVO.RUN_CURSOR_FROM_SCENE: _exec_run_cursor_from_scene,
        DebugOperationVO.RUN_INSPECT: _exec_run_inspect,
    }

    def debug_dir(self, subdir: DebugSubdirVO, explicit: FilePath | None) -> Path:
        """Resolve a debug output directory owned by the compositor aggregate."""
        return self._debug_dir(subdir.value, explicit.value if explicit else None)

    def run_ui(
        self,
        file_path: PsdFilePathVO,
        frame_index: int = 0,
        output_path: FilePath | None = None,
    ) -> int:
        """Render a single transparent Photoshop UI shell frame."""
        psd_path = Path(file_path.value)
        debug_root = self._debug_dir(f"ui-{psd_path.stem}", None)
        out = (
            Path(output_path.value)
            if output_path
            else (debug_root / f"photoshop-ui-{psd_path.stem}-f{frame_index}.png")
        )
        out.parent.mkdir(parents=True, exist_ok=True)

        # Stage both manifests so total_frames comes from the animator manifest,
        # matching the production run planning path (read_generated_manifests).
        scripting_data, animator_data = self._stage_manifest_pair(
            file_path, psd_path, debug_root
        )
        manifest_layers = self._manifest_layers_from_data(scripting_data)
        total_frames = DebugAggregateImpl._manifest_int(
            animator_data, "total_frames"
        )
        layer_images = load_psd_root_layers(psd_path)
        doc_rect = photoshop_document_rect(DEBUG_OUTPUT_SIZE)
        shell_image, rows_image = self._photoshop_ui.generate_photoshop_ui(
            manifest_layers,
            layer_images,
            frame_index,
            DEBUG_OUTPUT_SIZE,
            CanvasRect(*doc_rect),
            total_frames,
        )
        # The debug path composites the rows onto the shell in memory,
        # matching the CPU software rasterizer's behaviour.
        if rows_image is not None:
            from modules.compositor.src.utility_photoshop_geometry import shell_layout
            rows_y = shell_layout(DEBUG_OUTPUT_SIZE).rows_region[1]
            shell_image.alpha_composite(rows_image, dest=(0, rows_y))
        if isinstance(shell_image, Image.Image):
            shell_image.save(out)
        else:
            raise TypeError("Generated Photoshop UI frame is not a PIL Image")
        print(f"Photoshop UI shell frame {frame_index} saved to: {out}")
        return 0

    def run_mockup(
        self,
        file_path: PsdFilePathVO,
        frame_index: int | None = None,
        output_dir: FilePath | None = None,
        contact_sheet: bool = False,
    ) -> int:
        """Render debug frame(s) with safe-area overlays and optional contact sheet."""
        psd_path = Path(file_path.value)
        out_dir = self._debug_dir(
            f"mockup-{psd_path.stem}",
            output_dir.value if output_dir else None,
        )
        assets = self._build_assets(psd_path, out_dir, file_path)

        target_indices = self._target_frame_indices(frame_index, assets.total_frames)
        rendered_frames = self._render_mockup_frames(assets, target_indices, out_dir)

        if contact_sheet and rendered_frames:
            sheet = render_debug_contact_sheet(rendered_frames)
            sheet_path = out_dir / "contact-sheet.png"
            sheet.save(sheet_path)
            print(f"Generated contact sheet -> {sheet_path}")

        return 0

    def run_mockup_from_scene(
        self,
        scene: CompositedSceneVO,
        frame_index: int | None = None,
        output_dir: FilePath | None = None,
    ) -> list[tuple[int, Image.Image]]:
        """Render mockup debug frames from a pre-built cached scene VO.

        Reuses the scene's staged manifests, layer cache, mapping, and camera
        geometry without re-running Scripting + Animator, so a caller that
        already pays the pipeline cost for a render does not pay it again for
        each debug subcommand.
        """
        out_dir = self._debug_dir(
            f"mockup-scene-{scene.source_path.stem}",
            output_dir.value if output_dir else None,
        )
        assets = self._assets_from_scene(scene)
        target_indices = self._target_frame_indices(frame_index, assets.total_frames)
        return self._render_mockup_frames(assets, target_indices, out_dir)

    def run_cursor(
        self,
        file_path: PsdFilePathVO,
        frame_index: int | None = None,
        output_dir: FilePath | None = None,
    ) -> int:
        """Render isolated cursor trail and brush ring overlay debug frames."""
        psd_path = Path(file_path.value)
        out_dir = self._debug_dir(
            f"cursor-{psd_path.stem}",
            output_dir.value if output_dir else None,
        )
        # Cursor frames draw no design planes, so skip the base-layer mapping
        # outright instead of mapping every plane and then discarding it
        # (each mapping writes a base texture PNG the cursor path never reads).
        assets = self._build_assets(psd_path, out_dir, file_path, map_base_layers=False)

        target_indices = self._target_frame_indices(frame_index, assets.total_frames)
        self._render_cursor_frames(assets, target_indices, out_dir)
        return 0

    def run_cursor_from_scene(
        self,
        scene: CompositedSceneVO,
        frame_index: int | None = None,
        output_dir: FilePath | None = None,
    ) -> None:
        """Render cursor debug frames from a pre-built cached scene VO."""
        out_dir = self._debug_dir(
            f"cursor-scene-{scene.source_path.stem}",
            output_dir.value if output_dir else None,
        )
        assets = self._build_cursor_assets(self._assets_from_scene(scene))
        target_indices = self._target_frame_indices(frame_index, assets.total_frames)
        self._render_cursor_frames(assets, target_indices, out_dir)

    def compose_debug_frame(self, request: DebugFrameRequestVO) -> FilePath:
        """Delegate to the debug-inspection collaborator."""
        return self._debug_inspection.compose_debug_frame(request)

    def compose_cursor_frame(self, request: DebugCursorFrameRequestVO) -> FilePath:
        """Delegate to the debug-inspection collaborator."""
        return self._debug_inspection.compose_cursor_frame(request)

    def run_inspect(
        self,
        file_path: PsdFilePathVO,
        as_json: bool = False,
    ) -> int:
        """Print 2.5D scene geometry metrics and safe-zone camera coordinate mapping."""
        psd_path = Path(file_path.value)
        layer_images = load_psd_root_layers(psd_path)
        scene_size, scene_origin = infer_scene_bounds(layer_images)
        doc_rect = photoshop_document_rect(DEBUG_OUTPUT_SIZE)
        data = {
            "file": file_path.value,
            "scene_size": {"width": scene_size[0], "height": scene_size[1]},
            "scene_origin": {"x": scene_origin[0], "y": scene_origin[1]},
            "document_rect": {
                "x": doc_rect[0],
                "y": doc_rect[1],
                "width": doc_rect[2],
                "height": doc_rect[3],
            },
            "output_size": {
                "width": DEBUG_OUTPUT_SIZE[0],
                "height": DEBUG_OUTPUT_SIZE[1],
            },
        }
        if as_json:
            print(json.dumps(data, indent=2))
        else:
            print(f"2.5D Scene Geometry for {file_path.value}:")
            print(f"  Scene Size   : {scene_size[0]} x {scene_size[1]} px")
            print(f"  Scene Origin : ({scene_origin[0]}, {scene_origin[1]})")
            print(
                f"  Doc Rect     : ({doc_rect[0]}, {doc_rect[1]}) "
                f"{doc_rect[2]} x {doc_rect[3]} px"
            )
            print(
                f"  Output Size  : {DEBUG_OUTPUT_SIZE[0]} x {DEBUG_OUTPUT_SIZE[1]} px"
            )
        return 0

    # ─── Block 3: Module Helpers ───
    def __repr__(self) -> str:
        return "DebugAggregateImpl()"

    @staticmethod
    def _debug_dir(subdir: str, explicit: str | None) -> Path:
        """Resolve one debug output directory owned by the compositor aggregate."""
        if explicit is not None:
            p = Path(explicit)
            p.mkdir(parents=True, exist_ok=True)
            return p
        out = XDGPaths.cache_dir() / "debug" / subdir
        if out.exists():
            shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True, exist_ok=True)
        return out

    @staticmethod
    def _target_frame_indices(frame_index: int | None, total_frames: int) -> list[int]:
        """Resolve requested indices, sampling five spread frames by default."""
        if frame_index is not None:
            if frame_index < 0 or frame_index >= total_frames:
                raise DomainValidationError(
                    f"Frame index {frame_index} out of range [0, {total_frames - 1}]"
                )
            return [frame_index]
        return [
            0,
            total_frames // 4,
            total_frames // 2,
            (3 * total_frames) // 4,
            total_frames - 1,
        ]

    def _stage_manifest_pair(
        self,
        file_path: PsdFilePathVO,
        psd_path: Path,
        out_dir: Path,
    ) -> tuple[dict[str, object], dict[str, object]]:
        """Run the Scripting and Animator stages inside out_dir and parse both manifests."""
        scripting_path = out_dir / "scripting.json"
        animator_path = out_dir / "animator.json"
        self._scripting.orchestrate(
            file_path, output_path=ManifestPathVO(value=str(scripting_path))
        )
        self._animator.orchestrate(
            manifest_path=FilePath(value=str(scripting_path)),
            output_path=FilePath(value=str(animator_path)),
            psd_path=FilePath(value=str(psd_path)),
        )
        scripting_data = json.loads(scripting_path.read_text(encoding="utf-8"))
        animator_data = json.loads(animator_path.read_text(encoding="utf-8"))
        return scripting_data, animator_data

    def _load_manifests_from_scene(
        self, scene: CompositedSceneVO
    ) -> tuple[dict[str, object], dict[str, object]]:
        """Re-parse a cached scene VO's staged manifests without re-running stages."""
        scripting_data = json.loads(
            scene.scripting_manifest_path.read_text(encoding="utf-8")
        )
        animator_data = json.loads(
            scene.animator_manifest_path.read_text(encoding="utf-8")
        )
        return scripting_data, animator_data

    @staticmethod
    def _manifest_layers_from_data(
        scripting_data: dict[str, object],
    ) -> list[dict[str, object]]:
        layers = scripting_data.get("layers")
        return cast(list[dict[str, object]], layers) if isinstance(layers, list) else []

    @staticmethod
    def _manifest_int(data: dict[str, object], key: str) -> int:
        """Read one required integer manifest field or raise a domain error."""
        value = data.get(key)
        if isinstance(value, int):
            return value
        if isinstance(value, float):
            return int(value)
        if isinstance(value, str):
            try:
                return int(value, 0)
            except ValueError:
                pass
        raise CompositorError(f"Manifest field {key!r} is missing or not an integer")

    @staticmethod
    def _manifest_float(data: dict[str, object], key: str) -> float:
        """Read one float manifest field, falling back to the pipeline default."""
        value = data.get(key)
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str):
            try:
                return float(value)
            except ValueError:
                pass
        return float(DEFAULT_FPS)

    def _safe_zone_screen_transform(
        self,
        layer_images: dict[str, tuple[tuple[int, int, int, int], object]],
        manifest_layers: list[dict[str, object]],
        doc_rect: tuple[int, int, int, int],
    ) -> ScreenSpaceTransform:
        """Fit the extracted artwork silhouette inside the Photoshop safe area."""
        doc_safe = (
            doc_rect[0] + DOCUMENT_SAFE_INSET_PX,
            doc_rect[1] + DOCUMENT_SAFE_INSET_PX,
            doc_rect[2] - DOCUMENT_SAFE_INSET_PX,
            doc_rect[3] - DOCUMENT_SAFE_INSET_PX,
        )
        document_viewport = (
            float(doc_rect[0]),
            float(doc_rect[1]),
            float(doc_rect[2]),
            float(doc_rect[3]),
        )
        return self._design_mockup.adaptive_safe_zone_transform(
            DEBUG_OUTPUT_SIZE,
            doc_rect,
            layer_images,
            manifest_layers,
            doc_safe,
            document_viewport,
        )

    def _build_assets(
        self,
        psd_path: Path,
        out_dir: Path,
        file_path: PsdFilePathVO,
        *,
        map_base_layers: bool = True,
    ) -> DebugAssetBundle:
        """Run Scripting + Animator and precompute the mapping, transforms, and layers.

        This replaces the duplicated ``_build_mockup_assets`` /
        ``_build_cursor_assets`` body with one shared preparation path.
        ``map_base_layers=False`` skips the mockup-specific base-plane mapping
        for callers that never draw design planes (the cursor debug path):
        mapping builds — and writes to disk — a base texture PNG per manifest
        layer, work a cursor overlay frame discards immediately.
        """
        tex_dir = out_dir / "textures"
        tex_dir.mkdir(parents=True, exist_ok=True)

        scripting_data, animator_data = self._stage_manifest_pair(
            file_path, psd_path, out_dir
        )
        manifest_layers = self._manifest_layers_from_data(scripting_data)
        layer_images = load_psd_root_layers(psd_path)
        scene_size, scene_origin = infer_scene_bounds(layer_images)
        doc_rect = photoshop_document_rect(DEBUG_OUTPUT_SIZE)
        mapping = CanvasMapping.from_scene_bounds(
            DEBUG_OUTPUT_SIZE,
            scene_size,
            scene_origin,
            document_rect=CanvasRect(*doc_rect),
        )
        screen_transform = self._safe_zone_screen_transform(
            layer_images, manifest_layers, doc_rect
        )
        base_layers = (
            self._design_mockup.map_layers(
                layer_images, manifest_layers, scene_size, tex_dir, scene_origin
            )
            if map_base_layers
            else None
        )
        return DebugAssetBundle(
            psd_path=psd_path,
            layer_images=layer_images,
            scene_size=scene_size,
            scene_origin=scene_origin,
            document_rect=doc_rect,
            mapping=mapping,
            screen_transform=screen_transform,
            manifest_layers=manifest_layers,
            animator_layers=cast(dict[str, object], animator_data.get("layers", {})),
            tex_dir=tex_dir,
            total_frames=self._manifest_int(animator_data, "total_frames"),
            fps=self._manifest_float(animator_data, "fps"),
            base_layers=base_layers,
        )

    def _assets_from_scene(self, scene: CompositedSceneVO) -> DebugAssetBundle:
        """Reuse a cached scene VO's staged manifests and layer cache.

        The scene already owns layered assets, scene geometry, mapping, and the
        safe-zone transform, so only the base-layer mapping is skipped-free:
        cursor paths that need no design planes are served with a ``None``
        base-layer slot instead of re-running ``map_layers``.
        """
        tex_dir = scene.scene_tex_dir
        scripting_data, animator_data = self._load_manifests_from_scene(scene)
        manifest_layers = self._manifest_layers_from_data(scripting_data)
        doc_rect = photoshop_document_rect(DEBUG_OUTPUT_SIZE)
        return DebugAssetBundle(
            psd_path=scene.source_path,
            layer_images=scene.layer_images,
            scene_size=scene.canvas_size,
            scene_origin=scene.scene_origin,
            document_rect=doc_rect,
            mapping=scene.mapping,
            screen_transform=scene.screen_transform,
            manifest_layers=manifest_layers,
            animator_layers=cast(dict[str, object], animator_data.get("layers", {})),
            tex_dir=tex_dir,
            total_frames=self._manifest_int(animator_data, "total_frames"),
            fps=self._manifest_float(animator_data, "fps"),
            base_layers=scene.design_mockup_layers or None,
        )

    def _build_cursor_assets(
        self,
        assets: DebugAssetBundle,
    ) -> DebugAssetBundle:
        """Prepare cursor-debug assets without the mockup-specific base-layer mapping.

        Cursor frames do not need mapped design planes, so this path drops the
        base-layer slot and reuses the shared scene-geometry prep.
        """
        return DebugAssetBundle(
            psd_path=assets.psd_path,
            layer_images=assets.layer_images,
            scene_size=assets.scene_size,
            scene_origin=assets.scene_origin,
            document_rect=assets.document_rect,
            mapping=assets.mapping,
            screen_transform=assets.screen_transform,
            manifest_layers=assets.manifest_layers,
            animator_layers=assets.animator_layers,
            tex_dir=assets.tex_dir,
            total_frames=assets.total_frames,
            fps=assets.fps,
            base_layers=None,
        )

    def _render_mockup_frames(
        self,
        assets: DebugAssetBundle,
        target_indices: list[int],
        out_dir: Path,
    ) -> list[tuple[int, Image.Image]]:
        """Render each requested frame with camera state and safe-area overlays."""
        # One validated timeline for the whole debug command: the animated
        # ranges cannot change between the sampled frames.
        timeline = CameraTimeline.from_manifest_layers(assets.manifest_layers)
        rendered_frames: list[tuple[int, Image.Image]] = []
        for idx in target_indices:
            cam = compute_frame_camera_state(
                assets.manifest_layers,
                assets.layer_images,
                assets.animator_layers,
                idx,
                assets.scene_size,
                assets.scene_origin,
                assets.mapping.scene_fit_scale,
                DEFAULT_CAMERA_DISTANCE,
                ease=silk_ease,
                timeline=timeline,
            )
            mockup_layers = self._design_mockup.generate_design_mockup(
                DesignMockupFrameRequest(
                    base_layers=assets.base_layers or (),
                    layer_images=assets.layer_images,
                    manifest_layers=assets.manifest_layers,
                    animator_layers=assets.animator_layers,
                    frame_index=idx,
                    canvas_size=assets.scene_size,
                    texture_dir=assets.tex_dir,
                    scene_origin=assets.scene_origin,
                    screen_transform=assets.screen_transform,
                    camera_state=cam,
                    output_size=DEBUG_OUTPUT_SIZE,
                    mapping=assets.mapping,
                )
            )
            frame_planes: Mapping[str, SceneLayer] = {}
            for layer in mockup_layers:
                if layer.visible:
                    frame_planes[layer.layer_id] = layer
            sprite = self._interaction_ui.generate_interaction_ui(
                InteractionFrameContext(
                    output_size=DEBUG_OUTPUT_SIZE,
                    layer_images=assets.layer_images,
                    manifest_layers=assets.manifest_layers,
                    animator_layers=assets.animator_layers,
                    texture_dir=assets.tex_dir,
                    scene_size=assets.scene_size,
                    scene_origin=assets.scene_origin,
                    document_rect=assets.document_rect,
                    screen_transform=assets.screen_transform,
                    canvas_mapping=assets.mapping,
                    camera_state=cam,
                    frame_planes=frame_planes,
                ),
                idx,
            )
            print(f"frame {idx}: cursor={sprite.cursor_image is not None}, pos={tuple(round(v, 1) for v in sprite.cursor_position)}, brush={sprite.brush_image is not None}, pos={tuple(round(v, 1) for v in sprite.brush_position)}, layers={[l.name for l in mockup_layers if l.visible][:3]}")
            interaction_layers = self._build_interaction_scene_layers(
                cam, sprite, assets.mapping
            )
            frame_out = out_dir / f"frame-{idx:04d}.png"
            self._debug_inspection.compose_debug_frame(
                DebugFrameRequestVO(
                    camera=cam,
                    output_path=FilePath(value=str(frame_out)),
                    layers=tuple(mockup_layers) + tuple(interaction_layers),
                    frame_index=idx,
                    fps=assets.fps,
                )
            )
            rendered_frames.append((idx, Image.open(frame_out).convert("RGBA")))
            print(f"Rendered mockup debug frame {idx} -> {frame_out}")
        return rendered_frames

    def _build_interaction_scene_layers(
        self,
        cam: CameraState,
        sprite: InteractionSpriteVO,
        mapping: CanvasMapping,
    ) -> tuple[SceneLayer, ...]:
        """Build the cursor and brush-ring sprite scene layers for one frame.

        This mirrors the production compositor overlay path so the debug
        mockup frame shows the same interaction UI that the final MP4
        composites (or, when the production path drops them, proves they are
        not merely absent from this debug view).
        """
        layers: list[SceneLayer] = []
        scale = mapping.output_plane_world_scale(cam, plane_z=100.0)
        if sprite.cursor_image is not None:
            cursor_x, cursor_y = sprite.cursor_position
            world_pos = world_anchor_for_output_point(
                DEBUG_OUTPUT_SIZE, (cursor_x, cursor_y), cam, plane_z=100.0
            )
            layers.append(
                SceneLayer(
                    layer_id="interaction-cursor",
                    name="Cursor Sprite",
                    kind=SceneLayerKind.CURSOR,
                    texture_path="",
                    image_data=sprite.cursor_image,
                    transform=SceneTransform(
                        position=world_pos,
                        scale=Scale3(scale, scale, 1.0),
                    ),
                    visible=True,
                )
            )
        if sprite.brush_image is not None:
            brush_x, brush_y = sprite.brush_position
            world_pos = world_anchor_for_output_point(
                DEBUG_OUTPUT_SIZE, (brush_x, brush_y), cam, plane_z=100.0
            )
            layers.append(
                SceneLayer(
                    layer_id="interaction-brush",
                    name="Brush Ring Sprite",
                    kind=SceneLayerKind.CURSOR,
                    texture_path="",
                    image_data=sprite.brush_image,
                    transform=SceneTransform(
                        position=world_pos,
                        scale=Scale3(scale, scale, 1.0),
                    ),
                    visible=True,
                )
            )
        return tuple(layers)

    def _render_cursor_frames(
        self,
        assets: DebugAssetBundle,
        target_indices: list[int],
        out_dir: Path,
    ) -> None:
        """Composite each cursor overlay onto a checkerboard background and save it."""
        context = InteractionFrameContext(
            output_size=DEBUG_OUTPUT_SIZE,
            layer_images=assets.layer_images,
            manifest_layers=assets.manifest_layers,
            animator_layers=assets.animator_layers,
            texture_dir=assets.tex_dir,
            scene_size=assets.scene_size,
            scene_origin=assets.scene_origin,
            document_rect=assets.document_rect,
            screen_transform=assets.screen_transform,
            canvas_mapping=assets.mapping,
        )
        for idx in target_indices:
            sprite = self._interaction_ui.generate_interaction_ui(context, idx)
            frame_out = out_dir / f"cursor-frame-{idx:04d}.png"
            canvas = Image.new("RGBA", DEBUG_OUTPUT_SIZE, (0, 0, 0, 0))
            if sprite.cursor_image is not None:
                cx, cy = int(sprite.cursor_position[0]), int(sprite.cursor_position[1])
                cursor_img = cast(Image.Image, sprite.cursor_image)
                canvas.alpha_composite(cursor_img, dest=(cx, cy))
            if sprite.brush_image is not None:
                bx, by = int(sprite.brush_position[0]), int(sprite.brush_position[1])
                brush_img = cast(Image.Image, sprite.brush_image)
                half = brush_img.width // 2
                canvas.alpha_composite(brush_img, dest=(bx - half, by - half))
            canvas.save(frame_out)
            print(f"Rendered cursor debug frame {idx} -> {frame_out}")


__all__ = [
    "DebugAggregateImpl",
    "DebugAssetBundle",
]
