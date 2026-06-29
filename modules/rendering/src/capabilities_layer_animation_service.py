"""
Module: layer_animation_service_module.py

Tujuan:
    Timeline + frame → Layer animation state service

Masalah:
    Need a service interface for querying layer animation states

Solusi:
    Service that provides layer animation state access for the rendering pipeline
"""

from types import MethodType, SimpleNamespace
from typing import Any

# Import from protocol directly (avoid circular import)
from src.core._02_capabilities._04_rendering.rendering_protocol import (
    LayerEntity,
    LayerRenderConfig,
    iterate_layer_states,
)

# Use TYPE_CHECKING pattern to avoid circular import, RenderFrame may not exist yet
try:
    from src.core._02_capabilities._04_rendering.rendering_protocol import RenderFrame
except ImportError:
    RenderFrame = Any  # type: ignore[assignment,misc]

from ..rendering_protocol import LayerCompositorPort


def _LayerAnimationService____init__(self, config: LayerRenderConfig):
    self.config = config
    self.cumulative_masks: dict[str, Any] = {}
    self.compositor_adapter: LayerCompositorPort | None = None
    self._layer_states: dict[str, Any] = {}
    self._current_action: Any = None


def _LayerAnimationService__wire(self, compositor_adapter: LayerCompositorPort) -> None:
    """Inject the compositor adapter."""
    self.compositor_adapter = compositor_adapter


def _LayerAnimationService__initialize_layers(self, layers: list[LayerEntity]) -> None:
    """
    Initialize layers for animation.
    Sets up default state for each layer.
    """
    for layer in layers:
        layer_id = str(layer.id) if hasattr(layer, "id") else str(layer)
        if layer_id not in self._layer_states:
            self._layer_states[layer_id] = {
                "progress": 0.0,
                "opacity": 1.0,
                "visible": True,
                "position": (
                    self.config.canvas_width / 2,
                    self.config.canvas_height / 2,
                ),
            }


def _LayerAnimationService__reset_frame_state(self) -> None:
    """Reset transient per-frame state (called at start of each frame)."""
    self._current_action = None


def _LayerAnimationService__update(self, action: Any | None, progress: float) -> None:
    """Update animation state based on action and progress."""
    self._current_action = action
    if action and hasattr(action, "layer_id"):
        layer_id = str(action.layer_id)

        from src.core._01_taxonomy._01_value_objects._09_animation.action_type_value import (
            RevealStyle,
        )
        from src.core._01_taxonomy._01_value_objects._04_temporal.easing_curve_value import (
            EasingCurve,
        )
        from src.core._01_taxonomy._01_value_objects._04_temporal.easing_type import (
            EasingType,
        )

        # Determine easing curve based on action
        curve = EasingCurve("default", EasingType.EASE_IN_OUT_CUBIC.value)
        eased_p = curve.apply(progress)

        # Default state
        opacity = 1.0
        target_pos = getattr(action, "target_position", None)

        if target_pos:
            target_x = getattr(
                target_pos,
                "x",
                target_pos[0]
                if isinstance(target_pos, tuple)
                else self.config.canvas_width / 2,
            )
            target_y = getattr(
                target_pos,
                "y",
                target_pos[1]
                if isinstance(target_pos, tuple)
                else self.config.canvas_height / 2,
            )
            pos = (target_x, target_y)
        else:
            pos = (self.config.canvas_width / 2, self.config.canvas_height / 2)

        action_type = getattr(action, "reveal_style", None)

        if action_type == RevealStyle.FADE:
            opacity = eased_p
        elif action_type == RevealStyle.DRAG:
            # Simulate a pop-up drag effect from below
            start_y = pos[1] + 200
            current_y = start_y + (pos[1] - start_y) * eased_p
            pos = (pos[0], current_y)
            opacity = eased_p
        elif action_type == RevealStyle.BRUSH:
            # Stand-in for brush effect until masking is fully decoupled
            opacity = eased_p
        else:
            opacity = eased_p

        self._layer_states[layer_id] = {
            "progress": progress,
            "opacity": opacity,
            "visible": opacity > 0.01,
            "position": pos,
        }


def _LayerAnimationService__get_layer_state(self, layer_id: str) -> Any:
    """Get current state for a layer."""
    return self._layer_states.get(
        str(layer_id),
        {
            "progress": 0.0,
            "opacity": 1.0,
            "visible": True,
            "position": (self.config.canvas_width / 2, self.config.canvas_height / 2),
        },
    )


def _LayerAnimationService__generate_frames(
    self,
    layer: LayerEntity,
    timeline_info: dict[str, Any],
    controller: Any | None = None,
) -> list[RenderFrame]:
    """
    Generate frames using the iterate_layer_states logic.
    If no external controller is provided, uses self as the controller.
    """
    ctrl = controller if controller is not None else self
    if hasattr(ctrl, "calculate_initialize_layers"):
        ctrl.calculate_initialize_layers([layer])
    return list(iterate_layer_states(layer, timeline_info, ctrl))


def LayerAnimationService(*args, **kwargs):
    """Factory compatibility wrapper replacing class `LayerAnimationService`."""
    _obj = SimpleNamespace(_capability_name="LayerAnimationService")
    setattr(_obj, "wire", MethodType(_LayerAnimationService__wire, _obj))
    setattr(
        _obj,
        "calculate_initialize_layers",
        MethodType(_LayerAnimationService__initialize_layers, _obj),
    )
    setattr(
        _obj,
        "reset_frame_state",
        MethodType(_LayerAnimationService__reset_frame_state, _obj),
    )
    setattr(_obj, "update", MethodType(_LayerAnimationService__update, _obj))
    setattr(
        _obj,
        "get_layer_state",
        MethodType(_LayerAnimationService__get_layer_state, _obj),
    )
    setattr(
        _obj,
        "generate_frames",
        MethodType(_LayerAnimationService__generate_frames, _obj),
    )
    _LayerAnimationService____init__(_obj, *args, **kwargs)
    return _obj


def create_layer_animation_service(config: LayerRenderConfig) -> LayerAnimationService:
    """Factory function for LayerAnimationService."""
    return LayerAnimationService(config)
