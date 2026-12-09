"""Scene-layout capability: static geometry, base planes, and scene assembly."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

from modules.compositor.src.contract_canvas_mapping_protocol import (
    ICanvasMappingProtocol,
)
from modules.compositor.src.contract_compositor_scene_assembly_protocol import (
    ICompositorSceneAssemblyProtocol,
)
from modules.compositor.src.contract_design_mockup_protocol import (
    IDesignMockupProtocol,
)
from modules.compositor.src.taxonomy_compositor_constant import (
    DEFAULT_CAMERA_DISTANCE,
    DOCUMENT_CANVAS_PLANE_Z,
    DOCUMENT_SAFE_INSET_PX,
)
from modules.compositor.src.taxonomy_compositor_error import SceneAssemblyError
from modules.compositor.src.taxonomy_compositor_preparation_vo import (
    CompositorManifestsVO,
    CompositorRunPathsVO,
    CompositorTimingVO,
    SceneLayoutVO,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneLayer,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    CanvasRect,
    CompositedSceneVO,
    ScreenSpaceTransform,
)
from modules.compositor.src.utility_photoshop_geometry import (
    photoshop_document_rect,
)
from modules.compositor.src.utility_scene_planes import (
    build_document_canvas_plane,
    build_workspace_background_plane,
)
from modules.compositor.src.utility_texture_registry import store_texture
from modules.shared.src.taxonomy_pipeline_state_vo import PsdToMp4Config


# ─── Block 1: Module Declaration ───
class CapabilitiesCompositorSceneAssembly(ICompositorSceneAssemblyProtocol):
    """Resolve one run's static scene geometry and assemble its scene graph."""

    def __init__(
        self,
        design_mockup: IDesignMockupProtocol,
        canvas_mapping: ICanvasMappingProtocol,
    ) -> None:
        self._design_mockup = design_mockup
        self._canvas_mapping = canvas_mapping

    # ─── Block 2: Module Contract ───
    def resolve_layout(
        self,
        paths: CompositorRunPathsVO,
        manifests: CompositorManifestsVO,
        config: PsdToMp4Config,
    ) -> SceneLayoutVO:
        """Resolve scene geometry, mappings, planes, and safe-zone transform."""
        output_size = (config.width, config.height)
        width, height = output_size
        if width * 16 != height * 9:
            raise SceneAssemblyError(
                f"Output size {width}x{height} does not match the configured 9:16 ratio"
            )
        layer_images = self._design_mockup.load_psd_root_layers(paths.source_path)
        canvas_size, scene_origin = self._design_mockup.infer_scene_space(layer_images)
        design_mockup_layers = self._design_mockup.map_layers(
            layer_images,
            manifests.scripting_layers,
            canvas_size,
            paths.scene_tex_dir,
            scene_origin,
        )
        runtime_document_rect = photoshop_document_rect(output_size)
        frame_mapping = self._canvas_mapping.build_canvas_mapping(
            output_size,
            canvas_size,
            scene_origin,
            document_rect=CanvasRect(*runtime_document_rect),
        )
        screen_transform = self._safe_zone_transform(
            output_size, runtime_document_rect, layer_images, manifests.scripting_layers
        )
        return SceneLayoutVO(
            layer_images=layer_images,
            canvas_size=canvas_size,
            scene_origin=scene_origin,
            design_mockup_layers=tuple(design_mockup_layers),
            runtime_document_rect=runtime_document_rect,
            frame_mapping=frame_mapping,
            screen_transform=screen_transform,
        )

    def assemble_scene(
        self,
        paths: CompositorRunPathsVO,
        manifests: CompositorManifestsVO,
        timing: CompositorTimingVO,
        layout: SceneLayoutVO,
        config: PsdToMp4Config,
    ) -> CompositedSceneVO:
        """Build the immutable composited-scene value object."""
        output_size = (config.width, config.height)
        mapping = layout.frame_mapping
        canvas_scale = mapping.output_plane_world_scale(plane_z=DOCUMENT_CANVAS_PLANE_Z)
        background_plane, canvas_plane = self._store_base_planes(
            paths.scene_tex_dir, output_size, canvas_scale
        )
        return CompositedSceneVO(
            source_path=paths.source_path,
            scripting_manifest_path=paths.scripting_manifest_path,
            animator_manifest_path=paths.animator_manifest_path,
            total_frames=timing.total_frames,
            fps=timing.fps,
            output_size=output_size,
            scene_tex_dir=paths.scene_tex_dir,
            manifest_layers=manifests.scripting_layers,
            animator_layers=manifests.animator_layers,
            layer_images=layout.layer_images,
            canvas_size=layout.canvas_size,
            scene_origin=layout.scene_origin,
            design_mockup_layers=layout.design_mockup_layers,
            background_plane=background_plane,
            canvas_plane=canvas_plane,
            runtime_document_rect=layout.runtime_document_rect,
            doc_canvas_rect=CanvasRect(*layout.runtime_document_rect),
            screen_transform=layout.screen_transform,
            mapping=mapping,
            camera_distance=DEFAULT_CAMERA_DISTANCE,
            scene_fit_scale=mapping.scene_fit_scale,
            ui_scale=mapping.ui_scale,
            canvas_scale=canvas_scale,
            interaction_scale=mapping.ui_scale,
        )

    # ─── Block 3: Module Helpers ───
    def __repr__(self) -> str:
        return (
            "CapabilitiesCompositorSceneAssembly("
            f"design_mockup={self._design_mockup!r}, "
            f"canvas_mapping={self._canvas_mapping!r})"
        )

    def _safe_zone_transform(
        self,
        output_size: tuple[int, int],
        runtime_document_rect: tuple[int, int, int, int],
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        manifest_layers: Sequence[Mapping[str, object]],
    ) -> ScreenSpaceTransform:
        """Build the adaptive safe-zone transform from the document safe area."""
        document_safe = (
            runtime_document_rect[0] + DOCUMENT_SAFE_INSET_PX,
            runtime_document_rect[1] + DOCUMENT_SAFE_INSET_PX,
            runtime_document_rect[2] - DOCUMENT_SAFE_INSET_PX,
            runtime_document_rect[3] - DOCUMENT_SAFE_INSET_PX,
        )
        return self._design_mockup.adaptive_safe_zone_transform(
            output_size,
            runtime_document_rect,
            layer_images,
            manifest_layers,
            (
                float(document_safe[0]),
                float(document_safe[1]),
                float(document_safe[2]),
                float(document_safe[3]),
            ),
            (
                float(runtime_document_rect[0]),
                float(runtime_document_rect[1]),
                float(runtime_document_rect[2]),
                float(runtime_document_rect[3]),
            ),
        )

    @staticmethod
    def _store_base_planes(
        texture_dir: Path,
        output_size: tuple[int, int],
        canvas_scale: float,
    ) -> tuple[SceneLayer, SceneLayer]:
        """Persist and wrap the static background and document-canvas planes."""
        background_plane = build_workspace_background_plane(texture_dir, output_size)
        store_texture(background_plane.texture_path, background_plane.image_data)
        canvas_plane = build_document_canvas_plane(
            texture_dir, output_size, canvas_scale
        )
        store_texture(canvas_plane.texture_path, canvas_plane.image_data)
        return background_plane, canvas_plane


__all__ = ["CapabilitiesCompositorSceneAssembly"]
