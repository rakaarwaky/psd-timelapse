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

/// EffectCraft transport from `EFFECTCRAFT_TRANSPORT`, falling back to the
/// default.
///
/// An unrecognised non-empty value prints a warning naming the value and the
/// `mcp-stdio` fallback on stderr (SA-S5-006); an empty or unset variable
/// selects the default silently. This differs from the CLI flag behaviour:
/// an invalid `--effectcraft-transport` value exits 1.
#[must_use]
pub fn transport_from_env() -> EffectcraftTransportConfig {
    match std::env::var("EFFECTCRAFT_TRANSPORT") {
        Ok(raw) if !raw.trim().is_empty() => {
            match EffectcraftTransportConfig::parse_cli_value(&raw, false) {
                Ok(config) => config,
                Err(_err) => {
                    eprintln!(
                        "warning: invalid EFFECTCRAFT_TRANSPORT value {raw:?}; falling back to mcp-stdio"
                    );
                    EffectcraftTransportConfig::default()
                }
            }
        }
        _ => EffectcraftTransportConfig::default(),
    }
}

/// Workspace root: the process working directory, or `.` when it is unavailable.
#[must_use]
pub fn workspace_root() -> String {
    std::env::current_dir()
        .map(|path| path.to_string_lossy().into_owned())
        .unwrap_or_else(|_| ".".to_string())
}
