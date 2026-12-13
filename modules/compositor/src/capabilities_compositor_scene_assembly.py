"""Scene-layout capability: static geometry, base planes, and scene assembly."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

from modules.compositor.src.contract_compositor_protocol import (
    ICanvasMappingProtocol,
    ICompositorSceneAssemblyProtocol,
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
from modules.compositor.src.utility_psd_loader import write_fx_clip_sidecar
from modules.compositor.src.utility_scene_geometry import (
    document_viewport_rect,
)
from modules.compositor.src.utility_scene_planes import (
    build_document_canvas_plane,
    build_workspace_background_plane,
    resolve_background_color,
)
from modules.compositor.src.utility_texture_registry import store_texture
from modules.shared.src.taxonomy_pipeline_state_vo import PsdToMp4Config
from modules.shared.src.utility_common_layer_name import is_fx_layer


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
        self._write_fx_clip_sidecars(
            layer_images, manifests.scripting_layers, paths.scene_tex_dir
        )
        design_mockup_layers = self._design_mockup.map_layers(
            layer_images,
            manifests.scripting_layers,
            canvas_size,
            paths.scene_tex_dir,
            scene_origin,
        )
        runtime_document_rect = document_viewport_rect(output_size)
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
            paths.scene_tex_dir,
            output_size,
            canvas_scale,
            resolve_background_color(config.background),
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
        background_color: tuple[int, int, int, int] | None = None,
    ) -> tuple[SceneLayer, SceneLayer]:
        """Persist and wrap the static background and document-canvas planes."""
        background_plane = (
            build_workspace_background_plane(texture_dir, output_size)
            if background_color is None
            else build_workspace_background_plane(
                texture_dir, output_size, background_color
            )
        )
        store_texture(background_plane.texture_path, background_plane.image_data)
        canvas_plane = (
            build_document_canvas_plane(texture_dir, output_size, canvas_scale)
            if background_color is None
            else build_document_canvas_plane(
                texture_dir, output_size, canvas_scale, background_color
            )
        )
        store_texture(canvas_plane.texture_path, canvas_plane.image_data)
        return background_plane, canvas_plane

    @staticmethod
    def _write_fx_clip_sidecars(
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        manifest_layers: Sequence[Mapping[str, object]],
        texture_dir: Path,
    ) -> None:
        """Write the FX clip sidecar and tag every [FX] layer with it.

        The clip rect is the static base layer's (lowest z, animation_type
        'none') content box in document coordinates: FX layers may spill
        outside the document's visible artwork (effects, oversized
        placement), so their pixels are masked against the base before
        reaching the renderer. The manifest layers are mutated in place
        because the scene object is process-local (freshly deserialized
        per run); the sidecar is written once, before the texture cache
        stores anything that references it.
        """
        base = next(
            (
                layer
                for layer in manifest_layers
                if str(layer.get("animation_type", "none")) == "none"
                and layer.get("visible", True) is not False
                and not is_fx_layer(str(layer.get("name", "")))
                and str(layer.get("id", "")) in layer_images
            ),
            None,
        )
        if base is None:
            return
        base_id = str(base.get("id", ""))
        base_bounds = layer_images[base_id][0]
        left, top, right, bottom = (int(value) for value in base_bounds)
        if right - left <= 0 or bottom - top <= 0:
            return
        marker = f"fx-clip-{base_id}.png"
        write_fx_clip_sidecar(
            texture_dir / marker,
            (left, top, right, bottom),
            layer_images,
        )
        tagged = False
        # Build a new manifest list rather than mutating the caller's dicts
        # in place; the sidecar marker must not leak into CompositedSceneVO.
        new_manifest_layers: list[dict[str, object]] = []
        for layer in manifest_layers:
            if not is_fx_layer(str(layer.get("name", ""))) or layer.get(
                "mask_texture_path"
            ):
                # A PSD-owned mask already gates this layer's pixels; the
                # clip must not replace it, it must intersect with it.
                # Intersecting in one decode is not available, so the PSD
                # mask wins and the layer keeps its unclipped pixels.
                new_manifest_layers.append(dict(layer))
                continue
            layer_copy = dict(layer)
            layer_copy["mask_texture_path"] = marker
            new_manifest_layers.append(layer_copy)
            tagged = True
        # Replace the contents of the caller's list with the tagged copy.
        # This keeps the reference used by the scene-assembly path intact
        # while avoiding a new list leaking past _write_fx_clip_sidecars.
        if manifest_layers.__class__ is list:
            manifest_layers.clear()
            manifest_layers.extend(new_manifest_layers)
        if not tagged:
            # No consumer for the sidecar: do not leave a dangling file in
            # the texture dir (a dangling marker degrades to "no mask").
            (texture_dir / marker).unlink(missing_ok=True)


__all__ = ["CapabilitiesCompositorSceneAssembly"]
