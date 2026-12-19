//! Opt-in bearer/CSRF authorization and password hashing helpers (utility layer).
//!
//! Preemptively relocated from `modules/api/src/` to `crates/shared/src/` per
//! AES703 (surface folders may not hold `utility_*` files). All comparisons are
//! constant-time via `subtle::ConstantTimeEq`.

use std::env;
use std::io;

use subtle::ConstantTimeEq;

use crate::taxonomy_auth_constant::{
    AUTH_PASSWORD_HASH_ENV_VAR, AUTH_TOKEN_ENV_VAR, AUTH_USERNAME_ENV_VAR, BEARER_PREFIX,
    CSRF_TOKEN_ENV_VAR,
};

fn configured_env(name: &str) -> String {
    env::var(name)
        .map(|v| v.trim().to_owned())
        .unwrap_or_default()
}

fn constant_time_equals(expected: &str, provided: &str) -> bool {
    bool::from(ConstantTimeEq::ct_eq(
        expected.as_bytes(),
        provided.as_bytes(),
    ))
}

/// Return `true` when the `Authorization` header carries `expected_token`.
///
/// When `expected_token` is empty, bearer auth is disabled and every call passes.
#[must_use]
pub fn bearer_token_valid(authorization_header: &str, expected_token: &str) -> bool {
    if expected_token.is_empty() {
        return true;
    }
    let Some(rest) = authorization_header.strip_prefix(BEARER_PREFIX) else {
        return false;
    };
    let provided = rest.trim();
    !provided.is_empty() && constant_time_equals(expected_token, provided)
}

/// Return `true` when the CSRF header carries `expected_csrf`.
///
/// When `expected_csrf` is empty, CSRF enforcement is disabled.
#[must_use]
pub fn csrf_token_valid(csrf_header: &str, expected_csrf: &str) -> bool {
    if expected_csrf.is_empty() {
        return true;
    }
    let trimmed = csrf_header.trim();
    !trimmed.is_empty() && constant_time_equals(expected_csrf, trimmed)
}

/// Return the configured bearer token, or `""` when auth is off.
#[must_use]
pub fn configured_auth_token() -> String {
    configured_env(AUTH_TOKEN_ENV_VAR)
}

/// Return the configured CSRF token, or `""` when CSRF is off.
#[must_use]
pub fn configured_csrf_token() -> String {
    configured_env(CSRF_TOKEN_ENV_VAR)
}

/// Return the configured login username, or `""` when login is off.
#[must_use]
pub fn configured_auth_username() -> String {
    configured_env(AUTH_USERNAME_ENV_VAR)
}

/// Return the configured password hash, or `""` when login is off.
#[must_use]
pub fn configured_password_hash() -> String {
    configured_env(AUTH_PASSWORD_HASH_ENV_VAR)
}

/// Return `true` when both login username and password hash are configured.
#[must_use]
pub fn login_configured() -> bool {
    !configured_auth_username().is_empty() && !configured_password_hash().is_empty()
}

/// Return `true` when `raw_path` contains a `..` parent traversal segment.
#[must_use]
pub fn has_parent_traversal(raw_path: &str) -> bool {
    raw_path
        .replace('\\', "/")
        .split('/')
        .any(|segment| segment == "..")
}

/// Hash a plaintext password using PBKDF2-HMAC-SHA256 (`pbkdf2_sha256$<iter>$<salt_b64>$<hash_b64>`).
///
/// This is the preferred format for new password hashes (including `PSD_AUTH_PASSWORD_HASH`).
#[must_use = "use the resulting hash; store it or verify it before discarding"]
pub fn hash_password(password: &str) -> io::Result<String> {
    crate::utility_common_password::hash_password(password)
}

/// Verify a plaintext password against a stored `pbkdf2_sha256$` or `pbkdf2$` hash.
#[must_use]
pub fn verify_password(password: &str, stored_hash: &str) -> bool {
    crate::utility_common_password::verify_password(password, stored_hash)
}
