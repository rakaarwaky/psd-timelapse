"""
Purpose: System aggregate — facade that combines config, logging, and job execution.
"""

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import (
    MessageVO, ToggleVO, SourceVO, ConfigKeyVO, ConfigDataVO, CountVO,
)


class SystemAggregate(ABC):
    """
    Role: Cross-cutting infrastructure coordinator.
    Responsibility: Manages configuration, logging, and job execution.
    """

    @abstractmethod
    def wire(
        self,
        config_port: object = None,
        logging_port: object = None,
        job_port: object = None,
    ) -> None:
        """Inject protocol dependencies via DI."""
        ...

    # ── Config ──────────────────────────────────────────────────────

    @abstractmethod
    def load_config(self, source: SourceVO = SourceVO()) -> ConfigDataVO:
        """Load configuration from source."""
        ...

    @abstractmethod
    def save_config(self, data: ConfigDataVO, source: SourceVO = SourceVO()) -> ToggleVO:
        """Save configuration to source."""
        ...

    @abstractmethod
    def get_config(self, key: ConfigKeyVO, default: object = None) -> object:
        """Get config value by key."""
        ...

    # ── Logging ─────────────────────────────────────────────────────

    @abstractmethod
    def log_info(self, msg: MessageVO) -> ToggleVO:
        """Log info message."""
        ...

    @abstractmethod
    def log_warning(self, msg: MessageVO) -> ToggleVO:
        """Log warning message."""
        ...

    @abstractmethod
    def log_error(self, msg: MessageVO) -> ToggleVO:
        """Log error message."""
        ...

    @abstractmethod
    def health_check(self) -> ToggleVO:
        """Check system health."""
        ...

    # ── Job Execution ───────────────────────────────────────────────

    @abstractmethod
    def get_job_stats(self) -> ConfigDataVO:
        """Get job queue statistics."""
        ...

    @abstractmethod
    def get_pending_count(self) -> CountVO:
        """Get number of pending jobs."""
        ...
