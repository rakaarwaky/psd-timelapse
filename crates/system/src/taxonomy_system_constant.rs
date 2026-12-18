//! Literal constants for the local P0 System controller.

use psd_shared::taxonomy_common_constant::{
    DEFAULT_FRAME_RATE as SHARED_DEFAULT_FRAME_RATE,
    DEFAULT_OUTPUT_HEIGHT as SHARED_DEFAULT_OUTPUT_HEIGHT,
    DEFAULT_OUTPUT_WIDTH as SHARED_DEFAULT_OUTPUT_WIDTH,
};

/// Default output width in pixels.
pub const DEFAULT_OUTPUT_WIDTH: u32 = SHARED_DEFAULT_OUTPUT_WIDTH;
/// Default output height in pixels.
pub const DEFAULT_OUTPUT_HEIGHT: u32 = SHARED_DEFAULT_OUTPUT_HEIGHT;
/// Default output frame rate in frames per second.
pub const DEFAULT_FRAME_RATE: f64 = SHARED_DEFAULT_FRAME_RATE;
/// Certified default video codec.
pub const DEFAULT_CODEC: &str = "libx264";
/// Certified default constant rate factor.
pub const DEFAULT_CRF: u32 = 18;
/// Default encoder speed preset.
pub const DEFAULT_PRESET: &str = "veryfast";
/// Certified default pixel format.
pub const DEFAULT_PIXEL_FORMAT: &str = "yuv420p";
/// Default output video file extension.
pub const DEFAULT_OUTPUT_SUFFIX: &str = ".mp4";
/// Supported input document extension.
pub const SUPPORTED_INPUT_SUFFIX: &str = ".psd";

/// Total number of active progress stages in a full run.
pub const STAGE_COUNT: usize = 6;

/// Canonical lowercase values for terminal pipeline stages.
pub const TERMINAL_STAGE_VALUES: &[&str] = &["completed", "failed", "cancelled"];

/// Configuration file name inside `.psdtimelapse/` or XDG config dir.
pub const CONFIG_FILE_NAME: &str = "config.json";
/// Project-local workspace symlink/directory name.
pub const WORKSPACE_DIR_NAME: &str = ".psdtimelapse";
/// Project-local virtualenv symlink name.
pub const VENV_LINK_NAME: &str = ".venv";
/// Directory name skipped during orphan run sweeps.
pub const VENV_SWEEP_SKIP_NAME: &str = "venv";
/// Environment variable overriding configuration file discovery.
pub const CONFIG_ENV_VAR: &str = "PSD_TIMELAPSE_CONFIG";

/// JSON key declaring the configuration schema version.
pub const CONFIG_SCHEMA_KEY: &str = "schema_version";
/// Current supported configuration schema version.
pub const CONFIG_SCHEMA_VERSION: i64 = 1;

/// Certified output specification fields that cannot be overridden in config.
pub const LOCKED_CONFIG_FIELDS: &[&str] =
    &["width", "height", "fps", "crf", "codec", "pixel_format"];
/// Human-readable reason locked config fields are rejected.
pub const LOCKED_CONFIG_REASON: &str = "certified output spec (PRD.md:48, PRD.md:59, PRD.md:236)";
/// Configuration fields that may be overridden in `config.json`.
pub const OVERRIDABLE_CONFIG_FIELDS: &[&str] = &[
    "preset",
    "output_dir",
    "workspace_dir",
    "cleanup_on_failure",
];
