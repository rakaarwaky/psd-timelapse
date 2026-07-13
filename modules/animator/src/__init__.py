"""
Module: modules/animator/src/__init__.py

Entry point for Animator - motion, timing, and interpolation logic.
Exports public API from capabilities, contracts, and infrastructure.
"""

from .agent_animator_orchestrator import AnimatorAgent, AnimatorAgentFactory

from .capabilities_animation_path_builder import AnimationPathBuilder

from .capabilities_brush_animator import BrushAnimator

from .capabilities_brush_generator import BrushGenerator

from .capabilities_camera_processor import CameraDirector

from .capabilities_drag_processor import DragProcessor

from .capabilities_position_resolver import PositionResolver

from .capabilities_timeline_processor import TimelineProcessor

from .capabilities_validation_checker import ValidationChecker

from .infrastructure_animator_manifest_reader import AdapterAnimatorManifestReader

from .infrastructure_animator_manifest_writer import AdapterAnimatorManifestWriter

__all__ = [
    "AnimatorAgent",
    "AnimatorAgentFactory",
    "AdapterAnimatorManifestReader",
    "AdapterAnimatorManifestWriter",
    "AnimationPathBuilder",
    "BrushAnimator",
    "BrushGenerator",
    "CameraDirector",
    "DragProcessor",
    "PositionResolver",
    "TimelineProcessor",
    "ValidationChecker",
]
