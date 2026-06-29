"""
Module: src/bootstrap/_00_foundation/__init__.py

Tujuan:
    Entry point untuk sub-modul _00_foundation.

Masalah:
    Akses terstruktur ke komponen internal bootstrap.

Solusi:
    Mengekspor fungsi dan kelas utama untuk proses inisialisasi aplikasi.
"""

from .app_orchestrator import (
    AppOrchestrator,
    PipelineResult,
    PipelineStepName,
    StepResult,
    app_orchestrator,
)
from .capability_wiring import CapabilityDependencies, create_capability_dependencies
from .infra_initializer import (
    InfrastructureContainer,
    initialize_infrastructure,
    shutdown_infrastructure,
)

__all__ = [
    # Orchestrator
    "AppOrchestrator",
    "app_orchestrator",
    # Pipeline
    "PipelineStepName",
    "StepResult",
    "PipelineResult",
    # Infrastructure
    "InfrastructureContainer",
    "initialize_infrastructure",
    "shutdown_infrastructure",
    # Capability Wiring
    "CapabilityDependencies",
    "create_capability_dependencies",
]
