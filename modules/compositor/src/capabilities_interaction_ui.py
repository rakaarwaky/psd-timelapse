"""Interaction UI capability to generate cursor and brush overlay planes."""

from collections.abc import Mapping
from pathlib import Path

from PIL import Image

from modules.compositor.src.utility_brush_reveal import (
    manifest_brush_progress,
)
from modules.compositor.src.utility_camera_framing import (
    manifest_motion_keyframe,
    plane_screen_quad,
    world_to_output_point,
)
from modules.compositor.src.utility_manifest_ui import (
    brush_cursor_position,
    brush_cursor_radius,
    draw_brush_cursor_ui,
    draw_mouse_pointer_ui,
    manifest_brush_size,
)
from modules.compositor.src.utility_texture_registry import (
    peek_texture,
    store_texture,
)
from modules.shared.src.compositor.contract_interaction_ui_protocol import (
    InteractionUIProtocol,
)
from modules.shared.src.compositor.taxonomy_compositor_constant import (
    MOUSE_POINTER_SIZE,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    InteractionFrameContext,
    SceneLayer,
    SceneLayerKind,
    as_float,
    clean_layer_name,
    is_layer_active_at_frame,
)

# Design artwork planes whose visible footprint carries the drag pointer.
_ARTWORK_KINDS = (SceneLayerKind.MOCKUP, SceneLayerKind.DESIGN)


