//! Shared PBKDF2-HMAC-SHA256 password hashing and verification (utility layer).
//!
//! Centralizes the KDF, salt generation, formatters, and verifiers shared by
//! `utility_common_auth` (operator config) and `utility_common_account` (account store).

use std::io;

use base64::Engine;
use base64::engine::general_purpose::STANDARD;
use hmac::Hmac;
use pbkdf2::pbkdf2;
use sha2::Sha256;
use subtle::ConstantTimeEq;

use crate::taxonomy_auth_constant::{
    PBKDF2_ITERATIONS, PBKDF2_KEY_LEN, PBKDF2_PREFIX, PBKDF2_SALT_BYTES, PBKDF2_SHA256_PREFIX,
};

/// Generate a cryptographically secure random salt.
fn generate_salt() -> io::Result<[u8; PBKDF2_SALT_BYTES]> {
    let mut salt = [0u8; PBKDF2_SALT_BYTES];
    getrandom::getrandom(&mut salt)
        .map_err(|err| io::Error::other(format!("random salt generation failed: {err}")))?;
    Ok(salt)
}

/// Core PBKDF2-HMAC-SHA256 key derivation.
fn derive_pbkdf2_sha256(
    password: &str,
    salt: &[u8],
    iterations: u32,
    key_len: usize,
) -> io::Result<Vec<u8>> {
    let mut derived = vec![0u8; key_len];
    pbkdf2::<Hmac<Sha256>>(password.as_bytes(), salt, iterations, &mut derived)
        .map_err(|err| io::Error::other(format!("pbkdf2 key derivation failed: {err}")))?;
    Ok(derived)
}

/// Encode a legacy hex-format hash: `pbkdf2$<salt_hex>$<digest_hex>`.
fn encode_pbkdf2_hex(salt: &[u8], hash: &[u8]) -> String {
    format!("{PBKDF2_PREFIX}{}${}", hex::encode(salt), hex::encode(hash))
}

/// Encode a modern base64-format hash: `pbkdf2_sha256$<iter>$<salt_b64>$<hash_b64>`.
fn encode_pbkdf2_sha256(iterations: u32, salt: &[u8], hash: &[u8]) -> String {
    let salt_b64 = Engine::encode(&STANDARD, salt);
    let hash_b64 = Engine::encode(&STANDARD, hash);
    format!("{PBKDF2_SHA256_PREFIX}{iterations}${salt_b64}${hash_b64}")
}

/// Constant-time digest comparison.
fn verify_pbkdf2_digest(password: &str, salt: &[u8], iterations: u32, expected: &[u8]) -> bool {
    if salt.is_empty() || iterations == 0 || expected.len() != PBKDF2_KEY_LEN {
        return false;
    }
    let mut derived = [0u8; PBKDF2_KEY_LEN];
    if pbkdf2::<Hmac<Sha256>>(password.as_bytes(), salt, iterations, &mut derived).is_err() {
        return false;
    }
    bool::from(ConstantTimeEq::ct_eq(derived.as_slice(), expected))
}

/// Parse and verify a modern `pbkdf2_sha256$<iter>$<salt_b64>$<hash_b64>` string.
fn verify_pbkdf2_sha256_format(password: &str, rest: &str) -> bool {
    let mut parts = rest.split('$');
    let (Some(iter_str), Some(salt_b64), Some(hash_b64), None) =
        (parts.next(), parts.next(), parts.next(), parts.next())
    else {
        return false;
    };
    let Ok(iterations) = iter_str.parse::<u32>() else {
        return false;
    };
    let (Ok(salt), Ok(expected)) = (
        Engine::decode(&STANDARD, salt_b64),
        Engine::decode(&STANDARD, hash_b64),
    ) else {
        return false;
    };
    verify_pbkdf2_digest(password, &salt, iterations, &expected)
}

/// Parse and verify a legacy `pbkdf2$<salt_hex>$<digest_hex>` string.
fn verify_pbkdf2_hex_format(password: &str, rest: &str) -> bool {
    let mut parts = rest.split('$');
    let (Some(salt_hex), Some(digest_hex), None) = (parts.next(), parts.next(), parts.next())
    else {
        return false;
    };
    let (Ok(salt), Ok(expected)) = (hex::decode(salt_hex), hex::decode(digest_hex)) else {
        return false;
    };
    verify_pbkdf2_digest(password, &salt, PBKDF2_ITERATIONS, &expected)
}

/// Hash a plaintext password using PBKDF2-HMAC-SHA256 in the modern
/// `pbkdf2_sha256$<iter>$<salt_b64>$<hash_b64>` format.
///
/// This is the preferred format for new password hashes (including `PSD_AUTH_PASSWORD_HASH`).
pub fn hash_password(password: &str) -> io::Result<String> {
    let salt = generate_salt()?;
    let derived = derive_pbkdf2_sha256(password, &salt, PBKDF2_ITERATIONS, PBKDF2_KEY_LEN)?;
    Ok(encode_pbkdf2_sha256(PBKDF2_ITERATIONS, &salt, &derived))
}

/// Hash a plaintext password using PBKDF2-HMAC-SHA256 in the legacy account-store
/// `pbkdf2$<salt_hex>$<digest_hex>` format.
///
/// For operator-configured `PSD_AUTH_PASSWORD_HASH` values, prefer
/// `hash_password` (`pbkdf2_sha256$` format). Both formats
/// are accepted by `verify_password` and `verify_account_password`.
pub fn hash_account_password(password: &str) -> io::Result<String> {
    let salt = generate_salt()?;
    let derived = derive_pbkdf2_sha256(password, &salt, PBKDF2_ITERATIONS, PBKDF2_KEY_LEN)?;
    Ok(encode_pbkdf2_hex(&salt, &derived))
}

/// Verify a plaintext password against a stored `pbkdf2_sha256$` or `pbkdf2$` hash.
pub fn verify_password(password: &str, stored_hash: &str) -> bool {
    if stored_hash.is_empty() {
        return false;
    }
    if let Some(rest) = stored_hash.strip_prefix(PBKDF2_SHA256_PREFIX) {
        return verify_pbkdf2_sha256_format(password, rest);
    }
    if let Some(rest) = stored_hash.strip_prefix(PBKDF2_PREFIX) {
        return verify_pbkdf2_hex_format(password, rest);
    }
    false
}
