"""Composition root for the local PSD Timelapse API surface."""

from modules.api.src.surface_api_controller import ApiController
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.system.src.root_system_container import SystemContainer


class ApiContainer:
    """Wire the FastAPI surface onto the local System controller."""

    def __init__(self, config_path: FilePath | None = None) -> None:
        self._system = SystemContainer(config_path=config_path)
        self._controller = ApiController(self._system.orchestrator)

    @property
    def app(self):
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


def build_api_feature(config_path: FilePath | None = None) -> dict[str, object]:
    """Build the API feature graph for an application entrypoint."""
    container = ApiContainer(config_path=config_path)
    return {
        "api_app": container.app,
        "api_controller": container.controller,
        "container": container,
    }


__all__ = ["ApiContainer", "build_api_feature"]
