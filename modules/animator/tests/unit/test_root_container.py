"""Unit tests for AnimatorContainer."""

import unittest

from modules.animator.src.root_animator_container import AnimatorContainer


class TestAnimatorContainer(unittest.TestCase):
    """Verify animator dependency wiring."""

    def test_container_wires_all_dependencies(self) -> None:
        """Verify that all infrastructure dependencies are resolved/wired."""
        container = AnimatorContainer()

        self.assertIsNotNone(container.orchestrator)
        self.assertIsNotNone(container.manifest_reader)
        self.assertIsNotNone(container.manifest_writer)

    def test_orchestrator_has_wired_protocols(self) -> None:
        """Verify that the animator orchestrator has wired protocols."""
        container = AnimatorContainer()
        orchestrator = container.orchestrator

        self.assertIsNotNone(orchestrator._manifest_reader)
        self.assertIsNotNone(orchestrator._manifest_writer)
        self.assertIsNotNone(orchestrator._timeline_processor)
