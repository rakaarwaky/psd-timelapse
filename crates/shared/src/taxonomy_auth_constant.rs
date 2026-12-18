//! Authorization and account-store vocabulary constants (taxonomy layer).
//!
//! Compile-time literals only (AES401): environment variable names, HTTP header
//! names, file permission modes, and PBKDF2-HMAC-SHA256 parameters shared by
//! `utility_common_auth` and `utility_common_account`.

/// Environment variable holding the bearer token for mutating API calls.
pub const AUTH_TOKEN_ENV_VAR: &str = "PSD_API_AUTH_TOKEN";

/// Environment variable holding the optional CSRF second-factor token.
pub const CSRF_TOKEN_ENV_VAR: &str = "PSD_API_CSRF_TOKEN";

/// Environment variable holding the login username.
pub const AUTH_USERNAME_ENV_VAR: &str = "PSD_AUTH_USERNAME";

/// Environment variable holding the hashed login password.
pub const AUTH_PASSWORD_HASH_ENV_VAR: &str = "PSD_AUTH_PASSWORD_HASH";

/// HTTP header carrying the bearer token.
pub const AUTHORIZATION_HEADER: &str = "Authorization";

/// HTTP header carrying the CSRF token.
pub const CSRF_HEADER: &str = "X-CSRF-Token";

/// Prefix required on `Authorization` header values for bearer tokens.
pub const BEARER_PREFIX: &str = "Bearer ";

/// Default PBKDF2-HMAC-SHA256 iteration count.
pub const PBKDF2_ITERATIONS: u32 = 200_000;

/// Random salt length in bytes for password hashing.
pub const PBKDF2_SALT_BYTES: usize = 16;

/// Derived key length in bytes for PBKDF2-HMAC-SHA256.
pub const PBKDF2_KEY_LEN: usize = 32;

/// Prefix for account-store PBKDF2 hex hashes (`pbkdf2$<salt_hex>$<digest_hex>`).
pub const PBKDF2_PREFIX: &str = "pbkdf2$";

/// Prefix for self-describing PBKDF2-SHA256 base64 hashes (`pbkdf2_sha256$<iter>$<salt_b64>$<hash_b64>`).
pub const PBKDF2_SHA256_PREFIX: &str = "pbkdf2_sha256$";

/// POSIX permission mode for the accounts JSON file (`0o600`).
pub const ACCOUNTS_FILE_MODE: u32 = 0o600;

/// POSIX permission mode for the accounts config directory (`0o700`).
pub const ACCOUNTS_DIR_MODE: u32 = 0o700;
