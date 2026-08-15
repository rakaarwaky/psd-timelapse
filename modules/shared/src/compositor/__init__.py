"""
Module: shared.rendering

Purpose:
    Shared types for the rendering feature (events, errors, config, protocols).
"""
from .contract_rendering_protocol import RendererProtocol
from .contract_renderer_protocol import RendererPort
from .contract_media_adapter_protocol import MediaAdapterProtocol
from .contract_rendering_adapter_protocol import ArrayMathPort, ExrExportPort, GpuRendererPort, ImageLibraryPort, RenderingAdapterPort
from .contract_deterministic_bound_protocol import DeterministicBoundGuard

__all__ = [
    "VIDEO_CODEC_H264",
    "VIDEO_CODEC_H265",
    "VIDEO_CODEC_VP9",
    "VIDEO_CODEC_AV1",
    "PIXEL_FORMAT_YUV420P",
    "PIXEL_FORMAT_YUV422P",
    "PIXEL_FORMAT_YUV444P",
    "PIXEL_FORMAT_RGB24",
    "PIXEL_FORMAT_RGBA",
    "QUALITY_PRESET_LOSSLESS",
    "QUALITY_PRESET_HIGH",
    "QUALITY_PRESET_MEDIUM",
    "QUALITY_PRESET_LOW",
    "RendererProtocol",
    "RendererPort",
    "MediaAdapterProtocol",
    "ArrayMathPort",
    "ExrExportPort",
    "GpuRendererPort",
    "ImageLibraryPort",
    "RenderingAdapterPort",
    "DeterministicBoundGuard",
]
