//! EffectCraft transport configuration value object.
//!
//! Shared taxonomy VO for selecting the persistent transport backend
//! used by `EffectcraftSession` (AES102 taxonomy suffix `vo`).
//!
//! Variants use kebab-case for serde (CLI/env friendly).

use serde::{Deserialize, Serialize};

/// Transport backend selection for EffectCraft operations.
///
/// Default transport is `Subprocess` (no behaviour change in PR1).
///
/// Serde/CLI wire form (kebab-case): `subprocess`, `mcp-stdio`,
/// `bridge-tcp` (mirrored in `DATA.md`).
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "kebab-case")]
pub enum EffectcraftTransportConfig {
    /// Current: fresh `effectcraft-cli` process per command (subprocess).
    #[default]
    Subprocess,
    /// Persistent stdio-based JSON-RPC 2.0 (headless, default for CI).
    McpStdio,
    /// Persistent TCP bridge to `effectcraft --control` GUI (desktop).
    BridgeTcp,
}

#[cfg(test)]
mod tests {
    use super::EffectcraftTransportConfig;

    #[test]
    fn default_resolves_to_subprocess() {
        assert_eq!(
            EffectcraftTransportConfig::default(),
            EffectcraftTransportConfig::Subprocess
        );
    }

    #[test]
    fn serde_round_trips_use_kebab_case() {
        for config in [
            EffectcraftTransportConfig::Subprocess,
            EffectcraftTransportConfig::McpStdio,
            EffectcraftTransportConfig::BridgeTcp,
        ] {
            let json = serde_json::to_string(&config).expect("serialize");
            match config {
                EffectcraftTransportConfig::Subprocess => {
                    assert_eq!(json, "\"subprocess\"");
                }
                EffectcraftTransportConfig::McpStdio => {
                    assert_eq!(json, "\"mcp-stdio\"");
                }
                EffectcraftTransportConfig::BridgeTcp => {
                    assert_eq!(json, "\"bridge-tcp\"");
                }
            }
            let back: EffectcraftTransportConfig =
                serde_json::from_str(&json).expect("deserialize");
            assert_eq!(back, config);
        }
    }
}
