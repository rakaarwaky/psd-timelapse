# PURPOSE: Validation checker protocol (contract layer).

from abc import ABC, abstractmethod

from ..animator.taxonomy_animator_domain_vo import (
    ModuleValidationReport,
    Scale2D,
    ToolType,
)


class ValidationCheckerProtocol(ABC):
    """Protocol for validation checker capabilities."""

    @staticmethod
    @abstractmethod
    def validate_module() -> ModuleValidationReport: ...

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
