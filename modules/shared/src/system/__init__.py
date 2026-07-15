"""
Module: shared.system

Purpose:
    Shared adapter-port contracts for the system module (monitoring / adapter layer).
"""

from .contract_system_adapter_port import (
    SystemAdapterPort,
    SystemMonitorPort,
    adapter_layer,
)

__all__ = [
    "SystemAdapterPort",
    "SystemMonitorPort",
    "adapter_layer",
]
