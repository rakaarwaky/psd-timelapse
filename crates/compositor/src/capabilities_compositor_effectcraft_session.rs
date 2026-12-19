//! EffectCraft session capability.
//!
//! In PR1 the session is a skeleton: `connect` resolves the
//! `EffectcraftTransportConfig` to the internal transport enum, and
//! command methods return a not-yet-wired domain error. The
//! per-transport connection fields (McpStdio/BridgeTcp) land in
//! PR2/PR3; Subprocess mode delegates to the `run_effectcraft` helper
//! in PR5.
//!
//! Implements `ICompositorEffectcraftSessionProtocol` (AES403).

use crate::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol;
use crate::taxonomy_compositor_error::CompositorDomainError;
use psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig;
use serde_json::Value;
use std::path::Path;

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Internal runtime transport enum (owned by `EffectcraftSession`).
///
/// `Fake` is test-only and not part of `EffectcraftTransportConfig`; it
/// lands with the `EffectcraftSession::fake()` helper in PR4.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub enum EffectcraftTransport {
    /// Spawn a fresh `effectcraft-cli` per call (current behaviour).
    #[default]
    Subprocess,
    /// Persistent `effectcraft-cli mcp` over stdio (headless).
    McpStdio,
    /// Persistent TCP bridge to `effectcraft --control` GUI.
    BridgeTcp,
}

/// Persistent EffectCraft session.
///
/// Implements `ICompositorEffectcraftSessionProtocol`. The `connect`
/// helper resolves `EffectcraftTransportConfig` to `EffectcraftTransport`.
/// Production callers use `EffectcraftTransportConfig` only.
///
/// `Default` means not connected yet: the transport kind defaults to
/// `Subprocess`, and command methods report not-connected until
/// `connect` is called.
#[derive(Default, Debug)]
pub struct EffectcraftSession {
    /// Selected transport kind; read by every command method.
    transport: EffectcraftTransport,
}

/// Effect type unifying subprocess, MCP, and bridge failures.
///
/// Internal to the capabilities layer. Carries infrastructure payloads
/// (`io::Error`, `serde_json::Error`, `String`). Mapped to
/// `CompositorDomainError` at the `ICompositorEffectcraftSessionProtocol`
/// boundary.
///
/// In PR1 only `NotConnected` is produced; the remaining variants are
/// forward surface: `Mcp`/`Json`/`Timeout` by PR2, `Bridge` by PR3,
/// `Spawn` by PR2/PR5.
#[derive(Debug, thiserror::Error)]
pub enum EffectcraftError {
    #[error("spawn failed: {0}")]
    Spawn(std::io::Error),
    #[error("transport not connected")]
    NotConnected,
    #[error("MCP error: {0}")]
    Mcp(String),
    #[error("bridge error: {0}")]
    Bridge(String),
    #[error("JSON parse: {0}")]
    Json(serde_json::Error),
    #[error("IO: {0}")]
    Io(std::io::Error),
    #[error("timeout after {secs}s")]
    Timeout { secs: u64 },
}

impl From<EffectcraftError> for CompositorDomainError {
    fn from(e: EffectcraftError) -> Self {
        match e {
            EffectcraftError::Spawn(err) | EffectcraftError::Io(err) => {
                CompositorDomainError::Io(err.to_string())
            }
            other => CompositorDomainError::Validation(other.to_string()),
        }
    }
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl ICompositorEffectcraftSessionProtocol for EffectcraftSession {
    fn connect(
        &mut self,
        config: EffectcraftTransportConfig,
        addr: Option<&str>,
        token: Option<&str>,
    ) -> Result<(), CompositorDomainError> {
        // PR1: resolve config to the internal transport enum; McpStdio spawn
        // lands in PR2, BridgeTcp handshake in PR3, Subprocess delegation in PR5.
        match config {
            EffectcraftTransportConfig::Subprocess => {
                self.transport = EffectcraftTransport::Subprocess;
            }
            EffectcraftTransportConfig::McpStdio => {
                self.transport = EffectcraftTransport::McpStdio;
            }
            EffectcraftTransportConfig::BridgeTcp => {
                // PR3: handshake stores addr/token.
                let _ = (addr, token);
                self.transport = EffectcraftTransport::BridgeTcp;
            }
        }
        Ok(())
    }

    fn exec(&mut self, command: &str, params: Value) -> Result<Value, CompositorDomainError> {
        // PR1 skeleton: command dispatch is wired per-transport in PR2/PR3/PR5.
        let _ = (command, params, self.transport);
        Err(EffectcraftError::NotConnected.into())
    }

    fn batch(&mut self, steps: Vec<(String, Value)>) -> Result<Vec<Value>, CompositorDomainError> {
        let _ = (steps, self.transport);
        Err(EffectcraftError::NotConnected.into())
    }

    fn info(&mut self) -> Result<Value, CompositorDomainError> {
        let _ = self.transport;
        Err(EffectcraftError::NotConnected.into())
    }

    fn save(&mut self, ecproj_path: &Path) -> Result<(), CompositorDomainError> {
        let _ = (ecproj_path, self.transport);
        Err(EffectcraftError::NotConnected.into())
    }

    fn close(&mut self) -> Result<(), CompositorDomainError> {
        // PR1 skeleton: child/bridge teardown lands with the transports.
        let _ = self.transport;
        Ok(())
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────
impl EffectcraftSession {
    /// Return the resolved transport kind (observable after `connect`).
    #[must_use]
    pub fn transport(&self) -> EffectcraftTransport {
        self.transport
    }
}

// PR4 adds the `#[cfg(test)]` `fake()` helper.
