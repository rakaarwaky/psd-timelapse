"""Typed local CLI surface exports."""

from .surface_cli_entry import cli_surface_types

AnimatorCommand, ScriptingCommand, SystemCommand = cli_surface_types()

__all__ = ["AnimatorCommand", "ScriptingCommand", "SystemCommand"]
