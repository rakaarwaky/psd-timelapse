"""
Module: modules/animator/src/__init__.py

Entry point for Animator - motion, timing, and interpolation logic.
Exports public API from capabilities, contracts, and infrastructure.
"""

from .agent_animator_orchestrator import AnimatorOrchestrator
from .capabilities_brush_path import BrushPathAnimator
from .capabilities_drag_path import DragPathAnimator
from .capabilities_manifest_writer import ManifestWriter
from .contract_animator_manifest_writer_protocol import IManifestWriterProtocol
from .root_animator_container import AnimatorContainer
from .utility_animator_clip_warning import warn_clip_clamped
from .utility_animator_easing import natural_arc
from .utility_animator_timeline import compute_reveal_frame_range

__all__ = [
    "AnimatorContainer",
    "AnimatorOrchestrator",
    "BrushPathAnimator",
    "DragPathAnimator",
    "IManifestWriterProtocol",
    "ManifestWriter",
    "compute_reveal_frame_range",
    "natural_arc",
    "warn_clip_clamped",
]
