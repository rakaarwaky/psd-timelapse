"""
Module: composition_pipeline.py

Tujuan:
    Port references → Validated composition pipeline ready to process

Masalah:
    Compositor depends on 4 ports (MaskGenerator, Renderer, LayerCompositor, Video) that may not be available

Solusi:
    Wires all compositor ports, validates readiness, reports pipeline status with required/optional port distinction
"""

from __future__ import annotations
from types import MethodType, SimpleNamespace

from typing import Dict, List

from ..compositor_protocol import (
    CompositionPipelineConfig,
    PipelinePortStatus,
)


def _CompositionPipeline____init__(self, config: CompositionPipelineConfig):
    self._config = config
    self._mask_gen = config.mask_generator
    self._renderer = config.renderer
    self._layer_comp = config.layer_compositor
    self._video = config.video_encoder


def _CompositionPipeline__validate_pipeline(self) -> List[PipelinePortStatus]:
    """
    Validate that all pipeline ports are ready.

    Returns list of port statuses. Pipeline can run with
    optional ports missing, but required ports (renderer,
    layer_compositor) must be present.
    """
    statuses = []
    statuses.append(
        PipelinePortStatus(
            name="mask_generator",
            is_available=self._mask_gen is not None,
            can_process=True,
        )
    )
    if self._renderer is not None:
        ready = getattr(self._renderer, "is_ready", lambda: True)()
        statuses.append(
            PipelinePortStatus(name="renderer", is_available=True, can_process=ready)
        )
    else:
        statuses.append(
            PipelinePortStatus(
                name="renderer",
                is_available=False,
                can_process=False,
                error="Renderer port is required",
            )
        )
    if self._layer_comp is not None:
        ready = getattr(self._layer_comp, "is_ready", lambda: True)()
        statuses.append(
            PipelinePortStatus(
                name="layer_compositor", is_available=True, can_process=ready
            )
        )
    else:
        statuses.append(
            PipelinePortStatus(
                name="layer_compositor",
                is_available=False,
                can_process=False,
                error="Layer compositor port is required",
            )
        )
    if self._video is not None:
        ready = getattr(self._video, "is_ready", lambda: True)()
        statuses.append(
            PipelinePortStatus(
                name="video_encoder", is_available=True, can_process=ready
            )
        )
    else:
        statuses.append(
            PipelinePortStatus(
                name="video_encoder",
                is_available=False,
                can_process=False,
                error="Video port is required for encoding",
            )
        )
    return statuses


def _CompositionPipeline__can_process(self) -> bool:
    """Check if pipeline has all required ports ready."""
    statuses = self.validate_pipeline()
    required = [
        s
        for s in statuses
        if s.name in ("renderer", "layer_compositor", "video_encoder")
    ]
    return all((s.can_process for s in required))


def _CompositionPipeline__get_pipeline_summary(self) -> Dict[str, bool]:
    """Get a simple summary of pipeline readiness."""
    statuses = self.validate_pipeline()
    return {s.name: s.is_available for s in statuses}


def CompositionPipeline(*args, **kwargs):
    """Factory compatibility wrapper replacing class `CompositionPipeline`."""
    _obj = SimpleNamespace(_capability_name="CompositionPipeline")
    setattr(
        _obj,
        "validate_pipeline",
        MethodType(_CompositionPipeline__validate_pipeline, _obj),
    )
    setattr(_obj, "can_process", MethodType(_CompositionPipeline__can_process, _obj))
    setattr(
        _obj,
        "get_pipeline_summary",
        MethodType(_CompositionPipeline__get_pipeline_summary, _obj),
    )
    _CompositionPipeline____init__(_obj, *args, **kwargs)
    return _obj
