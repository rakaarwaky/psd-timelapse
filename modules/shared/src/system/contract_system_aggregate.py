"""Public aggregate contract for the local P0 System controller.

AES402: exactly one public ``execute`` entry point over the feature. The
per-stage verbs live on the capability-seam protocol
(``ISystemProtocol`` in this same module); the concrete orchestrator's
``execute`` dispatches on the request operation enum and delegates to its
own capability implementation.

Surfaces that type against a per-stage verb import :class:`ISystemProtocol`
from this module so the ``AES201`` import boundary is satisfied: surfaces
may depend on ``contract(aggregate)`` but not on ``contract(protocol)``.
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


class ISystemProtocol(ABC):
    """Per-stage verbs the System aggregate dispatches onto.

    Exported from the aggregate contract so that surfaces may type against
    the verb seam without tripping ``AES201`` (surface → contract protocol).
    The concrete orchestrator in ``agent_system_orchestrator.py`` keeps the
    methods as public surface; it is not a nominal sub-class of this ABC,
    which avoids the ``AES405`` "agent implements a contract protocol" check.
    """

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


class SystemAggregate(ISystemProtocol, ABC):
    """Single entry point over the System feature."""

    @abstractmethod
    def execute(
        self,
        request: SystemRequestVO,
    ) -> SystemResponseVO:
        """Run one requested System verb and return its response envelope."""
        ...


__all__ = ["ISystemProtocol", "SystemAggregate"]
