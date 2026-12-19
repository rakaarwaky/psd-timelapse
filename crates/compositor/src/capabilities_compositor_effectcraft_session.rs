//! EffectCraft session: persistent transport layer for driving EffectCraft.
//!
//! Replaces per-call `effectcraft-cli` subprocess invocations with one
//! long-lived connection. The transport is selected via
//! [`EffectcraftTransportConfig`] (shared crate); the internal
//! [`EffectcraftTransport`] adds a test-only `Fake` variant.

use std::path::Path;

use serde_json::Value;

use psd_shared::EffectcraftTransportConfig;

use crate::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol;
use crate::taxonomy_compositor_error::CompositorDomainError;

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Transport for EffectCraft operations.
///
/// This is the *internal runtime* enum owned by `EffectcraftSession`
/// (compositor crate). `Fake` is test-only and intentionally NOT part of
/// the user-facing `EffectcraftTransportConfig` (shared crate) — tests
/// select `Fake` directly, while production code and user configuration
/// always use `EffectcraftTransportConfig` as the public entry point.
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
    /// TCP bridge fields (used when transport == BridgeTcp).
    bridge_addr: Option<String>,
    bridge_token: Option<String>,
}

impl Default for EffectcraftSession {
    fn default() -> Self {
        Self {
            transport: EffectcraftTransport::Subprocess,
            bridge_addr: None,
            bridge_token: None,
        }
    }
}

/// Test-only constructor for the in-memory transport.
///
/// Documentation convention: this helper is test-only; production code
/// always starts from `Default` + `connect`. It is intentionally public
/// so that dedicated test files in `tests/` can import it without
/// requiring `#[cfg(test)]` visibility through the lib boundary.
impl EffectcraftSession {
    pub fn fake() -> Self {
        Self {
            transport: EffectcraftTransport::Fake,
            bridge_addr: None,
            bridge_token: None,
        }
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
        self.transport = match config {
            EffectcraftTransportConfig::Subprocess => EffectcraftTransport::Subprocess,
            EffectcraftTransportConfig::McpStdio => EffectcraftTransport::McpStdio,
            EffectcraftTransportConfig::BridgeTcp => EffectcraftTransport::BridgeTcp,
        };
        // Bridge fields only apply to the BridgeTcp transport.
        if matches!(self.transport, EffectcraftTransport::BridgeTcp) {
            self.bridge_addr = addr.map(ToString::to_string);
            self.bridge_token = token.map(ToString::to_string);
        } else {
            self.bridge_addr = None;
            self.bridge_token = None;
        }
        Ok(())
    }

    /// Execute one engine command.
    fn exec(&mut self, _command: &str, _params: Value) -> Result<Value, CompositorDomainError> {
        Ok(Value::Null) // PR 2/3/4 implement.
    }

    /// Execute a sequence of engine commands atomically.
    fn batch(&mut self, _steps: Vec<(String, Value)>) -> Result<Vec<Value>, CompositorDomainError> {
        Ok(Vec::new()) // PR 2/3/4 implement.
    }

    /// Return session state as a JSON value.
    fn info(&mut self) -> Result<Value, CompositorDomainError> {
        Ok(Value::Null)
    }

    /// Persist the active project to `ecproj_path`.
    fn save(&mut self, _ecproj_path: &Path) -> Result<(), CompositorDomainError> {
        Ok(()) // PR 2/3/4 implement.
    }

    /// Disconnect and release all transport resources.
    fn close(&mut self) -> Result<(), CompositorDomainError> {
        self.bridge_addr = None;
        self.bridge_token = None;
        Ok(())
    }
}

// ─── Block 3: Module Helpers ─────────────────────────────────────────────────
//
// This block is intentionally left empty; test-only helpers are placed in
// dedicated test files to keep the capability source free of test-only code.
