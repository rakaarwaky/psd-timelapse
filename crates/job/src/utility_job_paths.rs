//! `psd-job` — Shared path and display conventions for PSD scene preparation.
//!
//! AES404: stateless free functions only. The Job capabilities and the
//! CLI/TUI surfaces all derive the same manifest path, debug work directory,
//! and path display truncation from here so the conventions cannot drift.

use std::path::{Path, PathBuf};

/// `<stem>.manifest.json` next to the input PSD.
#[must_use]
pub fn manifest_path_for(input_path: &str) -> String {
    Path::new(input_path)
        .with_extension("manifest.json")
        .to_string_lossy()
        .into_owned()
}

/// `.debug/<psd-stem>` at the process cwd, resolved to an absolute path.
///
/// One subdirectory per PSD stem so parallel runs of different PSDs do not
/// collide. Absolute so EffectCraft transports that validate write roots and
/// relative invocations both work.
#[must_use]
pub fn work_dir_for_psd(psd_path: &Path) -> PathBuf {
    let cwd = std::env::current_dir().unwrap_or_else(|_| PathBuf::from("."));
    let stem = psd_path
        .file_stem()
        .map(|s| s.to_string_lossy().into_owned())
        .unwrap_or_else(|| "unknown".to_string());
    cwd.join(".debug").join(stem)
}

/// Shorten a long path in the middle so both ends stay readable.
///
/// Paths at or under `max_chars` are returned unchanged; `max_chars < 4` is
/// treated as "no budget" and also returns the path unchanged, because a middle
/// ellipsis needs room for at least one character on each side.
#[must_use]
pub fn display_path(path: &str, max_chars: usize) -> String {
    let count = path.chars().count();
    if count <= max_chars || max_chars < 4 {
        return path.to_string();
    }
    let keep = (max_chars - 1) / 2;
    let head: String = path.chars().take(keep).collect();
    let tail: String = path.chars().skip(count - keep).collect();
    format!("{head}…{tail}")
}
