//! EffectCraft transport configuration value object.
//!
//! Shared taxonomy VO for selecting the persistent transport backend
//! used by `EffectcraftSession` (AES102 taxonomy suffix `vo`).
//!
//! Variants use kebab-case for serde (CLI/env friendly).

use serde::{Deserialize, Serialize};

/// Transport backend selection for EffectCraft operations.
///
/// The default transport is `McpStdio` (plan `d77e51ff` PR8); `Subprocess`
/// is used on explicit selection (`--effectcraft-transport subprocess` or
/// `EFFECTCRAFT_TRANSPORT=subprocess`) or automatic fallback when
/// persistent connect/spawn fails.
///
/// Serde/CLI wire form (kebab-case): `subprocess`, `mcp-stdio`,
/// `bridge-tcp`, `fake` (mirrored in `DATA.md`).
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "kebab-case")]
pub enum EffectcraftTransportConfig {
    /// Fresh `effectcraft-cli` process per command (explicit selection or fallback).
    Subprocess,
    /// Persistent stdio-based JSON-RPC 2.0 (headless, default).
    #[default]
    McpStdio,
    /// Persistent TCP bridge to `effectcraft --control` GUI (desktop).
    BridgeTcp,
    /// In-memory transport for tests and `--effectcraft-transport fake`.
    Fake,
}

impl EffectcraftTransportConfig {
    /// Return the kebab-case CLI/env wire form of this config.
    ///
    /// `Subprocess` → `"subprocess"`, `McpStdio` → `"mcp-stdio"`,
    /// `BridgeTcp` → `"bridge-tcp"`, `Fake` → `"fake"`.
    pub fn as_cli_value(&self) -> &'static str {
        match self {
            EffectcraftTransportConfig::Subprocess => "subprocess",
            EffectcraftTransportConfig::McpStdio => "mcp-stdio",
            EffectcraftTransportConfig::BridgeTcp => "bridge-tcp",
            EffectcraftTransportConfig::Fake => "fake",
        }
    }

    /// Parse a kebab-case CLI/env token into a transport config.
    ///
    /// Accepts `subprocess`, `mcp-stdio`, `bridge-tcp`, and `fake`.
    /// When `strip_json` is `true`, JSON-quoted forms (`"mcp-stdio"`)
    /// are unwrapped before matching. Unrecognized or empty values
    /// yield `Err(value)`.
    pub fn parse_cli_value(
        raw: &str,
        strip_json: bool,
    ) -> Result<EffectcraftTransportConfig, String> {
        let value = Self::cli_value(raw, strip_json);
        Ok(match value.as_str() {
            "subprocess" => EffectcraftTransportConfig::Subprocess,
            "mcp-stdio" => EffectcraftTransportConfig::McpStdio,
            "bridge-tcp" => EffectcraftTransportConfig::BridgeTcp,
            "fake" => EffectcraftTransportConfig::Fake,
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
    fn default_resolves_to_mcp_stdio() {
        assert_eq!(
            EffectcraftTransportConfig::default(),
            EffectcraftTransportConfig::McpStdio
        );
    }

    #[test]
    fn parse_cli_value_accepts_kebab_variants() {
        for (raw, expected) in [
            ("subprocess", EffectcraftTransportConfig::Subprocess),
            ("mcp-stdio", EffectcraftTransportConfig::McpStdio),
            ("bridge-tcp", EffectcraftTransportConfig::BridgeTcp),
            ("fake", EffectcraftTransportConfig::Fake),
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
        // Empty and unrecognized values are rejected.
        assert_eq!(
            EffectcraftTransportConfig::parse_cli_value("", false),
            Err(String::new())
        );
        assert_eq!(
            EffectcraftTransportConfig::parse_cli_value("   ", true),
            Err(String::new())
        );
        assert!(EffectcraftTransportConfig::parse_cli_value("bogus", true).is_err());
        assert!(EffectcraftTransportConfig::parse_cli_value("bogus", false).is_err());
        // Whitespace is tolerated.
        assert_eq!(
            EffectcraftTransportConfig::parse_cli_value("  mcp-stdio  ", true),
            Ok(EffectcraftTransportConfig::McpStdio)
        );
    }

    #[test]
    fn as_cli_value_round_trips_with_parse_cli_value() {
        for (config, expected) in [
            (EffectcraftTransportConfig::Subprocess, "subprocess"),
            (EffectcraftTransportConfig::McpStdio, "mcp-stdio"),
            (EffectcraftTransportConfig::BridgeTcp, "bridge-tcp"),
            (EffectcraftTransportConfig::Fake, "fake"),
        ] {
            let cli = config.as_cli_value();
            assert_eq!(cli, expected);
            assert_eq!(
                EffectcraftTransportConfig::parse_cli_value(cli, false),
                Ok(config)
            );
        }
    }

    #[test]
    fn serde_round_trips_use_kebab_case() {
        for config in [
            EffectcraftTransportConfig::Subprocess,
            EffectcraftTransportConfig::McpStdio,
            EffectcraftTransportConfig::BridgeTcp,
            EffectcraftTransportConfig::Fake,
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
                EffectcraftTransportConfig::Fake => {
                    assert_eq!(json, "\"fake\"");
                }
            }
            let back: EffectcraftTransportConfig =
                serde_json::from_str(&json).expect("deserialize");
            assert_eq!(back, config);
        }
    }
}
