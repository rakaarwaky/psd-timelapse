"""Scripting port contract — inbound/outbound interfaces for PSD operations."""

from typing import Any, Dict, List, Protocol

from .taxonomy_scripting_vo import PsdFilePathVO, ManifestPathVO


class PsdInputPort(Protocol):
    """Inbound port for reading PSD files into the scripting domain."""

    def load_psd(self, file_path: PsdFilePathVO) -> Any:
        """Load PSD layers from a file path. Returns list of layer info objects."""
        ...

    def get_psd_info(self, file_path: PsdFilePathVO) -> Dict[str, Any]:
        """Get metadata about a PSD file without full parsing."""
        ...


class PsdReaderPort(Protocol):
    """Inbound port for reading PSD file handles."""

    def open(self, path: PsdFilePathVO) -> Any:
        """Open a PSD file and return a handle."""
        ...

    def get_layers(self, handle: Any) -> List[Any]:
        """Extract layer info from a PSD handle."""
        ...

    def extract_layer_image(self, layer_handle: Any) -> Any:
        """Extract image data from a layer handle."""
        ...


class ManifestWriterPort(Protocol):
    """Outbound port for writing render manifests."""

    def save_manifest(self, manifest: Any, output_path: ManifestPathVO) -> ManifestPathVO:
        """Save a manifest to disk. Returns the saved file path."""
        ...


class GpuRenderPort(Protocol):
    """Outbound port for GPU rendering operations."""

    def setup_viewport(self, config: Any) -> Any:
        """Set up the rendering viewport."""
        ...

    def render_frame(self, frame_data: Any) -> Any:
        """Render a single frame."""
        ...
