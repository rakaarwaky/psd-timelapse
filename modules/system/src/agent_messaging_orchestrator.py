"""
Module: messaging_orchestrator.py

Purpose:
    Orchestrator for the Messaging Layer (Event Bus, PubSub, Queue).

Problem:
    Coordination of messaging module initialization and shutdown must be centralized to maintain inter-component dependencies (such as Redis).

Solution:
    MessagingOrchestrator manages initial setup and resource release for the entire message exchange system in the infrastructure.
"""

from typing import Any, Dict

from modules.system.src.infrastructure_structured_logger import LogEvent
from modules.system.src.capabilities_render_job import logger
from modules.system.src.infrastructure_pubsub import pubsub
from src.infrastructure._04_messaging import default_queue, event_bus  # UNRESOLVED
from src.infrastructure.infrastructure_orchestrator import InfraOrchestrator  # UNRESOLVED


class MessagingOrchestrator(InfraOrchestrator):
    """
    Orchestrator for Messaging Layer.
    Handles Event Bus, PubSub, and Queues.
    """

    async def initialize(self) -> Dict[str, Any]:
        logger.info(
            "Initializing Messaging Layer...",
            extra={"event": LogEvent.SYSTEM_STARTUP},
        )

        messaging_healthy = True
        components: Dict[str, Any] = {
            "event_bus": event_bus,
            "pubsub": None,
            "queue": None,
        }

        # Initialize PubSub (depends on Redis)
        try:
            pubsub.initialize()
            components["pubsub"] = pubsub
        except Exception as e:
            messaging_healthy = False
            logger.warning(
                f"PubSub initialization failed (Redis may be down): {e}",
                extra={"event": LogEvent.SYSTEM_WARNING},
            )

        # Initialize Queue (depends on Redis)
        try:
            if hasattr(default_queue, "initialize"):
                default_queue.initialize()
            components["queue"] = default_queue
        except Exception as e:
            messaging_healthy = False
            logger.warning(
                f"Queue initialization failed (Redis may be down): {e}",
                extra={"event": LogEvent.SYSTEM_WARNING},
            )

        if not messaging_healthy:
            logger.warning(
                "Messaging layer partially degraded — some features may be unavailable",
                extra={"event": LogEvent.SYSTEM_WARNING},
            )

        components["messaging_healthy"] = messaging_healthy
        return components

    async def shutdown(self) -> None:
        logger.info(
            "Shutting down Messaging Layer...",
            extra={"event": LogEvent.SYSTEM_SHUTDOWN},
        )
        try:
            if hasattr(pubsub, "shutdown"):
                pubsub.shutdown()
            if hasattr(default_queue, "shutdown"):
                default_queue.shutdown()
        except Exception as e:
            logger.warning(
                f"Error during messaging shutdown: {e}",
                extra={"event": LogEvent.SYSTEM_WARNING},
            )
