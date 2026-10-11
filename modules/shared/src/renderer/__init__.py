"""Shared renderer taxonomy and contract modules."""

from modules.shared.src.renderer.contract_frame_rasterizer_protocol import (
    FrameRasterizerProtocol,
)
from modules.shared.src.renderer.contract_render_context_protocol import (
    RenderContextProtocol,
)
from modules.shared.src.renderer.contract_renderer_aggregate import (
    RendererAggregate,
)
from modules.shared.src.renderer.contract_renderer_protocol import (
    RendererCapabilitySeamProtocol,
)
from modules.shared.src.renderer.contract_surface_manager_protocol import (
    SurfaceManagerProtocol,
)
from modules.shared.src.renderer.contract_video_encoder_protocol import (
    VideoEncoderProtocol,
)
from modules.shared.src.renderer.taxonomy_renderer_constant import (
    ENCODING_TIMEOUT_SECONDS,
    RENDER_TEXTURE_CACHE_LIMIT,
)
from modules.shared.src.renderer.taxonomy_renderer_error import (
    CodecSelectionError,
    GpuContextBindError,
    GpuInitializationError,
    RasterizationError,
    RendererError,
    SurfaceManagementError,
    VideoEncodingError,
)
from modules.shared.src.renderer.taxonomy_renderer_vo import (
    AspectRatio,
    EncodingConfig,
    FrameBufferBytesVO,
    QualityPresetVO,
    RecordingParams,
    RenderBackendKind,
    RenderContextVO,
    RenderDeviceConfigVO,
    RendererOperationVO,
    RendererRequestVO,
    RendererResponseVO,
    RenderResultVO,
    RenderSessionVO,
    SurfaceHandleVO,
    resolve_layer_pixels,
)

__all__ = [
    "ENCODING_TIMEOUT_SECONDS",
    "RENDER_TEXTURE_CACHE_LIMIT",
    "AspectRatio",
    "CodecSelectionError",
    "EncodingConfig",
    "FrameBufferBytesVO",
    "FrameRasterizerProtocol",
    "GpuContextBindError",
    "GpuInitializationError",
    "QualityPresetVO",
    "RasterizationError",
    "RecordingParams",
    "RenderBackendKind",
    "RenderContextProtocol",
    "RenderContextVO",
    "RenderDeviceConfigVO",
    "RenderResultVO",
    "RenderSessionVO",
    "RendererAggregate",
    "RendererCapabilitySeamProtocol",
    "RendererError",
    "RendererOperationVO",
    "RendererRequestVO",
    "RendererResponseVO",
    "SurfaceHandleVO",
    "SurfaceManagementError",
    "SurfaceManagerProtocol",
    "VideoEncoderProtocol",
    "VideoEncodingError",
    "resolve_layer_pixels",
]
