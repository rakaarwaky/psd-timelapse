"""
Module: infrastructure/__init__.py

Purpose:
    Root of the application infrastructure module.

Problem:
    Provides defined infrastructure structure guidelines (Platform, Persistence, External, Messaging, Filesystem, Scheduling).

Solution:
    Global export for infrastructure orchestration protocol as the main foundation for technical module development.
"""

from .infrastructure_orchestrator import InfraOrchestrator

__all__ = ["InfraOrchestrator"]
