"""Module: agent_animator_orchestrator.py"""

from modules.shared.src.animator.contract_animator_aggregate import AnimatorAggregate
from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    AnimationPlan,
    BrushTool,
    LayerEntity,
    RenderState,
    TimelineAggregate,
    WorldId,
)
from modules.shared.src.animator.taxonomy_animator_camera_vo import Vector2D
from modules.shared.src.animator.taxonomy_animator_motion_math import interpolate_opacity
from modules.shared.src.animator.taxonomy_animator_temporal_vo import Action
from modules.shared.src.common.taxonomy_common_vo import AnimationPath


class AnimatorAgent(AnimatorAggregate):

    def __init__(self, *args, **kwargs):
        self.infra = None
        self.capability_deps = None

    def orchestrate(self, animator, *args, **kwargs):
        """Implement aggregate contract."""
        return {"status": "bypassed"}

    def wire(self, infra: object, capability_deps: dict[str, object] = None) -> None:
        """Inject dependencies."""
        self.infra = infra
        self.capability_deps = capability_deps

    def _dep(self, name: str, *args, **kwargs):
        """Resolve a capability function via injected dependency map."""
        deps = self.capability_deps
        if isinstance(deps, dict) and name in deps and callable(deps[name]):
            return deps[name](*args, **kwargs)
        return None

    def create_animator(self, *args, **kwargs) -> AnimatorAggregate:
        return self._dep("create_animator", *args, **kwargs)

    def create_animation_path(self, *args, **kwargs) -> AnimationPath:
        return self._dep("create_animation_path", *args, **kwargs)

    def create_brush_tool_for_layer(self, *args, **kwargs) -> BrushTool:
        return self._dep("create_brush_tool_for_layer", *args, **kwargs)

    def generate_reveal_mask(self, *args, **kwargs) -> object:
        return self._dep("generate_reveal_mask", *args, **kwargs)

    def apply_animation(
        self, layer: LayerEntity, action: Action, progress: float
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

    def calculate_timeline(
        self, plan: AnimationPlan, world_id: WorldId, validate_causality: bool = True
    ) -> TimelineAggregate:
        return self._dep("calculate_timeline", plan, world_id, validate_causality)
