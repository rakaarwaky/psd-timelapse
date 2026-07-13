"""Module: capabilities_validation_checker.py"""
from typing import TYPE_CHECKING

from modules.shared.src.common.taxonomy_common_vo import Rect2D
from modules.shared.src.common.contract_adapter_port import (
    CompositorPort,
    RendererPort,
    TimePort,
    VideoPort,
)
from modules.shared.src.compositor.taxonomy_compositor_ui_entity import CursorEntity
from modules.shared.src.compositor.taxonomy_compositor_ui_vo import CursorStyle
from modules.shared.src.animator.contract_validation_checker_protocol import ValidationCheckerProtocol
from modules.shared.src.animator.contract_animator_state_protocol import (
    AnimatorProtocol,
)
from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    ANIMATOR_MODULE_NAME,
    Action,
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
    STATUS_ERROR,
    STATUS_MISSING,
    STATUS_OK,
    Scale2D,
    SpatialDimension,
    ToolType,
    VisualRevealStyle,
)
# ============================================================
# SECTION: capabilities_module_validator
# ============================================================
import importlib

ANIMATOR_REQUIRED_EXPORT = "AnimatorAgent"

class ModuleValidator(ValidationCheckerProtocol):
    # [Public] Validate the animator module
    @staticmethod
    def validate_module() -> ModuleValidationReport:
        """Validate the animator module.
        Performs the following checks:
        1. Verifies AnimatorAgent is importable
        2. Verifies __init__.py has Manifest section
        3. Verifies AnimatorProtocol is defined
        Returns:
            ModuleValidationReport with validation results.
        """
        errors: list[str] = []
        checks: dict[str, str] = {}
        # Check 1: Export importability
        export_name, export_status = ModuleValidator._check_export_importable()
        checks[export_name] = export_status
        if export_status != STATUS_OK:
            errors.append(
                f"Cannot import '{ANIMATOR_REQUIRED_EXPORT}' from animator capability"
             )
        # Check 2: Manifest compliance
        manifest_name, manifest_status = ModuleValidator._check_manifest_compliance()
        checks[manifest_name] = manifest_status
        if manifest_status != STATUS_OK:
            errors.append("animator capability missing 'Manifest:' section in __init__.py")
        # Check 3: Protocol integrity
        protocol_name, protocol_status = ModuleValidator._check_protocol_integrity()
        checks[protocol_name] = protocol_status
        if protocol_status != STATUS_OK:
            errors.append("animator protocol (AnimatorProtocol) not found")
        # Build report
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

    # [Helper] Check if AnimatorAgent is importable using dynamic discovery
    @staticmethod
    def _check_export_importable() -> tuple[str, str]:
        """Check if AnimatorAgent is importable using dynamic discovery.
        Returns:
            Tuple of (check_name, status).
        """
        try:
            module_path = "src.core._02_capabilities._02_animator.animator_agent"
            module = importlib.import_module(module_path)
            agent = getattr(module, ANIMATOR_REQUIRED_EXPORT, None)
            if agent and callable(agent):
                return (ANIMATOR_REQUIRED_EXPORT, STATUS_OK)
            return (ANIMATOR_REQUIRED_EXPORT, STATUS_ERROR)
        except (ImportError, ModuleNotFoundError):
            return (ANIMATOR_REQUIRED_EXPORT, STATUS_MISSING)

    # [Helper] Check if animator __init__.py has Manifest section using dynamic discovery
    @staticmethod
    def _check_manifest_compliance() -> tuple[str, str]:
        """Check if animator __init__.py has Manifest section using dynamic discovery.
        Returns:
            Tuple of (check_name, status).
        """
        try:
            module_path = "src.core._02_capabilities._02_animator"
            target_module = importlib.import_module(module_path)
            docstring = target_module.__doc__ or ""
            if "Manifest:" in docstring:
                return ("manifest_compliance", STATUS_OK)
            return ("manifest_compliance", STATUS_MISSING)
        except (ImportError, ModuleNotFoundError):
            return ("manifest_compliance", STATUS_ERROR)

    # [Helper] Check that animator protocol is properly defined
    @staticmethod
    def _check_protocol_integrity() -> tuple[str, str]:
        """Check that animator protocol is properly defined.
        Returns:
            Tuple of (check_name, status).
        """
        try:
            module_path = "src.core._02_capabilities._02_animator.animator_protocol"
            module = importlib.import_module(module_path)
            protocol = getattr(module, "AnimatorProtocol", None)
            if protocol is not None:
                return ("animator_protocol", STATUS_OK)
            return ("animator_protocol", STATUS_MISSING)
        except (ImportError, ModuleNotFoundError):
            return ("animator_protocol", STATUS_ERROR)

