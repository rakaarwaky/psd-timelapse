# PURPOSE: Validation checker protocol (contract layer).

from abc import ABC, abstractmethod

from ..animator.taxonomy_animator_domain_vo import (
    Scale2D,
    ToolType,
)


class ValidationCheckerProtocol(ABC):
    """Protocol for validation checker capabilities."""

    @abstractmethod
    def validate_animator_config(self, config) -> bool: ...

    @abstractmethod
    def validate_layer_entity(self, layer) -> bool: ...

    @staticmethod
    @abstractmethod
    def validate_module() -> object: ...

    @staticmethod
    @abstractmethod
    def validate_animator_outputs(
        frames: list | None,
        expected_count: int | None = None,
    ) -> bool: ...

    @staticmethod
    @abstractmethod
    def validate_animator_type(name: str, obj: object) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_action(obj: object) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_animator(obj: object) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_animator_config(obj: object) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_animator_protocol(obj: object) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_base_reveal_mask(obj: object) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_base_spatial_dimension(obj: object) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_base_timeline_aggregate(obj: object) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_brush_cursor_entity_base(obj: object) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_brush_cursor_state(obj: object) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_compositor_port(obj: object) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_cursor_entity(obj: object) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_cursor_style(obj: object) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_drag_cursor_entity_base(obj: object) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_drag_cursor_state(obj: object) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_layer_entity(obj: object) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_motion_pipeline_config(obj: object) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_policy_cinematic_motion_blur(obj: object) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_policy_discrete_action(obj: object) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_rect2d(obj: object) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_renderer_port(obj: object) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_spatial_dimension(obj: object) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_time_port(obj: object) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_video_port(obj: object) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_visual_reveal_style(obj: object) -> bool: ...

    @staticmethod
    @abstractmethod
    def guard_scale(scale: Scale2D) -> Scale2D: ...

    @staticmethod
    @abstractmethod
    def ensure_uniform(scale: Scale2D) -> Scale2D: ...

    @staticmethod
    @abstractmethod
    def is_safe_scale(scale: Scale2D) -> bool: ...

    @staticmethod
    @abstractmethod
    def resolve_tool_type(raw: str) -> ToolType: ...

    @staticmethod
    @abstractmethod
    def is_painting_tool(tool: ToolType) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_retouching_tool(tool: ToolType) -> bool: ...

    @staticmethod
    @abstractmethod
    def get_default_brush_tool() -> ToolType: ...

    @staticmethod
    @abstractmethod
    def validate_frame_count(frames: int) -> int: ...

    @staticmethod
    @abstractmethod
    def validate_brush_size(size: int) -> int: ...

    @staticmethod
    @abstractmethod
    def ease_midpoint() -> float: ...

    @staticmethod
    @abstractmethod
    def module_name() -> str: ...
