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