# ============================================================
# SECTION: capabilities_output_validator
# ============================================================
if TYPE_CHECKING:
    ...

AnimatorOutputValidationError = ValueError

class OutputValidator:
    # [Public] Validate generated animation frames
    @staticmethod
    def validate_animator_outputs(
        frames: list[RenderFrame] | None,
        expected_count: int | None = None,
    ) -> bool:
        """
        Validate generated animation frames.
        Args:
            frames: List of generated RenderFrame objects
            expected_count: Optional expected frame count for verification
        Returns:
            True if all outputs are valid
        Raises:
            AnimatorOutputValidationError: If validation fails
        """
        errors: list[str] = []
        if frames is None:
            errors.append("frames list is required but was None")
        elif len(frames) == 0:
            errors.append("frames list cannot be empty")
        else:
            # Validate each frame has required data
            for idx, frame in enumerate(frames):
                if not TypeGuards._is_valid_frame(frame):
                    errors.append(f"Frame {idx} is missing required data")
                    break  # Stop on first invalid frame
            # Check expected count if provided
            if expected_count is not None and len(frames) != expected_count:
                errors.append(f"Expected {expected_count} frames but got {len(frames)}")
        if errors:
            raise AnimatorOutputValidationError("; ".join(errors))
        return True

# ============================================================
# SECTION: capabilities_type_guards
# ============================================================

