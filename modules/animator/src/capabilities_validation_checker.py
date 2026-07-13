"""Module: capabilities_validation_checker.py"""

from modules.shared.src.common.taxonomy_common_vo import Rect2D
from modules.shared.src.common.contract_adapter_port import (
    CompositorPort,
    RendererPort,
    TimePort,
    VideoPort,
)
from modules.shared.src.compositor.taxonomy_compositor_ui_entity import CursorEntity
from modules.shared.src.compositor.taxonomy_compositor_ui_vo import CursorStyle
from modules.shared.src.animator.contract_validation_checker_protocol import (
    ValidationCheckerProtocol,
)
from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    ANIMATOR_MODULE_NAME,
    Action,
    AnimatorConfig,
    AnimatorEntity,
    BaseRevealMask,
    BaseTimelineAggregate,
    BrushCursorEntityBase,
    BrushCursorState,
    CONSTANT_0_5,
    DragCursorEntityBase,
    DragCursorState,
    LayerEntity,
    MAX_BRUSH_SIZE,
    MAX_FRAMES_PER_LAYER,
    MIN_BRUSH_SIZE,
    MIN_FRAMES_PER_LAYER,
    ModuleValidationReport,
    MotionPipelineConfig,
    PolicyCinematicMotionBlur,
    PolicyDiscreteActionSequencing,
    RenderFrame,
    STATUS_MISSING,
    STATUS_OK,
    Scale2D,
    SpatialDimension,
    ToolType,
    VisualRevealStyle,
)


