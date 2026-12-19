//! EffectCraft session capability.
//!
//! Persistent EffectCraft session that owns the transport connection
//! (McpStdio or BridgeTcp) or the child process (Subprocess). Implements
//! `ICompositorEffectcraftSessionProtocol` (AES403). In PR1 the session is
//! a skeleton: `connect` resolves the config to the internal transport
//! enum, and command methods return a not-yet-wired domain error until
//! the McpStdio/BridgeTcp/Fake transports land in PR2/PR3/PR4.
//! Subprocess mode delegates to the `run_effectcraft` helper in PR5.

use crate::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol;
use crate::taxonomy_compositor_error::CompositorDomainError;
use psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig;
use serde_json::Value;
use std::io::BufReader;
use std::path::Path;
use std::process::Child;

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Internal runtime transport enum (owned by `EffectcraftSession`).
///
/// `Fake` is test-only and not part of `EffectcraftTransportConfig`.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub enum EffectcraftTransport {
    /// Spawn `effectcraft-cli` per call (current behaviour).
    #[default]
    Subprocess,
    /// Persistent `effectcraft-cli mcp` over stdio (headless).
    McpStdio,
    /// Persistent TCP bridge to `effectcraft --control` GUI.
    BridgeTcp,
    /// In-memory transport for tests (test-only).
    Fake,
}

/// Persistent EffectCraft session.
///
/// Implements `ICompositorEffectcraftSessionProtocol`. The `connect`
/// helper resolves `EffectcraftTransportConfig` to `EffectcraftTransport`.
/// Production callers use `EffectcraftTransportConfig` only.
#[derive(Default)]
pub struct EffectcraftSession {
    transport: EffectcraftTransport,
    // Subprocess handles land in PR5, MCP id tracking in PR2, bridge
    // handshake in PR3, and pending-response routing in PR2/PR3.
    #[allow(dead_code)]
    child: Option<Child>,
    #[allow(dead_code)]
    stdin: Option<std::process::ChildStdin>,
    #[allow(dead_code)]
    reader: Option<BufReader<std::process::ChildStdout>>,
    #[allow(dead_code)]
    next_id: u64,
    bridge_addr: Option<String>,
    bridge_token: Option<String>,
    #[allow(dead_code)]
    pending: std::collections::HashMap<u64, std::sync::mpsc::Sender<Value>>,
}

impl EffectcraftSession {
    /// Internal: mark the transport as connected.
    fn set_transport(&mut self, transport: EffectcraftTransport) {
        self.transport = transport;
    }

    /// Internal: current transport kind.
    fn transport(&self) -> EffectcraftTransport {
        self.transport
    }
}

/// Effect type unifying subprocess, MCP, and bridge failures.
///
/// Internal to the capabilities layer. Carries infrastructure payloads
/// (`io::Error`, `serde_json::Error`, `String`). Mapped to
/// `CompositorDomainError` at the `ICompositorEffectcraftSessionProtocol`
/// boundary.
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
            EffectcraftError::Io(err) => CompositorDomainError::Io(err.to_string()),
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
                self.set_transport(EffectcraftTransport::Subprocess)
            }
            EffectcraftTransportConfig::McpStdio => {
                self.set_transport(EffectcraftTransport::McpStdio)
            }
            EffectcraftTransportConfig::BridgeTcp => {
                self.bridge_addr = addr.map(ToString::to_string);
                self.bridge_token = token.map(ToString::to_string);
                self.set_transport(EffectcraftTransport::BridgeTcp);
            }
        }
        Ok(())
    }

    fn exec(&mut self, command: &str, params: Value) -> Result<Value, CompositorDomainError> {
        // PR1 skeleton: command dispatch is wired per-transport in PR2/PR3/PR5.
        let _ = (command, params);
        Err(EffectcraftError::NotConnected.into())
    }

    fn batch(&mut self, steps: Vec<(String, Value)>) -> Result<Vec<Value>, CompositorDomainError> {
        let _ = steps;
        Err(EffectcraftError::NotConnected.into())
    }

    fn info(&mut self) -> Result<Value, CompositorDomainError> {
        Err(EffectcraftError::NotConnected.into())
    }

    fn save(&mut self, ecproj_path: &Path) -> Result<(), CompositorDomainError> {
        let _ = ecproj_path;
        Err(EffectcraftError::NotConnected.into())
    }

    fn close(&mut self) -> Result<(), CompositorDomainError> {
        // PR1 skeleton: child/bridge teardown lands with the transports.
        let _ = self.transport();
        Ok(())
    }
}
