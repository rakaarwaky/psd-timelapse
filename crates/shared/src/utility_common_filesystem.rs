//! Timestamp formatting and manifest file helpers.

use std::fs;
use std::path::{Path, PathBuf};

use chrono::Utc;

use crate::taxonomy_xdg_paths_vo::XDGPaths;

/// Timestamp format for manifest files: `20261228_105106`.
pub const MANIFEST_TIMESTAMP_FORMAT: &str = "%Y%m%d_%H%M%S";

/// Return the current UTC time formatted with `MANIFEST_TIMESTAMP_FORMAT`.
#[must_use]
pub fn manifest_timestamp() -> String {
    Utc::now().format(MANIFEST_TIMESTAMP_FORMAT).to_string()
}

/// Return true when `path_value` names a directory output target.
#[must_use]
pub fn is_directory_output(path_value: &str) -> bool {
    let path = Path::new(path_value);
    path.is_dir() || path_value.ends_with('/') || path_value.ends_with(std::path::MAIN_SEPARATOR)
}

/// Resolve the output path for a manifest JSON artifact.
///
/// - no `output_path` + PSD stem → `<psd_output_dir(stem)>/manifest/<stem_name>.json`
/// - no `output_path` + no PSD stem → `<manifest_dir>/<stem_name>-<timestamp>.json`
/// - directory `output_path` → `<dir>/<stem_name>-<psd_stem|timestamp>.json`
/// - file `output_path` → the path as given
#[must_use]
pub fn resolve_manifest_output(
    stem_name: &str,
    output_path: Option<&str>,
    psd_stem: Option<&str>,
    timestamp: Option<&str>,
) -> PathBuf {
    let Some(path_value) = output_path else {
        if let Some(stem) = psd_stem {
            return XDGPaths::psd_output_dir(stem, timestamp)
                .join("manifest")
                .join(format!("{stem_name}.json"));
        }
        let ts = timestamp
            .map(str::to_owned)
            .unwrap_or_else(manifest_timestamp);
        return XDGPaths::manifest_dir().join(format!("{stem_name}-{ts}.json"));
    };

    let path = Path::new(path_value);
    if is_directory_output(path_value) {
        let filename = match psd_stem {
            Some(stem) => format!("{stem_name}-{stem}.json"),
            None => {
                let ts = timestamp
                    .map(str::to_owned)
                    .unwrap_or_else(manifest_timestamp);
                format!("{stem_name}-{ts}.json")
            }
        };
        return path.join(filename);
    }
    path.to_path_buf()
}

/// Create parent directories as needed and atomically write `json` to `path`.
///
/// Writes to a sibling tmp file then renames into place (the same pattern as
/// the job ledger) so a crash or concurrent reader never observes a partially
/// written manifest (BE-S2-005).
///
/// On failure returns the failing stage (`"create_dir"` or `"write"`) and the
/// underlying I/O error so callers can format their domain error message.
pub fn write_json_artifact(path: &Path, json: &str) -> Result<(), (&'static str, std::io::Error)> {
    if let Some(parent) = path.parent().filter(|p| !p.as_os_str().is_empty()) {
        fs::create_dir_all(parent).map_err(|error| ("create_dir", error))?;
    }
    let tmp = path.with_extension(format!("json.tmp.{}", std::process::id()));
    fs::write(&tmp, json).map_err(|error| {
        let _ = fs::remove_file(&tmp);
        ("write", error)
    })?;
    fs::rename(&tmp, path).map_err(|error| {
        let _ = fs::remove_file(&tmp);
        ("write", error)
    })
}
