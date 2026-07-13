"""Module: capabilities_validation_checker.py"""

from modules.shared.src.animator.contract_validation_checker_protocol import (
    ValidationCheckerProtocol,
)
from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    ANIMATOR_MODULE_NAME,
    AnimatorConfig,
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

    @staticmethod
    def _check_protocol_integrity() -> tuple[str, str]:
        from modules.shared.src.animator.contract_animator_state_protocol import AnimatorProtocol
        if AnimatorProtocol is not None:
            return ("animator_protocol", STATUS_OK)
        return ("animator_protocol", STATUS_MISSING)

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

    @staticmethod
    def _is_valid_frame(frame: RenderFrame) -> bool:
        if frame is None:
            return False
        required_attrs = ["frame_index"]
        for attr in required_attrs:
            if not hasattr(frame, attr):
                return False
        return True

    @staticmethod
    def validate_animator_type(name: str, obj: object) -> bool:
        guard = ValidationChecker.ANIMATOR_TYPE_GUARDS.get(name)
        if guard is None:
            return False
        return guard(obj)

    ANIMATOR_TYPE_GUARDS = {
        "action": lambda obj: isinstance(obj, __import__('modules.shared.src.animator.taxonomy_animator_domain_vo', fromlist=['Action']).Action),
        "animator": lambda obj: isinstance(obj, __import__('modules.shared.src.animator.taxonomy_animator_domain_vo', fromlist=['AnimatorEntity']).AnimatorEntity),
        "animator_config": lambda obj: isinstance(obj, AnimatorConfig),
        "brush_cursor_state": lambda obj: isinstance(obj, BrushCursorState),
        "cursor_entity": lambda obj: isinstance(obj, __import__('modules.shared.src.compositor.taxonomy_compositor_ui_entity', fromlist=['CursorEntity']).CursorEntity),
        "drag_cursor_state": lambda obj: isinstance(obj, DragCursorState),
        "layer_entity": lambda obj: isinstance(obj, LayerEntity),
        "renderer_port": lambda obj: isinstance(obj, __import__('modules.shared.src.common.contract_adapter_port', fromlist=['RendererPort']).RendererPort),
        "time_port": lambda obj: isinstance(obj, __import__('modules.shared.src.common.contract_adapter_port', fromlist=['TimePort']).TimePort),
        "video_port": lambda obj: isinstance(obj, __import__('modules.shared.src.common.contract_adapter_port', fromlist=['VideoPort']).VideoPort),
    }

    _MIN_SCALE = 0.01
    _MAX_SCALE = 100.0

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
