//! `psd-tui` — Path mechanics for the debug pipeline.
//!
//! AES404: stateless free functions that mirror what `debug scripting` and
//! `debug animator` derive, so the Pipeline tab writes its artifacts beside the
//! input PSD exactly like the CLI does (DS-TUI-005).

use std::path::{Path, PathBuf};

/// `<stem>.manifest.json` next to the input PSD (same as `debug scripting`).
#[must_use]
pub fn manifest_path_for(input_path: &str) -> String {
    Path::new(input_path)
        .with_extension("manifest.json")
        .to_string_lossy()
        .into_owned()
}

/// `.psd-timelapse-debug` next to the input PSD (same as `debug animator`).
#[must_use]
pub fn pipeline_work_dir(psd_path: &str) -> PathBuf {
    Path::new(psd_path)
        .parent()
        .filter(|parent| !parent.as_os_str().is_empty())
        .unwrap_or_else(|| Path::new("."))
        .join(".psd-timelapse-debug")
}
