# PURPOSE: Agent-level protocol for scripting orchestrator

from abc import ABC, abstractmethod, abstractmethod


class ScriptingAgent(ABC):
    """
    Role: The Scripter
    Responsibility: Executes procedural logic, automation scripts, and
    action sequences. Transforms user intent into executable commands.
    """

    @abstractmethod
    def analyze_layers(self, layers: list[object], config: object) -> list[object]:
        """Analyze layers for animation potential."""
        ...

    @abstractmethod
    def plan_timeline(self, analysis: list[object], config: object) -> object:
        """Plan a sequence of animation actions."""
        ...

    @abstractmethod
    def generate_manifest(self, timeline: object, config: object) -> object:
        """Generate a render manifest from a timeline plan."""
        ...

    @abstractmethod
    def execute_gpu_render(self, manifest: object, config: object) -> object:
        """Execute the render sequence on GPU."""
        ...
