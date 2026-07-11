"""
Module: shared.system

Purpose:
    Shared types for the system feature (events, config, job management, protocols).
"""

from .taxonomy_system_event import PhaseChangedEvent, FrameCompletedEvent, ProgressUpdatedEvent, ETAUpdatedEvent
from .taxonomy_system_config_vo import SystemConfig, PipelineStage, JobPriority, JobStatus, JobMetadata, PipelineMetrics, JobManifest
from .taxonomy_system_constant import JOB_PRIORITY_LOW, JOB_PRIORITY_NORMAL, JOB_PRIORITY_HIGH, JOB_PRIORITY_CRITICAL
from .taxonomy_system_jobs_error import JobErrorCategory, JobNotFoundError, JobCancelledError, InvalidJobStateError, DuplicateJobError, JobQueueFullError
from .contract_system_protocol import SystemGovernor
from .contract_system_adapter_port import CachePort, SystemAdapterPort, SystemMonitorPort
from .contract_io_adapter_port import IOAdapterProtocol
from .contract_telemetry_adapter_port import TelemetryAdapterProtocol

__all__ = [
    "PhaseChangedEvent",
    "FrameCompletedEvent",
    "ProgressUpdatedEvent",
    "ETAUpdatedEvent",
    "SystemConfig",
    "PipelineStage",
    "JobPriority",
    "JobStatus",
    "JobMetadata",
    "PipelineMetrics",
    "JobManifest",
    "JOB_PRIORITY_LOW",
    "JOB_PRIORITY_NORMAL",
    "JOB_PRIORITY_HIGH",
    "JOB_PRIORITY_CRITICAL",
    "JobErrorCategory",
    "JobNotFoundError",
    "JobCancelledError",
    "InvalidJobStateError",
    "DuplicateJobError",
    "JobQueueFullError",
    "SystemGovernor",
    "CachePort",
    "SystemAdapterPort",
    "SystemMonitorPort",
    "IOAdapterProtocol",
    "TelemetryAdapterProtocol",
]
