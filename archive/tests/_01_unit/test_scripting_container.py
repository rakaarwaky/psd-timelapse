from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.scripting.src.surface_scripting_command import ScriptingCommand


def test_container_provides_command_and_orchestrator():
    container = ScriptingContainer()
    assert container.command is not None
    assert container.orchestrator is not None


def test_command_run_parse_returns_dict_with_success_key():
    container = ScriptingContainer()
    result = container.command.run_parse("tests/test.psd")
    assert "success" in result


def test_container_wires_all_capabilities_and_validation():
    """AES503/AES504: every capability and the module validator are reachable."""
    container = ScriptingContainer()
    for cap in (
        "classify_layer",
        "analyze_layer",
        "plan_narrative",
        "create_timeline",
        "save_manifest",
        "validate_module",
        "orchestrator",
    ):
        assert getattr(container, cap) is not None, f"{cap} is not wired"


def test_init_exports_are_importable():
    """AES203/AES506: every name in __all__ must resolve to a real object."""
    import modules.scripting.src as scripting_pkg

    assert len(scripting_pkg.__all__) > 0
    for name in scripting_pkg.__all__:
        assert hasattr(scripting_pkg, name), f"{name} exported but undefined"
