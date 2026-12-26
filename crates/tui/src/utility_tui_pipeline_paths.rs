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

/// `.debug/<psd-stem>` at the process cwd (same as `debug animator` in the
/// CLI), resolved to an absolute path so EffectCraft transports accept it.
#[must_use]
pub fn pipeline_work_dir(psd_path: &str) -> PathBuf {
    let cwd = std::env::current_dir().unwrap_or_else(|_| PathBuf::from("."));
    let stem = Path::new(psd_path)
        .file_stem()
        .map(|s| s.to_string_lossy().into_owned())
        .unwrap_or_else(|| "unknown".to_string());
    cwd.join(".debug").join(stem)
}
