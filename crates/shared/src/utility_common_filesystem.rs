//! Filesystem provisioning for the XDG base directories (utility layer).
//!
//! Taxonomy answers *where* the app's files live; this module performs the I/O
//! of creating them so `taxonomy_xdg_paths_vo` stays free of side effects.

use std::fs;
use std::io;
use std::path::{Path, PathBuf};

use chrono::Utc;

use crate::taxonomy_transport_constant::{
    BASE_DIR_MODE, MANIFEST_TIMESTAMP_FORMAT, RUNTIME_DIR_MODE,
};
use crate::taxonomy_xdg_paths_vo::XDGPaths;

#[cfg(unix)]
fn apply_dir_mode(path: &Path, mode: u32) -> io::Result<()> {
    use std::os::unix::fs::PermissionsExt;
    fs::set_permissions(path, fs::Permissions::from_mode(mode))
}

#[cfg(not(unix))]
fn apply_dir_mode(_path: &Path, _mode: u32) -> io::Result<()> {
    Ok(())
}

/// Return the current UTC time formatted with `MANIFEST_TIMESTAMP_FORMAT`.
#[must_use]
pub fn manifest_timestamp() -> String {
    Utc::now().format(MANIFEST_TIMESTAMP_FORMAT).to_string()
}

/// Create each directory in `dirs` recursively and tighten permissions to `0o700`.
pub fn ensure_dirs_private(dirs: &[PathBuf]) -> io::Result<()> {
    for dir in dirs {
        fs::create_dir_all(dir)?;
        let _ = apply_dir_mode(dir, BASE_DIR_MODE);
    }
    Ok(())
}

/// Create the four XDG base directories (config, data, cache, state) with mode `0o700`.
///
/// The runtime directory is excluded because it has no `$HOME` fallback and
/// must only be provisioned via `ensure_runtime_dir`.
pub fn ensure_base_dirs() -> io::Result<()> {
    let dirs = [
        XDGPaths::config_dir(),
        XDGPaths::data_dir(),
        XDGPaths::cache_dir(),
        XDGPaths::state_dir(),
    ];
    ensure_dirs_private(&dirs)
}

/// Create and return a private runtime directory with mode `0o700`, or `None`.
pub fn ensure_runtime_dir_at(runtime: Option<PathBuf>) -> io::Result<Option<PathBuf>> {
    let Some(dir) = runtime else {
        return Ok(None);
    };
    fs::create_dir_all(&dir)?;
    apply_dir_mode(&dir, RUNTIME_DIR_MODE)?;
    Ok(Some(dir))
}

/// Create and return `XDGPaths::runtime_dir()` with mode `0o700`, or `None`.
pub fn ensure_runtime_dir() -> io::Result<Option<PathBuf>> {
    ensure_runtime_dir_at(XDGPaths::runtime_dir())
}
