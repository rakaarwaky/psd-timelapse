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
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "kebab-case")]
pub enum EffectcraftTransportConfig {
    /// Current: fresh `effectcraft-cli` process per command (subprocess).
    Subprocess,
    /// Persistent stdio-based JSON-RPC 2.0 (headless, default for CI).
    McpStdio,
    /// Persistent TCP bridge to `effectcraft --control` GUI (desktop).
    BridgeTcp,
}

impl Default for EffectcraftTransportConfig {
    fn default() -> Self {
        Self::Subprocess
    }
}
