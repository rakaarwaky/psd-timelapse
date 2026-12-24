//! EffectCraft transport configuration value object.
//!
//! Shared taxonomy VO for selecting the persistent transport backend
//! used by `EffectcraftSession` (AES102 taxonomy suffix `vo`).
//!
//! Variants use kebab-case for serde (CLI/env friendly).

use serde::{Deserialize, Serialize};

/// Transport backend selection for EffectCraft operations.
///
/// Production uses `McpStdio` (persistent headless JSON-RPC 2.0 over
/// stdio, the default). `Fake` is an in-memory transport reserved for
/// tests; it is selected explicitly via `EffectcraftSession::
/// with_fake_transport()`.
///
/// Serde/CLI wire form (kebab-case): `mcp-stdio`, `fake` (mirrored in
/// `DATA.md`).
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "kebab-case")]
pub enum EffectcraftTransportConfig {
    /// Persistent stdio-based JSON-RPC 2.0 (headless, default).
    #[default]
    McpStdio,
    /// In-memory transport for tests; no process, no network.
    Fake,
}

impl EffectcraftTransportConfig {
    /// Return the kebab-case CLI/env wire form of this config.
    ///
    /// `McpStdio` → `"mcp-stdio"`, `Fake` → `"fake"`.
    pub fn as_cli_value(&self) -> &'static str {
        match self {
            EffectcraftTransportConfig::McpStdio => "mcp-stdio",
            EffectcraftTransportConfig::Fake => "fake",
        }
    }

    /// Parse a kebab-case CLI/env token into a transport config.
    ///
    /// Accepts `mcp-stdio` and `fake`. When `strip_json` is `true`,
    /// JSON-quoted forms (`"mcp-stdio"`) are unwrapped before
    /// matching. Unrecognized or empty values yield `Err(value)`.
    pub fn parse_cli_value(
        raw: &str,
        strip_json: bool,
    ) -> Result<EffectcraftTransportConfig, String> {
        let value = Self::cli_value(raw, strip_json);
        Ok(match value.as_str() {
            "mcp-stdio" => EffectcraftTransportConfig::McpStdio,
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
            ("mcp-stdio", EffectcraftTransportConfig::McpStdio),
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
            (EffectcraftTransportConfig::McpStdio, "mcp-stdio"),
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
            EffectcraftTransportConfig::McpStdio,
            EffectcraftTransportConfig::Fake,
        ] {
            let json = serde_json::to_string(&config).expect("serialize");
            match config {
                EffectcraftTransportConfig::McpStdio => {
                    assert_eq!(json, "\"mcp-stdio\"");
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
