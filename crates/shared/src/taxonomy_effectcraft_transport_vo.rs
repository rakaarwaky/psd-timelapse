//! EffectCraft transport selection vocabulary (taxonomy layer).
//!
//! User-facing selection of how the compositor drives EffectCraft. Serde
//! naming is kebab-case so JSON, CLI flags, and env vars all spell it the
//! same way. This enum deliberately has no test-only variant: users can
//! never select an in-memory fake.

use serde::{Deserialize, Serialize};

/// How the compositor talks to EffectCraft.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "kebab-case")]
pub enum EffectcraftTransportConfig {
    /// Spawn a fresh `effectcraft-cli` process per command (current behaviour).
    #[default]
    Subprocess,
    /// One persistent `effectcraft-cli mcp` process over stdio.
    McpStdio,
    /// One persistent TCP connection to the EffectCraft GUI control server.
    BridgeTcp,
}
