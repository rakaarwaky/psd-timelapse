//! EffectCraft session capability.
//!
//! `connect` resolves the `EffectcraftTransportConfig` to the internal
//! transport enum. The `Fake` transport is a ready-to-use in-memory
//! session (PR4): `exec`/`batch`/`info`/`save` operate on the
//! in-memory `state` map so tests never need `effectcraft-cli` on
//! PATH. The per-transport connection fields (McpStdio/BridgeTcp)
//! land in PR2/PR3; Subprocess mode delegates to the `run_effectcraft`
//! helper in PR5.
//!
//! Implements `ICompositorEffectcraftSessionProtocol` (AES403).

use std::collections::HashMap;
use std::io::Write;
use std::path::Path;

use serde_json::{Value, json};

use crate::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol;
use crate::taxonomy_compositor_error::CompositorDomainError;
use psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig;

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Internal runtime transport enum (owned by `EffectcraftSession`).
///
/// `Fake` is test-only and not part of `EffectcraftTransportConfig`;
/// tests select it through the `EffectcraftSession::with_fake_transport()`
/// helper (plan `d77e51ff` §2), so production code and user
/// configuration never name it.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub enum EffectcraftTransport {
    /// Spawn a fresh `effectcraft-cli` per call (current behaviour).
    #[default]
    Subprocess,
    /// Persistent `effectcraft-cli mcp` over stdio (headless).
    McpStdio,
    /// Persistent TCP bridge to `effectcraft --control` GUI.
    BridgeTcp,
    /// In-memory transport for tests; no process, no network.
    Fake,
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
///
/// Under `Fake` the `state` map holds the in-memory project
/// (plan `d77e51ff` §2): `exec`/`batch` mutate it, `info` serialises
/// it, `save` writes it to disk. The map stays empty for the other
/// transports until PR2/PR3/PR5 wire them.
#[derive(Default, Debug)]
pub struct EffectcraftSession {
    /// Selected transport kind; read by every command method.
    transport: EffectcraftTransport,
    /// In-memory project state, active when `transport == Fake`.
    state: HashMap<String, Value>,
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
        let transport = match config {
            EffectcraftTransportConfig::Subprocess => EffectcraftTransport::Subprocess,
            EffectcraftTransportConfig::McpStdio => EffectcraftTransport::McpStdio,
            EffectcraftTransportConfig::BridgeTcp => {
                // PR3: handshake stores addr/token.
                let _ = (addr, token);
                EffectcraftTransport::BridgeTcp
            }
        };
        self.transport = transport;
        Ok(())
    }

    fn exec(&mut self, command: &str, params: Value) -> Result<Value, CompositorDomainError> {
        if self.transport == EffectcraftTransport::Fake {
            return Ok(self.fake_exec(command, params));
        }
        // PR1 skeleton: command dispatch is wired per-transport in PR2/PR3/PR5.
        let _ = (command, params, self.transport);
        Err(EffectcraftError::NotConnected.into())
    }

    fn batch(&mut self, steps: Vec<(String, Value)>) -> Result<Vec<Value>, CompositorDomainError> {
        if self.transport == EffectcraftTransport::Fake {
            let results = steps
                .into_iter()
                .map(|(command, params)| self.fake_exec(&command, params))
                .collect();
            return Ok(results);
        }
        let _ = (steps, self.transport);
        Err(EffectcraftError::NotConnected.into())
    }

    fn info(&mut self) -> Result<Value, CompositorDomainError> {
        if self.transport == EffectcraftTransport::Fake {
            return Ok(Value::Object(self.state.clone().into_iter().collect()));
        }
        let _ = self.transport;
        Err(EffectcraftError::NotConnected.into())
    }

    fn save(&mut self, ecproj_path: &Path) -> Result<(), CompositorDomainError> {
        if self.transport == EffectcraftTransport::Fake {
            let json = serde_json::to_string_pretty(&Value::Object(
                self.state.clone().into_iter().collect(),
            ))
            .map_err(EffectcraftError::Json)?;
            let mut file = std::fs::File::create(ecproj_path).map_err(EffectcraftError::Io)?;
            file.write_all(json.as_bytes())
                .map_err(EffectcraftError::Io)?;
            return Ok(());
        }
        let _ = (ecproj_path, self.transport);
        Err(EffectcraftError::NotConnected.into())
    }

    fn close(&mut self) -> Result<(), CompositorDomainError> {
        // PR1 skeleton: child/bridge teardown lands with the transports.
        // Fake needs no teardown: the state map is dropped with the session.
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

    /// Return a ready-to-use session backed by `EffectcraftTransport::Fake`
    /// (plan `d77e51ff` §2). Bypasses the public `connect` entry point and
    /// needs no `effectcraft-cli` on PATH; production callers use
    /// `connect(EffectcraftTransportConfig, ...)` only, so the Fake variant
    /// never appears on a user-facing path.
    #[must_use]
    pub fn with_fake_transport() -> Self {
        Self {
            transport: EffectcraftTransport::Fake,
            ..Self::default()
        }
    }

    /// Fake dispatch: mutate `state` and return the step result.
    fn fake_exec(&mut self, command: &str, params: Value) -> Value {
        match command {
            "comp.new" => {
                self.state.insert(
                    "comp".to_string(),
                    json!({
                        "name": params.get("name").cloned().unwrap_or_else(|| Value::String("comp".to_string())),
                        "layers": []
                    }),
                );
                json!({"ok": true})
            }
            "file.import" => {
                // Synthetic item ID, deterministic per import call.
                let next = self
                    .state
                    .get("imported")
                    .and_then(|v| v.as_array().map(|a| a.len()))
                    .unwrap_or(0);
                let id = format!("import-{next}");
                self.push_list_entry(
                    "imported",
                    json!({"id": id, "source": params.get("source").cloned().unwrap_or(Value::Null)}),
                );
                json!({"id": id})
            }
            "prop.addKey" => {
                let layer = params.get("layer").cloned().unwrap_or(Value::Null);
                let frame = params.get("frame").cloned().unwrap_or(Value::Null);
                let value = params.get("value").cloned().unwrap_or(Value::Null);
                self.push_list_entry(
                    "keyframes",
                    json!({"layer": layer, "frame": frame, "value": value}),
                );
                json!({"ok": true})
            }
            _ => json!({}),
        }
    }

    /// Append `item` to the `key` list, creating the list if absent.
    fn push_list_entry(&mut self, key: &str, item: Value) {
        let list = self
            .state
            .entry(key.to_string())
            .or_insert_with(|| Value::Array(Vec::new()));
        if let Value::Array(items) = list {
            items.push(item);
        }
    }
}
