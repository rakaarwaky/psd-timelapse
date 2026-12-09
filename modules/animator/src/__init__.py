"""
Module: modules/animator/src/__init__.py

Entry point for Animator - motion, timing, and interpolation logic.
Exports public API from capabilities, contracts, and infrastructure.
"""

from .agent_animator_orchestrator import AnimatorOrchestrator
from .capabilities_animator_runner import AnimatorCapability
from .capabilities_brush_path import BrushPathAnimator
from .capabilities_drag_path import DragPathAnimator
from .capabilities_manifest_writer import ManifestWriter
from .contract_animate_brush_protocol import IAnimateBrushProtocol
from .contract_animator_manifest_writer_protocol import IManifestWriterProtocol
from .contract_drag_path_protocol import IDragPathGeneratorProtocol
from .root_animator_container import AnimatorContainer
from .utility_animator_clip_warning import warn_clip_clamped
from .utility_animator_silk_easing import natural_arc
from .utility_animator_timeline import compute_reveal_frame_range
from .utility_motion_quality import motion_quality_issues

__all__ = [
    "AnimatorCapability",
    "AnimatorContainer",
    "AnimatorOrchestrator",
    "BrushPathAnimator",
    "DragPathAnimator",
    "IAnimateBrushProtocol",
    "IDragPathGeneratorProtocol",
    "IManifestWriterProtocol",
    "ManifestWriter",
    "compute_reveal_frame_range",
    "motion_quality_issues",
    "natural_arc",
    "warn_clip_clamped",
]
