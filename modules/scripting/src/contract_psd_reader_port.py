"""
PSD Reader Port — Outbound interface for PSD file operations.

Implemented by: infrastructure_psd_tools_adapter.py
Called by: agent_scripting_orchestrator.py
"""

from typing import Any, Dict, List, Protocol

from .taxonomy_scripting_vo import PsdFilePathVO


class PsdInputPort(Protocol):
    """Port for reading PSD files into the scripting domain."""

    def load_psd(self, file_path: PsdFilePathVO) -> List[Any]:
        """Load PSD layers from a file path."""
        ...

    def get_psd_info(self, file_path: PsdFilePathVO) -> Dict[str, Any]:
        """Get metadata about a PSD file without full parsing."""
        ...


class PsdReaderPort(Protocol):
    """Port for reading PSD file handles."""

    def open(self, path: PsdFilePathVO) -> Any:
        """Open a PSD file and return a handle."""
        ...

    def get_layers(self, handle: Any) -> List[Any]:
        """Extract layer info from a PSD handle."""
        ...

    def extract_layer_image(self, layer_handle: Any) -> Any:
        """Extract image data from a layer handle."""
        ...
