"""Interaction UI capability to generate cursor and brush overlay planes."""

from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path

from PIL import Image

from modules.compositor.src.utility_frame_composer import (
    as_float,
    manifest_brush_progress,
    manifest_motion_keyframe,
)
from modules.compositor.src.utility_manifest_ui import (
    brush_cursor_position,
    brush_cursor_radius,
    draw_brush_cursor_ui,
    draw_mouse_pointer_ui,
    manifest_brush_size,
)
from modules.compositor.src.utility_technical_rendering import (
    store_texture,
)
from modules.shared.src.compositor.contract_canvas_mapping_protocol import (
    CanvasMappingProtocol,
)
from modules.shared.src.compositor.contract_interaction_ui_protocol import (
    InteractionUIProtocol,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CanvasRect,
    InteractionFrameContext,
)


class CapabilitiesInteractionUI(InteractionUIProtocol):
    """Build cursor and brush UI as a transparent texture plane per frame."""

    # ─── Block 1: Class Definition & Constructor ──────────────
    def __init__(self, canvas_mapping: CanvasMappingProtocol) -> None:
        self._canvas_mapping = canvas_mapping

    # ─── Block 2: Public Contract (domain protocol ONLY) ─────
    def generate_interaction_ui(
        self, context: InteractionFrameContext, frame_index: int
    ) -> Path:
        """Render cursor/brush overlay and store it to the designated texture path."""
        # Step 1: Build the shared canvas mapping for this compositor run.
        mapping = self._canvas_mapping.build_canvas_mapping(
            context.output_size,
            context.scene_size,
            context.scene_origin,
            CanvasRect(*context.document_rect),
        )
        # Step 2: Bind the mapping into an immutable derived context and
        # prepare the transparent overlay canvas.
        context = replace(context, canvas_mapping=mapping)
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

    def _is_manifest_layer_active(
        self, manifest: Mapping[str, object], frame_index: int
    ) -> bool:
        animation_type = str(manifest.get("animation_type", "none")).lower()
        if animation_type not in {"brush", "drag"}:
            return False
        visible_range = manifest.get("visible_range", [0, -1])
        if not isinstance(visible_range, (list, tuple)) or len(visible_range) != 2:
            return False
        return int(visible_range[0]) <= frame_index <= int(visible_range[1])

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
        layer_name = str(manifest.get("name", "")).split("\x00", 1)[0]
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
        if not self._is_manifest_layer_active(manifest, frame_index):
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
        delta_x, delta_y = self._motion_delta(keyframe, context.scene_size)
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
        self, keyframe: Mapping[str, object], scene_size: tuple[int, int]
    ) -> tuple[float, float]:
        x = as_float(keyframe.get("x"), default=0.5)
        y = as_float(keyframe.get("y"), default=0.5)
        return ((x - 0.5) * scene_size[0], (y - 0.5) * scene_size[1])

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
