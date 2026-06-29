"""
Module: port_registry.py

Tujuan:
    Port definitions → Centralized port registry with readiness checking

Masalah:
    System has 17+ ports that must be wired, validated for readiness, and fallback to defaults (NullNotifier)

Solusi:
    Typed port registration with required/optional distinction, readiness validation, NullNotifier fallback, and ExternalAdapters integration
"""

from __future__ import annotations

from types import MethodType, SimpleNamespace
from typing import Any, Dict, List, Optional

from src.core._02_capabilities._05_system.null_notifier import NullNotifier
from src.core._02_capabilities._05_system.system_protocol import (
    PORT_TYPE_REGISTRY,
    get_system_port_definitions,
)

from .._10_services.time_service import get_time_port
from ..system_protocol import (
    AssetManager,
    ExternalAdapters,
    PortStatus,
    RegistryReport,
    TimePort,
)

# Internal mapping for type checking (if needed by registry logic)
# Moved to taxonomy to keep capability layer data-free.
_PORT_TYPES = PORT_TYPE_REGISTRY


def _PortRegistry____init__(self, adapters: Optional[ExternalAdapters] = None):
    self._ports: Dict[str, Any] = {}
    self._adapters = adapters or ExternalAdapters()
    self._notifier = NullNotifier()
    self._asset_manager = AssetManager()


def _PortRegistry__register(self, name: str, port: Any) -> None:
    """Register a port implementation."""
    self._ports[name] = port


def _PortRegistry__get(self, name: str) -> Optional[Any]:
    """Get a registered port by name."""
    return self._ports.get(name)


def _PortRegistry__check_readiness(self) -> RegistryReport:
    """
    Check readiness of all defined ports.

    For each port definition, tries to retrieve from registry
    or instantiate. Reports which are available and whether
    all required ports are ready.

    Returns:
        RegistryReport with full status.
    """
    statuses: List[PortStatus] = []
    all_required_ok = True
    for name, required in get_system_port_definitions():
        port = self._ports.get(name)
        if port is not None:
            statuses.append(
                PortStatus(name=name, is_available=True, is_required=required)
            )
        elif not required:
            statuses.append(
                PortStatus(
                    name=name,
                    is_available=False,
                    is_required=False,
                    error="Not configured (optional)",
                )
            )
        else:
            all_required_ok = False
            statuses.append(
                PortStatus(
                    name=name,
                    is_available=False,
                    is_required=True,
                    error="Required port not registered!",
                )
            )
    available_count = sum((1 for s in statuses if s.is_available))
    return RegistryReport(
        ports=statuses,
        all_required_ready=all_required_ok,
        total_available=available_count,
        total_ports=len(statuses),
    )


def _PortRegistry__get_notifier(self) -> NullNotifier:
    """Get the notification port, defaulting to NullNotifier."""
    return self._ports.get("notification", self._notifier)


def _PortRegistry__get_asset_manager(self) -> AssetManager:
    """Get the asset manager."""
    return self._asset_manager


def PortRegistry(*args, **kwargs):
    """Factory compatibility wrapper replacing class `PortRegistry`."""
    _obj = SimpleNamespace(_capability_name="PortRegistry")
    setattr(_obj, "register", MethodType(_PortRegistry__register, _obj))
    setattr(_obj, "get", MethodType(_PortRegistry__get, _obj))
    setattr(_obj, "check_readiness", MethodType(_PortRegistry__check_readiness, _obj))
    setattr(_obj, "get_notifier", MethodType(_PortRegistry__get_notifier, _obj))
    setattr(
        _obj, "get_asset_manager", MethodType(_PortRegistry__get_asset_manager, _obj)
    )
    _PortRegistry____init__(_obj, *args, **kwargs)
    return _obj


def create_default_registry() -> PortRegistry:
    """
    Create a port registry with sensible defaults for development.
    """
    registry = PortRegistry()

    # Wire defaults for optional ports
    from src.core._02_capabilities._05_system._10_services.notification_service import (
        get_notification_port,
    )

    registry.register("notification", get_notification_port())
    time_port: TimePort = get_time_port()
    registry.register("time", time_port)

    return registry
