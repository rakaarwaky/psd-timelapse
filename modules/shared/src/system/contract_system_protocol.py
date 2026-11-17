"""Protocols for local System controller support services and pipeline execution."""

from abc import ABC, abstractmethod
from collections.abc import Callable

from modules.shared.src.common.taxonomy_common_vo import (
    FilePath,
    Uuid,
)
from modules.shared.src.common.taxonomy_logging_constant import LOGGER_NAME
from modules.shared.src.common.taxonomy_pipeline_state_vo import PipelineProgress
from modules.shared.src.system.taxonomy_system_constant import (
    DEFAULT_OUTPUT_WIDTH,
    WorkspaceInitResult,
)
from modules.shared.src.system.taxonomy_system_vo import (
    MessageVO,
    ProgressSnapshotVO,
    RenderRequestVO,
    RunPathsVO,
    SystemConfigVO,
    SystemPipelineResultVO,
    ToggleVO,
)


class ISystemConfigurationProtocol(ABC):
    """Load validated local P0 controller configuration."""

    default_output_width = DEFAULT_OUTPUT_WIDTH

    @abstractmethod
    def load(self) -> SystemConfigVO:
        """Return the current validated System configuration."""
        ...


class ISystemWorkspaceProtocol(ABC):
    """Validate inputs and manage one run's local workspace."""

    @abstractmethod
    def validate_input(self, request: RenderRequestVO) -> ToggleVO:
        """Validate that a requested PSD exists and is supported."""
        ...

    @abstractmethod
    def prepare(
        self,
        run_id: Uuid,
        request: RenderRequestVO,
        config: SystemConfigVO,
    ) -> RunPathsVO:
        """Create and return concrete output, workspace, and log paths."""
        ...

    @abstractmethod
    def cleanup(self, paths: RunPathsVO, preserve_debug: bool = False) -> ToggleVO:
        """Remove temporary and unsuccessful output artifacts."""
        ...

    @abstractmethod
    def init_workspace(self, target_dir: FilePath | None = None) -> WorkspaceInitResult:
        """Initialize local .psdtimelapse directory with XDG symlinks."""
        ...


class ISystemProgressProtocol(ABC):
    """Aggregate downstream progress into one monotonic run snapshot."""

    @abstractmethod
    def snapshot(
        self,
        run_id: Uuid,
        progress: PipelineProgress,
    ) -> ProgressSnapshotVO:
        """Return a monotonic System progress snapshot."""
        ...

    @abstractmethod
    def reset(self, run_id: Uuid) -> None:
        """Forget monotonic tracking for one finished run identity."""
        ...


class ISystemEvidenceProtocol(ABC):
    """Persist structured local lifecycle evidence for one run."""

    @abstractmethod
    def initialize(self, paths: RunPathsVO) -> ToggleVO:
        """Create the run evidence destination."""
        ...

    @abstractmethod
    def record_progress(self, snapshot: ProgressSnapshotVO) -> ToggleVO:
        """Persist one lifecycle/progress record."""
        ...

    @abstractmethod
    def record_error(
        self,
        run_id: Uuid,
        message: MessageVO,
        code: str = "",
        stage: str = "",
    ) -> ToggleVO:
        """Persist one failure or cancellation record with code/stage context."""
        ...

    @abstractmethod
    def log_path(self, run_id: Uuid) -> FilePath | None:
        """Return the local evidence path for a run, if known."""
        ...

    @abstractmethod
    def flush(self, run_id: Uuid) -> ToggleVO:
        """Write out and release one run's evidence destination at terminal state."""
        ...


class ISystemLoggingProtocol(ABC):
    """Append level-filtered records to the app log, never to a stream."""

    logger_name = LOGGER_NAME

    @abstractmethod
    def debug(
        self,
        message: str,
        *args: object,
        exc_info: bool = False,
    ) -> None:
        """Write one record at DEBUG level."""
        ...

    @abstractmethod
    def info(
        self,
        message: str,
        *args: object,
        exc_info: bool = False,
    ) -> None:
        """Write one record at INFO level."""
        ...

    @abstractmethod
    def warning(
        self,
        message: str,
        *args: object,
        exc_info: bool = False,
    ) -> None:
        """Write one record at WARNING level."""
        ...

    @abstractmethod
    def error(
        self,
        message: str,
        *args: object,
        exc_info: bool = False,
    ) -> None:
        """Write one record at ERROR level."""
        ...


class ISystemPipelineProtocol(ABC):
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


__all__ = [
    "ISystemConfigurationProtocol",
    "ISystemEvidenceProtocol",
    "ISystemLoggingProtocol",
    "ISystemPipelineProtocol",
    "ISystemProgressProtocol",
    "ISystemWorkspaceProtocol",
]