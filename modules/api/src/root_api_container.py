"""Composition root for the local PSD Timelapse API surface."""

from fastapi import FastAPI

from modules.api.src.surface_api_controller import ApiController
from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.system.src.root_system_container import SystemContainer


class ApiContainer:
    """Wire the FastAPI surface onto the local System and Scripting aggregates."""

    def __init__(self, config_path: FilePath | None = None) -> None:
        self._system = SystemContainer(config_path=config_path)
        self._scripting = ScriptingContainer()
        self._controller = ApiController(
            orchestrator=self._system.orchestrator,
            scripting=self._scripting.orchestrator,
        )

    @property
    def app(self) -> FastAPI:
        """Return the FastAPI application."""
        return self._controller.app

    @property
    def controller(self) -> ApiController:
        """Return the API controller surface."""
        return self._controller

    @property
    def system(self) -> SystemContainer:
        """Return the wired System controller container."""
        return self._system

    @property
    def scripting(self) -> ScriptingContainer:
        """Return the wired Scripting container that backs input inspection."""
        return self._scripting


def build_api_feature(config_path: FilePath | None = None) -> dict[str, object]:
    """Build the API feature graph for an application entrypoint."""
    container = ApiContainer(config_path=config_path)
    return {
        "api_app": container.app,
        "api_controller": container.controller,
        "container": container,
    }


__all__ = ["ApiContainer", "build_api_feature"]
