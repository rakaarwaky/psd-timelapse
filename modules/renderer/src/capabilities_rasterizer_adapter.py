"""Concrete IRasterizerProtocol adapter over the CPU software rasterizer.

Lives in the capabilities layer (not utility) because it is a class that
implements a shared contract, which AES404 forbids in utility files.
The Compositor container wires this adapter into CapabilitiesDebugInspection
so the compositor depends on the shared IRasterizerProtocol contract rather
than on the renderer implementation module directly.
"""

from __future__ import annotations

from PIL import Image

from modules.shared.src.compositor.taxonomy_compositor_vo import SceneFrame
from modules.shared.src.renderer.contract_rasterizer_protocol import (
    IRasterizerProtocol,
)
from modules.shared.src.renderer.taxonomy_renderer_vo import SurfaceImageResolver
from modules.shared.src.renderer.utility_software_rasterizer import (
    render_scene_software,
)


# ─── Block 1: Struct Definition ───────────────────────────
class SoftwareRasterizerAdapter(IRasterizerProtocol):
    """``IRasterizerProtocol`` implementation backed by the CPU software rasterizer."""

    # ─── Block 2: Protocol Trait Implementation ─────────────
    def __init__(self, surface_manager: SurfaceImageResolver | None = None) -> None:
        self._surface_manager = surface_manager

    # ─── Block 3: Constructors, Std Traits, Helpers ─────────
    def rasterize(self, scene_frame: SceneFrame) -> Image.Image:
        return render_scene_software(scene_frame, self._surface_manager)


__all__ = ["SoftwareRasterizerAdapter"]
