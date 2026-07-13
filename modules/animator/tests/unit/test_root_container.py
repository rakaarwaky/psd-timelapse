"""Unit tests for AnimatorContainer."""

from modules.animator.src.root_animator_container import AnimatorContainer


def test_container_wires_all_dependencies():
    """Verify that all infrastructure and capability dependencies are resolved/wired."""
    container = AnimatorContainer()

    # Check orchestrator and infrastructure
    assert container.orchestrator is not None
    assert container.manifest_reader is not None
    assert container.manifest_writer is not None

    # Check capability bindings
    assert container.create_animator is not None
    assert container.create_animation_path is not None
    assert container.create_brush_tool_for_layer is not None
    assert container.generate_reveal_mask is not None
    assert container.calculate_timeline is not None


def test_orchestrator_has_wired_capabilities():
    """Verify that orchestrator (AnimatorAgent) has wired capability_deps."""
    container = AnimatorContainer()
    orchestrator = container.orchestrator

    # Verify that capabilities called on the orchestrator delegation work or map
    assert hasattr(orchestrator, "capability_deps")
    assert orchestrator.capability_deps is not None
    assert orchestrator.capability_deps["create_animator"] == container.create_animator
    assert orchestrator.capability_deps["create_animation_path"] == container.create_animation_path
    assert orchestrator.capability_deps["create_brush_tool_for_layer"] == container.create_brush_tool_for_layer
    assert orchestrator.capability_deps["generate_reveal_mask"] == container.generate_reveal_mask
    assert orchestrator.capability_deps["calculate_timeline"] == container.calculate_timeline
