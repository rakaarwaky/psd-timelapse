"""Interaction UI capability to generate cursor and brush overlay planes."""

from collections.abc import Mapping

from PIL import Image, ImageDraw

from modules.compositor.src.contract_compositor_protocol import (
    IInteractionUIProtocol,
)
from modules.compositor.src.taxonomy_compositor_cache_vo import (
    is_layer_active_at_frame,
)
from modules.compositor.src.taxonomy_compositor_constant import (
    CURSOR_FOLLOW_THROUGH_FRAMES,
    CURSOR_FOLLOW_THROUGH_STRENGTH,
    MOUSE_POINTER_HOTSPOT,
    MOUSE_POINTER_SIZE,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneLayer,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    InteractionFrameContext,
    RootLayerRecord,
    as_float,
)
from modules.compositor.src.utility_brush_reveal import (
    manifest_brush_progress,
)
from modules.compositor.src.utility_camera_framing import (
    manifest_motion_keyframe,
    world_to_output_point,
)
from modules.compositor.src.utility_manifest_ui import (
    _load_mouse_cursor,
    brush_cursor_position,
    brush_cursor_radius,
    manifest_brush_size,
)
from modules.renderer.src.taxonomy_renderer_vo import InteractionSpriteVO


# ─── Block 1: Module Declaration ───
class CapabilitiesInteractionUI(IInteractionUIProtocol):
    """Resolve cursor and brush sprites with their projected positions."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Module Contract ───
    def generate_interaction_ui(
        self,
        context: InteractionFrameContext,
        frame_index: int,
    ) -> InteractionSpriteVO:
        """Resolve cursor/brush sprites and their projected positions."""
        if context.canvas_mapping is None:
            raise ValueError("InteractionFrameContext.canvas_mapping is required")
        sprite = InteractionSpriteVO()
        for manifest in context.manifest_layers:
            result = self._resolve_layer_sprites(context, manifest, frame_index)
            if result is not None:
                sprite = result
                break
        return sprite

    # ─── Block 3: Module Helpers ───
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
        return (1, 1)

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
        layer_id = str(manifest.get("id", ""))
        layer_data = context.layer_images.get(layer_id)
        if layer_data is None:
            return None
        bbox, payload = layer_data
        if isinstance(payload, RootLayerRecord):
            image = payload.image
        else:
            image = payload
        if not isinstance(image, Image.Image):
            return None
        return bbox, image

    def _overlay_assets(
        self,
        context: InteractionFrameContext,
        manifest: Mapping[str, object],
        frame_index: int,
    ) -> (
        tuple[
            Mapping[str, object],
            Mapping[str, object],
            Image.Image,
            tuple[int, int, int, int],
            Mapping[str, object],
        ]
        | None
    ):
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

    def _resolve_brush_sprite(
        self,
        context: InteractionFrameContext,
        manifest: Mapping[str, object],
        animator_layer: Mapping[str, object],
        frame_index: int,
        raw_image: Image.Image,
        destination: tuple[int, int],
    ) -> InteractionSpriteVO | None:
        """Resolve the brush ring sprite and its projected position."""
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
                return None
            x, y = self._plane_native_to_output(context, plane, point, destination)
            if not self._on_canvas((x, y), context.output_size):
                return None
            radius = radius * self._plane_pixels_per_scene(context, plane)
        else:
            x, y = self._static_to_output(point, context)
            if context.screen_transform is not None:
                radius = radius * context.screen_transform.pixels_per_scene
            elif context.canvas_mapping is not None:
                radius = radius * context.canvas_mapping.ui_scale
        brush_image = self._make_brush_ring(radius)
        return InteractionSpriteVO(
            brush_image=brush_image,
            brush_position=(x, y),
            brush_radius=radius,
        )

    def _resolve_mouse_pointer(
        self,
        context: InteractionFrameContext,
        manifest: Mapping[str, object],
        animator_layer: Mapping[str, object],
        frame_index: int,
        raw_image: Image.Image,
        destination: tuple[int, int],
    ) -> InteractionSpriteVO | None:
        """Resolve the mouse pointer sprite and its projected position.

        t_e5769cda: one rule — the arrow TIP sits at the dragged design's
        center as seen through the frame camera, every frame, so the cursor
        grips the design from the first drag frame and moves WITH it. The
        animator motion keyframe IS the artwork's path (FRD FR-001); reading
        it a second time as a pointer path (PR #47) double-applied the motion
        and the hole clamp then parked the glyph at the hole bottom until the
        design arrived — the visible spawn-and-wait artifact. Mid-flight the
        design center projects outside the document hole; the interaction
        plane composites ABOVE the chrome (#46), so the glyph rides over the
        panels like a real drag from off-canvas. Clamp ONLY to the output
        frame so the glyph never leaves the video.
        """
        camera_planes = self._camera_planes(context)
        if camera_planes is not None:
            _, planes = camera_planes
            plane = planes.get(str(manifest.get("id", "")))
            if plane is None or not plane.visible:
                return None
            tip_x, tip_y = self._plane_center_to_output(context, plane)
            # AN-16: grip near the entering edge instead of the mathematically
            # perfect center. The offset is derived from layer geometry, so the
            # gesture looks intentional while remaining fully deterministic.
            grip = 0.08 * self._plane_pixels_per_scene(context, plane)
            direction = str(manifest.get("source_direction", "center"))
            horizontal = raw_image.size[0] * grip
            vertical = raw_image.size[1] * grip
            if "left" in direction:
                tip_x -= horizontal
            elif "right" in direction:
                tip_x += horizontal
            if "top" in direction:
                tip_y -= vertical
            elif "bottom" in direction:
                tip_y += vertical
            # AN-05: the pointer has less mass than the camera but still trails
            # the artwork very slightly, then catches up over the first frames
            # after the artwork settles. Derive velocity from manifest poses so
            # random-access and sequential renders remain byte-identical.
            current = manifest_motion_keyframe(animator_layer, frame_index)
            previous = manifest_motion_keyframe(
                animator_layer,
                frame_index - CURSOR_FOLLOW_THROUGH_FRAMES,
            )
            if current is not None and previous is not None:
                velocity_x = as_float(current.get("x"), 0.0) - as_float(
                    previous.get("x"), 0.0
                )
                velocity_y = as_float(current.get("y"), 0.0) - as_float(
                    previous.get("y"), 0.0
                )
                pixels_per_scene = self._plane_pixels_per_scene(context, plane)
                tip_x -= velocity_x * pixels_per_scene * CURSOR_FOLLOW_THROUGH_STRENGTH
                tip_y -= velocity_y * pixels_per_scene * CURSOR_FOLLOW_THROUGH_STRENGTH
        else:
            center = (
                destination[0] + raw_image.size[0] / 2.0,
                destination[1] + raw_image.size[1] / 2.0,
            )
            tip_x, tip_y = self._static_to_output(center, context)
        # Output-frame clamp only (t_e5769cda requirement 2): the whole glyph
        # stays in the video, the document hole never stops the pointer.
        hotspot_x, hotspot_y = MOUSE_POINTER_HOTSPOT
        width, height = context.output_size
        dest_x = max(0.0, min(tip_x - hotspot_x, float(width) - MOUSE_POINTER_SIZE))
        dest_y = max(0.0, min(tip_y - hotspot_y, float(height) - MOUSE_POINTER_SIZE))
        cursor_image = _load_mouse_cursor()
        return InteractionSpriteVO(
            cursor_image=cursor_image,
            cursor_position=(dest_x, dest_y),
        )

    @staticmethod
    def _make_brush_ring(radius: float) -> Image.Image:
        """Create a small opaque brush-ring sprite centred in its tile."""
        from modules.compositor.src.taxonomy_compositor_constant import (
            BRUSH_MIN_RADIUS,
        )

        visible_radius = max(radius, BRUSH_MIN_RADIUS)
        size = int(visible_radius * 2) + 16
        sprite = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(sprite, "RGBA")
        cx = size // 2
        cy = size // 2
        ring_width = max(3, int(visible_radius // 6))
        ring_outer = int(cx - visible_radius)
        ring_center = int(cx + visible_radius // 3)
        ring_bounds = (
            ring_outer,
            ring_outer,
            ring_outer + int(visible_radius * 2),
            ring_outer + int(visible_radius * 2),
        )
        ring_center_bounds = (
            int(cx - ring_center),
            int(cy - ring_center),
            int(cx + ring_center),
            int(cy + ring_center),
        )
        # Draw a single crisp circle outline (no filled interior) so the ring
        # reads as the brush frontier rather than a solid disc.
        draw.ellipse(ring_bounds, outline=(0, 0, 0, 255), width=ring_width)
        draw.ellipse(ring_center_bounds, outline=(255, 255, 255, 255), width=ring_width)
        draw.ellipse(
            (cx - 3, cy - 3, cx + 3, cy + 3),
            fill=(255, 255, 255, 255),
        )
        return sprite

    def _plane_center_to_output(
        self,
        context: InteractionFrameContext,
        plane: SceneLayer,
    ) -> tuple[float, float]:
        """Project the dragged plane's own center through the frame camera.

        Same pinhole math as the artwork renderer: local (0,0,0) under the
        plane's live model transform, straight through world_to_output_point.
        """
        camera = context.camera_state
        if camera is None:  # guarded by _camera_planes callers
            raise ValueError("Camera state is required for plane-center mapping")
        transform = plane.transform
        world = (transform.position.x, transform.position.y, transform.position.z)
        return world_to_output_point(context.output_size, camera, world)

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

    def _resolve_layer_sprites(
        self,
        context: InteractionFrameContext,
        manifest: Mapping[str, object],
        frame_index: int,
    ) -> InteractionSpriteVO | None:
        """Resolve the sprites for one manifest layer, or None when inactive."""
        assets = self._overlay_assets(context, manifest, frame_index)
        if assets is None:
            return None
        _, animator_layer, candidate_image, bbox, keyframe = assets
        delta_x, delta_y = self._motion_delta(keyframe, manifest, context)
        destination = (int(bbox[0] + delta_x), int(bbox[1] + delta_y))
        animation_type = str(manifest.get("animation_type", "none")).lower()
        if animation_type not in {"brush", "drag", "none"}:
            raise ValueError(
                f"Unsupported animation_type {animation_type!r}; "
                "expected one of 'brush', 'drag', 'none'"
            )
        if animation_type == "brush":
            return self._resolve_brush_sprite(
                context,
                manifest,
                animator_layer,
                frame_index,
                candidate_image,
                destination,
            )
        return self._resolve_mouse_pointer(
            context,
            manifest,
            animator_layer,
            frame_index,
            candidate_image,
            destination,
        )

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
        x = left + (point[0] - context.scene_origin[0]) / max(
            context.scene_size[0], 1
        ) * (right - left)
        y = top + (point[1] - context.scene_origin[1]) / max(
            context.scene_size[1], 1
        ) * (bottom - top)
        return x, y


__all__ = ["CapabilitiesInteractionUI"]
