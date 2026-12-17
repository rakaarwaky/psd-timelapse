//! L2 System feature member for `psd-timelapse`.
//!
//! Coordinates sequential PSD-to-MP4 render runs through an injected 6-protocol
//! `SystemOrchestrator` (`ISystemAggregate`): configuration, XDG workspace and
//! orphan cleanup, monotonic progress aggregation, JSONL run evidence,
//! `tracing-appender` rotating app logging, and an EffectCraft-backed pipeline
//! that lists, runs, and stops jobs end-to-end.

#![forbid(unsafe_code)]

pub mod agent_system_orchestrator;
pub mod capabilities_system_configuration;
pub mod capabilities_system_evidence;
pub mod capabilities_system_effectcraft_pipeline;
pub mod capabilities_system_logging;
pub mod capabilities_system_progress;
pub mod capabilities_system_workspace;
pub mod contract_system_aggregate;
pub mod contract_system_protocol;
pub mod root_system_container;
pub mod taxonomy_system_constant;
pub mod taxonomy_system_error;
pub mod taxonomy_system_request_vo;
pub mod taxonomy_system_vo;
pub mod utility_orphan_cleanup;
mod utility_system_helpers;

pub use agent_system_orchestrator::SystemOrchestrator;
pub use capabilities_system_configuration::CapabilitiesSystemConfiguration;
pub use capabilities_system_evidence::CapabilitiesSystemEvidence;
pub use capabilities_system_logging::{
    CapabilitiesSystemLogging, file_logging_enabled, log_file_path,
};
pub use capabilities_system_progress::CapabilitiesSystemProgress;
pub use capabilities_system_workspace::CapabilitiesSystemWorkspace;
pub use contract_system_aggregate::ISystemAggregate;
pub use contract_system_protocol::{
    ISystemConfigurationProtocol, ISystemEvidenceProtocol, ISystemLoggingProtocol,
    ISystemPipelineProtocol, ISystemProgressProtocol, ISystemWorkspaceProtocol,
    PipelineProgressCallback,
};
pub use capabilities_system_effectcraft_pipeline::CapabilitiesSystemEffectcraftPipeline;
pub use root_system_container::{
    SystemContainer, SystemContainerOverrides, build_system_orchestrator,
};
pub use taxonomy_system_constant::{
    CONFIG_ENV_VAR, CONFIG_FILE_NAME, CONFIG_SCHEMA_KEY, CONFIG_SCHEMA_VERSION, DEFAULT_CODEC,
    DEFAULT_CRF, DEFAULT_FRAME_RATE, DEFAULT_OUTPUT_HEIGHT, DEFAULT_OUTPUT_SUFFIX,
    DEFAULT_OUTPUT_WIDTH, DEFAULT_PIXEL_FORMAT, DEFAULT_PRESET, LOCKED_CONFIG_FIELDS,
    LOCKED_CONFIG_REASON, OVERRIDABLE_CONFIG_FIELDS, STAGE_COUNT, SUPPORTED_INPUT_SUFFIX,
    TERMINAL_STAGE_VALUES, VENV_LINK_NAME, VENV_SWEEP_SKIP_NAME, WORKSPACE_DIR_NAME,
};
pub use taxonomy_system_error::{SystemControllerError, SystemDomainError, SystemErrorCode};
pub use taxonomy_system_request_vo::{SystemOperationVO, SystemRequestVO, SystemResponseVO};
pub use taxonomy_system_vo::{
    CodecVO, CrfVO, ListRunsItemVO, MessageVO, PixelDimension, PixelFormatVO, PresetVO,
    ProgressSnapshotVO, QueuedJobVO, RenderRequestVO, RunErrorVO, RunEvidenceRecordVO, RunHandleVO,
    RunPathsVO, RunResultVO, RunState, SystemConfigVO, SystemPipelineResultVO,
    SystemProgressCallback, SystemStageTimeouts, Timestamp, WorkspaceInitResult,
};
pub use utility_orphan_cleanup::{
    is_orphan_run_dir, matches_run_folder_pattern, prune_orphan_runs,
};
