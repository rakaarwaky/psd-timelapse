//! Shared L0 kernel for `psd-timelapse`.
//!
//! Holds genuinely cross-feature value objects, constants, domain error
//! envelopes, and stateless utility helpers imported by L1–L3 crates.
//! Conforms to AES701 shared-crate purity: no `capabilities_*`, `agent_*`,
//! or `surface_*` modules exist here.
//!
//! Includes the three API policy utilities (`utility_common_auth`,
//! `utility_common_network`, `utility_common_output_policy`) relocated
//! preemptively from `modules/api/src/` per AES703.

#![forbid(unsafe_code)]

pub mod taxonomy_auth_constant;
pub mod taxonomy_common_constant;
pub mod taxonomy_common_error;
pub mod taxonomy_common_vo;
pub mod taxonomy_logging_constant;
pub mod taxonomy_path_vo;
pub mod taxonomy_pipeline_state_error;
pub mod taxonomy_pipeline_state_vo;
pub mod taxonomy_transport_constant;
pub mod taxonomy_xdg_paths_vo;
pub mod utility_common_account;
pub mod utility_common_auth;
pub mod utility_common_filesystem;
pub mod utility_common_layer_name;
pub mod utility_common_network;
pub mod utility_common_output_policy;
pub mod utility_common_request_context;

pub use taxonomy_auth_constant::{
    ACCOUNTS_DIR_MODE, ACCOUNTS_FILE_MODE, AUTH_PASSWORD_HASH_ENV_VAR, AUTH_TOKEN_ENV_VAR,
    AUTH_USERNAME_ENV_VAR, AUTHORIZATION_HEADER, BEARER_PREFIX, CSRF_HEADER, CSRF_TOKEN_ENV_VAR,
    PBKDF2_ITERATIONS, PBKDF2_KEY_LEN, PBKDF2_PREFIX, PBKDF2_SALT_BYTES, PBKDF2_SHA256_PREFIX,
};
pub use taxonomy_common_constant::{
    APP_NAME, CANVAS_CENTER_X, CANVAS_CENTER_Y, DEFAULT_FPS, DEFAULT_FRAME_RATE, DEFAULT_HEIGHT,
    DEFAULT_OUTPUT_HEIGHT, DEFAULT_OUTPUT_SIZE, DEFAULT_OUTPUT_WIDTH, DEFAULT_WIDTH, FPS,
    VIDEO_HEIGHT, VIDEO_WIDTH,
};
pub use taxonomy_common_error::{
    CommonDomainError, ConfigurationError, DomainValidationError, PipelineTimeoutError,
    ResourceConflictError, ResourceNotFoundError,
};
pub use taxonomy_common_vo::{
    BlendMode, Bounds, Duration, ErrorMessage, FilePath, FrameCount, FrameRate, Opacity, Rect2D,
    RequestIdToken, Uuid,
};
pub use taxonomy_logging_constant::{
    DEFAULT_LOG_LEVEL, LOG_FILE_BACKUP_COUNT, LOG_FILE_DISABLED_VALUE, LOG_FILE_ENV_VAR,
    LOG_FILE_MAX_BYTES, LOG_FILE_NAME, LOG_FORMAT, LOG_LEVEL_ENV_VAR, LOGGER_NAME,
    VALID_LOG_LEVELS,
};
pub use taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};
pub use taxonomy_pipeline_state_error::{PipelineCancelledError, PipelineStateError};
pub use taxonomy_pipeline_state_vo::{PipelineProgress, PipelineStage, PsdToMp4Config};
pub use taxonomy_transport_constant::{
    ALLOW_ANY_OUTPUT_ENV_VAR, API_CORS_ORIGINS_ENV_VAR, API_HOST_ENV_VAR, API_PORT_ENV_VAR,
    BASE_DIR_MODE, DEFAULT_API_HOST, DEFAULT_API_PORT, HOSTED_PROFILE_ENV_VAR, LOOPBACK_API_HOSTS,
    LOOPBACK_ORIGIN_REGEX, MANIFEST_TIMESTAMP_FORMAT, MAX_API_PORT, MIN_API_PORT,
    REQUEST_ID_ENV_VAR, REQUEST_ID_HEADER, RUN_FOLDER_TIMESTAMP_FORMAT, RUNTIME_DIR_MODE,
    TRUTHY_ENV_VALUES, WILDCARD_HOSTS,
};
pub use taxonomy_xdg_paths_vo::XDGPaths;
