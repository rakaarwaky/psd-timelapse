"""
Module: src/bootstrap/_02_production/_00_wiring/Wiring_Health.py

Tujuan:
    Komponen pendukung bootstrap layer.

Masalah:
    Logika inisialisasi yang tersegmentasi.

Solusi:
    Mengimplementasikan bagian spesifik dari proses startup atau operasional aplikasi.
"""

import time
from typing import Any

from src.bootstrap._00_foundation.infra_initializer import InfrastructureContainer


class HealthWiring:
    """
    Health check and monitoring wiring.

    Monitors system health, collects metrics, and manages alerts.
    """

    def __init__(self, infra: InfrastructureContainer):
        """
        Initialize health check wiring.

        Args:
            infra: Initialized infrastructure container
        """
        self.infra = infra

        # Health Check Service
        self.health_check_service = self.infra.logger_port

        # Metrics Collection
        self.metrics_collector = None
        self.prometheus_metrics = None

        # Alert System
        self.alert_service = self.infra.services.get("notifier", None)

    def check_health(self) -> dict[str, Any]:
        """
        Perform comprehensive health check.

        Returns:
            Dict with health status of all components
        """
        health_status = {
            "status": "healthy",
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "components": {},
        }

        # Check database
        health_status["components"]["database"] = self._check_database()

        # Check redis
        health_status["components"]["cache"] = self._check_cache()

        # Check storage
        health_status["components"]["storage"] = self._check_storage()

        # Check services
        health_status["components"]["services"] = self._check_services()

        # Determine overall status
        for comp_name, comp_status in health_status["components"].items():
            if isinstance(comp_status, dict) and comp_status.get("status") != "up":
                health_status["status"] = "degraded"
                break

        return health_status

    def _check_database(self) -> dict[str, Any]:
        """Check database health via real connection test."""
        db_manager = self.infra.services.get("db_manager", None)
        if db_manager is None:
            return {"status": "down", "connection": False, "latency_ms": -1}

        try:
            start = time.monotonic()
            pool_status = db_manager.get_pool_status()
            latency = round((time.monotonic() - start) * 1000, 2)

            is_active = pool_status.get("status") == "active"
            return {
                "status": "up" if is_active else "degraded",
                "connection": is_active,
                "latency_ms": latency,
                "pool": pool_status,
            }
        except Exception as e:
            return {"status": "down", "connection": False, "error": str(e)}

    def _check_cache(self) -> dict[str, Any]:
        """Check Redis cache health via real PING."""
        redis_client = self.infra.services.get("redis", None)
        if redis_client is None:
            return {"status": "down", "connection": False}

        try:
            start = time.monotonic()
            pong = redis_client.ping() if hasattr(redis_client, "ping") else False
            latency = round((time.monotonic() - start) * 1000, 2)

            return {
                "status": "up" if pong else "down",
                "connection": bool(pong),
                "latency_ms": latency,
            }
        except Exception as e:
            return {"status": "down", "connection": False, "error": str(e)}

    def _check_storage(self) -> dict[str, Any]:
        """Check MinIO/S3 storage health via real bucket list."""
        storage = self.infra.services.get("storage", None)
        if storage is None:
            return {"status": "down", "connection": False}

        try:
            is_fallback = getattr(storage, "is_fallback", False)
            start = time.monotonic()

            if hasattr(storage, "list_buckets"):
                storage.list_buckets()
            elif hasattr(storage, "list_files"):
                storage.list_files()

            latency = round((time.monotonic() - start) * 1000, 2)

            return {
                "status": "up",
                "connection": True,
                "latency_ms": latency,
                "fallback_mode": is_fallback,
            }
        except Exception as e:
            return {"status": "down", "connection": False, "error": str(e)}

    def _check_services(self) -> dict[str, Any]:
        """Check all service health."""
        services_health = {}

        # GPU Renderer
        gpu = self.infra.services.get("gpu_renderer", None)
        services_health["gpu_renderer"] = {
            "status": "up" if gpu is not None else "absent",
            "device": type(gpu).__name__ if gpu else "None",
        }

        # Notification Service
        notifier = self.infra.services.get("notifier", None)
        services_health["notification"] = {
            "status": "up" if notifier is not None else "absent",
        }

        return services_health


__all__ = [
    "HealthWiring",
]
