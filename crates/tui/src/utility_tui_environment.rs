//! `psd-tui` — Environment reads the TUI surface needs at launch.
//!
//! AES404: stateless free functions over the process environment. Centralising
//! the reads keeps every "what does the environment say" question in one file,
//! and keeps the fallbacks (`NO_COLOR` unset, transport default) explicit.

use psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig;

/// True when `NO_COLOR` is set to a non-empty value (DS-TUI-011).
#[must_use]
pub fn no_color_requested() -> bool {
    std::env::var_os("NO_COLOR").is_some_and(|value| !value.is_empty())
}

/// EffectCraft transport from `EFFECTCRAFT_TRANSPORT`, falling back to the default.
///
/// An unrecognised value falls back to `mcp-stdio`, matching the CLI flag
/// behaviour documented in `README.md`.
#[must_use]
pub fn transport_from_env() -> EffectcraftTransportConfig {
    std::env::var("EFFECTCRAFT_TRANSPORT")
        .ok()
        .and_then(|raw| EffectcraftTransportConfig::parse_cli_value(&raw, false).ok())
        .unwrap_or_default()
}

/// Workspace root: the process working directory, or `.` when it is unavailable.
#[must_use]
pub fn workspace_root() -> String {
    std::env::current_dir()
        .map(|path| path.to_string_lossy().into_owned())
        .unwrap_or_else(|_| ".".to_string())
}
