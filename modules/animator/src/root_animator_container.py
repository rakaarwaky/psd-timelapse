"""Animator DI container — wires all animator module dependencies."""

from typing import Any, Dict, Optional

from modules.animator.src.agent_animator_orchestrator import AnimatorAgent
from modules.animator.src.infrastructure_animator_manifest_reader import (
    AdapterAnimatorManifestReader,
)
from modules.animator.src.infrastructure_animator_manifest_writer import (
    AdapterAnimatorManifestWriter,
)
from modules.animator.src.capabilities_timeline_processor import (
    AnimatorFactory,
    TimelineCalculator,
)
from modules.animator.src.capabilities_animation_path_builder import (
    AnimationPathCreator,
)
from modules.animator.src.capabilities_brush_generator import (
    BrushToolCreator,
    RevealMaskGenerator,
)


class AnimatorContainer:
    """DI container for the animator module.

    Wires infrastructure adapters, capability functions, and agent orchestrator
    into a cohesive unit.
    """

    def __init__(
        self,
        manifest_reader: Optional[AdapterAnimatorManifestReader] = None,
        manifest_writer: Optional[AdapterAnimatorManifestWriter] = None,
    ):
        # Infrastructure
        self._manifest_reader = manifest_reader or AdapterAnimatorManifestReader()
        self._manifest_writer = manifest_writer or AdapterAnimatorManifestWriter()

        # Capabilities
        self._create_animator = AnimatorFactory.create_animator
        self._create_animation_path = AnimationPathCreator.create_animation_path
        self._create_brush_tool_for_layer = BrushToolCreator.create_brush_tool_for_layer
        self._generate_reveal_mask = RevealMaskGenerator.generate_reveal_mask
        self._calculate_timeline = TimelineCalculator.calculate_timeline

        # Prepare capability dependencies dictionary for the orchestrator
        self._capability_deps = {
            "create_animator": self._create_animator,
            "create_animation_path": self._create_animation_path,
            "create_brush_tool_for_layer": self._create_brush_tool_for_layer,
            "generate_reveal_mask": self._generate_reveal_mask,
            "calculate_timeline": self._calculate_timeline,
        }

        # Agent Orchestrator
        self._orchestrator = AnimatorAgent()
        self._orchestrator.wire(
            infra=self,
            capability_deps=self._capability_deps,
        )

    @property
    def orchestrator(self) -> Any:
        return self._orchestrator

    @property
    def manifest_reader(self) -> AdapterAnimatorManifestReader:
        return self._manifest_reader

    @property
    def manifest_writer(self) -> AdapterAnimatorManifestWriter:
        return self._manifest_writer

    @property
    def create_animator(self):
        return self._create_animator

    @property
    def create_animation_path(self):
        return self._create_animation_path

    @property
    def create_brush_tool_for_layer(self):
        return self._create_brush_tool_for_layer

    @property
    def generate_reveal_mask(self):
        return self._generate_reveal_mask

    @property
    def calculate_timeline(self):
        return self._calculate_timeline
