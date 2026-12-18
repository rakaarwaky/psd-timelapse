//! Transport, network policy, output confinement, and XDG formatting constants.
//!
//! Compile-time literals only (AES401). Stateless helpers in
//! `utility_common_network`, `utility_common_output_policy`,
//! `utility_common_filesystem`, and `utility_common_request_context` import
//! these constants without violating AES201.

/// Environment variable holding the API bind host.
pub const API_HOST_ENV_VAR: &str = "PSD_API_HOST";

/// Environment variable holding the API bind port.
pub const API_PORT_ENV_VAR: &str = "PSD_API_PORT";

/// Environment variable holding comma-separated extra CORS origins.
pub const API_CORS_ORIGINS_ENV_VAR: &str = "PSD_API_CORS_ORIGINS";

/// Operator switch indicating the process is reachable beyond loopback.
pub const HOSTED_PROFILE_ENV_VAR: &str = "PSD_TIMELAPSE_HOSTED";

/// Operator switch lifting output confinement for a local terminal session.
pub const ALLOW_ANY_OUTPUT_ENV_VAR: &str = "PSD_TL_ALLOW_ANY_OUTPUT";

/// Default local API bind host.
pub const DEFAULT_API_HOST: &str = "127.0.0.1";

/// Default local API bind port.
pub const DEFAULT_API_PORT: u16 = 8000;

/// Minimum valid TCP port.
pub const MIN_API_PORT: u16 = 1;

/// Maximum valid TCP port.
pub const MAX_API_PORT: u16 = 65535;

/// Explicit loopback host spellings.
pub const LOOPBACK_API_HOSTS: &[&str] = &["127.0.0.1", "localhost", "::1", "[::1]"];

/// Wildcard host spellings treated as non-loopback.
pub const WILDCARD_HOSTS: &[&str] = &["", "*", "::"];

/// Case-insensitive truthy environment variable values.
pub const TRUTHY_ENV_VALUES: &[&str] = &["1", "true", "yes", "on"];

/// Regex matching trusted local loopback browser origins.
pub const LOOPBACK_ORIGIN_REGEX: &str = r"https?://(localhost|127\.0\.0\.1|\[::1\])(:\d+)?";

/// HTTP header carrying a caller-supplied request correlation identifier.
pub const REQUEST_ID_HEADER: &str = "X-Request-ID";

/// Environment variable allowing an operator to name a run's request ID.
pub const REQUEST_ID_ENV_VAR: &str = "PSD_REQUEST_ID";

/// POSIX permission mode for XDG base directories (`0o700`).
pub const BASE_DIR_MODE: u32 = 0o700;

/// POSIX permission mode for the XDG runtime directory (`0o700`).
pub const RUNTIME_DIR_MODE: u32 = 0o700;

/// Run-folder timestamp format (ISO-like readable): `2026-08-29_10h51m06s`.
pub const RUN_FOLDER_TIMESTAMP_FORMAT: &str = "%Y-%m-%d_%Hh%Mm%Ss";

/// Legacy manifest filename timestamp format: `20260712_123456`.
pub const MANIFEST_TIMESTAMP_FORMAT: &str = "%Y%m%d_%H%M%S";
