"""
Purpose: DI container that wires all system module dependencies together.
"""

from modules.system.src.agent_system_orchestrator import SystemAgent
from modules.system.src.infrastructure_system_config import ConfigMigrationAdapter
from modules.system.src.infrastructure_logging_monitor import LoggingMonitorAdapter
from modules.system.src.infrastructure_job_execution import Queue


class SystemContainer:
    """DI container for the system module.

    Wires config, logging, and job execution adapters
    into the SystemAgent orchestrator.
    """

    def __init__(self):
        # Infrastructure (ports)
        self._config_port = ConfigMigrationAdapter()
        self._logging_port = LoggingMonitorAdapter()
        self._job_port = Queue(name="system")

        # Agent orchestrator
        self._orchestrator = SystemAgent()
        self._orchestrator.wire(
            config_port=self._config_port,
            logging_port=self._logging_port,
            job_port=self._job_port,
        )

    @property
    def orchestrator(self):
        return self._orchestrator

    @property
    def config_port(self):
        return self._config_port

    @property
    def logging_port(self):
        return self._logging_port

    @property
    def job_port(self):
        return self._job_port
