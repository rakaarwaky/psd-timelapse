//! EffectCraft session: persistent transport layer for driving EffectCraft.
//!
//! Replaces per-call `effectcraft-cli` subprocess invocations with one
//! long-lived connection. The transport is selected via
//! [`EffectcraftTransportConfig`] (shared crate); the internal
//! [`EffectcraftTransport`] adds a test-only `Fake` variant.

use std::collections::HashMap;
use std::io::BufReader;
use std::path::Path;
use std::process::Child;
use std::sync::mpsc;

use serde_json::Value;

use psd_shared::EffectcraftTransportConfig;

use crate::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol;
use crate::taxonomy_compositor_error::CompositorDomainError;

// ─── Block 1: Types ─────────────────────────────────────────────────────────

/// Transport for EffectCraft operations.
///
/// This is the *internal runtime* enum owned by `EffectcraftSession`
/// (compositor crate). `Fake` is test-only and intentionally NOT part of
/// the user-facing `EffectcraftTransportConfig` (shared crate) — tests
/// select `Fake` directly through the `#[cfg(test)]`
/// `EffectcraftSession::fake()` helper, while production code and user
/// configuration always use `EffectcraftTransportConfig` as the public
/// entry point.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum EffectcraftTransport {
    /// Spawn `effectcraft-cli` per call (current behaviour).
    Subprocess,
    /// Persistent `effectcraft-cli mcp` over stdio (headless, default for CI).
    McpStdio,
    /// Persistent TCP bridge to `effectcraft --control PORT` (desktop GUI).
    BridgeTcp,
    /// In-memory transport for tests; test-only, no user selection.
    Fake,
}

/// Persistent EffectCraft session.
///
/// Implemented over `ICompositorEffectcraftSessionProtocol` (Block 2). The
/// `connect` helper resolves `EffectcraftTransportConfig` →
/// `EffectcraftTransport`; all production callers only ever name
/// `EffectcraftTransportConfig`.
pub struct EffectcraftSession {
    transport: EffectcraftTransport,
    child: Option<Child>,
    stdin: Option<std::process::ChildStdin>,
    reader: Option<BufReader<std::process::ChildStdout>>,
    next_id: u64,
    /// TCP bridge fields (used when transport == BridgeTcp).
    bridge_addr: Option<String>,
    bridge_token: Option<String>,
    /// MCP request/response correlation.
    pending: HashMap<u64, mpsc::Sender<Value>>,
}

impl Default for EffectcraftSession {
    fn default() -> Self {
        Self {
            transport: EffectcraftTransport::Subprocess,
            child: None,
            stdin: None,
            reader: None,
            next_id: 0,
            bridge_addr: None,
            bridge_token: None,
            pending: HashMap::new(),
        }
    }
}

/// Error type unifying subprocess, MCP, and bridge failures.
///
/// Internal to the capabilities layer. Carries infrastructure payloads
/// (`io::Error`, `serde_json::Error`, `String`) — legal here (AES401's
/// primitive ban applies to taxonomy `_error` files, not capabilities).
/// Mapped to `CompositorDomainError` at the protocol boundary (Block 2).
#[derive(Debug, thiserror::Error)]
pub enum EffectcraftError {
    /// The `effectcraft-cli` process failed to spawn.
    #[error("spawn failed: {0}")]
    Spawn(std::io::Error),
    /// A command was issued before `connect`.
    #[error("transport not connected")]
    NotConnected,
    /// JSON-RPC error returned by the MCP server.
    #[error("MCP error: {0}")]
    Mcp(String),
    /// TCP bridge handshake or I/O failure.
    #[error("bridge error: {0}")]
    Bridge(String),
    /// JSON payload failed to parse.
    #[error("JSON parse: {0}")]
    Json(serde_json::Error),
    /// I/O failure on the transport.
    #[error("IO: {0}")]
    Io(std::io::Error),
    /// The transport read timed out.
    #[error("timeout after {secs}s")]
    Timeout { secs: u64 },
}

impl From<EffectcraftError> for CompositorDomainError {
    fn from(e: EffectcraftError) -> Self {
        CompositorDomainError::Validation(e.to_string())
    }
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl ICompositorEffectcraftSessionProtocol for EffectcraftSession {
    /// Connect a session using the user-facing config enum.
    fn connect(
        &mut self,
        config: EffectcraftTransportConfig,
        addr: Option<&str>,
        token: Option<&str>,
    ) -> Result<(), CompositorDomainError> {
        // PR 2 (McpStdio), PR 3 (BridgeTcp), and PR 4 (Fake) implement
        // the real transport bodies. PR 1 is a skeleton: record the
        // configuration and return `Ok`.
        self.transport = match config {
            EffectcraftTransportConfig::Subprocess => EffectcraftTransport::Subprocess,
            EffectcraftTransportConfig::McpStdio => EffectcraftTransport::McpStdio,
            EffectcraftTransportConfig::BridgeTcp => EffectcraftTransport::BridgeTcp,
        };
        self.bridge_addr = addr.map(ToString::to_string);
        self.bridge_token = token.map(ToString::to_string);
        Ok(())
    }

    /// Execute one engine command.
    fn exec(&mut self, command: &str, params: Value) -> Result<Value, CompositorDomainError> {
        let _ = (command, params, &mut self.next_id); // PR 2/3/4 implement.
        Ok(Value::Null)
    }

    /// Execute a sequence of engine commands atomically.
    fn batch(&mut self, steps: Vec<(String, Value)>) -> Result<Vec<Value>, CompositorDomainError> {
        let _ = steps; // PR 2/3/4 implement.
        Ok(Vec::new())
    }

    /// Return session state as a JSON value.
    fn info(&mut self) -> Result<Value, CompositorDomainError> {
        Ok(Value::Null)
    }

    /// Persist the active project to `ecproj_path`.
    fn save(&mut self, ecproj_path: &Path) -> Result<(), CompositorDomainError> {
        let _ = ecproj_path; // PR 2/3/4 implement.
        Ok(())
    }

    /// Disconnect and release all transport resources.
    fn close(&mut self) -> Result<(), CompositorDomainError> {
        self.child = None;
        self.stdin = None;
        self.reader = None;
        self.pending.clear();
        Ok(())
    }
}

// ─── Test helpers ───────────────────────────────────────────────────────────

#[cfg(test)]
impl EffectcraftSession {
    /// Construct an in-memory fake session for tests.
    pub fn fake() -> Self {
        Self {
            transport: EffectcraftTransport::Fake,
            ..Default::default()
        }
    }
}
