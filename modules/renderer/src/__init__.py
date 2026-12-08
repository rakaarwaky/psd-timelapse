"""Renderer bounded context package.

Concrete adapters and capabilities are imported from their defining modules to
avoid importing optional GPU capabilities when the CPU fallback is selected.

The re-export of ``RendererCapability`` (via ``capabilities_renderer_runner``)
stays, but the package ``__init__`` no longer re-exports
``IFrameRasterizerProtocol``: that class's defining module
(``contract_frame_rasterizer_protocol``) imports the GPU blend/FBO value
objects at module level, which pull in OpenGL. That import chain previously
crashed every module in the renderer package (and thus the whole CLI import
chain) on headless hosts with no EGL/GL context. Consumers that need the
protocol import it directly from its defining module — which is what the
rest of the codebase already does for the concrete capability classes.
"""

from .capabilities_renderer_runner import RendererCapability

__all__: list[str] = ["RendererCapability"]
