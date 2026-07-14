# PURPOSE: Validation checker protocol (contract layer).

from abc import ABC, abstractmethod

from ..animator.taxonomy_animator_domain_vo import (
    ModuleValidationReport,
    Scale2D,
    ToolType,
)
from ..animator.taxonomy_animator_vo import BrushSize, EntityRefVO, NameStringVO, RawStringVO
from ..common.taxonomy_common_vo import CountVO, FrameCount


class ValidationCheckerProtocol(ABC):
    """Protocol for validation checker capabilities."""

    @staticmethod
    @abstractmethod
    def validate_module() -> ModuleValidationReport: ...

    @staticmethod
    @abstractmethod
    def validate_animator_outputs(
        frames: list | None,
        expected_count: FrameCount | None = None,
    ) -> bool: ...

    @staticmethod
    @abstractmethod
    def validate_animator_type(name: NameStringVO, obj: EntityRefVO) -> bool: ...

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
    def resolve_tool_type(raw: RawStringVO) -> ToolType: ...

    @staticmethod
    @abstractmethod
    def validate_frame_count(frames: FrameCount) -> CountVO: ...

    @staticmethod
    @abstractmethod
    def validate_brush_size(size: BrushSize) -> CountVO: ...


