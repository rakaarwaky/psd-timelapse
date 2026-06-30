"""
Module: Worker_Service.py

Purpose:
    Worker process manager for executing Delayed Tasks.

Problem:
    Task queue in Redis requires an active worker process that continuously retrieves and runs the tasks.

Solution:
    WorkerService manages RQ worker lifecycle within the application environment.
"""

from typing import List, Optional

from redis import Redis
from rq import Queue, Worker

from src.infrastructure._01_platform._01_config import config
from src.infrastructure._01_platform._02_observability.Logger_Structured import (
    Logger_Structured,
)


class WorkerService:
    """Service to manage RQ workers"""

    def __init__(
        self,
        redis_client: Optional[Redis] = None,
        queues: Optional[List[str]] = None,
        worker_name: Optional[str] = None,
    ):
        # Initialize config
        self.config = config

        # Initialize Redis client if not provided
        if redis_client is None:
            from redis import Redis as RedisClient

            redis_client = RedisClient(
                host=self.config.get("REDIS_HOST"),
                port=self.config.get("REDIS_PORT"),
                db=self.config.get("REDIS_DB"),
                password=self.config.get("REDIS_PASSWORD"),
                decode_responses=True,
            )

        self.redis = redis_client
        self.queues = queues or ["default"]
        self.worker_name = worker_name
        self.worker: Optional[Worker] = None
        self.logger = Logger_Structured(__name__)

    def start(self, with_scheduler: bool = False):
        """Start the worker"""
        try:
            self.logger.info(
                "Starting RQ worker",
                extra={
                    "queues": self.queues,
                    "worker_name": self.worker_name,
                    "with_scheduler": with_scheduler,
                    "redis_host": self.redis.connection_pool.connection_kwargs.get(
                        "host"
                    ),
                    "redis_port": self.redis.connection_pool.connection_kwargs.get(
                        "port"
                    ),
                },
            )

            # Import tasks to ensure they're registered

            # Create queues
            queues = [
                Queue(queue_name, connection=self.redis) for queue_name in self.queues
            ]

            # Create worker
            self.worker = Worker(
                queues=queues, name=self.worker_name, connection=self.redis
            )

            # Start worker
            if with_scheduler:
                self.worker.work(with_scheduler=True)
            else:
                self.worker.work()

        except KeyboardInterrupt:
            self.logger.info("Worker stopped by user interrupt")
        except Exception as e:
            self.logger.error(
                "Worker failed to start",
                extra={"error": str(e), "error_type": type(e).__name__},
                exc_info=True,
            )
            raise

    def stop(self):
        """Stop the worker gracefully"""
        if self.worker:
            self.logger.info("Stopping worker", extra={"worker_name": self.worker.name})
            self.worker.shutdown()
            self.logger.info("Worker stopped")

    def get_worker_info(self) -> dict:
        """Get worker information"""
        if not self.worker:
            return {"status": "not_started"}

        return {
            "name": self.worker.name,
            "queues": [queue.name for queue in self.worker.queues],
            "state": self.worker.get_state(),
            "birth_date": self.worker.birth_date.isoformat()
            if self.worker.birth_date
            else None,
            "successful_job_count": self.worker.successful_job_count,
            "failed_job_count": self.worker.failed_job_count,
        }
