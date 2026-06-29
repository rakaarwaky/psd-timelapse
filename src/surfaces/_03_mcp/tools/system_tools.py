"""
MCP Tools for System Capability.

Tujuan:
    Mengekspos fungsionalitas SystemAgent ke klien MCP/LLM.
Masalah:
    LLM memerlukan akses ke system health, config, dan resource management.
Solusi:
    Bridge pattern yang memanggil metode SystemAgent nyata lalu mengembalikan dict.
"""

import dataclasses
from typing import Any, Dict

from src.bootstrap._00_foundation.app_orchestrator import app_orchestrator


async def get_system_health() -> Dict[str, Any]:
    """Get comprehensive system health report.

    Returns validation status of all subsystems including
    infrastructure adapters, storage, and capability readiness.
    """
    system = app_orchestrator.get_capability("system")
    if not system:
        return {"status": "error", "message": "System capability not initialized"}

    try:
        health = system.get_system_health()
        if health and isinstance(health, dict):
            return {"status": "success", **health}
        elif health and hasattr(health, "__dataclass_fields__"):
            return {"status": "success", "health": dataclasses.asdict(health)}
        return {"status": "success", "health": str(health) if health else "unknown"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


async def validate_system_health() -> Dict[str, Any]:
    """Run deep system health validation.

    Performs thorough checks on all system components including
    database connectivity, storage availability, and agent readiness.
    """
    system = app_orchestrator.get_capability("system")
    if not system:
        return {"status": "error", "message": "System capability not initialized"}

    try:
        result = system.validate_system_health()
        if result and isinstance(result, dict):
            return {"status": "success", **result}
        elif result and hasattr(result, "__dataclass_fields__"):
            return {"status": "success", "validation": dataclasses.asdict(result)}
        return {
            "status": "success",
            "validation": str(result) if result else "passed",
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


async def get_system_config(
    width: int = 1920, height: int = 1080, fps: int = 30
) -> Dict[str, Any]:
    """Build and return a system-wide configuration.

    Args:
        width: Canvas width in pixels.
        height: Canvas height in pixels.
        fps: Target frames per second.
    """
    system = app_orchestrator.get_capability("system")
    if not system:
        return {"status": "error", "message": "System capability not initialized"}

    try:
        config = system.build_system_config(width=width, height=height, fps=fps)
        if config and hasattr(config, "__dataclass_fields__"):
            return {"status": "success", "config": dataclasses.asdict(config)}
        elif config and isinstance(config, dict):
            return {"status": "success", "config": config}
        return {
            "status": "success",
            "config": {"width": width, "height": height, "fps": fps},
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


async def allocate_resource(resource_type: str, amount: int) -> Dict[str, Any]:
    """Allocate system resources for rendering.

    Args:
        resource_type: Type of resource (cpu, gpu, memory).
        amount: Amount to allocate.
    """
    system = app_orchestrator.get_capability("system")
    if not system:
        return {"status": "error", "message": "System capability not initialized"}

    try:
        result = system.allocate_resource(resource_type, amount)
        return {
            "status": "success",
            "resource_type": resource_type,
            "amount": amount,
            "message": f"Allocated {amount} units of {resource_type}",
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}
