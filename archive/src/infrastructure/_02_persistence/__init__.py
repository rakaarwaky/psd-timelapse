"""
Module: _05_orchestration/__init__.py

Tujuan:
    Entry point untuk orchestrator layer persistence.

Masalah:
    Inisialisasi layer persistence harus terisolasi dalam satu orchestrator.

Solusi:
    Eksport PersistenceOrchestrator.
"""

from .Persistence_Orchestrator import PersistenceOrchestrator

__all__ = ["PersistenceOrchestrator"]
