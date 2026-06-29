"""
Scripting Contracts Module

Combines: aggregate, layer_classifier_protocol, port

Responsibilities:
- High-level aggregate facade for scripting operations
- Layer classification protocol implementation
- Inbound/outbound port definitions for PSD operations
"""

from typing import Any, Dict, List, Optional, Protocol

from .taxonomy_scripting_vo import PsdFilePathVO, ManifestPathVO, TimelineConfigVO
from ..scripting_protocol import (
    ClassificationResult,
    LayerEntity,
)


# --- Aggregate Facade ---


class ScriptingAggregate(Protocol):
    """Aggregate facade combining all scripting operations.

    The orchestrator implements this protocol to expose the full
    scripting pipeline: PSD parsing -> layer classification ->
    narrative planning -> timeline generation -> manifest output.
    """

    def parse_psd(self, file_path: PsdFilePathVO, **kwargs: Any) -> Any:
        """Parse a PSD file and produce an animation plan."""
        ...

    def classify_layers(self, layers: Any) -> Any:
        """Classify PSD layers for animation potential."""
        ...

    def plan_narrative(self, layers: Any, project_key: str = "PSDTL") -> Any:
        """Build a design narrative from layer information."""
        ...

    def generate_timeline(self, layers: Any, config: Optional[TimelineConfigVO] = None) -> Any:
        """Generate a timeline from classified layers."""
        ...

    def generate_manifest(self, timeline: Any, **kwargs: Any) -> Any:
        """Generate a render manifest from a timeline."""
        ...

    def validate_psd(self, file_path: PsdFilePathVO) -> Dict[str, Any]:
        """Validate PSD structure and return validation results."""
        ...


# --- Layer Classifier Protocol ---


def classify_layer(layer: LayerEntity) -> ClassificationResult:
    """Classifies a generic PSD layer into a domain semantic category based on hints."""
    name = layer.name.lower()
    parent_name = (
        layer.parent.lower() if hasattr(layer, "parent") and layer.parent else ""
    )

    # Check for text elements
    if "text" in name or "copy" in name or getattr(layer, "text", None):
        return ClassificationResult.TEXT

    # Check for structural overlays
    if (
        "overlay" in name
        or "ui" in name
        or "gui" in name
        or "layout" in name
        or parent_name == "ui"
    ):
        return ClassificationResult.OVERLAY

    # Check for background
    if "bg" in name or "background" in name or parent_name == "bg":
        return ClassificationResult.BACKGROUND

    # Check for sketch artifacts
    if "sketch" in name or "draft" in name or "rough" in name:
        return ClassificationResult.SKETCH

    # Default to subject / active rendering item
    return ClassificationResult.SUBJECT


# --- Port Definitions ---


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
