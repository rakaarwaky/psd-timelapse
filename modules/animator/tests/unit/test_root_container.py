"""Unit tests for AnimatorContainer."""

from modules.animator.src.root_animator_container import AnimatorContainer


def test_container_wires_all_dependencies():
    """Verify that all infrastructure dependencies are resolved/wired."""
    container = AnimatorContainer()

    # Check orchestrator and infrastructure
    assert container.orchestrator is not None
    assert container.manifest_reader is not None
    assert container.manifest_writer is not None


def test_orchestrator_has_wired_protocols():
    """Verify that orchestrator (AnimatorAgent) has wired protocols."""
    container = AnimatorContainer()
    orchestrator = container.orchestrator

    # Verify protocols are wired
    assert orchestrator._manifest_reader is not None
    assert orchestrator._manifest_writer is not None
    assert orchestrator._timeline_processor is not None
