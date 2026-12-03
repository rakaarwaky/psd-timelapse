"""Renderer bounded context package.

Concrete adapters and capabilities are imported from their defining modules to
avoid importing optional GPU capabilities when the CPU fallback is selected.
"""

from .contract_frame_rasterizer_protocol import IFrameRasterizerProtocol
from .capabilities_renderer_protocol import RendererCapability

__all__: list[str] = ["IFrameRasterizerProtocol", "RendererCapability"]
