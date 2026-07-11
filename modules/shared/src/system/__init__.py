"""
Module: shared.system

Purpose:
    Shared types for the system feature (events, config, job management, protocols).
"""

from .taxonomy_system_event import (
    PhaseChangedEvent,
    FrameCompletedEvent,
    ProgressUpdatedEvent,
    ETAUpdatedEvent,
)
from .taxonomy_system_config_vo import (
    SystemConfig,
    PipelineStage,
    JobStatus,
    JobMetadata,
    PipelineMetrics,
    JobManifest,
)
from .taxonomy_system_constant import *
from .taxonomy_system_jobs_error import (
    JobErrorCategory,
    JobNotFoundError,
    JobCancelledError,
    InvalidJobStateError,
    DuplicateJobError,
    JobQueueFullError,
)
from .contract_system_protocol import *
from .contract_system_adapter_ports import *
from .contract_io_adapter_port import *
from .contract_telemetry_adapter_port import *

__all__ = [
    # Events
    "PhaseChangedEvent",
    "FrameCompletedEvent",
    "ProgressUpdatedEvent",
    "ETAUpdatedEvent",
    # Config VOs
    "SystemConfig",
    "PipelineStage",
    "JobStatus",
    "JobMetadata",
    "PipelineMetrics",
    "JobManifest",
    # Jobs Errors
    "JobErrorCategory",
    "JobNotFoundError",
    "JobCancelledError",
    "InvalidJobStateError",
    "DuplicateJobError",
    "JobQueueFullError",
]
