"""
Module: system_orchestrator.py

Tujuan:
    Department list → Orchestrated department execution chain

Masalah:
    4 departments (analysis→planning→generation→execution) must run in sequence with data passing

Solusi:
    Orchestrator that chains department execution: analysis → planning → generation → execution → result
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from src.core._02_capabilities._05_system.system_protocol import (
    DEFAULT_BASE_PATH,
    DEFAULT_STORAGE_PATH,
    to_dto,
)

from .._05_manifest import manifest_service
from .._07_logic import system_validator
from .._08_events import event_publisher
from .._08_events.event_publisher import EventType
from ..system_protocol import SystemState

# ============================================================
# Module-level State
# ============================================================

_storage_path: str = DEFAULT_STORAGE_PATH
_base_path: str = DEFAULT_BASE_PATH
_state = SystemState()

# ============================================================
# Lifecycle Management
# ============================================================


def configure(
    storage_path: Optional[str] = None, base_path: Optional[str] = None
) -> None:
    """Configure orchestrator settings."""
    global _storage_path, _base_path
    if storage_path:
        _storage_path = storage_path
    if base_path:
        _base_path = base_path


def initialize() -> bool:
    """
    Initialize the system.
    """
    if _state.is_initialized:
        return True

    # Run validation
    report = system_validator.validate_all()

    if not report.passed:
        _state.last_error = f"Validation failed: {report.failed_count} checks"
        _state.error_count = report.failed_count
        return False

    _state.is_initialized = True

    # Emit initialization event
    event_publisher.emit(
        EventType.SYSTEM_INFO,
        data={"message": "System initialized"},
        source="SystemOrchestrator",
    )

    return True


def shutdown() -> None:
    """
    Shutdown the system.
    """
    # Clear active project
    _state.active_project_id = None
    _state.is_running = False

    # Clear event subscriptions
    event_publisher.clear_all_subscriptions()

    # Reset state
    _state.is_initialized = False

    # Emit shutdown event
    event_publisher.emit(
        EventType.SYSTEM_INFO,
        data={"message": "System shutdown"},
        source="SystemOrchestrator",
    )


# ============================================================
# Project Management
# ============================================================


def start_project(project_id: str) -> bool:
    """
    Start a new render project.
    """
    if not _state.is_initialized:
        if not initialize():
            return False

    _state.active_project_id = project_id
    _state.is_running = True

    # Create project manifest
    manifest_service.create_manifest(project_id)

    # Emit event
    event_publisher.emit(
        EventType.RENDER_STARTED,
        data={"project_id": project_id},
        source="SystemOrchestrator",
        correlation_id=project_id,
    )

    return True


def end_project(success: bool = True) -> None:
    """
    End the current project.
    """
    project_id = _state.active_project_id

    if success:
        event_publisher.emit(
            EventType.RENDER_COMPLETED,
            data={"project_id": project_id},
            source="SystemOrchestrator",
            correlation_id=project_id,
        )
    else:
        event_publisher.emit(
            EventType.RENDER_FAILED,
            data={"project_id": project_id},
            source="SystemOrchestrator",
            correlation_id=project_id,
        )

    _state.active_project_id = None
    _state.is_running = False


# ============================================================
# Error Handling
# ============================================================


def report_error(error: str, details: Optional[Dict[str, Any]] = None) -> None:
    """
    Report a system error.
    """
    _state.error_count += 1
    _state.last_error = error

    event_publisher.emit(
        EventType.SYSTEM_ERROR,
        data={
            "error": error,
            "details": details or {},
            "total_errors": _state.error_count,
        },
        source="SystemOrchestrator",
    )


def report_warning(warning: str, details: Optional[Dict[str, Any]] = None) -> None:
    """
    Report a system warning.
    """
    _state.warning_count += 1

    event_publisher.emit(
        EventType.SYSTEM_WARNING,
        data={
            "warning": warning,
            "details": details or {},
            "total_warnings": _state.warning_count,
        },
        source="SystemOrchestrator",
    )


# ============================================================
# Status & Diagnostics
# ============================================================


def get_status() -> Dict[str, Any]:
    """
    Get system status.
    """
    return {
        "initialized": _state.is_initialized,
        "running": _state.is_running,
        "active_project": _state.active_project_id,
        "error_count": _state.error_count,
        "warning_count": _state.warning_count,
        "last_error": _state.last_error,
        "event_subscribers": event_publisher.get_subscriber_count(),
    }


def get_diagnostics() -> Dict[str, Any]:
    """
    Get full system diagnostics.
    """
    report = system_validator.validate_all()

    return {
        "status": get_status(),
        "validation": to_dto(report),
    }


def reset_counts() -> None:
    """Reset error and warning counts."""
    _state.error_count = 0
    _state.warning_count = 0
    _state.last_error = None


def get_state() -> SystemState:
    """Get current system state."""
    return _state