# ─── Block 1: Class Definition & Constructor ──────────────
class CapabilitiesInteractionUI(InteractionUIProtocol):
    """Build cursor and brush UI as a transparent texture plane per frame."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Public Contract (domain protocol ONLY) ─────
    def generate_interaction_ui(
        self,
        context: InteractionFrameContext,
        frame_index: int,
    ) -> Path:
        """Render cursor/brush overlay and store it to the designated texture path."""
        if context.canvas_mapping is None:
            raise ValueError("InteractionFrameContext.canvas_mapping is required")
        overlay = Image.new("RGBA", context.output_size, (0, 0, 0, 0))
        # Step 3: Render the first active manifest layer onto the overlay.
        for manifest in context.manifest_layers:
            if self._render_layer_overlay(context, overlay, manifest, frame_index):
                break
        # Step 4: Store the overlay texture and return its path.
        path = context.texture_dir / f"interaction-{frame_index:06d}.png"
        store_texture(str(path), overlay)
        return path

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────────
    def __repr__(self) -> str:
        return "CapabilitiesInteractionUI()"

    @staticmethod
    def _camera_planes(
        context: InteractionFrameContext,
    ) -> tuple[object, Mapping[str, SceneLayer]] | None:
        """Return (camera, live planes) when overlay must follow the animation."""
        if context.camera_state is None or context.frame_planes is None:
            return None
        return context.camera_state, context.frame_planes

    def _plane_pixels_per_scene(
        self, context: InteractionFrameContext, plane: SceneLayer
    ) -> float:
        """Screen pixels per scene pixel for one live plane under the camera."""
        camera = context.camera_state
        if camera is None:  # guarded by _camera_planes callers
            return 1.0
        depth = max(camera.position.z - plane.transform.position.z, 1e-3)
        pinhole = camera.focal_length * context.output_size[1] / 36.0
        return plane.transform.scale.x * pinhole / depth

    @staticmethod
    def _plane_texture_size(plane: SceneLayer) -> tuple[int, int]:
        """Resolve the plane texture dimensions without re-decoding eagerly."""
        image = plane.image_data
        if isinstance(image, Image.Image):
            return image.size
        texture = peek_texture(plane.texture_path)
        return texture.size if texture is not None else (1, 1)

    def _animator_layer_for(
        self, context: InteractionFrameContext, manifest: Mapping[str, object]
    ) -> Mapping[str, object] | None:
        layer_id = str(manifest.get("id", ""))
        animator_layer = context.animator_layers.get(layer_id, {})
        if not isinstance(animator_layer, Mapping):
            return None
        return animator_layer

    def _layer_image_for(
        self, context: InteractionFrameContext, manifest: Mapping[str, object]
    ) -> tuple[tuple[int, int, int, int], Image.Image] | None:
        layer_name = clean_layer_name(manifest.get("name", ""))
        layer_data = context.layer_images.get(layer_name)
        if layer_data is None:
            return None
        bbox, candidate_image = layer_data
        if not isinstance(candidate_image, Image.Image):
            return None
        return bbox, candidate_image

    def _overlay_assets(
        self,
        context: InteractionFrameContext,
        manifest: Mapping[str, object],
        frame_index: int,
    ) -> tuple[
        Mapping[str, object],
        Mapping[str, object],
        Image.Image,
        tuple[int, int, int, int],
        Mapping[str, object],
    ] | None:
        """Resolve every asset required to draw one overlay, or None."""
        if not is_layer_active_at_frame(manifest, frame_index):
            return None
        animator_layer = self._animator_layer_for(context, manifest)
        image_info = self._layer_image_for(context, manifest)
        if animator_layer is None or image_info is None:
            return None
        keyframe = manifest_motion_keyframe(animator_layer, frame_index)
        if keyframe is None:
            return None
        bbox, candidate_image = image_info
        return manifest, animator_layer, candidate_image, bbox, keyframe

    def _draw_brush_cursor(
        self,
        context: InteractionFrameContext,
        overlay: Image.Image,
        manifest: Mapping[str, object],
        animator_layer: Mapping[str, object],
        frame_index: int,
        raw_image: Image.Image,
        destination: tuple[int, int],
    ) -> None:
        progress = manifest_brush_progress(animator_layer, frame_index)
        point = brush_cursor_position(
            destination,
            raw_image.size,
            progress,
            str(manifest.get("source_direction", "")),
            str(manifest.get("motion", "")),
        )
        radius = brush_cursor_radius(
            raw_image.size,
            manifest_brush_size(animator_layer, frame_index, as_float),
        )
        camera_planes = self._camera_planes(context)
        if camera_planes is not None:
            _, planes = camera_planes
            plane = planes.get(str(manifest.get("id", "")))
            if plane is None or not plane.visible:
                return
            x, y = self._plane_native_to_output(context, plane, point, destination)
            if not self._on_canvas((x, y), context.output_size):
                return
            radius = radius * self._plane_pixels_per_scene(context, plane)
        else:
            x, y = self._static_to_output(point, context)
            if context.screen_transform is not None:
                radius = radius * context.screen_transform.pixels_per_scene
            elif context.canvas_mapping is not None:
                radius = radius * context.canvas_mapping.ui_scale
        draw_brush_cursor_ui(overlay, x, y, radius)

    def _draw_mouse_pointer(
        self,
        context: InteractionFrameContext,
        overlay: Image.Image,
        manifest: Mapping[str, object],
        raw_image: Image.Image,
        destination: tuple[int, int],
    ) -> None:
        """Park the pointer on the artwork the viewer sees through the hole."""
        anchor: tuple[float, float] | None
        camera_planes = self._camera_planes(context)
        if camera_planes is not None:
            anchor = self._visible_art_anchor(context, camera_planes[1])
            if anchor is None:
                return
        else:
            point = (
                destination[0] + raw_image.size[0] / 2.0,
                destination[1] + raw_image.size[1] / 2.0,
            )
            anchor = self._static_to_output(point, context)
        x, y = anchor
        # Keep the whole glyph inside the document hole: it can never park on
        # the Layers-panel chrome below it.
        left, top, right, bottom = context.document_rect
        x = max(left, min(x, right - MOUSE_POINTER_SIZE))
        y = max(top, min(y, bottom - MOUSE_POINTER_SIZE))
        draw_mouse_pointer_ui(overlay, x, y)

    def _visible_art_anchor(
        self,
        context: InteractionFrameContext,
        planes: Mapping[str, SceneLayer],
    ) -> tuple[float, float] | None:
        """Output-px center of the artwork footprint visible through the hole."""
        camera = context.camera_state
        if camera is None:
            return None
        left, top, right, bottom = context.document_rect
        union: tuple[float, float, float, float] | None = None
        for plane in planes.values():
            if plane.kind not in _ARTWORK_KINDS or not plane.visible:
                continue
            quad = plane_screen_quad(
                context.output_size, camera, plane, self._plane_texture_size(plane)
            )
            xs = [p[0] for p in quad]
            ys = [p[1] for p in quad]
            x0, y0 = max(min(xs), left), max(min(ys), top)
            x1, y1 = min(max(xs), right), min(max(ys), bottom)
            if x1 <= x0 or y1 <= y0:
                continue
            union = (
                (x0, y0, x1, y1)
                if union is None
                else (
                    min(union[0], x0),
                    min(union[1], y0),
                    max(union[2], x1),
                    max(union[3], y1),
                )
            )
        if union is None:
            return None
        return (union[0] + union[2]) / 2.0, (union[1] + union[3]) / 2.0

    def _plane_native_to_output(
        self,
        context: InteractionFrameContext,
        plane: SceneLayer,
        point: tuple[float, float],
        destination: tuple[int, int],
    ) -> tuple[float, float]:
        """Map a native scene point onto the plane's projected screen quad.

        The plane's live transform already carries the motion delta, so the
        offset is measured from the moved destination corner in raw-texture
        units — never re-added.
        """
        camera = context.camera_state
        if camera is None:  # guarded by _camera_planes callers
            return self._static_to_output(point, context)
        texture_width, texture_height = self._plane_texture_size(plane)
        offset_x = (point[0] - destination[0]) / max(texture_width, 1)
        offset_y = (point[1] - destination[1]) / max(texture_height, 1)
        transform = plane.transform
        world = (
            transform.position.x + (offset_x - 0.5) * texture_width * transform.scale.x,
            transform.position.y
            + (0.5 - offset_y) * texture_height * transform.scale.y,
            transform.position.z,
        )
        return world_to_output_point(context.output_size, camera, world)

    @staticmethod
    def _on_canvas(point: tuple[float, float], size: tuple[int, int]) -> bool:
        return 0.0 <= point[0] < float(size[0]) and 0.0 <= point[1] < float(size[1])

    def _render_layer_overlay(
        self,
        context: InteractionFrameContext,
        overlay: Image.Image,
        manifest: Mapping[str, object],
        frame_index: int,
    ) -> bool:
        assets = self._overlay_assets(context, manifest, frame_index)
        if assets is None:
            return False
        _, animator_layer, candidate_image, bbox, keyframe = assets
        delta_x, delta_y = self._motion_delta(keyframe, manifest, context)
        destination = (int(bbox[0] + delta_x), int(bbox[1] + delta_y))
        animation_type = str(manifest.get("animation_type", "none")).lower()
        if animation_type == "brush":
            self._draw_brush_cursor(
                context,
                overlay,
                manifest,
                animator_layer,
                frame_index,
                candidate_image,
                destination,
            )
        else:
            self._draw_mouse_pointer(
                context, overlay, manifest, candidate_image, destination
            )
        return True

    def _motion_delta(
        self,
        keyframe: Mapping[str, object],
        manifest: Mapping[str, object],
        context: InteractionFrameContext,
    ) -> tuple[float, float]:
        """Return the keyframe displacement in native scene px via Canvas Mapping.

        Contract (locked centrally, PRD 2.4 coordinate ownership): animator
        motion keyframe x,y are absolute Base Canvas pixels — the previous
        normalized [0..1] reading here flung every cursor/brush ring ~100k+
        px off-frame, producing a fully transparent interaction overlay.
        """
        mapping = context.canvas_mapping
        if mapping is None:  # guarded at entry; keeps mypy narrow
            raise ValueError("InteractionFrameContext.canvas_mapping is required")
        return mapping.animator_keyframe_delta(keyframe, manifest)

    @staticmethod
    def _static_to_output(
        point: tuple[float, float], context: InteractionFrameContext
    ) -> tuple[float, float]:
        """Legacy rest-pose mapping (debug CLI, benches without camera state)."""
        if context.screen_transform is not None:
            return context.screen_transform.native_to_output(point)
        left, top, right, bottom = context.document_rect
        x = (
            left
            + (point[0] - context.scene_origin[0])
            / max(context.scene_size[0], 1)
            * (right - left)
        )
        y = (
            top
            + (point[1] - context.scene_origin[1])
            / max(context.scene_size[1], 1)
            * (bottom - top)
        )
        return x, y


__all__ = ["CapabilitiesInteractionUI"]
