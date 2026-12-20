//! EffectCraft transport configuration value object.
//!
//! Shared taxonomy VO for selecting the persistent transport backend
//! used by `EffectcraftSession` (AES102 taxonomy suffix `vo`).
//!
//! Variants use kebab-case for serde (CLI/env friendly).

use serde::{Deserialize, Serialize};

/// Transport backend selection for EffectCraft operations.
///
/// The no-selection fallback default is `Subprocess`; the `effectcraft_mcp`
/// compositor Cargo feature flips the *compile-time* fallback to `McpStdio`
/// via `EffectcraftSession::resolve_transport_cli` (plan `d77e51ff` PR7).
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

impl EffectcraftTransportConfig {
    /// Return the kebab-case CLI/env wire form of this config.
    ///
    /// `Subprocess` → `"subprocess"`, `McpStdio` → `"mcp-stdio"`,
    /// `BridgeTcp` → `"bridge-tcp"`.
    pub fn as_cli_value(&self) -> &'static str {
        match self {
            EffectcraftTransportConfig::Subprocess => "subprocess",
            EffectcraftTransportConfig::McpStdio => "mcp-stdio",
            EffectcraftTransportConfig::BridgeTcp => "bridge-tcp",
        }
    }

    /// Parse a kebab-case CLI/env token into a transport config.
    ///
    /// Accepts the three documented variants plus `fake` (test-only marker
    /// for `EffectcraftSession::with_fake_transport()`); `fake` maps to
    /// `Subprocess` on the public enum, matching `resolve_transport`
    /// semantics. The optional `strip_json` flag mirrors
    /// `EffectcraftSession::effectcraft_transport_env_value` so JSON-quoted
    /// forms (`"mcp-stdio"`) parse in the shared single place. Unrecognized
    /// non-empty values yield `Err(value)`.
    pub fn parse_cli_value(
        raw: &str,
        strip_json: bool,
    ) -> Result<EffectcraftTransportConfig, String> {
        let value = Self::cli_value(raw, strip_json);
        Ok(match value.as_str() {
            "subprocess" => EffectcraftTransportConfig::Subprocess,
            "mcp-stdio" => EffectcraftTransportConfig::McpStdio,
            "bridge-tcp" => EffectcraftTransportConfig::BridgeTcp,
            // `fake` is test-only (plan d77e51ff PR6): the Fake variant is
            // not part of the public config enum; it resolves to
            // Subprocess here and is detected separately by
            // `EffectcraftSession::fake_transport_selected()`.
            "fake" => EffectcraftTransportConfig::Subprocess,
            _ => return Err(value),
        })
    }

    fn cli_value(raw: &str, strip_json: bool) -> String {
        let trimmed = raw.trim();
        if !strip_json {
            return trimmed.to_owned();
        }
        trimmed
            .strip_prefix('"')
            .and_then(|s| s.strip_suffix('"'))
            .map(str::to_owned)
            .unwrap_or_else(|| trimmed.to_owned())
    }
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
    fn parse_cli_value_accepts_kebab_variants() {
        for (raw, expected) in [
            ("subprocess", EffectcraftTransportConfig::Subprocess),
            ("mcp-stdio", EffectcraftTransportConfig::McpStdio),
            ("bridge-tcp", EffectcraftTransportConfig::BridgeTcp),
            // `fake` (test-only, plan d77e51ff PR6) maps to Subprocess on
            // the public config enum.
            ("fake", EffectcraftTransportConfig::Subprocess),
        ] {
            assert_eq!(
                EffectcraftTransportConfig::parse_cli_value(raw, true),
                Ok(expected),
                "parse_cli_value({raw:?}, true) must resolve to {expected:?}"
            );
        }
        // JSON-quoted forms are accepted with strip_json = true.
        assert_eq!(
            EffectcraftTransportConfig::parse_cli_value(r#""mcp-stdio""#, true),
            Ok(EffectcraftTransportConfig::McpStdio)
        );
        // Without strip_json the quoted form is unrecognized.
        assert!(EffectcraftTransportConfig::parse_cli_value(r#""mcp-stdio""#, false).is_err());
        // Unrecognized non-empty values are rejected.
        assert!(EffectcraftTransportConfig::parse_cli_value("bogus", true).is_err());
        assert!(EffectcraftTransportConfig::parse_cli_value("bogus", false).is_err());
        // Whitespace is tolerated.
        assert_eq!(
            EffectcraftTransportConfig::parse_cli_value("  mcp-stdio  ", true),
            Ok(EffectcraftTransportConfig::McpStdio)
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
