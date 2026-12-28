//! XDG Base Directory paths (taxonomy layer).
//!
//! Linux XDG standard paths for PSD Timelapse. This module is the single source
//! of truth for filesystem locations: resolution only — it never creates a
//! directory or touches the disk. Directory provisioning belongs to the
//! consuming crate's filesystem helper.

use std::path::PathBuf;

use chrono::Local;

use crate::taxonomy_common_constant::APP_NAME;

/// Timestamp format for per-PSD run folders (ISO-like readable):
/// `2026-08-29_10h51m06s`.
pub const RUN_FOLDER_TIMESTAMP_FORMAT: &str = "%Y-%m-%d_%Hh%Mm%Ss";

fn home_dir() -> PathBuf {
    let raw = std::env::var("HOME").unwrap_or_default();
    if raw.is_empty() {
        PathBuf::from(".")
    } else {
        PathBuf::from(raw)
    }
}

fn resolve_data_dir() -> PathBuf {
    if let Ok(raw) = std::env::var("XDG_DATA_HOME") {
        let trimmed = raw.trim();
        if !trimmed.is_empty() {
            let candidate = PathBuf::from(trimmed);
            if candidate.is_absolute() {
                return candidate.join(APP_NAME);
            }
        }
    }
    home_dir().join(".local/share").join(APP_NAME)
}

/// Build the run-folder leaf `<psd-stem>-<timestamp>`, generating the
/// timestamp when none (or an empty one) is supplied.
fn run_folder_leaf(psd_stem: &str, timestamp: Option<&str>) -> String {
    let ts = match timestamp {
        Some(value) if !value.is_empty() => value.to_owned(),
        _ => Local::now().format(RUN_FOLDER_TIMESTAMP_FORMAT).to_string(),
    };
    format!("{psd_stem}-{ts}")
}

/// Linux XDG Base Directory specification paths.
///
/// Only the accessors actually consumed by the workspace are exposed:
/// [`Self::data_dir`], [`Self::manifest_dir`], and [`Self::psd_output_dir`].
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct XDGPaths;

impl XDGPaths {
    /// `~/.local/share/psd-timelapse/` — User data (manifests, outputs).
    ///
    /// Respects an absolute `$XDG_DATA_HOME` override; a relative or blank
    /// value falls back to `$HOME/.local/share`.
    #[must_use]
    pub fn data_dir() -> PathBuf {
        resolve_data_dir()
    }

    /// `<data_dir>/manifest/` — Manifests for renders without a PSD stem.
    #[must_use]
    pub fn manifest_dir() -> PathBuf {
        Self::data_dir().join("manifest")
    }

    /// `<data_dir>/<psd-stem>-<timestamp>/` — Per-PSD output root.
    #[must_use]
    pub fn psd_output_dir(psd_stem: &str, timestamp: Option<&str>) -> PathBuf {
        Self::data_dir().join(run_folder_leaf(psd_stem, timestamp))
    }
}

#[cfg(test)]
mod tests {
    use super::XDGPaths;

    #[test]
    fn psd_output_dir_builds_stem_runfolder_under_data_dir() {
        let dir = XDGPaths::psd_output_dir("hoodie", Some("2026-12-13_10h00m00s"));
        assert!(dir.starts_with(XDGPaths::data_dir()));
        assert_eq!(
            dir.file_name().and_then(|n| n.to_str()),
            Some("hoodie-2026-12-13_10h00m00s")
        );
    }

    #[test]
    fn psd_output_dir_generates_a_timestamped_folder_when_missing() {
        let dir = XDGPaths::psd_output_dir("hoodie", None);
        assert!(dir.starts_with(XDGPaths::data_dir()));
        let leaf = dir.file_name().expect("leaf dir");
        assert!(leaf
            .to_str()
            .expect("utf-8 leaf")
            .starts_with("hoodie-"));
    }

    #[test]
    fn manifest_dir_sits_under_data_dir() {
        assert_eq!(XDGPaths::manifest_dir(), XDGPaths::data_dir().join("manifest"));
    }
}
