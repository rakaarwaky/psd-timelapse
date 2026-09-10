"""Interaction UI capability to generate cursor and brush overlay planes."""

from collections.abc import Mapping
from pathlib import Path

from PIL import Image

from modules.compositor.src.utility_brush_reveal import (
    manifest_brush_progress,
)
from modules.compositor.src.utility_camera_framing import (
    manifest_motion_keyframe,
)
from modules.compositor.src.utility_manifest_ui import (
    brush_cursor_position,
    brush_cursor_radius,
    draw_brush_cursor_ui,
    draw_mouse_pointer_ui,
    manifest_brush_size,
)
from modules.compositor.src.utility_texture_registry import (
    store_texture,
)
from modules.shared.src.compositor.contract_interaction_ui_protocol import (
    InteractionUIProtocol,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    InteractionFrameContext,
    as_float,
    clean_layer_name,
    is_layer_active_at_frame,
)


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
    def _radius_scale(context: InteractionFrameContext) -> float:
        """Resolve the cursor radius scale from transform or canvas mapping."""
        if context.screen_transform is not None:
            return context.screen_transform.pixels_per_scene
        if context.canvas_mapping is not None:
            return context.canvas_mapping.ui_scale
        return 1.0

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
        x, y = self._to_output(point, context)
        draw_brush_cursor_ui(overlay, x, y, radius * self._radius_scale(context))

    def _draw_mouse_pointer(
        self,
        context: InteractionFrameContext,
        overlay: Image.Image,
        raw_image: Image.Image,
        destination: tuple[int, int],
    ) -> None:
        point = (
            destination[0] + raw_image.size[0] / 2.0,
            destination[1] + raw_image.size[1] / 2.0,
        )
        x, y = self._to_output(point, context)
        draw_mouse_pointer_ui(overlay, x, y)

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
            self._draw_mouse_pointer(context, overlay, candidate_image, destination)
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

    def _to_output(
        self, point: tuple[float, float], context: InteractionFrameContext
    ) -> tuple[float, float]:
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
