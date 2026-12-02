"""Renderer bounded context package.

Concrete adapters and capabilities are imported from their defining modules to
avoid importing optional GPU capabilities when the CPU fallback is selected.
"""

from .contract_frame_rasterizer_protocol import IFrameRasterizerProtocol

__all__: list[str] = ["IFrameRasterizerProtocol"]
