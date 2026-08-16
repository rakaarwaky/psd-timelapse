"""
Purpose: DI container that wires all system module dependencies together.
"""

from collections.abc import Callable

from redis import Redis

from modules.shared.src.common.taxonomy_config_vo import config
from modules.shared.src.system.contract_system_aggregate import SystemAggregate
from modules.system.src import agent_system_orchestrator
from modules.system.src.capabilities_distributed_lock import LockManager
from modules.system.src.capabilities_job_queue import Queue
from modules.system.src.capabilities_logging_monitor import LoggingMonitorAdapter
from modules.system.src.capabilities_queue_worker import QueueWorker
from modules.system.src.capabilities_scheduler_service import SchedulerService
from modules.system.src.capabilities_system_config import ConfigMigrationAdapter


def build_system_orchestrator(
    config_port: ConfigMigrationAdapter,
    logging_port: LoggingMonitorAdapter,
    job_port: Queue,
) -> agent_system_orchestrator.SystemOrchestrator:
    """Build the system orchestrator with its active ports injected."""
    orchestrator = agent_system_orchestrator.SystemOrchestrator(
        config_port=config_port,
        logging_port=logging_port,
        job_port=job_port,
    )
    if not isinstance(orchestrator, SystemAggregate):
        raise TypeError("SystemOrchestrator must implement SystemAggregate")
    return orchestrator


def build_system_feature() -> dict[str, object]:
    """Build the system feature graph and expose its orchestrator."""
    container = SystemContainer()
    return {
        "config": container.config_port,
        "logging": container.logging_port,
        "queue": container.job_port,
        "system_orchestrator": container.orchestrator,
    }


class SystemContainer:
    """DI container for the system module.

    Wires configuration, logging, queue, lock, worker, and scheduler
    capabilities into the system agent and exposes them for application startup
    code to control explicitly.
    """

    def __init__(
        self,
        redis_client: Redis | None = None,
        job_processor: Callable[[object], object] | None = None,
    ) -> None:
        self._config_port = ConfigMigrationAdapter()
        self._logging_port = LoggingMonitorAdapter()
        self._job_port = Queue(name="system")

        self._redis = redis_client or self._create_redis_client()
        self._lock_manager = LockManager(self._redis)
        self._worker = QueueWorker(
            queue=self._job_port,
            processor=job_processor or self._default_job_processor,
            worker_name="system",
        )
        self._scheduler = SchedulerService(
            redis_client=self._redis,
            lock_manager=self._lock_manager,
        )

        self._orchestrator = build_system_orchestrator(
            self._config_port,
            self._logging_port,
            self._job_port,
        )

    @staticmethod
    def _create_redis_client() -> Redis:
        password = config.REDIS_PASSWORD
        password_value = (
            password.get_secret_value() if password is not None else None
        )
        return Redis(
            host=config.REDIS_HOST,
            port=config.REDIS_PORT,
            db=config.REDIS_DB,
            password=password_value,
            decode_responses=True,
        )

    @staticmethod
    def _default_job_processor(payload: object) -> object:
        """Default processor preserves payloads until application code injects one."""
        return payload

    @property
    def orchestrator(self) -> agent_system_orchestrator.SystemOrchestrator:
        return self._orchestrator

    @property
    def config_port(self) -> ConfigMigrationAdapter:
        return self._config_port

    @property
    def logging_port(self) -> LoggingMonitorAdapter:
        return self._logging_port

    @property
    def job_port(self) -> Queue:
        return self._job_port

    @property
    def redis(self) -> Redis:
        return self._redis

    @property
    def lock_manager(self) -> LockManager:
        return self._lock_manager

    @property
    def worker(self) -> QueueWorker:
        return self._worker

    @property
    def scheduler(self) -> SchedulerService:
        return self._scheduler
