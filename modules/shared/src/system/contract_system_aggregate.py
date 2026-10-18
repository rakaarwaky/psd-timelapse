"""Public aggregate contract for the local P0 System controller.

AES402: exactly one public ``execute`` entry point over the feature. The
per-stage verbs are declared here so surfaces type against the aggregate
instead of a separate protocol contract. The concrete orchestrator's
``execute`` dispatches on the request operation enum and delegates to its
own capability implementation.
"""

from abc import ABC, abstractmethod
from collections.abc import Callable

from modules.shared.src.common.taxonomy_common_vo import Duration, FilePath, Uuid
from modules.shared.src.common.taxonomy_pipeline_state_vo import PipelineStage
from modules.shared.src.system.taxonomy_system_constant import WorkspaceInitResult
from modules.shared.src.system.taxonomy_system_vo import (
    ProgressSnapshotVO,
    RenderRequestVO,
    RunHandleVO,
    RunResultVO,
    SystemConfigVO,
    SystemRequestVO,
    SystemResponseVO,
    ToggleVO,
)


class SystemAggregate(ABC):
    """Public contract for the local P0 System controller.

    ``execute`` is the single public entry point (AES402). The per-stage
    verbs are also declared so surfaces can call them directly without
    importing a separate protocol contract.
    """

    @abstractmethod
    def execute(
        self,
        request: SystemRequestVO,
    ) -> SystemResponseVO:
        """Run one requested System verb and return its response envelope."""
        ...

    @abstractmethod
    def load_config(self) -> SystemConfigVO:
        """Return validated local P0 configuration."""
        ...

    @abstractmethod
    def start_render(
        self,
        request: RenderRequestVO,
        progress_callback: Callable[[ProgressSnapshotVO], None] | None = None,
    ) -> RunHandleVO:
        """Start one render, rejecting a second active run."""
        ...

    @abstractmethod
    def get_state(self, run_id: Uuid | None = None) -> PipelineStage:
        """Return the current controller state."""
        ...

    @abstractmethod
    def get_progress(self, run_id: Uuid | None = None) -> ProgressSnapshotVO:
        """Return the current run-level progress snapshot."""
        ...

    @abstractmethod
    def cancel_render(self, run_id: Uuid | None = None) -> ToggleVO:
        """Request cancellation of the active run."""
        ...

    @abstractmethod
    def get_run_result(self, run_id: Uuid | None = None) -> RunResultVO | None:
        """Return terminal run evidence when available."""
        ...

    @abstractmethod
    def wait_for_completion(
        self,
        run_id: Uuid,
        timeout: Duration | None = None,
    ) -> RunResultVO:
        """Wait for one run to reach a terminal result."""
        ...

    @abstractmethod
    def retry_render(
        self,
        run_id: Uuid | None = None,
        progress_callback: Callable[[ProgressSnapshotVO], None] | None = None,
    ) -> RunHandleVO:
        """Retry the most recent terminal run with a fresh identity."""
        ...

    @abstractmethod
    def init_workspace(self, target_dir: FilePath | None = None) -> WorkspaceInitResult:
        """Initialize local .psdtimelapse workspace with XDG symlinks."""
        ...


__all__ = ["SystemAggregate"]
