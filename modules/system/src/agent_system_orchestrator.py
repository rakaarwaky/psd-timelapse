"""
Purpose: System agent — orchestrates config, logging, and job execution.
"""

from modules.shared.src.system.contract_system_aggregate import SystemAggregate
from modules.shared.src.system.contract_config_adapter_protocol import ConfigAdapterPort
from modules.shared.src.system.contract_logging_adapter_protocol import LoggingMonitorPort
from modules.shared.src.system.contract_job_execution_protocol import JobExecutionPort
from modules.shared.src.common.taxonomy_common_vo import (
    CountVO, MessageVO, ToggleVO, SourceVO, ConfigKeyVO, ConfigDataVO,
)


class SystemOrchestrator(SystemAggregate):
    """Cross-cutting infrastructure coordinator.

    Coordinates configuration, logging, and job execution
    via DI-injected protocol ports.
    """

    def __init__(
        self,
        config_port: ConfigAdapterPort | None = None,
        logging_port: LoggingMonitorPort | None = None,
        job_port: JobExecutionPort | None = None,
    ) -> None:
        self._config_port: ConfigAdapterPort | None = None
        self._logging_port: LoggingMonitorPort | None = None
        self._job_port: JobExecutionPort | None = None
        if any((config_port, logging_port, job_port)):
            self.wire(config_port=config_port, logging_port=logging_port, job_port=job_port)

    def wire(
        self,
        config_port: ConfigAdapterPort | None = None,
        logging_port: LoggingMonitorPort | None = None,
        job_port: JobExecutionPort | None = None,
    ) -> None:
        """Inject protocol dependencies via DI."""
        self._config_port = config_port
        self._logging_port = logging_port
        self._job_port = job_port

    # ── Config ──────────────────────────────────────────────────────

    def load_config(self, source: SourceVO = SourceVO()) -> ConfigDataVO:
        if self._config_port is None:
            raise RuntimeError("SystemAgent not wired: config_port is None")
        return self._config_port.load(source)

    def save_config(self, data: ConfigDataVO, source: SourceVO = SourceVO()) -> ToggleVO:
        if self._config_port is None:
            raise RuntimeError("SystemAgent not wired: config_port is None")
        return self._config_port.save(data, source)

    def get_config(self, key: ConfigKeyVO, default: object = None) -> object:
        if self._config_port is None:
            raise RuntimeError("SystemAgent not wired: config_port is None")
        return self._config_port.get(key, default)

    # ── Logging ─────────────────────────────────────────────────────

    def log_info(self, msg: MessageVO) -> ToggleVO:
        if self._logging_port is None:
            raise RuntimeError("SystemAgent not wired: logging_port is None")
        return self._logging_port.info(msg)

    def log_warning(self, msg: MessageVO) -> ToggleVO:
        if self._logging_port is None:
            raise RuntimeError("SystemAgent not wired: logging_port is None")
        return self._logging_port.warning(msg)

    def log_error(self, msg: MessageVO) -> ToggleVO:
        if self._logging_port is None:
            raise RuntimeError("SystemAgent not wired: logging_port is None")
        return self._logging_port.error(msg)

    def health_check(self) -> ToggleVO:
        if self._logging_port is None:
            raise RuntimeError("SystemAgent not wired: logging_port is None")
        return self._logging_port.health_check()

    # ── Job Execution ───────────────────────────────────────────────

    def get_job_stats(self) -> ConfigDataVO:
        if self._job_port is None:
            raise RuntimeError("SystemAgent not wired: job_port is None")
        return self._job_port.get_stats()

    def get_pending_count(self) -> CountVO:
        if self._job_port is None:
            raise RuntimeError("SystemAgent not wired: job_port is None")
        return self._job_port.get_pending_count()


SystemAgent = SystemOrchestrator