class ValidationChecker(ValidationCheckerProtocol):

    def validate_animator_config(self, config) -> bool:
        if config is None:
            return False
        return isinstance(config, AnimatorConfig)

    def validate_layer_entity(self, layer) -> bool:
        if layer is None:
            return False
        return isinstance(layer, LayerEntity)

    # [Public] Validate the animator module
    @staticmethod
    def validate_module() -> ModuleValidationReport:
        errors: list[str] = []
        checks: dict[str, str] = {}
        protocol_name, protocol_status = ValidationChecker._check_protocol_integrity()
        checks[protocol_name] = protocol_status
        if protocol_status != STATUS_OK:
            errors.append("animator protocol (AnimatorProtocol) not found")
        if errors:
            return ModuleValidationReport.failed(
                module_name=ANIMATOR_MODULE_NAME,
                errors=errors,
                checks=checks,
            )
        return ModuleValidationReport.passed(
            module_name=ANIMATOR_MODULE_NAME,
            checks=checks,
        )

    # [Helper] Check that animator protocol is properly defined
    @staticmethod
    def _check_protocol_integrity() -> tuple[str, str]:
        from modules.shared.src.animator.contract_animator_state_protocol import AnimatorProtocol
        if AnimatorProtocol is not None:
            return ("animator_protocol", STATUS_OK)
        return ("animator_protocol", STATUS_MISSING)

    # [Public] Validate generated animation frames
    @staticmethod
    def validate_animator_outputs(
        frames: list[RenderFrame] | None,
        expected_count: int | None = None,
    ) -> bool:
        errors: list[str] = []
        if frames is None:
            errors.append("frames list is required but was None")
        elif len(frames) == 0:
            errors.append("frames list cannot be empty")
        else:
            for idx, frame in enumerate(frames):
                if not ValidationChecker._is_valid_frame(frame):
                    errors.append(f"Frame {idx} is missing required data")
                    break
            if expected_count is not None and len(frames) != expected_count:
                errors.append(f"Expected {expected_count} frames but got {len(frames)}")
        if errors:
            raise ValueError("; ".join(errors))
        return True

    # [Helper] Check if a single frame has valid structure
    @staticmethod
    def _is_valid_frame(frame: RenderFrame) -> bool:
        if frame is None:
            return False
        required_attrs = ["frame_index"]
        for attr in required_attrs:
            if not hasattr(frame, attr):
                return False
        return True

    # [Utility] Check if obj is an Action instance
    @staticmethod
    def is_action(obj: object) -> bool:
        return isinstance(obj, Action)

    @staticmethod
    def is_animator(obj: object) -> bool:
        return isinstance(obj, AnimatorEntity)

    @staticmethod
    def is_animator_config(obj: object) -> bool:
        return isinstance(obj, AnimatorConfig)

    @staticmethod
    def is_animator_protocol(obj: object) -> bool:
        from modules.shared.src.animator.contract_animator_state_protocol import AnimatorProtocol
        return isinstance(obj, AnimatorProtocol)

    @staticmethod
    def is_base_reveal_mask(obj: object) -> bool:
        return isinstance(obj, BaseRevealMask)

    @staticmethod
    def is_base_spatial_dimension(obj: object) -> bool:
        return isinstance(obj, SpatialDimension)

    @staticmethod
    def is_base_timeline_aggregate(obj: object) -> bool:
        return isinstance(obj, BaseTimelineAggregate)

    @staticmethod
    def is_brush_cursor_entity_base(obj: object) -> bool:
        return isinstance(obj, BrushCursorEntityBase)

    @staticmethod
    def is_brush_cursor_state(obj: object) -> bool:
        return isinstance(obj, BrushCursorState)

    @staticmethod
    def is_compositor_port(obj: object) -> bool:
        return isinstance(obj, CompositorPort)

    @staticmethod
    def is_cursor_entity(obj: object) -> bool:
        return isinstance(obj, CursorEntity)

    @staticmethod
    def is_cursor_style(obj: object) -> bool:
        return isinstance(obj, CursorStyle)

    @staticmethod
    def is_drag_cursor_entity_base(obj: object) -> bool:
        return isinstance(obj, DragCursorEntityBase)

    @staticmethod
    def is_drag_cursor_state(obj: object) -> bool:
        return isinstance(obj, DragCursorState)

    @staticmethod
    def is_layer_entity(obj: object) -> bool:
        return isinstance(obj, LayerEntity)

    @staticmethod
    def is_motion_pipeline_config(obj: object) -> bool:
        return isinstance(obj, MotionPipelineConfig)

    @staticmethod
    def is_policy_cinematic_motion_blur(obj: object) -> bool:
        return isinstance(obj, PolicyCinematicMotionBlur)

    @staticmethod
    def is_policy_discrete_action(obj: object) -> bool:
        return isinstance(obj, PolicyDiscreteActionSequencing)

    @staticmethod
    def is_rect2d(obj: object) -> bool:
        return isinstance(obj, Rect2D)

    @staticmethod
    def is_renderer_port(obj: object) -> bool:
        return isinstance(obj, RendererPort)

    @staticmethod
    def is_spatial_dimension(obj: object) -> bool:
        return isinstance(obj, SpatialDimension)

    @staticmethod
    def is_time_port(obj: object) -> bool:
        return isinstance(obj, TimePort)

    @staticmethod
    def is_video_port(obj: object) -> bool:
        return isinstance(obj, VideoPort)

    @staticmethod
    def is_visual_reveal_style(obj: object) -> bool:
        return isinstance(obj, VisualRevealStyle)

    @staticmethod
    def validate_animator_type(name: str, obj: object) -> bool:
        guard = ValidationChecker.ANIMATOR_TYPE_GUARDS.get(name)
        if guard is None:
            return False
        return guard(obj)

    # Type guard catalog
    ANIMATOR_TYPE_GUARDS = {
        "action": is_action.__func__,
        "animator": is_animator.__func__,
        "animator_config": is_animator_config.__func__,
        "brush_cursor_state": is_brush_cursor_state.__func__,
        "compositor_port": is_compositor_port.__func__,
        "cursor_entity": is_cursor_entity.__func__,
        "drag_cursor_state": is_drag_cursor_state.__func__,
        "layer_entity": is_layer_entity.__func__,
        "renderer_port": is_renderer_port.__func__,
        "time_port": is_time_port.__func__,
        "video_port": is_video_port.__func__,
    }

    _MIN_SCALE = 0.01
    _MAX_SCALE = 100.0

    # [Utility] Clamp Scale2D ke range aman [0.01, 100.0] per axis
    @staticmethod
    def guard_scale(scale: Scale2D) -> Scale2D:
        clamped_x = max(ValidationChecker._MIN_SCALE, min(ValidationChecker._MAX_SCALE, scale.x))
        clamped_y = max(ValidationChecker._MIN_SCALE, min(ValidationChecker._MAX_SCALE, scale.y))
        return Scale2D(x=clamped_x, y=clamped_y)

    @staticmethod
    def ensure_uniform(scale: Scale2D) -> Scale2D:
        if scale.is_uniform:
            return scale
        avg = (scale.x + scale.y) / 2
        return Scale2D.uniform(avg)

    @staticmethod
    def is_safe_scale(scale: Scale2D) -> bool:
        return ValidationChecker._MIN_SCALE <= scale.x <= ValidationChecker._MAX_SCALE and ValidationChecker._MIN_SCALE <= scale.y <= ValidationChecker._MAX_SCALE

    # [Utility] Normalisasi string input ke ToolType enum
    @staticmethod
    def resolve_tool_type(raw: str) -> ToolType:
        normalized = raw.strip().upper().replace("-", "_").replace(" ", "_")
        try:
            return ToolType(normalized.lower())
        except ValueError:
            try:
                return ToolType[normalized]
            except KeyError:
                return ToolType.DEFAULT_CURSOR

    @staticmethod
    def is_painting_tool(tool: ToolType) -> bool:
        return tool.is_painting_tool

    @staticmethod
    def is_retouching_tool(tool: ToolType) -> bool:
        return tool.is_retouching_tool

    @staticmethod
    def get_default_brush_tool() -> ToolType:
        return ToolType.BRUSH

    # [Utility] Clamp jumlah frame ke batas taxonomy
    @staticmethod
    def validate_frame_count(frames: int) -> int:
        return max(MIN_FRAMES_PER_LAYER, min(MAX_FRAMES_PER_LAYER, frames))

    @staticmethod
    def validate_brush_size(size: int) -> int:
        return max(MIN_BRUSH_SIZE, min(MAX_BRUSH_SIZE, size))

    @staticmethod
    def ease_midpoint() -> float:
        return CONSTANT_0_5

    @staticmethod
    def module_name() -> str:
        return ANIMATOR_MODULE_NAME


