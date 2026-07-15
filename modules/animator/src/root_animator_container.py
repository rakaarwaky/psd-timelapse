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
        self._manifest_reader = manifest_reader or AdapterAnimatorManifestReader()
        self._manifest_writer = manifest_writer or AdapterAnimatorManifestWriter()
        self._timeline_processor = timeline_processor or TimelineProcessor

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