class TypeGuards:
    # [Helper] Check if a single frame has valid structure
    @staticmethod
    def _is_valid_frame(frame: RenderFrame) -> bool:
        """
        Check if a single frame has valid structure.
        Args:
            frame: RenderFrame to validate
        Returns:
            True if frame structure is valid
        """
        if frame is None:
            return False
        # Check for expected attributes
        required_attrs = ["frame_index"]
        for attr in required_attrs:
            if not hasattr(frame, attr):
                return False
        return True

    # [Utility] Check if obj is an Action instance
    @staticmethod
    def is_action(obj: object) -> bool:
        """Check if obj is an Action instance."""
        return isinstance(obj, Action)

    @staticmethod
    def is_animator(obj: object) -> bool:
        """Check if obj is an Animator instance."""
        return isinstance(obj, Animator)

    @staticmethod
    def is_animator_config(obj: object) -> bool:
        """Check if obj is an AnimatorConfig instance."""
        return isinstance(obj, AnimatorConfig)

    @staticmethod
    def is_animator_protocol(obj: object) -> bool:
        """Check if obj implements AnimatorProtocol."""
        return isinstance(obj, AnimatorProtocol)

    @staticmethod
    def is_base_reveal_mask(obj: object) -> bool:
        """Check if obj is a BaseRevealMask."""
        return isinstance(obj, BaseRevealMask)

    @staticmethod
    def is_base_spatial_dimension(obj: object) -> bool:
        """Check if obj corresponds to a spatial dimension (Legacy wrapper)."""
        return isinstance(obj, SpatialDimension)

    @staticmethod
    def is_base_timeline_aggregate(obj: object) -> bool:
        """Check if obj is a BaseTimelineAggregate."""
        return isinstance(obj, BaseTimelineAggregate)

    @staticmethod
    def is_brush_cursor_entity_base(obj: object) -> bool:
        """Check if obj is a BrushCursorEntityBase."""
        return isinstance(obj, BrushCursorEntityBase)

    @staticmethod
    def is_brush_cursor_state(obj: object) -> bool:
        """Check if obj is a BrushCursorState."""
        return isinstance(obj, BrushCursorState)

    @staticmethod
    def is_compositor_port(obj: object) -> bool:
        """Check if obj implements CompositorPort."""
        return isinstance(obj, CompositorPort)

    @staticmethod
    def is_cursor_entity(obj: object) -> bool:
        """Check if obj is a CursorEntity."""
        return isinstance(obj, CursorEntity)

    @staticmethod
    def is_cursor_style(obj: object) -> bool:
        """Check if obj is a CursorStyle."""
        return isinstance(obj, CursorStyle)

    @staticmethod
    def is_drag_cursor_entity_base(obj: object) -> bool:
        """Check if obj is a DragCursorEntityBase."""
        return isinstance(obj, DragCursorEntityBase)

    @staticmethod
    def is_drag_cursor_state(obj: object) -> bool:
        """Check if obj is a DragCursorState."""
        return isinstance(obj, DragCursorState)

    @staticmethod
    def is_layer_entity(obj: object) -> bool:
        """Check if obj is a LayerEntity."""
        return isinstance(obj, LayerEntity)

    @staticmethod
    def is_motion_pipeline_config(obj: object) -> bool:
        """Check if obj is a MotionPipelineConfig."""
        return isinstance(obj, MotionPipelineConfig)

    @staticmethod
    def is_policy_cinematic_motion_blur(obj: object) -> bool:
        """Check if obj is a PolicyCinematicMotionBlur."""
        return isinstance(obj, PolicyCinematicMotionBlur)

    @staticmethod
    def is_policy_discrete_action(obj: object) -> bool:
        """Check if obj is a PolicyDiscreteActionSequencing."""
        return isinstance(obj, PolicyDiscreteActionSequencing)

    @staticmethod
    def is_rect2d(obj: object) -> bool:
        """Check if obj is a Rect2D."""
        return isinstance(obj, Rect2D)

    @staticmethod
    def is_renderer_port(obj: object) -> bool:
        """Check if obj implements RendererPort."""
        return isinstance(obj, RendererPort)

    @staticmethod
    def is_spatial_dimension(obj: object) -> bool:
        """Check if obj is a SpatialDimension."""
        return isinstance(obj, SpatialDimension)

    @staticmethod
    def is_time_port(obj: object) -> bool:
        """Check if obj implements TimePort."""
        return isinstance(obj, TimePort)

    @staticmethod
    def is_video_port(obj: object) -> bool:
        """Check if obj implements VideoPort."""
        return isinstance(obj, VideoPort)

    @staticmethod
    def is_visual_reveal_style(obj: object) -> bool:
        """Check if obj is a VisualRevealStyle."""
        return isinstance(obj, VisualRevealStyle)

    @staticmethod
    def validate_animator_type(name: str, obj: object) -> bool:
        """Validate an object against its expected animator type."""
        guard = ANIMATOR_TYPE_GUARDS.get(name)
        if guard is None:
            return False
        return guard(obj)

# Type guard catalog
ANIMATOR_TYPE_GUARDS = {
    "action": TypeGuards.is_action,
    "animator": TypeGuards.is_animator,
    "animator_config": TypeGuards.is_animator_config,
    "brush_cursor_state": TypeGuards.is_brush_cursor_state,
    "compositor_port": TypeGuards.is_compositor_port,
    "cursor_entity": TypeGuards.is_cursor_entity,
    "drag_cursor_state": TypeGuards.is_drag_cursor_state,
    "layer_entity": TypeGuards.is_layer_entity,
    "renderer_port": TypeGuards.is_renderer_port,
    "time_port": TypeGuards.is_time_port,
    "video_port": TypeGuards.is_video_port,
}

