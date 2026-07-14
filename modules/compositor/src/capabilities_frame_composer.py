"""
Module: capabilities_frame_composer.py

Tujuan:
    Layer stack + animation state + frame number → Complete composited frame

Masalah:
    Per-frame composition requires coordinating layer visibility, transforms, effects, and blending

Solusi:
    FrameComposer class that evaluates visibility, blends layers, and outputs buffer
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Dict, List, Optional

from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    LayerEntity,
    LayerRenderConfig,
)
from modules.shared.src.common.taxonomy_common_vo import BlendMode, Resolution
from modules.shared.src.compositor.taxonomy_compositor_visual_vo import FrameBuffer
from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import CompositorManifest, LayerManifest
from modules.shared.src.scripting.taxonomy_scripting_timeline_vo import TimelineAction

try:
    from ..contract_rendering_protocol import (
        AnimatorProtocol as AnimationController,
        RenderFrame,
    )
except ImportError:
    AnimationController = Any
    RenderFrame = Any


class FrameComposer:
    """Per-frame layer composition: z-sort, blend, opacity, manifest building."""

    # ── Frame Processing (merged from capabilities_frame_processor) ──

    @staticmethod
    def process_frame_action(
        service: AnimationController, time: float, action: Any
    ) -> None:
        """Update service state based on action progress."""
        if not action:
            return

        if time >= action.start_time and time <= (action.start_time + action.duration):
            p = (time - action.start_time) / action.duration
            service.update(action, p)
        elif time > (action.start_time + action.duration):
            service.update(action, 1.0)

    @staticmethod
    def render_frame(
        f: int,
        layer: LayerEntity,
        get_layer_image: Callable[[LayerEntity], Any],
        service: Any = None,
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

    # ── Compositing ─────────────────────────────────────────────────

    @staticmethod
    def compose_frame(
        layers: List[LayerEntity],
        frame_index: int,
        resolution: Resolution,
        timeline_actions: Optional[List[TimelineAction]] = None,
    ) -> FrameBuffer:
        """Compose a single frame from layers."""
        sorted_layers = FrameComposer._sort_layers_by_z(layers)

        action_map: Dict[str, TimelineAction] = {}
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

    @staticmethod
    def build_compositing_manifest(
        layers: List[LayerEntity],
        resolution: Resolution,
        fps: int = 24,
        total_frames: int = 0,
    ) -> CompositorManifest:
        """Build a compositing manifest describing all layers."""
        layer_manifests = []
        for layer in layers:
            layer_id = str(layer.id) if hasattr(layer, "id") else str(id(layer))
            layer_name = getattr(layer, "name", layer_id)
            classification = FrameComposer._classify_for_compositing(layer)
            render_config = LayerRenderConfig(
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

    # ── Helpers ─────────────────────────────────────────────────────

    @staticmethod
    def _sort_layers_by_z(layers: List[LayerEntity]) -> List[LayerEntity]:
        sortable = []
        for layer in layers:
            z_value = 0
            z_index = getattr(layer, "z_index", None)
            if z_index is not None:
                z_value = getattr(z_index, "value", 0)
            sortable.append((z_value, layer))
        sortable.sort(key=lambda x: x[0])
        return [layer for _, layer in sortable]

    @staticmethod
    def _get_layer_blend(layer: LayerEntity) -> BlendMode:
        blend = getattr(layer, "blend_mode", None)
        if isinstance(blend, BlendMode):
            return blend
        if isinstance(blend, str):
            try:
                return BlendMode(blend)
            except (ValueError, KeyError):
                pass
        return BlendMode.NORMAL

    @staticmethod
    def _get_layer_opacity(layer: LayerEntity, action: Optional[TimelineAction], frame_index: int) -> float:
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

    @staticmethod
    def _classify_for_compositing(layer: LayerEntity) -> Dict[str, Any]:
        result = {"needs_mask": False, "animation_type": "drag"}
        masks = getattr(layer, "masks", [])
        if masks:
            result["needs_mask"] = True
        blend = FrameComposer._get_layer_blend(layer)
        blend_category = FrameComposer.get_blend_category(blend)
        if blend_category in ("overlay", "light"):
            result["animation_type"] = "brush"
        return result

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
