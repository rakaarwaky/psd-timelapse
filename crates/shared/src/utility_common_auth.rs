//! Opt-in bearer/CSRF authorization and password hashing helpers (utility layer).
//!
//! Preemptively relocated from `modules/api/src/` to `crates/shared/src/` per
//! AES703 (surface folders may not hold `utility_*` files). All comparisons are
//! constant-time via `subtle::ConstantTimeEq`.

use std::env;
use std::io;

use base64::Engine;
use base64::engine::general_purpose::STANDARD;
use hmac::Hmac;
use pbkdf2::pbkdf2;
use sha2::Sha256;
use subtle::ConstantTimeEq;

use crate::taxonomy_auth_constant::{
    AUTH_PASSWORD_HASH_ENV_VAR, AUTH_TOKEN_ENV_VAR, AUTH_USERNAME_ENV_VAR, BEARER_PREFIX,
    CSRF_TOKEN_ENV_VAR, PBKDF2_ITERATIONS, PBKDF2_KEY_LEN, PBKDF2_PREFIX, PBKDF2_SALT_BYTES,
    PBKDF2_SHA256_PREFIX,
};

fn configured_env(name: &str) -> String {
    env::var(name)
        .map(|v| v.trim().to_owned())
        .unwrap_or_default()
}

fn constant_time_equals(expected: &str, provided: &str) -> bool {
    let expected_bytes = expected.as_bytes();
    let provided_bytes = provided.as_bytes();
    if expected_bytes.len() != provided_bytes.len() {
        return false;
    }
    bool::from(ConstantTimeEq::ct_eq(expected_bytes, provided_bytes))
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
pub fn hash_password(password: &str) -> io::Result<String> {
    let mut salt = [0u8; PBKDF2_SALT_BYTES];
    getrandom::getrandom(&mut salt)
        .map_err(|err| io::Error::other(format!("random salt generation failed: {err}")))?;
    let mut derived = [0u8; PBKDF2_KEY_LEN];
    pbkdf2::<Hmac<Sha256>>(password.as_bytes(), &salt, PBKDF2_ITERATIONS, &mut derived)
        .map_err(|err| io::Error::other(format!("pbkdf2 key derivation failed: {err}")))?;
    let salt_b64 = Engine::encode(&STANDARD, salt);
    let hash_b64 = Engine::encode(&STANDARD, derived);
    Ok(format!(
        "{PBKDF2_SHA256_PREFIX}{PBKDF2_ITERATIONS}${salt_b64}${hash_b64}"
    ))
}

/// Verify a plaintext password against a stored `pbkdf2_sha256$` or `pbkdf2$` hash.
#[must_use]
pub fn verify_password(password: &str, stored_hash: &str) -> bool {
    if stored_hash.is_empty() {
        return false;
    }
    if let Some(rest) = stored_hash.strip_prefix(PBKDF2_SHA256_PREFIX) {
        return verify_pbkdf2_sha256(password, rest);
    }
    if let Some(rest) = stored_hash.strip_prefix(PBKDF2_PREFIX) {
        return verify_pbkdf2_hex(password, rest);
    }
    false
}

fn verify_pbkdf2_sha256(password: &str, rest: &str) -> bool {
    let mut parts = rest.split('$');
    let (Some(iter_str), Some(salt_b64), Some(hash_b64), None) =
        (parts.next(), parts.next(), parts.next(), parts.next())
    else {
        return false;
    };
    let Ok(iterations) = iter_str.parse::<u32>() else {
        return false;
    };
    if iterations == 0 {
        return false;
    }
    let (Ok(salt), Ok(expected)) = (
        Engine::decode(&STANDARD, salt_b64),
        Engine::decode(&STANDARD, hash_b64),
    ) else {
        return false;
    };
    if expected.is_empty() {
        return false;
    }
    let mut derived = vec![0u8; expected.len()];
    if pbkdf2::<Hmac<Sha256>>(password.as_bytes(), &salt, iterations, &mut derived).is_err() {
        return false;
    }
    bool::from(ConstantTimeEq::ct_eq(
        derived.as_slice(),
        expected.as_slice(),
    ))
}

fn verify_pbkdf2_hex(password: &str, rest: &str) -> bool {
    let mut parts = rest.split('$');
    let (Some(salt_hex), Some(digest_hex), None) = (parts.next(), parts.next(), parts.next())
    else {
        return false;
    };
    let (Ok(salt), Ok(expected)) = (hex::decode(salt_hex), hex::decode(digest_hex)) else {
        return false;
    };
    if expected.is_empty() {
        return false;
    }
    let mut derived = vec![0u8; expected.len()];
    if pbkdf2::<Hmac<Sha256>>(password.as_bytes(), &salt, PBKDF2_ITERATIONS, &mut derived).is_err()
    {
        return false;
    }
    bool::from(ConstantTimeEq::ct_eq(
        derived.as_slice(),
        expected.as_slice(),
    ))
}
