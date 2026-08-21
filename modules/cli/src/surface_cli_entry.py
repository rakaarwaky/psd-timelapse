"""Reachable CLI surface entry for the application root."""

from .surface_cli_animator_command import AnimatorCommand
from .surface_cli_scripting_command import ScriptingCommand
from .surface_cli_system_command import SystemCommand


def cli_surface_types() -> tuple[
    type[AnimatorCommand], type[ScriptingCommand], type[SystemCommand]
]:
    """Return the registered smart surface types for root composition."""
    return AnimatorCommand, ScriptingCommand, SystemCommand


__all__ = [
    "AnimatorCommand",
    "ScriptingCommand",
    "SystemCommand",
    "cli_surface_types",
]
