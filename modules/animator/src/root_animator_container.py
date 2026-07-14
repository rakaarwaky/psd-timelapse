"""Animator DI container — wires all animator module dependencies."""

from modules.animator.src.agent_animator_orchestrator import AnimatorAgent
from modules.animator.src.infrastructure_animator_manifest_reader import (
    AdapterAnimatorManifestReader,
)
from modules.animator.src.infrastructure_animator_manifest_writer import (
    AdapterAnimatorManifestWriter,
)
from modules.animator.src.capabilities_timeline_processor import TimelineProcessor
from modules.animator.src.capabilities_animation_path_builder import AnimationPathBuilder
from modules.animator.src.capabilities_brush_generator import BrushGenerator

class AnimatorContainer:
    """DI container for the animator module.

    Wires infrastructure adapters, capability functions, and agent orchestrator
    into a cohesive unit.
    """

    def __init__(
        self,
        manifest_reader: AdapterAnimatorManifestReader | None = None,
        manifest_writer: AdapterAnimatorManifestWriter | None = None,
    ):
        self._manifest_reader = manifest_reader or AdapterAnimatorManifestReader()
        self._manifest_writer = manifest_writer or AdapterAnimatorManifestWriter()

        self._capability_deps = {
            "create_animator": TimelineProcessor.create_animator,
            "create_animation_path": AnimationPathBuilder.create_animation_path,
            "create_brush_tool_for_layer": BrushGenerator.create_brush_tool_for_layer,
            "generate_reveal_mask": BrushGenerator.generate_reveal_mask,
            "calculate_timeline": TimelineProcessor.calculate_timeline,
        }

        self._orchestrator = AnimatorAgent()
        self._orchestrator.wire(
            infra=self,
            capability_deps=self._capability_deps,
        )

    @property
    def orchestrator(self):
        return self._orchestrator

    @property
    def manifest_reader(self) -> AdapterAnimatorManifestReader:
        return self._manifest_reader

    @property
    def manifest_writer(self) -> AdapterAnimatorManifestWriter:
        return self._manifest_writer

    @property
    def create_animator(self):
        return TimelineProcessor.create_animator

    @property
    def create_animation_path(self):
        return AnimationPathBuilder.create_animation_path

    @property
    def create_brush_tool_for_layer(self):
        return BrushGenerator.create_brush_tool_for_layer

    @property
    def generate_reveal_mask(self):
        return BrushGenerator.generate_reveal_mask

    @property
    def calculate_timeline(self):
        return TimelineProcessor.calculate_timeline
