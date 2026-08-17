"""
Purpose: Layer stack + animation state + frame number → Complete composited frame.
"""

from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from modules.shared.src.compositor.taxonomy_compositor_constant import DEFAULT_FPS
from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    BrushCursorData,
    LayerEntity,
    LayerRenderConfig,
    RenderFrame,
)
from modules.shared.src.common.taxonomy_common_vo import BlendMode, Resolution
from modules.shared.src.animator.taxonomy_animator_constant import (
    CANVAS_CENTER_X,
    CANVAS_CENTER_Y,
)
from modules.shared.src.compositor.taxonomy_compositor_visual_vo import FrameBuffer
from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import CompositorManifest, LayerManifest
from modules.shared.src.scripting.taxonomy_scripting_timeline_vo import TimelineAction
from modules.shared.src.common.contract_adapter_protocol import ImageProcessingPort
from modules.shared.src.compositor.contract_safe_paste_protocol import SafePasteProtocol
from modules.shared.src.compositor.contract_layer_service_protocol import LayerRetrievalProtocol
from modules.shared.src.compositor.contract_frame_composer_protocol import FrameComposerProtocol
from modules.shared.src.animator.taxonomy_animator_camera_vo import Vector2D
from modules.shared.src.animator.contract_animator_state_protocol import AnimatorProtocol


