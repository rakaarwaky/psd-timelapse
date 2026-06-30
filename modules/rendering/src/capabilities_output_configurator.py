"""
Module: output_configurator.py

Tujuan:
    Format + quality preset → Resolved codec configuration

Masalah:
    FFmpeg has hundreds of codec options; need a simple quality preset → codec parameter resolver

Solusi:
    Lookup table mapping format×quality (MP4/EXR × low/medium/high/ultra) to codec settings, includes file size estimation
"""

from __future__ import annotations

from src.core._02_capabilities._04_rendering.rendering_protocol import (
    CODEC_PRESETS,
)

from ..rendering_protocol import (
    CodecConfig,
    DeterministicBoundGuard,
    ExrCompression,
    OutputConfig,
    OutputFormat,
    OverlayAlignment,
    QualitySettings,
    RenderConfigDTO,
    RenderLoopConfig,
    RenderQuality,
)


def configure_output(
    format: OutputFormat = OutputFormat.MP4,
    quality: RenderQuality = RenderQuality.MEDIUM,
    fps: int = 24,
    total_frames: int = 0,
    max_frames: int = 0,
) -> OutputConfig:
    """
    Configure the complete output pipeline.

    This is the main entry point. It resolves the codec, bitrate,
    compression, loop guard, and overlay settings based on the
    format + quality combination.

    Args:
        format: Output format (MP4, EXR, etc.)
        quality: Quality preset.
        fps: Target frame rate.
        total_frames: Expected frame count (for size estimation).
        max_frames: Maximum frames (0 = no limit).

    Returns:
        OutputConfig with all settings resolved.
    """
    # Resolve codec
    codec = _resolve_codec(format, quality)

    # Build quality settings
    quality_settings = QualitySettings(
        quality=quality,
        anti_aliasing=quality != RenderQuality.LOW,
        motion_blur=quality == RenderQuality.HIGH,
    )

    # Build render loop config with guard
    guard = DeterministicBoundGuard(max_frames=max_frames or total_frames or 10000)
    loop_config = RenderLoopConfig(
        fps=fps,
        max_frames=max_frames,
        guard=guard,
    )

    # Overlay
    overlay_align = OverlayAlignment.BOTTOM_RIGHT

    # Estimate file size
    duration_seconds = total_frames / max(fps, 1)
    bitrate = getattr(codec, "bitrate_mbps", 8) if hasattr(codec, "bitrate_mbps") else 8
    estimated_mb = duration_seconds * bitrate / 8

    return OutputConfig(
        output_directory="",  # Placeholder since rendering_director handles output path
        video_format=format,
        quality=quality,
        codec=codec,
        loop_config=loop_config,
        overlay_alignment=overlay_align,
        estimated_file_size_mb=round(estimated_mb, 1),
    )


def _resolve_codec(
    format: OutputFormat,
    quality: RenderQuality,
) -> CodecConfig:
    """
    Resolve codec settings from the format × quality table.
    """
    # Check EXR format (image sequence, not video)
    if getattr(format, "value", str(format)) == "EXR":
        compression = (
            ExrCompression.ZIP if quality == RenderQuality.HIGH else ExrCompression.NONE
        )
        return CodecConfig(
            codec="exr",
            compression=compression,
            bit_depth=32 if quality == RenderQuality.HIGH else 16,
        )

    # Lookup from table
    preset = CODEC_PRESETS.get((format, quality))
    if preset:
        return CodecConfig(
            codec=preset["codec"],
            bitrate=f"{preset['bitrate_mbps']}M",
            bit_depth=preset["bit_depth"],
        )

    # Default fallback
    return CodecConfig(
        codec="h264",
        bitrate="8M",
        bit_depth=8,
    )


def build_render_config_dto(
    output: OutputConfig,
    layer_count: int,
    fps: int = 24,
) -> RenderConfigDTO:
    """
    Build a RenderConfigDTO from an OutputConfig.

    Args:
        output: The resolved output configuration.
        layer_count: Number of layers to render.
        fps: Frame rate.

    Returns:
        RenderConfigDTO ready for the render pipeline.
    """
    return RenderConfigDTO(
        fps=fps,
        quality=output.quality,
        output_format=output.video_format,
        layer_count=layer_count,
    )
