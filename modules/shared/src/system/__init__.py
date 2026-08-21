"""Shared taxonomy and contracts for the local System controller."""

from .contract_system_aggregate import SystemAggregate
from .contract_system_pipeline_protocol import SystemPipelineProtocol
from .contract_system_services_protocol import (
    SystemConfigurationProtocol,
    SystemEvidenceProtocol,
    SystemProgressProtocol,
    SystemWorkspaceProtocol,
)
from .taxonomy_system_constant import (
    DEFAULT_CODEC,
    DEFAULT_CRF,
    DEFAULT_FRAME_RATE,
    DEFAULT_OUTPUT_HEIGHT,
    DEFAULT_OUTPUT_SUFFIX,
    DEFAULT_OUTPUT_WIDTH,
    DEFAULT_PIXEL_FORMAT,
    DEFAULT_PRESET,
    SUPPORTED_INPUT_SUFFIX,
)
from .taxonomy_system_error import SystemControllerError, SystemErrorCode
from .taxonomy_system_vo import (
    CodecVO,
    CrfVO,
    PixelFormatVO,
    PresetVO,
    ProgressSnapshotVO,
    RenderRequestVO,
    RunErrorVO,
    RunEvidenceVO,
    RunHandleVO,
    RunPathsVO,
    RunResultVO,
    SystemConfigVO,
    SystemPipelineResultVO,
)

__all__ = [
    "DEFAULT_CODEC",
    "DEFAULT_CRF",
    "DEFAULT_FRAME_RATE",
    "DEFAULT_OUTPUT_HEIGHT",
    "DEFAULT_OUTPUT_SUFFIX",
    "DEFAULT_OUTPUT_WIDTH",
    "DEFAULT_PIXEL_FORMAT",
    "DEFAULT_PRESET",
    "SUPPORTED_INPUT_SUFFIX",
    "CodecVO",
    "CrfVO",
    "PixelFormatVO",
    "PresetVO",
    "ProgressSnapshotVO",
    "RenderRequestVO",
    "RunErrorVO",
    "RunEvidenceVO",
    "RunHandleVO",
    "RunPathsVO",
    "RunResultVO",
    "SystemAggregate",
    "SystemConfigVO",
    "SystemConfigurationProtocol",
    "SystemControllerError",
    "SystemErrorCode",
    "SystemEvidenceProtocol",
    "SystemPipelineProtocol",
    "SystemPipelineResultVO",
    "SystemProgressProtocol",
    "SystemWorkspaceProtocol",
]
