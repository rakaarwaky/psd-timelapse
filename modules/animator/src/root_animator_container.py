"""
Purpose: DI container that wires all animator module dependencies together.
"""

from modules.animator.src.agent_animator_orchestrator import AnimatorAgent
from modules.animator.src.infrastructure_animator_manifest_reader import (
    AdapterAnimatorManifestReader,
)
from modules.animator.src.infrastructure_animator_manifest_writer import (
    AdapterAnimatorManifestWriter,
)
from modules.animator.src.capabilities_timeline_processor import TimelineProcessor
from modules.animator.src.capabilities_brush_generator import BrushGenerator
from modules.animator.src.capabilities_validation_checker import ValidationChecker
from modules.animator.src.capabilities_animation_path_builder import AnimationPathBuilder
from modules.animator.src.capabilities_camera_processor import CameraDirector
from modules.animator.src.capabilities_drag_processor import DragProcessor
from modules.animator.src.capabilities_position_resolver import PositionResolver
from modules.animator.src.capabilities_brush_animator import BrushAnimator


class AnimatorContainer:
    """DI container for the animator module.

    Wires infrastructure adapters and capability protocols
    into the AnimatorAgent pipeline manager.
    """

    def __init__(
        self,
        manifest_reader=None,
        manifest_writer=None,
        timeline_processor=None,
    ):
        # Infrastructure (ports)
        self._manifest_reader = manifest_reader or AdapterAnimatorManifestReader()
        self._manifest_writer = manifest_writer or AdapterAnimatorManifestWriter()

        # Capabilities (protocols) — stateless, injected as classes
        self._timeline_processor = timeline_processor or TimelineProcessor
        self._brush_generator = BrushGenerator
        self._validation_checker = ValidationChecker
        self._animation_path_builder = AnimationPathBuilder
        self._camera_director = CameraDirector
        self._drag_processor = DragProcessor
        self._position_resolver = PositionResolver
        self._brush_animator = BrushAnimator

        # Agent orchestrator
        self._orchestrator = AnimatorAgent()
        self._orchestrator.wire(
            manifest_reader=self._manifest_reader,
            manifest_writer=self._manifest_writer,
            timeline_processor=self._timeline_processor,
        )

    @property
    def orchestrator(self):
        return self._orchestrator

    @property
    def manifest_reader(self):
        return self._manifest_reader

    @property
    def manifest_writer(self):
        return self._manifest_writer

    @property
    def brush_generator(self):
        return self._brush_generator

    @property
    def validation_checker(self):
        return self._validation_checker

    @property
    def animation_path_builder(self):
        return self._animation_path_builder

    @property
    def camera_director(self):
        return self._camera_director

    @property
    def drag_processor(self):
        return self._drag_processor

    @property
    def position_resolver(self):
        return self._position_resolver

    @property
    def brush_animator(self):
        return self._brush_animator
