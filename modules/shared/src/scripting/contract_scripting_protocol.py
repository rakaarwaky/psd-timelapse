# PURPOSE: Agent-level protocol for scripting orchestrator

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import LayerCollectionVO
from .taxonomy_scripting_timeline_vo import TimelineEntity
from .taxonomy_scripting_manifest_vo import CompositorManifest
from .taxonomy_scripting_validation_vo import ScriptDirectorConfig


class ScriptingAgent(ABC):
    """
    Role: The Scripter
    Responsibility: Executes procedural logic, automation scripts, and
    action sequences. Transforms user intent into executable commands.
    """

    @abstractmethod
    def analyze_layers(self, layers: LayerCollectionVO, config: ScriptDirectorConfig) -> LayerCollectionVO:
        """Analyze layers for animation potential."""
        ...

    @abstractmethod
    def plan_timeline(self, analysis: LayerCollectionVO, config: ScriptDirectorConfig) -> TimelineEntity:
        """Plan a sequence of animation actions."""
        ...

    @abstractmethod
    def generate_manifest(self, timeline: TimelineEntity, config: ScriptDirectorConfig) -> CompositorManifest:
        """Generate a render manifest from a timeline plan."""
        ...

    @abstractmethod
    def execute_gpu_render(self, manifest: CompositorManifest, config: ScriptDirectorConfig) -> object:
        """Execute the render sequence on GPU."""
        ...
