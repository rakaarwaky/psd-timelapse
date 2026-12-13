//! Account management helpers for PSD Timelapse (utility layer).
//!
//! Uses PBKDF2-HMAC-SHA256 (`pbkdf2` + `sha2`) with constant-time verification
//! (`subtle::ConstantTimeEq`) and `0o600`/`0o700` POSIX permissions on disk.

use std::collections::BTreeMap;
use std::env;
use std::fs;
use std::io;
use std::path::{Path, PathBuf};

use hmac::Hmac;
use pbkdf2::pbkdf2;
use sha2::Sha256;
use subtle::ConstantTimeEq;

use crate::taxonomy_auth_constant::{
    ACCOUNTS_DIR_MODE, ACCOUNTS_FILE_MODE, AUTH_PASSWORD_HASH_ENV_VAR, AUTH_USERNAME_ENV_VAR,
    PBKDF2_ITERATIONS, PBKDF2_KEY_LEN, PBKDF2_PREFIX, PBKDF2_SALT_BYTES,
};
use crate::taxonomy_xdg_paths_vo::XDGPaths;

#[cfg(unix)]
fn set_mode(path: &Path, mode: u32) -> io::Result<()> {
    use std::os::unix::fs::PermissionsExt;
    fs::set_permissions(path, fs::Permissions::from_mode(mode))
}

#[cfg(not(unix))]
fn set_mode(_path: &Path, _mode: u32) -> io::Result<()> {
    Ok(())
}

/// Return the default accounts store path (`<config_dir>/accounts.json`).
#[must_use]
pub fn accounts_path() -> PathBuf {
    XDGPaths::config_dir().join("accounts.json")
}

/// Hash a plaintext password using PBKDF2-HMAC-SHA256 in the `pbkdf2$<salt_hex>$<digest_hex>` format.
pub fn hash_account_password(password: &str) -> io::Result<String> {
    let mut salt = [0u8; PBKDF2_SALT_BYTES];
    getrandom::getrandom(&mut salt)
        .map_err(|err| io::Error::other(format!("random salt generation failed: {err}")))?;
    let mut digest = [0u8; PBKDF2_KEY_LEN];
    pbkdf2::<Hmac<Sha256>>(password.as_bytes(), &salt, PBKDF2_ITERATIONS, &mut digest)
        .map_err(|err| io::Error::other(format!("pbkdf2 key derivation failed: {err}")))?;
    Ok(format!(
        "{PBKDF2_PREFIX}{}${}",
        hex::encode(salt),
        hex::encode(digest)
    ))
}

/// Verify a plaintext password against a stored `pbkdf2$<salt_hex>$<digest_hex>` hash.
#[must_use]
pub fn verify_account_password(password: &str, hashed: &str) -> bool {
    let Some(rest) = hashed.strip_prefix(PBKDF2_PREFIX) else {
        return false;
    };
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

/// Load accounts from an explicit JSON file path, returning an empty map if missing or invalid.
#[must_use]
pub fn load_accounts_at(path: &Path) -> BTreeMap<String, String> {
    let Ok(raw) = fs::read_to_string(path) else {
        return BTreeMap::new();
    };
    serde_json::from_str::<BTreeMap<String, String>>(&raw).unwrap_or_default()
}

/// Load accounts from the default XDG config path.
#[must_use]
pub fn load_accounts() -> BTreeMap<String, String> {
    load_accounts_at(&accounts_path())
}

/// Save accounts to an explicit JSON file path with `0o700` parent dir and `0o600` file mode.
pub fn save_accounts_at(path: &Path, accounts: &BTreeMap<String, String>) -> io::Result<()> {
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent)?;
        let _ = set_mode(parent, ACCOUNTS_DIR_MODE);
    }
    let serialized = serde_json::to_string_pretty(accounts)
        .map_err(|err| io::Error::other(format!("failed to serialize accounts: {err}")))?;
    fs::write(path, serialized)?;
    set_mode(path, ACCOUNTS_FILE_MODE)?;
    Ok(())
}

/// Save accounts to the default XDG config path.
pub fn save_accounts(accounts: &BTreeMap<String, String>) -> io::Result<()> {
    save_accounts_at(&accounts_path(), accounts)
}

/// Create or update an account in the store at `path`.
pub fn create_account_at(path: &Path, username: &str, password: &str) -> io::Result<()> {
    let mut accounts = load_accounts_at(path);
    let hashed = hash_account_password(password)?;
    accounts.insert(username.to_owned(), hashed);
    save_accounts_at(path, &accounts)
}

/// Create or update an account in the default XDG accounts store.
pub fn create_account(username: &str, password: &str) -> io::Result<()> {
    create_account_at(&accounts_path(), username, password)
}

/// Delete an account from the store at `path`, returning `true` if it existed.
pub fn delete_account_at(path: &Path, username: &str) -> io::Result<bool> {
    let mut accounts = load_accounts_at(path);
    if accounts.remove(username).is_none() {
        return Ok(false);
    }
    save_accounts_at(path, &accounts)?;
    Ok(true)
}

/// Delete an account from the default XDG accounts store.
pub fn delete_account(username: &str) -> io::Result<bool> {
    delete_account_at(&accounts_path(), username)
}

/// Return sorted usernames from the store at `path`.
#[must_use]
pub fn list_usernames_at(path: &Path) -> Vec<String> {
    load_accounts_at(path).into_keys().collect()
}

/// Return sorted usernames from the default XDG accounts store.
#[must_use]
pub fn list_usernames() -> Vec<String> {
    list_usernames_at(&accounts_path())
}

/// Verify credentials against the store at `path`, falling back to explicit env credentials.
#[must_use]
pub fn verify_login_at(
    path: &Path,
    username: &str,
    password: &str,
    env_username: Option<&str>,
    env_password_hash: Option<&str>,
) -> bool {
    let accounts = load_accounts_at(path);
    if let Some(hashed) = accounts.get(username) {
        return verify_account_password(password, hashed);
    }
    let fallback_user = env_username.map(str::trim).unwrap_or_default();
    let fallback_hash = env_password_hash.map(str::trim).unwrap_or_default();
    if !fallback_user.is_empty() && !fallback_hash.is_empty() && username == fallback_user {
        return verify_account_password(password, fallback_hash);
    }
    false
}

/// Verify credentials against the default accounts store or `PSD_AUTH_USERNAME`/`PSD_AUTH_PASSWORD_HASH`.
#[must_use]
pub fn verify_login(username: &str, password: &str) -> bool {
    let env_user = env::var(AUTH_USERNAME_ENV_VAR).ok();
    let env_hash = env::var(AUTH_PASSWORD_HASH_ENV_VAR).ok();
    verify_login_at(
        &accounts_path(),
        username,
        password,
        env_user.as_deref(),
        env_hash.as_deref(),
    )
}
