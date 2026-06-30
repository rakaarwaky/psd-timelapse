"""
Tujuan: Menyediakan helper metadata pre-production pada capability scripting.
Masalah: Helper versi/deskripsi/factory timeline berada di taxonomy sebagai runtime utility.
Solusi: Memindahkan helper pre-production ke capability scripting agar logic operasi tidak hidup di taxonomy.
"""

from __future__ import annotations

from datetime import timedelta

from src.core._01_taxonomy._01_value_objects._06_narrative.pre_production import (
    Timeline,
)


def get_module_version() -> str:
    """Return current version for scripting pre-production module."""
    return "1.0.0-AES"


def describe_pre_production() -> str:
    """Return summary of pre-production capabilities."""
    return (
        "Pre-Production Module: Handles timeline management, "
        "layer transitions, and production planning. "
        "Enforces temporal integrity and resource budgeting."
    )


def create_empty_timeline() -> Timeline:
    """Factory helper for a clean timeline start."""
    return Timeline(duration=timedelta(0), frames_per_second=30.0, layer_transitions={})


__all__ = [
    "create_empty_timeline",
    "describe_pre_production",
    "get_module_version",
]
