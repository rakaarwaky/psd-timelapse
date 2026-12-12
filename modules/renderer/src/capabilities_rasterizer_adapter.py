"""Concrete IRasterizerProtocol adapter over the CPU software rasterizer.

Lives in the capabilities layer (not utility) because it is a class that
implements a shared contract, which AES404 forbids in utility files.
The Compositor container wires this adapter into CapabilitiesDebugInspection
so the compositor depends on the shared IRasterizerProtocol contract rather
than on the renderer implementation module directly.
"""

from __future__ import annotations

from PIL import Image

from modules.compositor.src.contract_compositor_protocol import (
    IRasterizerProtocol,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneFrame,
)
from modules.compositor.src.utility_software_rasterizer import (
    render_scene_software,
)
from modules.renderer.src.taxonomy_renderer_vo import SurfaceImageResolver


# ─── Block 1: Module Declaration ─
class SoftwareRasterizerAdapter(IRasterizerProtocol):
    """``IRasterizerProtocol`` implementation backed by the CPU software rasterizer."""

    # ─── Block 2: Module Contract ─
    def __init__(self, surface_manager: SurfaceImageResolver | None = None) -> None:
        self._surface_manager = surface_manager

    # ─── Block 3: Module Helpers ─
    def rasterize(self, scene_frame: SceneFrame) -> Image.Image:
        return render_scene_software(scene_frame, self._surface_manager)


__all__ = ["SoftwareRasterizerAdapter"]
