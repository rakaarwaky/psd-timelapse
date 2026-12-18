//! Account management helpers for PSD Timelapse (utility layer).
//!
//! Uses PBKDF2-HMAC-SHA256 (`pbkdf2` + `sha2`) with constant-time verification
//! (`subtle::ConstantTimeEq`) and `0o600`/`0o700` POSIX permissions on disk.

use std::collections::BTreeMap;
use std::env;
use std::fs::{self, OpenOptions};
use std::io::{self, Write};
use std::path::{Path, PathBuf};

use base64::Engine;
use base64::engine::general_purpose::STANDARD;
use hmac::Hmac;
use pbkdf2::pbkdf2;
use sha2::Sha256;
use subtle::ConstantTimeEq;

use crate::taxonomy_auth_constant::{
    ACCOUNTS_DIR_MODE, ACCOUNTS_FILE_MODE, AUTH_PASSWORD_HASH_ENV_VAR, AUTH_USERNAME_ENV_VAR,
    PBKDF2_ITERATIONS, PBKDF2_KEY_LEN, PBKDF2_PREFIX, PBKDF2_SALT_BYTES, PBKDF2_SHA256_PREFIX,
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

/// Hash a plaintext password using PBKDF2-HMAC-SHA256 in the legacy account-store
/// `pbkdf2$<salt_hex>$<digest_hex>` format.
///
/// For operator-configured `PSD_AUTH_PASSWORD_HASH` values, prefer
/// `utility_common_auth::hash_password` (`pbkdf2_sha256$` format). Both formats
/// are accepted by `verify_account_password` and `verify_login_at`.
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

/// Verify a plaintext password against a stored `pbkdf2_sha256$` or `pbkdf2$` hash.
#[must_use]
pub fn verify_account_password(password: &str, hashed: &str) -> bool {
    if let Some(rest) = hashed.strip_prefix(PBKDF2_SHA256_PREFIX) {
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
        return verify_pbkdf2_digest(password, &salt, iterations, &expected);
    }
    if let Some(rest) = hashed.strip_prefix(PBKDF2_PREFIX) {
        let mut parts = rest.split('$');
        let (Some(salt_hex), Some(digest_hex), None) = (parts.next(), parts.next(), parts.next())
        else {
            return false;
        };
        let (Ok(salt), Ok(expected)) = (hex::decode(salt_hex), hex::decode(digest_hex)) else {
            return false;
        };
        return verify_pbkdf2_digest(password, &salt, PBKDF2_ITERATIONS, &expected);
    }
    false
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

fn create_private_temp_file(path: &Path) -> io::Result<(PathBuf, fs::File)> {
    let parent = path.parent().unwrap_or_else(|| Path::new("."));
    let file_name = path
        .file_name()
        .and_then(|n| n.to_str())
        .unwrap_or("accounts.json");
    let mut suffix = [0u8; 8];
    getrandom::getrandom(&mut suffix)
        .map_err(|err| io::Error::other(format!("random temp suffix failed: {err}")))?;
    let tmp_path = parent.join(format!(".{file_name}.{}.tmp", hex::encode(suffix)));

    let mut opts = OpenOptions::new();
    opts.write(true).create_new(true);
    #[cfg(unix)]
    {
        use std::os::unix::fs::OpenOptionsExt;
        opts.mode(ACCOUNTS_FILE_MODE);
    }
    let file = opts.open(&tmp_path)?;
    Ok((tmp_path, file))
}

/// Save accounts to an explicit JSON file path with `0o700` parent dir and atomic `0o600` write.
pub fn save_accounts_at(path: &Path, accounts: &BTreeMap<String, String>) -> io::Result<()> {
    if let Some(parent) = path.parent()
        && !parent.as_os_str().is_empty()
    {
        fs::create_dir_all(parent)?;
        let _ = set_mode(parent, ACCOUNTS_DIR_MODE);
    }
    let serialized = serde_json::to_string_pretty(accounts)
        .map_err(|err| io::Error::other(format!("failed to serialize accounts: {err}")))?;
    let (tmp_path, mut tmp_file) = create_private_temp_file(path)?;
    let write_res = (|| -> io::Result<()> {
        tmp_file.write_all(serialized.as_bytes())?;
        tmp_file.sync_all()?;
        Ok(())
    })();
    if let Err(err) = write_res {
        let _ = fs::remove_file(&tmp_path);
        return Err(err);
    }
    drop(tmp_file);
    if let Err(err) = fs::rename(&tmp_path, path) {
        let _ = fs::remove_file(&tmp_path);
        return Err(err);
    }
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