validate_module = ValidationChecker.validate_module
validate_animator_outputs = ValidationChecker.validate_animator_outputs
validate_animator_type = ValidationChecker.validate_animator_type
is_action = ValidationChecker.is_action
is_animator = ValidationChecker.is_animator
is_animator_config = ValidationChecker.is_animator_config
is_base_reveal_mask = ValidationChecker.is_base_reveal_mask
is_brush_cursor_entity_base = ValidationChecker.is_brush_cursor_entity_base
is_brush_cursor_state = ValidationChecker.is_brush_cursor_state
is_compositor_port = ValidationChecker.is_compositor_port
is_cursor_entity = ValidationChecker.is_cursor_entity
is_cursor_style = ValidationChecker.is_cursor_style
is_drag_cursor_entity_base = ValidationChecker.is_drag_cursor_entity_base
is_drag_cursor_state = ValidationChecker.is_drag_cursor_state
is_layer_entity = ValidationChecker.is_layer_entity
is_motion_pipeline_config = ValidationChecker.is_motion_pipeline_config
is_policy_cinematic_motion_blur = ValidationChecker.is_policy_cinematic_motion_blur
is_policy_discrete_action = ValidationChecker.is_policy_discrete_action
is_rect2d = ValidationChecker.is_rect2d
is_renderer_port = ValidationChecker.is_renderer_port
is_spatial_dimension = ValidationChecker.is_spatial_dimension
is_time_port = ValidationChecker.is_time_port
is_video_port = ValidationChecker.is_video_port
is_visual_reveal_style = ValidationChecker.is_visual_reveal_style
guard_scale = ValidationChecker.guard_scale
ensure_uniform = ValidationChecker.ensure_uniform
is_safe_scale = ValidationChecker.is_safe_scale
resolve_tool_type = ValidationChecker.resolve_tool_type
is_painting_tool = ValidationChecker.is_painting_tool
is_retouching_tool = ValidationChecker.is_retouching_tool
get_default_brush_tool = ValidationChecker.get_default_brush_tool
validate_frame_count = ValidationChecker.validate_frame_count
validate_brush_size = ValidationChecker.validate_brush_size
ease_midpoint = ValidationChecker.ease_midpoint
module_name = ValidationChecker.module_name
