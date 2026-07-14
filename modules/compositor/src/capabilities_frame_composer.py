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

from typing import Any, Dict, List, Optional

from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    LayerEntity,
    LayerRenderConfig,
)
from modules.shared.src.common.taxonomy_common_vo import BlendMode, Resolution
from modules.shared.src.compositor.taxonomy_compositor_visual_vo import FrameBuffer
from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import CompositorManifest, LayerManifest
from modules.shared.src.scripting.taxonomy_scripting_timeline_vo import TimelineAction


class FrameComposer:
    """Per-frame layer composition: z-sort, blend, opacity, manifest building."""

    # [Public] Core entry — called by capability layer to compose a single frame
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

    # [Helper] Build compositing manifest describing all layers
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

    # [Helper] Sort layers by z-order for compositing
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

    # [Helper] Extract blend mode from layer entity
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

    # [Helper] Compute layer opacity with timeline action interpolation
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

    # [Helper] Classify layer for compositing needs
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

    # [Utility] Stateless blend-mode classification (no state, domain-agnostic)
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
