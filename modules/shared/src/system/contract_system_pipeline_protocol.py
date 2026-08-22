"""Contract for the System adapter that executes one Compositor pipeline run."""

from abc import ABC, abstractmethod
from collections.abc import Callable

from modules.shared.src.common.taxonomy_common_vo import ToggleVO, Uuid
from modules.shared.src.common.taxonomy_common_vo import Uuid
from modules.shared.src.common.taxonomy_pipeline_state_vo import PipelineProgress
from modules.shared.src.system.taxonomy_system_vo import (
    RenderRequestVO,
    SystemPipelineResultVO,
    ToggleVO,
)


class SystemPipelineProtocol(ABC):
    """Boundary between the System controller and a concrete pipeline executor."""

    @property
    @abstractmethod
    def active(self) -> bool:
        """Return whether the downstream pipeline is active."""
        ...

    @abstractmethod
    def render(
        self,
        run_id: Uuid,
        request: RenderRequestVO,
        progress_callback: Callable[[PipelineProgress], None],
    ) -> SystemPipelineResultVO:
        """Execute one render and adapt its result to System taxonomy."""
        ...

    @abstractmethod
    def cancel(self) -> ToggleVO:
        """Request cancellation from the active downstream pipeline."""
        ...


__all__ = ["SystemPipelineProtocol"]
