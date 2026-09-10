"""
Module: modules/animator/src/__init__.py

Entry point for Animator - motion, timing, and interpolation logic.
Exports public API from capabilities, contracts, and infrastructure.
"""

from .agent_animator_orchestrator import AnimatorOrchestrator
from .capabilities_brush_path import BrushPathAnimator
from .capabilities_drag_path import DragPathAnimator
from .capabilities_manifest_writer import ManifestWriter

__all__ = [
    "AnimatorOrchestrator",
    "BrushPathAnimator",
    "DragPathAnimator",
    "ManifestWriter",
]
