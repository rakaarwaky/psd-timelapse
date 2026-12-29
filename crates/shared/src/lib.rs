//! Shared L0 kernel for `psd-timelapse`.
//!
//! Holds genuinely cross-feature value objects, constants, domain error
//! envelopes, and stateless utility helpers imported by L1–L3 crates.
//! Conforms to AES701 shared-crate purity: no `capabilities_*`, `agent_*`,
//! or `surface_*` modules exist here.

pub mod taxonomy_common_constant;
pub mod taxonomy_common_error;
pub mod taxonomy_common_vo;
pub mod taxonomy_effectcraft_constant;
pub mod taxonomy_effectcraft_transport_vo;
pub mod taxonomy_logging_constant;
pub mod taxonomy_path_vo;
pub mod taxonomy_pipeline_state_error;
pub mod taxonomy_pipeline_state_vo;
pub mod taxonomy_xdg_paths_vo;
pub mod utility_common_canvas;
pub mod utility_common_filesystem;
pub mod utility_common_layer_name;

pub use taxonomy_common_constant::{
    APP_NAME, DEFAULT_ENCODER_PRESET, DEFAULT_FRAME_RATE, DEFAULT_HEIGHT, DEFAULT_OUTPUT_SIZE,
    DEFAULT_VIDEO_CODEC, DEFAULT_WIDTH,
};
pub use taxonomy_common_error::{
    CommonDomainError, ConfigurationError, DomainValidationError, PipelineTimeoutError,
    ResourceConflictError, ResourceNotFoundError,
};
pub use taxonomy_common_vo::sanitize_name;
pub use taxonomy_common_vo::{
    AnimationTypeParseError, AnimationTypeVO, BlendMode, Bounds, BrushStrokeVO, Duration,
    ErrorMessage, FilePath, FrameCount, FrameRate, Opacity, Rect2D, SweepAxis, Uuid, Vector3,
    as_float, validate_positive_size,
};
pub use taxonomy_effectcraft_constant::{BRUSH_REVEAL_NAME_PREFIX, MAIN_COMP_ID};
pub use taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig;
pub use taxonomy_logging_constant::{
    DEFAULT_LOG_LEVEL, LOG_FILE_BACKUP_COUNT, LOG_FILE_DISABLED_VALUE, LOG_FILE_ENV_VAR,
    LOG_FILE_MAX_BYTES, LOG_FILE_NAME, LOG_FORMAT, LOG_LEVEL_ENV_VAR, LOGGER_NAME,
    VALID_LOG_LEVELS,
};
pub use taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};
pub use taxonomy_pipeline_state_error::{PipelineCancelledError, PipelineStateError};
pub use taxonomy_pipeline_state_vo::{PipelineProgress, PipelineStage, PsdToMp4Config};
pub use taxonomy_xdg_paths_vo::XDGPaths;
pub use utility_common_canvas::fit_canvas;
pub use utility_common_filesystem::{
    MANIFEST_TIMESTAMP_FORMAT, is_directory_output, manifest_timestamp, resolve_manifest_output,
    write_json_artifact,
};
pub use utility_common_layer_name::is_fx_layer;