# ============================================================
# SECTION: capabilities_scale_guard
# ============================================================

_MIN_SCALE = 0.01
_MAX_SCALE = 100.0

class ScaleGuard:
    # [Utility] Clamp Scale2D ke range aman [0.01, 100.0] per axis
    @staticmethod
    def guard_scale(scale: Scale2D) -> Scale2D:
        """
        Clamp Scale2D ke range aman [0.01, 100.0] per axis.
        """
        clamped_x = max(_MIN_SCALE, min(_MAX_SCALE, scale.x))
        clamped_y = max(_MIN_SCALE, min(_MAX_SCALE, scale.y))
        return Scale2D(x=clamped_x, y=clamped_y)

    @staticmethod
    def ensure_uniform(scale: Scale2D) -> Scale2D:
        """
        Jika scale tidak uniform, paksa ke rata-rata kedua axis.
        Berguna untuk maintain aspect ratio saat animasi scaling.
        """
        if scale.is_uniform:
            return scale
        avg = (scale.x + scale.y) / 2
        return Scale2D.uniform(avg)

    @staticmethod
    def is_safe_scale(scale: Scale2D) -> bool:
        """Cek apakah scale berada dalam range aman."""
        return _MIN_SCALE <= scale.x <= _MAX_SCALE and _MIN_SCALE <= scale.y <= _MAX_SCALE

# ============================================================
# SECTION: capabilities_tool_type_registrar
# ============================================================

class ToolTypeRegistrar:
    # [Utility] Normalisasi string input ke ToolType enum
    @staticmethod
    def resolve_tool_type(raw: str) -> ToolType:
        """
        Normalisasi string input ke ToolType enum.
        Fallback ke DEFAULT_CURSOR.
        """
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
        """Cek apakah tool termasuk painting tools."""
        return tool.is_painting_tool

    @staticmethod
    def is_retouching_tool(tool: ToolType) -> bool:
        """Cek apakah tool termasuk retouching tools."""
        return tool.is_retouching_tool

    @staticmethod
    def get_default_brush_tool() -> ToolType:
        """Kembalikan tool brush default."""
        return ToolType.BRUSH

# ============================================================
# SECTION: capabilities_animator_constants
# ============================================================

class AnimatorConstants:
    # [Utility] Clamp jumlah frame ke batas taxonomy
    @staticmethod
    def validate_frame_count(frames: int) -> int:
        """Clamp jumlah frame ke batas taxonomy."""
        return max(MIN_FRAMES_PER_LAYER, min(MAX_FRAMES_PER_LAYER, frames))

    @staticmethod
    def validate_brush_size(size: int) -> int:
        """Clamp ukuran brush ke batas taxonomy."""
        return max(MIN_BRUSH_SIZE, min(MAX_BRUSH_SIZE, size))

    @staticmethod
    def ease_midpoint() -> float:
        """Kembalikan titik tengah easing dari taxonomy."""
        return CONSTANT_0_5

    @staticmethod
    def module_name() -> str:
        """Kembalikan nama modul animator untuk tagging telemetry/log."""
        return ANIMATOR_MODULE_NAME


validate_module = ModuleValidator.validate_module
validate_animator_outputs = OutputValidator.validate_animator_outputs
validate_animator_type = TypeGuards.validate_animator_type
guard_scale = ScaleGuard.guard_scale
ensure_uniform = ScaleGuard.ensure_uniform
is_safe_scale = ScaleGuard.is_safe_scale
resolve_tool_type = ToolTypeRegistrar.resolve_tool_type
is_painting_tool = ToolTypeRegistrar.is_painting_tool
is_retouching_tool = ToolTypeRegistrar.is_retouching_tool
get_default_brush_tool = ToolTypeRegistrar.get_default_brush_tool
validate_frame_count = AnimatorConstants.validate_frame_count
validate_brush_size = AnimatorConstants.validate_brush_size
ease_midpoint = AnimatorConstants.ease_midpoint
module_name = AnimatorConstants.module_name