class FrameComposer(FrameComposerProtocol, SafePasteProtocol, LayerRetrievalProtocol, AnimatorProtocol):
    """Per-frame layer composition: z-sort, blend, opacity, manifest building."""

    # ==========================================
    # [Public] Core Workflow Methods
    # ==========================================

    # [Public]
    def update(self, action: object, progress: object) -> None:
        """AnimatorProtocol contract — no-op for pure composition logic."""

    # [Public]
    def get_layer_state(self, layer_id: object) -> object:
        """AnimatorProtocol contract — returns None for pure composition logic."""
        return None

    # [Public]
    @staticmethod
    def process_frame_action(
        service: AnimatorProtocol, time: float, action: object
    ) -> None:
        """Update service state based on action progress."""
        if not action:
            return

        if time >= action.start_time and time <= (action.start_time + action.duration):
            p = (time - action.start_time) / action.duration
            service.update(action, p)
        elif time > (action.start_time + action.duration):
            service.update(action, 1.0)

    # [Public]
    @staticmethod
    def render_frame(
        f: int,
        layer: LayerEntity,
        get_layer_image: Callable[[LayerEntity], object],
        service: object = None,
    ) -> RenderFrame:
        """Generate the RenderFrame object for a given frame index."""
        base_image = get_layer_image(layer)
        state = None
        config = getattr(service, "config", None) if service else None

        if service and hasattr(service, "get_layer_state"):
            state = service.get_layer_state(str(layer.id))

        if state and config:
            from PIL import Image

            if isinstance(base_image, Image.Image):
                canvas = Image.new(
                    "RGBA",
                    (int(config.canvas_width), int(config.canvas_height)),
                    (0, 0, 0, 0),
                )

                visible = state.get("visible", True)
                if not visible:
                    return RenderFrame(f, layer.id, canvas, "active")

                opacity = state.get("opacity", 1.0)

                layer_pos = layer.position
                layer_x = getattr(
                    layer_pos,
                    "x",
                    layer_pos[0]
                    if isinstance(layer_pos, tuple)
                    else config.canvas_width / 2,
                )
                layer_y = getattr(
                    layer_pos,
                    "y",
                    layer_pos[1]
                    if isinstance(layer_pos, tuple)
                    else config.canvas_height / 2,
                )

                pos = state.get("position", (layer_x, layer_y))

                layer_img = base_image.copy()
                if layer_img.mode != "RGBA":
                    layer_img = layer_img.convert("RGBA")

                if opacity < 1.0:
                    r, g, b, a = layer_img.split()
                    a = a.point(lambda x: int(x * opacity))
                    layer_img = Image.merge("RGBA", (r, g, b, a))

                center_x = pos[0] if isinstance(pos, tuple) else getattr(pos, "x", layer_x)
                center_y = pos[1] if isinstance(pos, tuple) else getattr(pos, "y", layer_y)

                paste_x = int(center_x - layer_img.width / 2)
                paste_y = int(center_y - layer_img.height / 2)

                canvas.paste(layer_img, (paste_x, paste_y), layer_img)

                return RenderFrame(f, layer.id, canvas, "active")

        return RenderFrame(f, layer.id, base_image, "active")

    # [Public]
    @staticmethod
    def compose_frame(
        layers: list[LayerEntity],
        frame_index: int,
        resolution: Resolution,
        timeline_actions: list[TimelineAction] | None = None,
    ) -> FrameBuffer:
        """Compose a single frame from layers."""
        sorted_layers = FrameComposer._sort_layers_by_z(layers)

        action_map: dict[str, TimelineAction] = {}
        if timeline_actions:
            for action in timeline_actions:
                layer_id = getattr(action, "layer_id", None)
                if layer_id:
                    action_map[str(layer_id)] = action

        visible = []
        for layer in sorted_layers:
            layer_id = str(layer.id) if hasattr(layer, "id") else str(id(layer))
            blend = FrameComposer._get_layer_blend(layer)
            opacity = FrameComposer._get_layer_opacity(layer, action_map.get(layer_id), frame_index)
            if layer.visible and opacity > 0:
                visible.append({"id": layer_id, "blend_mode": blend, "opacity": opacity})

        return FrameBuffer(
            width=getattr(resolution, "width", 1920),
            height=getattr(resolution, "height", 1080),
            frame_index=frame_index,
            layer_count=len(visible),
        )

    # [Public]
    @staticmethod
    def build_compositing_manifest(
        layers: list[LayerEntity],
        resolution: Resolution,
        fps: int = DEFAULT_FPS,
        total_frames: int = 0,
    ) -> CompositorManifest:
        """Build a compositing manifest describing all layers."""
        layer_manifests = []
        for layer in layers:
            layer_id = str(layer.id) if hasattr(layer, "id") else str(id(layer))
            layer_name = getattr(layer, "name", layer_id)
            classification = FrameComposer._classify_for_compositing(layer)
            _render_config = LayerRenderConfig(
                blend_mode=FrameComposer._get_layer_blend(layer),
                needs_mask=classification.get("needs_mask", False),
            )
            manifest = LayerManifest(
                id=layer_id,
                name=layer_name,
                sequence_folder=f"{layer_id}/",
                animation_type=classification.get("animation_type", "drag"),
                visible_range=(0, max(total_frames - 1, 0)),
            )
            layer_manifests.append(manifest)
        return CompositorManifest(
            total_frames=total_frames, fps=fps,
            duration_seconds=total_frames / max(fps, 1), layers=layer_manifests,
        )

    # [Public]
    @staticmethod
    def compose_psd_content(
        layer_states: dict[str, object], find_layer_func: Callable[[str], LayerEntity | None],
        layer_service: LayerRetrievalProtocol, width: int, height: int,
        image_processor: ImageProcessingPort, document: object | None = None,
        mask_generator_fn: object = None, path_generator_fn: object = None,
        brush_tool_factory_fn: object = None,
        draw_brush_cursor_ui_fn: Callable[[object, float, float, float], None] | None = None,
        draw_drag_cursor_ui_fn: Callable[[object, float, float], None] | None = None,
        brush_cursor_entity: object = None, drag_cursor_entity: object = None,
        draw_brush_cursor_ui_fn_old: object = None, draw_drag_cursor_ui_fn_old: object = None,
        current_time: float | None = None, timeline_actions: list[object] | None = None,
    ) -> object:
        layers_to_draw = []
        for lid, state in layer_states.items():
            opacity = FrameComposer.as_float(getattr(state, "opacity", 1.0), default=1.0)
            if not state.visible or opacity <= 0:
                continue
            layer = find_layer_func(lid)
            if layer:
                layers_to_draw.append((layer, state))
        layers_to_draw.sort(key=lambda x: x[0].z_index)

        shift_x, shift_y = 0.0, 0.0
        content_width, content_height = int(width), int(height)
        should_expand = document is not None

        if should_expand and layers_to_draw:
            min_x, min_y = 0.0, 0.0
            max_x, max_y = float(width), float(height)
            has_bounds = False
            for layer, state in layers_to_draw:
                lb = getattr(layer, "bounds", None)
                if lb is None:
                    continue
                sp = getattr(state, "position", None) or getattr(layer, "center", None)
                if sp is None:
                    continue
                lw = FrameComposer.as_float(getattr(lb, "width", 0.0))
                lh = FrameComposer.as_float(getattr(lb, "height", 0.0))
                px = FrameComposer.as_float(getattr(sp, "x", 0.0))
                py = FrameComposer.as_float(getattr(sp, "y", 0.0))
                min_x = min(min_x, px - lw / 2.0)
                min_y = min(min_y, py - lh / 2.0)
                max_x = max(max_x, px + lw / 2.0)
                max_y = max(max_y, py + lh / 2.0)
                has_bounds = True
            if has_bounds:
                shift_x = -min_x if min_x < 0 else 0.0
                shift_y = -min_y if min_y < 0 else 0.0
                content_width = max(int(width), int(round(max_x + shift_x)))
                content_height = max(int(height), int(round(max_y + shift_y)))

        psd = document.create_image() if document else image_processor.create_empty_image(content_width, content_height, (0, 0, 0, 0))
        brush_cursors: list[BrushCursorData] = []

        for layer, state in layers_to_draw:
            state_for_draw = FrameComposer.shift_state_position(state, shift_x, shift_y)
            psd = FrameComposer.compose_single_layer(psd, layer, state_for_draw, layer_service, mask_generator_fn, path_generator_fn, brush_tool_factory_fn, image_processor, brush_cursors)

        if draw_brush_cursor_ui_fn and brush_cursors:
            for cd in brush_cursors:
                if cd.visible:
                    psd = draw_brush_cursor_ui_fn(psd, cd.position.x, cd.position.y, cd.size / 2)

        if draw_drag_cursor_ui_fn and not brush_cursors and layers_to_draw:
            animated_layer = animated_state = None
            if current_time and timeline_actions:
                for action in timeline_actions:
                    aid = getattr(action, "target_id", getattr(action, "layer_id", getattr(action, "entity_id", None)))
                    if aid is None:
                        continue
                    st = getattr(action, "start_time", 0.0)
                    dur = getattr(action, "duration", 1.0)
                    if st <= current_time <= st + dur:
                        for layer_item, s in layers_to_draw:
                            if str(layer_item.id) == str(aid) and getattr(s, "position", None) and s.visible:
                                animated_layer, animated_state = layer_item, s
                                break
                        if animated_layer:
                            break
            if animated_layer is None:
                for layer_item, s in layers_to_draw:
                    if getattr(s, "position", None) and s.visible:
                        animated_layer, animated_state = layer_item, s
                        break
            if animated_layer and animated_state:
                sp = getattr(animated_state, "position", None)
                if sp:
                    px = FrameComposer.as_float(getattr(sp, "x", 0.0))
                    py = FrameComposer.as_float(getattr(sp, "y", 0.0))
                    if px > 0 and py > 0:
                        psd = draw_drag_cursor_ui_fn(psd, px, py)
        return psd

    # [Public]
    @staticmethod
    def compose_manifest_frame(
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        manifest_layers: Sequence[Mapping[str, object]],
        animator_layers: Mapping[str, object],
        frame_index: int,
        canvas_size: tuple[int, int],
    ) -> object:
        """Compose a frame using sequential reveal ranges and animator keyframes.

        A scripting ``visible_range`` is the layer's reveal interval, not a
        lifetime interval. The layer is hidden before its start frame, animated
        through the interval, and held at its final animator state afterwards.
        Motion keyframe coordinates are interpreted as offsets from the
        animator's canonical canvas center so the PSD-native bounds remain the
        final placement of each layer.
        """
        from PIL import Image

        canvas = Image.new("RGBA", canvas_size, (0, 0, 0, 0))
        silhouette_layer = FrameComposer._find_silhouette_layer(
            layer_images, manifest_layers
        )
        for manifest_layer in manifest_layers:
            visible_range = manifest_layer.get("visible_range", [0, 0])
            if not isinstance(visible_range, (list, tuple)) or len(visible_range) != 2:
                raise ValueError("Manifest layer visible_range must contain two values")
            start_frame, _end_frame = int(visible_range[0]), int(visible_range[1])
            if frame_index < start_frame:
                continue
            layer_name = str(manifest_layer.get("name", "")).split("\\x00", 1)[0]
            layer_data = layer_images.get(layer_name)
            if layer_data is None:
                raise ValueError(f"Manifest layer {layer_name!r} is missing from PSD")
            bbox, raw_image = layer_data
            if not isinstance(raw_image, Image.Image):
                raise TypeError(f"Layer {layer_name!r} is not a Pillow image")
            image = raw_image.convert("RGBA")
            layer_id = str(manifest_layer.get("id", layer_name))
            animator_layer = animator_layers.get(layer_id)
            keyframe = FrameComposer._manifest_motion_keyframe(animator_layer, frame_index)
            offset_x = FrameComposer.as_float(keyframe.get("x"), default=CANVAS_CENTER_X)
            offset_y = FrameComposer.as_float(keyframe.get("y"), default=CANVAS_CENTER_Y)
            destination = (
                int(bbox[0] + round(offset_x - CANVAS_CENTER_X)),
                int(bbox[1] + round(offset_y - CANVAS_CENTER_Y)),
            )
            animation_type = str(manifest_layer.get("animation_type", "")).lower()
            if animation_type == "brush":
                progress = FrameComposer._manifest_brush_progress(
                    animator_layer, frame_index
                )
                image = FrameComposer._apply_brush_reveal(
                    image,
                    progress,
                    str(manifest_layer.get("motion", "")),
                    str(manifest_layer.get("source_direction", "")),
                )
            else:
                opacity = FrameComposer._manifest_opacity(animator_layer, frame_index)
                if opacity < 1.0:
                    red, green, blue, alpha = image.split()
                    image = Image.merge(
                        "RGBA", (red, green, blue, alpha.point(lambda value: int(value * opacity)))
                    )
            if animation_type in {"brush", "drag"}:
                clip_progress = FrameComposer._manifest_clip_progress(
                    manifest_layer, frame_index
                )
                image = FrameComposer._clip_brush_to_silhouette(
                    image, destination, silhouette_layer, clip_progress
                )
            FrameComposer._alpha_composite_clipped(canvas, image, destination)
        return FrameComposer._apply_manifest_ui(
            canvas, layer_images, manifest_layers, animator_layers, frame_index
        )

    @staticmethod
    def _apply_manifest_ui(
        canvas: object,
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        manifest_layers: Sequence[Mapping[str, object]],
        animator_layers: Mapping[str, object],
        frame_index: int,
    ) -> object:
        """Draw the active brush ring or mouse pointer above the PSD artwork."""
        from PIL import Image

        if not isinstance(canvas, Image.Image):
            raise TypeError("Manifest UI requires a Pillow canvas")
        for manifest_layer in manifest_layers:
            animation_type = str(manifest_layer.get("animation_type", "")).lower()
            if animation_type not in {"brush", "drag"}:
                continue
            clip_duration = FrameComposer.as_float(
                manifest_layer.get("clip_duration"), default=0.0
            )
            if clip_duration <= 0.0:
                continue
            visible_range = manifest_layer.get("visible_range", [0, 0])
            if not isinstance(visible_range, (list, tuple)) or len(visible_range) != 2:
                raise ValueError("Animated UI layer visible_range must contain two values")
            start_frame, end_frame = int(visible_range[0]), int(visible_range[1])
            clip_frame_count = int(round(clip_duration * DEFAULT_FPS))
            reveal_end_frame = end_frame - clip_frame_count
            if frame_index < start_frame or frame_index > reveal_end_frame:
                continue
            layer_name = str(manifest_layer.get("name", "")).split("\\x00", 1)[0]
            layer_data = layer_images.get(layer_name)
            if layer_data is None:
                continue
            bbox, raw_image = layer_data
            if not isinstance(raw_image, Image.Image):
                continue
            animator_layer = animator_layers.get(str(manifest_layer.get("id", layer_name)))
            keyframe = FrameComposer._manifest_motion_keyframe(animator_layer, frame_index)
            offset_x = FrameComposer.as_float(keyframe.get("x"), default=CANVAS_CENTER_X)
            offset_y = FrameComposer.as_float(keyframe.get("y"), default=CANVAS_CENTER_Y)
            destination = (
                int(bbox[0] + round(offset_x - CANVAS_CENTER_X)),
                int(bbox[1] + round(offset_y - CANVAS_CENTER_Y)),
            )
            if animation_type == "brush":
                progress = FrameComposer._manifest_brush_progress(
                    animator_layer, frame_index
                )
                position = FrameComposer._brush_cursor_position(
                    destination,
                    raw_image.size,
                    progress,
                    str(manifest_layer.get("source_direction", "")),
                    str(manifest_layer.get("motion", "")),
                )
                radius = FrameComposer._manifest_brush_size(animator_layer, frame_index) / 2.0
                return FrameComposer._draw_brush_cursor_ui(canvas, position[0], position[1], radius)
            position = (
                destination[0] + raw_image.width // 2,
                destination[1] + raw_image.height // 2,
            )
            return FrameComposer._draw_mouse_pointer_ui(canvas, position[0], position[1])
        return canvas

    @staticmethod
    def _manifest_brush_size(animator_layer: object, frame_index: int) -> float:
        """Return the active brush size for the moving brush ring."""
        if not isinstance(animator_layer, Mapping):
            return 10.0
        raw_keyframes = animator_layer.get("brush_keyframes", [])
        if not isinstance(raw_keyframes, list) or not raw_keyframes:
            return 10.0
        selected: Mapping[str, object] = raw_keyframes[0]
        for keyframe in raw_keyframes:
            if not isinstance(keyframe, Mapping):
                continue
            keyframe_frame = int(FrameComposer.as_float(keyframe.get("frame"), default=0.0))
            if keyframe_frame <= frame_index:
                selected = keyframe
            else:
                break
        return max(FrameComposer.as_float(selected.get("size"), default=10.0), 2.0)

    @staticmethod
    def _brush_cursor_position(
        destination: tuple[int, int],
        image_size: tuple[int, int],
        progress: float,
        source_direction: str,
        motion: str,
    ) -> tuple[float, float]:
        """Return the brush-ring position at the reveal frontier."""
        width, height = image_size
        normalized_progress = min(max(progress, 0.0), 1.0)
        direction = source_direction.lower() or ("top" if motion.lower() == "vertical" else "left")
        local_x = width * normalized_progress
        local_y = height / 2.0
        if direction == "right":
            local_x = width * (1.0 - normalized_progress)
        elif direction == "top":
            local_x = width / 2.0
            local_y = height * normalized_progress
        elif direction == "bottom":
            local_x = width / 2.0
            local_y = height * (1.0 - normalized_progress)
        return destination[0] + local_x, destination[1] + local_y

    @staticmethod
    def _draw_brush_cursor_ui(canvas: object, x: float, y: float, radius: float) -> object:
        """Draw a high-contrast brush ring with a small center mark."""
        from PIL import Image, ImageDraw

        if not isinstance(canvas, Image.Image):
            raise TypeError("Brush UI requires a Pillow canvas")
        draw = ImageDraw.Draw(canvas, "RGBA")
        visible_radius = max(radius, 8.0)
        bounds = (
            int(x - visible_radius),
            int(y - visible_radius),
            int(x + visible_radius),
            int(y + visible_radius),
        )
        draw.ellipse(bounds, outline=(0, 0, 0, 220), width=4)
        draw.ellipse(bounds, outline=(255, 255, 255, 235), width=2)
        draw.ellipse((int(x - 2), int(y - 2), int(x + 2), int(y + 2)), fill=(255, 255, 255, 235))
        return canvas

    @staticmethod
    def _draw_mouse_pointer_ui(canvas: object, x: float, y: float) -> object:
        """Draw the supplied macOS pointer asset at the active drag position."""
        from PIL import Image

        if not isinstance(canvas, Image.Image):
            raise TypeError("Mouse pointer UI requires a Pillow canvas")
        cursor_path = Path(__file__).resolve().parents[3] / "assets" / "macos_cursor.png"
        if not cursor_path.is_file():
            return canvas
        cursor = Image.open(cursor_path).convert("RGBA")
        cursor_size = 48
        cursor = cursor.resize((cursor_size, cursor_size), Image.Resampling.LANCZOS)
        canvas.alpha_composite(cursor, dest=(int(x), int(y)))
        return canvas

    # [Public]
    @staticmethod
    def prepare_canvas(image: object, output_size: tuple[int, int]) -> object:
        """Fit the complete PSD canvas into the output without clipping layers."""
        from PIL import Image

        if not isinstance(image, Image.Image):
            raise TypeError("Composed frame must be a Pillow image")
        output_width, output_height = output_size
        scale = min(output_width / image.width, output_height / image.height)
        resized = image.resize(
            (round(image.width * scale), round(image.height * scale)),
            Image.Resampling.LANCZOS,
        )
        letterboxed = Image.new("RGBA", output_size, (0, 0, 0, 0))
        left = (output_width - resized.width) // 2
        top = (output_height - resized.height) // 2
        letterboxed.alpha_composite(resized, dest=(left, top))
        return letterboxed

    # [Public]
    @staticmethod
    def apply_camera_motion(
        image: object, frame_index: int, total_frames: int, output_size: tuple[int, int]
    ) -> object:
        """Apply deterministic pan/zoom and brightness camera treatment."""
        from PIL import Image, ImageEnhance

        if not isinstance(image, Image.Image):
            raise TypeError("Prepared frame must be a Pillow image")
        output_width, output_height = output_size
        progress = frame_index / max(total_frames - 1, 1)
        zoom = 1.0 + 0.06 * progress
        crop_width = round(output_width / zoom)
        crop_height = round(output_height / zoom)
        x = round((output_width - crop_width) * progress)
        y = round((output_height - crop_height) * (1.0 - progress))
        frame = image.crop((x, y, x + crop_width, y + crop_height)).resize(
            (output_width, output_height), Image.Resampling.LANCZOS
        )
        return ImageEnhance.Brightness(frame).enhance(0.92 + 0.08 * progress)

    @staticmethod
    def _manifest_motion_keyframe(
        animator_layer: object, frame_index: int
    ) -> Mapping[str, object]:
        """Return the latest motion keyframe, holding the final state after end."""
        if not isinstance(animator_layer, Mapping):
            return {}
        raw_keyframes = animator_layer.get("motion_keyframes", [])
        if not isinstance(raw_keyframes, list) or not raw_keyframes:
            return {}
        selected: Mapping[str, object] = {}
        for keyframe in raw_keyframes:
            if not isinstance(keyframe, Mapping):
                continue
            keyframe_frame = int(FrameComposer.as_float(keyframe.get("frame"), default=0.0))
            if keyframe_frame <= frame_index:
                selected = keyframe
            else:
                break
        if selected:
            return selected
        first = raw_keyframes[0]
        return first if isinstance(first, Mapping) else {}

    @staticmethod
    def _manifest_opacity(animator_layer: object, frame_index: int) -> float:
        """Read interpolated opacity for drag/static animation only."""
        keyframe = FrameComposer._manifest_motion_keyframe(animator_layer, frame_index)
        return min(max(FrameComposer.as_float(keyframe.get("opacity"), default=1.0), 0.0), 1.0)

    @staticmethod
    def _manifest_brush_progress(animator_layer: object, frame_index: int) -> float:
        """Read brush pressure as reveal progress, never as layer opacity."""
        if not isinstance(animator_layer, Mapping):
            raise ValueError("Brush animation requires animator layer data")
        raw_keyframes = animator_layer.get("brush_keyframes", [])
        if not isinstance(raw_keyframes, list) or not raw_keyframes:
            raise ValueError("Brush animation requires brush keyframes")
        selected: Mapping[str, object] = raw_keyframes[0]
        for keyframe in raw_keyframes:
            if not isinstance(keyframe, Mapping):
                continue
            keyframe_frame = int(FrameComposer.as_float(keyframe.get("frame"), default=0.0))
            if keyframe_frame <= frame_index:
                selected = keyframe
            else:
                break
        pressure = FrameComposer.as_float(selected.get("pressure"), default=0.0)
        return min(max(pressure, 0.0), 1.0)

    @staticmethod
    def _manifest_clip_progress(
        manifest_layer: Mapping[str, object], frame_index: int
    ) -> float:
        """Return progressive silhouette clipping after a brush reveal completes."""
        visible_range = manifest_layer.get("visible_range", [0, 0])
        if not isinstance(visible_range, (list, tuple)) or len(visible_range) != 2:
            raise ValueError("Brush layer visible_range must contain two values")
        clip_duration = FrameComposer.as_float(
            manifest_layer.get("clip_duration"), default=0.0
        )
        clip_frame_count = int(round(clip_duration * DEFAULT_FPS))
        if clip_frame_count <= 0:
            return 1.0
        end_frame = int(visible_range[1])
        reveal_end_frame = end_frame - clip_frame_count
        if frame_index < reveal_end_frame:
            return 0.0
        if frame_index >= reveal_end_frame + clip_frame_count - 1:
            return 1.0
        return (frame_index - reveal_end_frame) / max(clip_frame_count - 1, 1)

    @staticmethod
    def _find_silhouette_layer(
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        manifest_layers: Sequence[Mapping[str, object]],
    ) -> object:
        """Return the static mockup layer used as the brush clipping silhouette."""
        fallback: object = None
        for manifest_layer in manifest_layers:
            if str(manifest_layer.get("animation_type", "")).lower() != "none":
                continue
            layer_name = str(manifest_layer.get("name", "")).split("\\x00", 1)[0]
            layer_data = layer_images.get(layer_name)
            if layer_data is None:
                continue
            if fallback is None:
                fallback = layer_data
            semantic_name = layer_name.lower()
            if "mockup" in semantic_name or "hoodie" in semantic_name:
                return layer_data
        return fallback

    @staticmethod
    def _clip_brush_to_silhouette(
        image: object,
        destination: tuple[int, int],
        silhouette_layer: object,
        clip_progress: float = 1.0,
    ) -> object:
        """Clip brush artwork to the alpha silhouette of the static mockup layer."""
        from PIL import Image, ImageChops

        if not isinstance(image, Image.Image):
            raise TypeError("Brush clipping requires a Pillow image")
        clip_progress = min(max(float(clip_progress), 0.0), 1.0)
        if clip_progress <= 0.0:
            return image
        if not isinstance(silhouette_layer, tuple) or len(silhouette_layer) != 2:
            return image
        silhouette_bbox, raw_silhouette = silhouette_layer
        if (
            not isinstance(silhouette_bbox, tuple)
            or len(silhouette_bbox) != 4
            or not isinstance(raw_silhouette, Image.Image)
        ):
            return image

        silhouette = raw_silhouette.convert("RGBA")
        silhouette_alpha = silhouette.getchannel("A")
        design_x, design_y = destination
        silhouette_x, silhouette_y = int(silhouette_bbox[0]), int(silhouette_bbox[1])
        overlap_left = max(design_x, silhouette_x)
        overlap_top = max(design_y, silhouette_y)
        overlap_right = min(design_x + image.width, silhouette_x + silhouette.width)
        overlap_bottom = min(design_y + image.height, silhouette_y + silhouette.height)
        if overlap_left >= overlap_right or overlap_top >= overlap_bottom:
            return Image.new("RGBA", image.size, (0, 0, 0, 0))

        local_mask = Image.new("L", image.size, 0)
        silhouette_crop = silhouette_alpha.crop(
            (
                overlap_left - silhouette_x,
                overlap_top - silhouette_y,
                overlap_right - silhouette_x,
                overlap_bottom - silhouette_y,
            )
        )
        local_mask.paste(silhouette_crop, (overlap_left - design_x, overlap_top - design_y))
        red, green, blue, alpha = image.convert("RGBA").split()
        clipped_alpha = ImageChops.multiply(alpha, local_mask)
        blended_alpha = Image.blend(alpha, clipped_alpha, clip_progress)
        return Image.merge("RGBA", (red, green, blue, blended_alpha))

    @staticmethod
    def _apply_brush_reveal(
        image: object, progress: float, motion: str, source_direction: str
    ) -> object:
        """Reveal a brush layer by painting a directional mask, not fading it."""
        from PIL import Image, ImageChops, ImageDraw, ImageFilter

        if not isinstance(image, Image.Image):
            raise TypeError("Brush reveal requires a Pillow image")
        if progress >= 1.0:
            return image
        mask = Image.new("L", image.size, 0)
        if progress <= 0.0:
            return Image.merge(
                "RGBA",
                (*image.convert("RGBA").split()[:3], mask),
            )
        draw = ImageDraw.Draw(mask)
        width, height = image.size
        direction = source_direction.lower()
        if not direction:
            direction = "top" if motion.lower() == "vertical" else "left"
        if direction == "right":
            boundary = round(width * (1.0 - progress))
            draw.rectangle((boundary, 0, width, height), fill=255)
        elif direction == "top":
            boundary = round(height * progress)
            draw.rectangle((0, 0, width, boundary), fill=255)
        elif direction == "bottom":
            boundary = round(height * (1.0 - progress))
            draw.rectangle((0, boundary, width, height), fill=255)
        else:
            boundary = round(width * progress)
            draw.rectangle((0, 0, boundary, height), fill=255)
        feather = max(1, round(min(width, height) * 0.025))
        mask = mask.filter(ImageFilter.GaussianBlur(radius=feather))
        rgba = image.convert("RGBA")
        red, green, blue, alpha = rgba.split()
        return Image.merge("RGBA", (red, green, blue, ImageChops.multiply(alpha, mask)))

    @staticmethod
    def _alpha_composite_clipped(canvas: object, image: object, destination: tuple[int, int]) -> None:
        """Composite a possibly off-canvas layer without losing visible pixels."""
        from PIL import Image

        if not isinstance(canvas, Image.Image) or not isinstance(image, Image.Image):
            raise TypeError("Canvas and layer image must be Pillow images")
        dest_x, dest_y = destination
        right = min(canvas.width, dest_x + image.width)
        bottom = min(canvas.height, dest_y + image.height)
        left = max(0, dest_x)
        top = max(0, dest_y)
        if left >= right or top >= bottom:
            return
        source = image.crop((left - dest_x, top - dest_y, right - dest_x, bottom - dest_y))
        canvas.alpha_composite(source, dest=(left, top))

    # [Public]
    @staticmethod
    def compose_from_render_states(
        states: list[object], find_layer_func: Callable[[str], LayerEntity | None],
        layer_service: LayerRetrievalProtocol, width: int, height: int,
        image_processor: ImageProcessingPort, document: object | None = None,
        apply_reveal_mask_fn: object = None, get_brush_cursor_pos_fn: object = None,
        draw_brush_cursor_ui_fn: Callable[[object, float, float, float], None] | None = None,
    ) -> object:
        layer_states = {}
        for state in states:
            layer_id = str(getattr(state, "layer_id", getattr(state, "id", "")))
            if layer_id:
                layer_states[layer_id] = state
        return FrameComposer.compose_psd_content(
            layer_states=layer_states, find_layer_func=find_layer_func,
            layer_service=layer_service, width=width, height=height,
            image_processor=image_processor, document=document,
            draw_brush_cursor_ui_fn=draw_brush_cursor_ui_fn,
        )

    # [Public]
    @staticmethod
    def compose_viewport_frame(
        world: object, viewport: object, camera: object,
        controller: object, layer_service: LayerRetrievalProtocol,
        image_processor: ImageProcessingPort,
        coordinate_mapper: object = None,
        mask_generator_fn: Callable[..., object] | None = None,
        apply_mask_fn: Callable[..., object] | None = None,
    ) -> object:
        """Compose a complete animation frame using Camera coordinates."""
        frame = image_processor.create_empty_image(
            viewport.output_width, viewport.output_height, viewport.background_color
        )
        mapper = coordinate_mapper
        for layer in world.scene.calculate_iterate_visible():
            state = controller.get_layer_state(layer.id)
            if state and state.visible and state.opacity > 0:
                frame = FrameComposer.composite_viewport_layer(
                    frame, layer, state, mapper, layer_service,
                    mask_generator_fn=mask_generator_fn, apply_mask_fn=apply_mask_fn,
                    image_processor=image_processor,
                )
        return frame

    # ==========================================
    # [Helper] Supporting Workflow Methods
    # ==========================================

    # [Helper]
    @staticmethod
    def _sort_layers_by_z(layers: list[LayerEntity]) -> list[LayerEntity]:
        sortable = []
        for layer in layers:
            z_value = 0
            z_index = getattr(layer, "z_index", None)
            if z_index is not None:
                z_value = getattr(z_index, "value", 0)
            sortable.append((z_value, layer))
        sortable.sort(key=lambda x: x[0])
        return [layer for _, layer in sortable]

    # [Helper]
    @staticmethod
    def _get_layer_blend(layer: LayerEntity) -> BlendMode:
        blend = getattr(layer, "blend_mode", None)
        if isinstance(blend, BlendMode):
            return blend
        if isinstance(blend, str):
            try:
                return BlendMode(blend)
            except (ValueError, KeyError):
                return BlendMode.NORMAL

    # [Helper]
    @staticmethod
    def _get_layer_opacity(layer: LayerEntity, action: TimelineAction | None, frame_index: int) -> float:
        base_opacity = 1.0
        transform = getattr(layer, "transform", None)
        if transform:
            base_opacity = getattr(transform, "opacity", 1.0)
        if action is None:
            return base_opacity
        start_time = getattr(action, "start_time", 0.0)
        duration = getattr(action, "duration", 1.0)
        if duration <= 0:
            return base_opacity
        target_opacity = getattr(action, "target_opacity", base_opacity)
        progress = min(max(frame_index / 24.0 - start_time, 0.0) / duration, 1.0)
        return base_opacity + (target_opacity - base_opacity) * progress

    # [Helper]
    @staticmethod
    def _classify_for_compositing(layer: LayerEntity) -> dict[str, object]:
        result = {"needs_mask": False, "animation_type": "drag"}
        masks = getattr(layer, "masks", [])
        if masks:
            result["needs_mask"] = True
        blend = FrameComposer._get_layer_blend(layer)
        blend_category = FrameComposer.get_blend_category(blend)
        if blend_category in ("overlay", "light"):
            result["animation_type"] = "brush"
        return result

    # [Helper]
    @staticmethod
    def compose_single_layer(
        psd: object, layer: LayerEntity, state: object, layer_service: LayerRetrievalProtocol,
        mask_generator_fn: object, path_generator_fn: object, brush_tool_factory_fn: object,
        image_processor: ImageProcessingPort, brush_cursors: list[BrushCursorData],
    ) -> object:
        img = layer_service.get_layer_image(layer)
        if not img:
            return psd
        raw_x = state.position.x - layer.bounds.width / 2
        raw_y = state.position.y - layer.bounds.height / 2
        pos_x, pos_y = int(raw_x), int(raw_y)
        opacity = FrameComposer.as_float(getattr(state, "opacity", 1.0), default=1.0)
        if opacity < 1.0:
            img = image_processor.apply_opacity(img, opacity)
        img = FrameComposer.apply_reveal_mask(img, state, layer, mask_generator_fn, path_generator_fn, brush_tool_factory_fn, image_processor, brush_cursors)
        if hasattr(state, "velocity"):
            img, blur_offset = image_processor.apply_motion_blur(img, state.velocity)
            pos_x += blur_offset[0]
            pos_y += blur_offset[1]
        return SafePasteProtocol.safe_paste(psd, img, (pos_x, pos_y), image_processor=image_processor)

    # [Helper]
    @staticmethod
    def composite_viewport_layer(
        base: object, layer: LayerEntity, state: object,
        mapper: object, layer_service: LayerRetrievalProtocol,
        image_processor: ImageProcessingPort,
        mask_generator_fn: Callable[..., object] | None = None,
        apply_mask_fn: Callable[..., object] | None = None,
    ) -> object:
        """Composite a single layer with animation state and camera transform."""
        if layer.image_data is None:
            return base
        layer_img = layer_service.get_layer_image(layer)
        if layer_img is None:
            return base
        if state.position.x != 0 or state.position.y != 0:
            viewport_pos = mapper.world_to_viewport(state.position)
        else:
            viewport_pos = mapper.world_to_viewport(Vector2D(layer.bounds.x, layer.bounds.y))
        new_width = int(layer.bounds.width * mapper.camera.zoom)
        new_height = int(layer.bounds.height * mapper.camera.zoom)
        if new_width <= 0 or new_height <= 0:
            return base
        img_to_composite = layer_img
        if 0 < state.reveal_progress < 1.0 and state.path and mask_generator_fn and apply_mask_fn:
            mask = mask_generator_fn(
                layer_size=layer_img.size, path=state.path, progress=state.reveal_progress,
                brush_size=state.brush_size, layer_origin=Vector2D(layer.bounds.x, layer.bounds.y),
            )
            if image_processor:
                img_to_composite = apply_mask_fn(layer_img, mask, image_processor)
            else:
                img_to_composite = apply_mask_fn(layer_img, mask)
        try:
            scaled = image_processor.resize(img_to_composite, (new_width, new_height), "lanczos")
        except Exception:
            return base
        if state.opacity < 1.0:
            scaled = image_processor.apply_opacity(scaled, state.opacity)
        try:
            return image_processor.paste_image(base, scaled, (int(viewport_pos.x), int(viewport_pos.y)), use_alpha=True)
        except Exception:
            return base

    # ==========================================
    # [Utility] Stateless Domain-Agnostic Tools
    # ==========================================

    # [Utility]
    @staticmethod
    def get_blend_category(mode: BlendMode) -> str:
        """Group blend modes by their primary visual effect."""
        if mode in (BlendMode.DARKEN, BlendMode.MULTIPLY, BlendMode.COLOR_BURN, BlendMode.LINEAR_BURN):
            return "Darken"
        if mode in (BlendMode.LIGHTEN, BlendMode.SCREEN, BlendMode.COLOR_DODGE, BlendMode.LINEAR_DODGE, BlendMode.ADD):
            return "Lighten"
        if mode in (BlendMode.OVERLAY, BlendMode.SOFT_LIGHT, BlendMode.HARD_LIGHT, BlendMode.VIVID_LIGHT, BlendMode.LINEAR_LIGHT, BlendMode.PIN_LIGHT, BlendMode.HARD_MIX):
            return "Contrast"
        if mode in (BlendMode.DIFFERENCE, BlendMode.EXCLUSION, BlendMode.SUBTRACT, BlendMode.DIVIDE):
            return "Inversion"
        if mode in (BlendMode.HUE, BlendMode.SATURATION, BlendMode.COLOR, BlendMode.LUMINOSITY):
            return "Component"
        return "Normal"

    # [Utility]
    @staticmethod
    def apply_reveal_mask(img: object, *args: object, **kwargs: object) -> object:
        """No-op placeholder — reveal mask not yet in shared taxonomy."""
        return img

    # [Utility]
    @staticmethod
    def as_float(value: object, default: float = 0.0) -> float:
        if hasattr(value, "value"):
            try:
                return float(value.value)
            except (TypeError, ValueError):
                return default
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    # [Utility]
    @staticmethod
    def shift_state_position(state: object, shift_x: float, shift_y: float) -> object:
        if shift_x == 0 and shift_y == 0:
            return state
        shifted = state.copy() if hasattr(state, "copy") and callable(state.copy) else state
        position = getattr(shifted, "position", None)
        if position is not None:
            shifted.position = Vector2D(
                FrameComposer.as_float(getattr(position, "x", 0.0)) + shift_x,
                FrameComposer.as_float(getattr(position, "y", 0.0)) + shift_y,
            )
        brush_position = getattr(shifted, "brush_position", None)
        if brush_position is not None:
            shifted.brush_position = Vector2D(
                FrameComposer.as_float(getattr(brush_position, "x", 0.0)) + shift_x,
                FrameComposer.as_float(getattr(brush_position, "y", 0.0)) + shift_y,
            )
        return shifted


