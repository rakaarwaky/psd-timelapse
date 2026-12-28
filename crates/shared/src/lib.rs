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

pub mod taxonomy_auth_constant;
pub mod taxonomy_common_constant;
pub mod taxonomy_common_error;
pub mod taxonomy_common_vo;
pub mod taxonomy_effectcraft_transport_vo;
pub mod taxonomy_logging_constant;
pub mod taxonomy_path_vo;
pub mod taxonomy_pipeline_state_error;
pub mod taxonomy_pipeline_state_vo;
pub mod taxonomy_transport_constant;
pub mod taxonomy_xdg_paths_vo;
pub mod utility_common_account;
pub mod utility_common_auth;
pub mod utility_common_canvas;
pub mod utility_common_filesystem;
pub mod utility_common_layer_name;
pub mod utility_common_network;
pub mod utility_common_output_policy;
pub mod utility_common_password;
pub mod utility_common_request_context;

pub use taxonomy_auth_constant::{
    ACCOUNTS_DIR_MODE, ACCOUNTS_FILE_MODE, AUTH_PASSWORD_HASH_ENV_VAR, AUTH_TOKEN_ENV_VAR,
    AUTH_USERNAME_ENV_VAR, AUTHORIZATION_HEADER, BEARER_PREFIX, CSRF_HEADER, CSRF_TOKEN_ENV_VAR,
    PBKDF2_ITERATIONS, PBKDF2_KEY_LEN, PBKDF2_PREFIX, PBKDF2_SALT_BYTES, PBKDF2_SHA256_PREFIX,
};
pub use taxonomy_common_constant::{
    APP_NAME, DEFAULT_ENCODER_PRESET, DEFAULT_FRAME_RATE, DEFAULT_HEIGHT, DEFAULT_OUTPUT_SIZE,
    DEFAULT_VIDEO_CODEC, DEFAULT_WIDTH,
};
pub use taxonomy_common_error::{
    CommonDomainError, ConfigurationError, DomainValidationError, PipelineTimeoutError,
    ResourceConflictError, ResourceNotFoundError,
};
pub use taxonomy_common_vo::{
    BlendMode, Bounds, Duration, ErrorMessage, FilePath, FrameCount, FrameRate, Opacity, Rect2D,
    RequestIdGuard, RequestIdToken, Uuid, Vector3, as_float, validate_positive_size,
};
pub use taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig;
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
pub use utility_common_account::{
    accounts_path, create_account, create_account_at, delete_account, delete_account_at,
    hash_account_password, list_usernames, list_usernames_at, load_accounts, load_accounts_at,
    save_accounts, save_accounts_at, verify_account_password, verify_env_login, verify_login,
    verify_login_at,
};
pub use utility_common_auth::{
    bearer_token_valid, configured_auth_token, configured_auth_username, configured_csrf_token,
    configured_password_hash, csrf_token_valid, has_parent_traversal, hash_password,
    login_configured, verify_password,
};
pub use utility_common_filesystem::{
    ensure_base_dirs, ensure_dirs_private, ensure_runtime_dir, ensure_runtime_dir_at,
    manifest_timestamp,
};
pub use utility_common_layer_name::is_fx_layer;
pub use utility_common_network::{
    extra_cors_origins, extra_cors_origins_from_map, hosted_profile_enabled, is_loopback_host,
};
pub use utility_common_output_policy::{any_output_allowed, resolve_for_write, under_managed_root};
pub use utility_common_request_context::{
    bind_request_id, current_request_id, new_request_id, reset_request_id, scope_request_id,
    with_request_id,
};
