//! App logging vocabulary: names, environment switches, and rotation limits.
//!
//! Only compile-time literals live here (AES401). Subscriber setup, level
//! resolution, and rotating file writers belong to the system logging
//! capability; `tracing` replaces Python's `logging` with zero import-time
//! global side effects.

/// Tracing target / logger identity for PSD Timelapse.
pub const LOGGER_NAME: &str = "psd_timelapse";

/// Rotating log filename under the XDG state directory.
pub const LOG_FILE_NAME: &str = "psd-timelapse.log";

/// Maximum rotating log file size in bytes (5 MiB).
pub const LOG_FILE_MAX_BYTES: u64 = 5 * 1024 * 1024;

/// Number of rotated log backups retained.
pub const LOG_FILE_BACKUP_COUNT: usize = 3;

/// Environment variable overriding the log file path.
pub const LOG_FILE_ENV_VAR: &str = "PSD_TL_LOG_FILE";

/// Environment variable overriding the log level.
pub const LOG_LEVEL_ENV_VAR: &str = "PSD_TL_LOG_LEVEL";

/// Sentinel value disabling file logging when set in `PSD_TL_LOG_FILE`.
pub const LOG_FILE_DISABLED_VALUE: &str = "0";

/// Default log level when `PSD_TL_LOG_LEVEL` is unset.
pub const DEFAULT_LOG_LEVEL: &str = "INFO";

/// Canonical log record format string.
pub const LOG_FORMAT: &str = "%(asctime)s %(levelname)s %(name)s %(message)s";

/// Recognized log level names.
pub const VALID_LOG_LEVELS: &[&str] = &["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"];
