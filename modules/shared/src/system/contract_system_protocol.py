"""Capability seam protocol for the System feature.

AES402 moves every per-stage verb off the single-entry-point
``SystemAggregate.execute`` and onto this named protocol, so the concrete
orchestrator keeps one dispatch arm that delegates to its own capability
implementation instead of the aggregate declaring one method per verb.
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
    ToggleVO,
)


class SystemCapabilitySeamProtocol(ABC):
    """Per-stage verbs the System aggregate dispatches onto."""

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


__all__ = ["SystemCapabilitySeamProtocol"]
