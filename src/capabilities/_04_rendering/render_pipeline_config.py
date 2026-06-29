"""
Module: render_pipeline_config.py

Tujuan:
    Port references + PSD layers → Complete render pipeline specification

Masalah:
    Render pipeline needs 6 ports (image processing, library, graphics, array math, overlay, EXR) plus quality settings and layer manifests

Solusi:
    Wires all rendering ports with NullOverlay fallback, builds quality settings from layer complexity, produces RenderRequestDTO + CompositorManifest
"""

from __future__ import annotations

from types import MethodType, SimpleNamespace
from typing import List, Optional

from ..rendering_protocol import (
    AnimatorEntity,
    AnimatorEntityBase,
    ArrayMathPort,
    CompositeLayer,
    CompositorManifest,
    ExrExportPort,
    GraphicsImageProcessingPort,
    ImageLibraryPort,
    ImageProcessingPort,
    NullOverlay,
    OverlayPort,
    PsdLayerInfo,
    RenderConfigEntityBase,
    RenderLayerManifest,
    RenderPipelineSpec,
    RenderPortStatus,
    RenderQualitySettings,
    RenderRequestDTO,
)


def _RenderPipelineBuilder____init__(
    self,
    image_processing: Optional[ImageProcessingPort] = None,
    image_library: Optional[ImageLibraryPort] = None,
    graphics_processing: Optional[GraphicsImageProcessingPort] = None,
    array_math: Optional[ArrayMathPort] = None,
    overlay: Optional[OverlayPort] = None,
    exr_export: Optional[ExrExportPort] = None,
):
    self._image_proc = image_processing
    self._image_lib = image_library
    self._graphics_proc = graphics_processing
    self._array_math = array_math
    self._overlay = overlay or NullOverlay()
    self._exr_export = exr_export
    self._config_base = RenderConfigEntityBase()
    self._animator_base = AnimatorEntityBase()
    self._animator_entity = AnimatorEntity()


def _RenderPipelineBuilder__check_ports(self) -> List[RenderPortStatus]:
    """
    Check readiness of all rendering ports.
    """
    return [
        RenderPortStatus("image_processing", self._image_proc is not None, True),
        RenderPortStatus("image_library", self._image_lib is not None, True),
        RenderPortStatus("graphics_processing", self._graphics_proc is not None, False),
        RenderPortStatus("array_math", self._array_math is not None, True),
        RenderPortStatus("overlay", self._overlay is not None, False),
        RenderPortStatus("exr_export", self._exr_export is not None, False),
    ]


def _RenderPipelineBuilder__build_pipeline_spec(
    self,
    layers: List[PsdLayerInfo],
    fps: int = 24,
    width: int = 1080,
    height: int = 1920,
) -> RenderPipelineSpec:
    """
    Build a complete pipeline specification from PSD layers.

    Steps:
        1. Build quality settings from resolution + layer complexity
        2. Build layer manifests from PSD layer info
        3. Build composite layers for blending
        4. Build compositor manifest
        5. Build final RenderRequestDTO

    Args:
        layers: PSD layer metadata.
        fps: Target frame rate.
        width: Output width.
        height: Output height.

    Returns:
        RenderPipelineSpec ready for execution.
    """
    layer_count = len(layers)
    if layer_count > 100:
        quality_level = "high"
    elif layer_count > 30:
        quality_level = "medium"
    else:
        quality_level = "low"
    quality = RenderQualitySettings(
        level=quality_level,
        anti_aliasing=quality_level != "low",
        motion_blur=quality_level == "high",
    )
    layer_manifests: List[RenderLayerManifest] = []
    for i, layer in enumerate(layers):
        manifest = RenderLayerManifest(
            layer_id=getattr(layer, "id", str(i)),
            layer_name=getattr(layer, "name", f"Layer_{i}"),
            z_index=i,
        )
        layer_manifests.append(manifest)
    composite_layers: List[CompositeLayer] = []
    for i, layer in enumerate(layers):
        comp = CompositeLayer(
            layer_id=getattr(layer, "id", str(i)),
            z_order=i,
            opacity=getattr(layer, "opacity", 255) / 255.0,
            blend_mode=getattr(layer, "blend_mode", "normal"),
        )
        composite_layers.append(comp)
    comp_manifest = CompositorManifest(
        layer_count=layer_count, total_composites=len(composite_layers)
    )
    request = RenderRequestDTO(
        fps=fps,
        width=width,
        height=height,
        layer_count=layer_count,
        quality=quality_level,
    )
    ports = self.check_ports()
    return RenderPipelineSpec(
        ports=ports,
        quality=quality,
        manifest=comp_manifest,
        layer_manifests=layer_manifests,
        request=request,
        overlay=self._overlay,
    )


def RenderPipelineBuilder(*args, **kwargs):
    """Factory compatibility wrapper replacing class `RenderPipelineBuilder`."""
    _obj = SimpleNamespace(_capability_name="RenderPipelineBuilder")
    setattr(_obj, "check_ports", MethodType(_RenderPipelineBuilder__check_ports, _obj))
    setattr(
        _obj,
        "build_pipeline_spec",
        MethodType(_RenderPipelineBuilder__build_pipeline_spec, _obj),
    )
    _RenderPipelineBuilder____init__(_obj, *args, **kwargs)
    return _obj
