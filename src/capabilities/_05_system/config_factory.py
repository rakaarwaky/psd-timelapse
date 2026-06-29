"""
Module: config_factory.py

Tujuan:
    Environment + defaults → Resolved system configuration

Masalah:
    System config comes from multiple sources (env vars, files, defaults) that need merging

Solusi:
    Factory that creates SystemConfig by merging environment, file, and default configuration sources
    Delegates resolution logic to Taxonomy SystemConfigResolver.
"""

from typing import Any, Dict


def create_system_config(data: Dict[str, Any]) -> Any:
    """
    Create system configuration by resolving provided data.

    Delegates resolution logic to Taxonomy SystemConfigResolver.
    """

    from src.core._02_capabilities._05_system.system_protocol import (
        SystemConfigResolver,
    )

    return SystemConfigResolver.resolve_config(data)
