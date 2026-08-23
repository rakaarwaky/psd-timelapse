"""Interaction UI capability to generate cursor and brush overlay planes."""

from collections.abc import Mapping, Sequence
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
from modules.shared.src.compositor.taxonomy_compositor_entity import UIOverlayEntity
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CanvasRect,
    ScreenSpaceTransform,
)


class CapabilitiesInteractionUI(InteractionUIProtocol):
    """Build cursor and brush UI as a transparent texture plane per frame."""

    # ─── Block 1: Class Definition & Constructor ──────────────
    def __init__(self, canvas_mapping: CanvasMappingProtocol) -> None:
        self._canvas_mapping = canvas_mapping

    # ─── Block 2: Public Contract (domain protocol ONLY) ─────
    def generate_interaction_ui(
        self,
        output_size: tuple[int, int],
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        manifest_layers: Sequence[Mapping[str, object]],
        animator_layers: Mapping[str, object],
        frame_index: int,
        texture_dir: Path,
        scene_size: tuple[int, int],
        scene_origin: tuple[int, int],
        document_rect: tuple[int, int, int, int],
        screen_transform: ScreenSpaceTransform | None = None,
        overlays: Sequence[UIOverlayEntity] | None = None,
    ) -> Path:
        """Render cursor/brush overlay and store it to the designated texture path."""
        # Step 1: Drop the reserved overlays parameter for this run.
        del overlays
        # Step 2: Build the shared canvas mapping for this compositor run.
        mapping = self._canvas_mapping.build_canvas_mapping(
            output_size, scene_size, scene_origin, CanvasRect(*document_rect)
        )
        # Step 3: Prepare the transparent overlay, radius scale, and
        # shared output parameters.
        overlay = Image.new("RGBA", output_size, (0, 0, 0, 0))
        radius_scale = (
            screen_transform.pixels_per_scene
            if screen_transform is not None
            else mapping.ui_scale
        )
        output_params = (output_size, document_rect, scene_size, scene_origin)

        # Step 4: Render the first active manifest layer onto the overlay.
        for manifest in manifest_layers:
            if self._render_layer_overlay(
                overlay,
                manifest,
                layer_images,
                animator_layers,
                frame_index,
                output_params,
                screen_transform,
                radius_scale,
            ):
                break

        # Step 5: Store the overlay texture and return its path.
        path = texture_dir / f"interaction-{frame_index:06d}.png"
        store_texture(str(path), overlay)
        return path

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────────
    def __repr__(self) -> str:
        return "CapabilitiesInteractionUI()"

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

    def _draw_brush_cursor(
        self,
        overlay: Image.Image,
        manifest: Mapping[str, object],
        animator_layer: Mapping[str, object],
        frame_index: int,
        raw_image: Image.Image,
        destination: tuple[int, int],
        output_params: tuple[tuple[int, int], tuple[int, int, int, int], tuple[int, int], tuple[int, int]],
        screen_transform: ScreenSpaceTransform | None,
        radius_scale: float,
    ) -> None:
        output_size, document_rect, scene_size, scene_origin = output_params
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
        x, y = self._to_output(
            point,
            output_size,
            document_rect,
            scene_size,
            scene_origin,
            screen_transform,
        )
        draw_brush_cursor_ui(overlay, x, y, radius * radius_scale)

    def _draw_mouse_pointer(
        self,
        overlay: Image.Image,
        raw_image: Image.Image,
        destination: tuple[int, int],
        output_params: tuple[tuple[int, int], tuple[int, int, int, int], tuple[int, int], tuple[int, int]],
        screen_transform: ScreenSpaceTransform | None,
    ) -> None:
        output_size, document_rect, scene_size, scene_origin = output_params
        point = (
            destination[0] + raw_image.size[0] / 2.0,
            destination[1] + raw_image.size[1] / 2.0,
        )
        x, y = self._to_output(
            point,
            output_size,
            document_rect,
            scene_size,
            scene_origin,
            screen_transform,
        )
        draw_mouse_pointer_ui(overlay, x, y)

    def _render_layer_overlay(
        self,
        overlay: Image.Image,
        manifest: Mapping[str, object],
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        animator_layers: Mapping[str, object],
        frame_index: int,
        output_params: tuple[tuple[int, int], tuple[int, int, int, int], tuple[int, int], tuple[int, int]],
        screen_transform: ScreenSpaceTransform | None,
        radius_scale: float,
    ) -> bool:
        if not self._is_manifest_layer_active(manifest, frame_index):
            return False

        layer_id = str(manifest.get("id", ""))
        animator_layer = animator_layers.get(layer_id, {})
        if not isinstance(animator_layer, Mapping):
            return False

        layer_name = str(manifest.get("name", "")).split("\x00", 1)[0]
        layer_data = layer_images.get(layer_name)
        if layer_data is None:
            return False

        bbox, candidate_image = layer_data
        if not isinstance(candidate_image, Image.Image):
            return False

        keyframe = manifest_motion_keyframe(animator_layer, frame_index)
        if keyframe is None:
            return False

        scene_size = output_params[2]
        delta_x, delta_y = self._motion_delta(keyframe, scene_size)
        destination = (int(bbox[0] + delta_x), int(bbox[1] + delta_y))
        animation_type = str(manifest.get("animation_type", "none")).lower()

        if animation_type == "brush":
            self._draw_brush_cursor(
                overlay,
                manifest,
                animator_layer,
                frame_index,
                candidate_image,
                destination,
                output_params,
                screen_transform,
                radius_scale,
            )
        else:
            self._draw_mouse_pointer(
                overlay,
                candidate_image,
                destination,
                output_params,
                screen_transform,
            )
        return True

    def _motion_delta(
        self, keyframe: Mapping[str, object], scene_size: tuple[int, int]
    ) -> tuple[float, float]:
        x = as_float(keyframe.get("x"), default=0.5)
        y = as_float(keyframe.get("y"), default=0.5)
        return ((x - 0.5) * scene_size[0], (y - 0.5) * scene_size[1])

    def _to_output(
        self,
        point: tuple[float, float],
        output_size: tuple[int, int],
        document_rect: tuple[int, int, int, int],
        scene_size: tuple[int, int],
        scene_origin: tuple[int, int],
        screen_transform: ScreenSpaceTransform | None = None,
    ) -> tuple[float, float]:
        if screen_transform is not None:
            return screen_transform.native_to_output(point)
        del output_size
        left, top, right, bottom = document_rect
        x = left + (point[0] - scene_origin[0]) / max(scene_size[0], 1) * (right - left)
        y = top + (point[1] - scene_origin[1]) / max(scene_size[1], 1) * (bottom - top)
        return x, y


__all__ = ["CapabilitiesInteractionUI"]
