"""Module: agent_animator_orchestrator.py"""
from types import MethodType, SimpleNamespace
from typing import List, Optional

from modules.shared.src.animator.contract_animator_aggregate import AnimatorAggregate
from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    LayerEntity,
    RenderState,
)
from modules.shared.src.scripting.taxonomy_scripting_narrative_vo import ActionHint
from modules.shared.src.animator.taxonomy_animator_camera_vo import Vector2D
from modules.shared.src.animator.taxonomy_animator_motion_math import (
    calculate_centroid,
    interpolate_opacity,
)
from modules.shared.src.scripting.taxonomy_scripting_document_vo import Point2D


class AnimatorAgentFactory(AnimatorAggregate):

    def orchestrate(self, animator, *args, **kwargs):
        """Implement aggregate contract."""
        return {"status": "bypassed"}

    @staticmethod
    def _init(self, *args, **kwargs):
        self.infra = None
        self.capability_deps = None

    @staticmethod
    def _dep(self, name: str, *args, **kwargs):
        """Resolve a capability function via injected dependency map."""
        deps = self.capability_deps
        if isinstance(deps, dict) and name in deps and callable(deps[name]):
            return deps[name](*args, **kwargs)
        return None

    @staticmethod
    def _wire(self, infra: object, capability_deps: object = None) -> None:
        """Inject dependencies (Synchronous for backward compatibility)."""
        self.infra = infra
        self.capability_deps = capability_deps

    @staticmethod
    async def _orchestrate(
        self, infra: object, capability_deps: object = None
    ) -> dict[str, object]:
        """Async orchestration entry point."""
        self.wire(infra, capability_deps)
        return {"animator": self}

    @staticmethod
    def _create_animator(self, *args, **kwargs) -> AnimatorAggregate:
        return AnimatorAgentFactory._dep(self, "create_animator", *args, **kwargs)

    @staticmethod
    def _create_animation_path(self, *args, **kwargs) -> object:
        return AnimatorAgentFactory._dep(self, "create_animation_path", *args, **kwargs)

    @staticmethod
    def _create_brush_tool_for_layer(self, *args, **kwargs) -> object:
        return AnimatorAgentFactory._dep(self, "create_brush_tool_for_layer", *args, **kwargs)

    @staticmethod
    def _generate_reveal_mask(self, *args, **kwargs) -> object:
        return AnimatorAgentFactory._dep(self, "generate_reveal_mask", *args, **kwargs)

    @staticmethod
    def _apply_animation(
        self, layer: object, action: object, progress: float
    ) -> RenderState:
        base_pos = Vector2D(
            layer.center.x if hasattr(layer, "center") and layer.center else 0.0,
            layer.center.y if hasattr(layer, "center") and layer.center else 0.0,
        )
        target_pos = (
            action.target_position if getattr(action, "target_position", None) else base_pos
        )
        target_op = getattr(action, "target_opacity", 1.0)
        if target_op is None:
            target_op = 1.0
        new_pos = (
            base_pos[0] + (target_pos[0] - base_pos[0]) * progress,
            base_pos[1] + (target_pos[1] - base_pos[1]) * progress,
        )
        new_op = interpolate_opacity(1.0, target_op, progress)
        return RenderState(
            layer_id=getattr(layer, "id", "unknown"),
            position=new_pos,
            opacity=new_op,
            visible=getattr(layer, "visible", True),
            z_index=getattr(layer, "z_index", 0),
        )

    @staticmethod
    def _calculate_timeline(
        self, plan: object, world_id: object, validate_causality: bool = True
    ) -> object:
        result = AnimatorAgentFactory._dep(self, "calculate_timeline", plan, world_id, validate_causality)
        return result


def AnimatorAgent(*args, **kwargs):
    """Factory compatibility wrapper replacing class AnimatorAgent."""
    _obj = SimpleNamespace(_capability_name="AnimatorAgent")
    setattr(_obj, "wire", MethodType(AnimatorAgentFactory._wire, _obj))
    setattr(_obj, "create_animator", MethodType(AnimatorAgentFactory._create_animator, _obj))
    setattr(
        _obj,
        "create_animation_path",
        MethodType(AnimatorAgentFactory._create_animation_path, _obj),
    )
    setattr(
        _obj,
        "create_brush_tool_for_layer",
        MethodType(AnimatorAgentFactory._create_brush_tool_for_layer, _obj),
    )
    setattr(
        _obj,
        "generate_reveal_mask",
        MethodType(AnimatorAgentFactory._generate_reveal_mask, _obj),
    )
    setattr(_obj, "apply_animation", MethodType(AnimatorAgentFactory._apply_animation, _obj))
    setattr(
        _obj, "calculate_timeline", MethodType(AnimatorAgentFactory._calculate_timeline, _obj)
    )
    setattr(_obj, "orchestrate", MethodType(AnimatorAgentFactory._orchestrate, _obj))
    AnimatorAgentFactory._init(_obj, *args, **kwargs)
    return _obj
