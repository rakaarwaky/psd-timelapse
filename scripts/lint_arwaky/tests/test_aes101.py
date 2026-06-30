"""Tests for AES101 naming convention and AES102 suffix rules."""
import pytest

from lint_arwaky.rules.aes101_naming import check_aes101
from lint_arwaky.rules.aes102_suffix import check_aes102


@pytest.mark.parametrize(
    "filename,expected_count",
    [
        ("taxonomy_user_vo.py", 0),
        ("contract_user_port.py", 0),
        ("capabilities_user_checker.py", 0),
        ("infrastructure_db_adapter.py", 0),
        ("agent_rendering_orchestrator.py", 0),
        ("surface_cli_command.py", 0),
        ("__init__.py", 0),
        ("main.rs", 0),
        ("lib.rs", 0),
        ("mod.rs", 0),
        ("root_cli_main_entry.py", 0),
        ("index.ts", 0),
        ("index.js", 0),
        ("Taxonomy_user_vo.py", 1),
        ("taxonomy-uservo.py", 1),
        ("taxonomy.py", 1),
        ("a_b.py", 0),
        ("invalid.py", 1),
    ],
)
def test_aes101_naming(filename, expected_count):
    violations = check_aes101(filename)
    assert len(violations) == expected_count


@pytest.mark.parametrize(
    "filename,layer,expected_count",
    [
        ("root_cli_main_entry.py", "root", 0),
        ("root_cli_main_foo.py", "root", 1),
        ("taxonomy_user_vo.py", "taxonomy", 0),
        ("taxonomy_user_helper.py", "taxonomy", 0),
        ("taxonomy_user_model.py", "taxonomy", 1),
        ("contract_user_port.py", "contract", 0),
        ("contract_user_protocol.py", "contract", 0),
        ("contract_user_service.py", "contract", 1),
        ("capabilities_user_checker.py", "capabilities", 0),
        ("capabilities_user_analyzer.py", "capabilities", 0),
        ("capabilities_user_vo.py", "capabilities", 1),
        ("infrastructure_db_adapter.py", "infrastructure", 0),
        ("infrastructure_user_provider.py", "infrastructure", 0),
        ("infrastructure_user_vo.py", "infrastructure", 1),
        ("agent_render_orchestrator.py", "agent", 0),
        ("agent_render_runner.py", "agent", 1),
        ("surface_cli_command.py", "surfaces", 0),
        ("surface_cli_controller.py", "surfaces", 0),
        ("surface_cli_view.py", "surfaces", 0),
        ("surface_cli_service.py", "surfaces", 1),
    ],
)
def test_aes102_suffix(filename, layer, expected_count):
    violations = check_aes102(filename, layer)
    assert len(violations) == expected_count
