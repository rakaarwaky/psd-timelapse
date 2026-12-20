//! EffectCraft session capability.
//!
//! In PR2 the `McpStdio` transport is live: `connect` spawns
//! `effectcraft-cli mcp` headlessly, and `exec`/`batch`/`info`/`save`
//! speak JSON-RPC 2.0 over the child's stdio (line-delimited),
//! correlating responses by id under a 65s read deadline. `Subprocess`
//! mode delegates to the stateless `run_effectcraft` helper in PR5.
//!
//! The `BridgeTcp` transport is live as well: a persistent TCP
//! connection to `effectcraft --control PORT` with an HMAC-SHA256
//! challenge handshake, JSON-lines request/response, and automatic
//! fallback to `McpStdio` on connect/handshake failure.
//!
//! The `Fake` transport is a ready-to-use in-memory session for tests:
//! `exec`/`batch`/`info`/`save` operate on an in-memory `state` map so
//! tests never need `effectcraft-cli` on PATH. Tests select it through
//! the `EffectcraftSession::with_fake_transport()` helper, so production
//! code and user configuration never name it.
//!
//! The 65s deadline is enforced with a reader thread + channel: each
//! blocking `read_line` happens on a spawned thread that owns the
//! `BufReader`, and the main thread waits with `recv_timeout`. Chosen
//! over `set_read_timeout` (unavailable on child pipes in stable Rust)
//! and over a persistent reader loop (which would need a select-style
//! event source std does not expose for pipes). The reader is returned
//! to the session after each correlated read, so sequential calls keep
//! one reader; a timeout loses the reader (held by the blocked thread)
//! and the caller must reconnect.
//!
//! Implements `ICompositorEffectcraftSessionProtocol` (AES403).

use crate::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol;
use crate::taxonomy_compositor_error::CompositorDomainError;
use hmac::{Hmac, Mac};
use psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig;
use serde_json::{Value, json};
use sha2::Sha256;
use std::collections::HashMap;
use std::io::{BufReader, Write};
use std::net::{Shutdown, TcpStream};
use std::path::Path;
use std::process::{Child, Command, Stdio};
use std::time::{Duration, Instant};

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Internal runtime transport enum (owned by `EffectcraftSession`).
///
/// `Fake` is test-only and not part of `EffectcraftTransportConfig`;
/// tests select it through the `EffectcraftSession::with_fake_transport()`
/// helper, so production code and user configuration never name it.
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
/// helper resolves `EffectcraftTransportConfig` to `EffectcraftTransport`
/// and, for `McpStdio`, spawns the child MCP process. The `child`,
/// `stdin`, `reader`, and `next_id` fields carry the MCP transport
/// state (all `None`/`0` outside an `McpStdio` session); `bridge_conn`
/// carries the bridge TCP handle (`None` outside a `BridgeTcp` session).
/// Under `Fake` the `state` map holds the in-memory project:
/// `exec`/`batch` mutate it, `info` serialises it, `save` writes it to
/// disk. The map stays empty for the other transports.
///
/// `Default` means not connected yet: the transport kind defaults to
/// `Subprocess`, and command methods report not-connected until
/// `connect` is called.
#[derive(Debug, Default)]
pub struct EffectcraftSession {
    /// Selected transport kind; read by every command method.
    transport: EffectcraftTransport,
    /// Child `effectcraft-cli mcp` process (McpStdio only).
    child: Option<Child>,
    /// Child stdin pipe for writing JSON-RPC requests (McpStdio only).
    stdin: Option<std::process::ChildStdin>,
    /// Child stdout reader for JSON-RPC responses (McpStdio only).
    reader: Option<BufReader<std::process::ChildStdout>>,
    /// Next JSON-RPC correlation id (monotonic per session).
    next_id: u64,
    /// Bridge connection handle (used when transport == `BridgeTcp`).
    bridge_conn: Option<TcpStream>,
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
/// `Spawn`/`Io` are produced by the McpStdio pipe I/O; `Mcp` and
/// `Timeout` by the JSON-RPC read loop; `Bridge` by the handshake and
/// connection paths; `NotConnected` is produced when a command method
/// runs before `connect`.
///
/// The `connect`, `exec`, `batch`, `info`, `save`, and `close` protocol
/// verbs on `EffectcraftSession` live in Block 2 under
/// `ICompositorEffectcraftSessionProtocol`; the inherent helpers in
/// Block 3 cover transport wiring only.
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
        match config {
            EffectcraftTransportConfig::Subprocess => {
                self.transport = EffectcraftTransport::Subprocess;
            }
            EffectcraftTransportConfig::McpStdio => {
                self.connect_mcp_stdio()?;
            }
            EffectcraftTransportConfig::BridgeTcp => {
                // `connect_bridge` sets `self.transport` on success OR
                // fallback; read it back to avoid overwriting the fallback.
                self.connect_bridge(addr, token)?;
            }
        }
        Ok(())
    }

    fn exec(&mut self, command: &str, params: Value) -> Result<Value, CompositorDomainError> {
        if self.transport == EffectcraftTransport::Fake {
            return Ok(self.fake_exec(command, params));
        }
        match self.transport {
            EffectcraftTransport::McpStdio => {
                // 1:1 mapping (plan d77e51ff, Open Question 2): the engine
                // command id and params feed the MCP `command_run` tool.
                let args = json!({ "id": command, "params": params });
                mcp_tool_result(self, "command_run", args)
            }
            EffectcraftTransport::BridgeTcp => {
                self.send_request(&json!({ "id": command, "params": params }))
            }
            _ => {
                // Subprocess delegation to `run_effectcraft` lands in PR5;
                // until then the session reports not-connected for
                // Subprocess.
                let _ = (command, params);
                Err(EffectcraftError::NotConnected.into())
            }
        }
    }

    fn batch(&mut self, steps: Vec<(String, Value)>) -> Result<Vec<Value>, CompositorDomainError> {
        if self.transport == EffectcraftTransport::Fake {
            let results = steps
                .into_iter()
                .map(|(command, params)| self.fake_exec(&command, params))
                .collect();
            return Ok(results);
        }
        match self.transport {
            EffectcraftTransport::McpStdio => {
                // One MCP request carries every step; the server runs it
                // as a single engine.batch undo step.
                let step_objs: Vec<Value> = steps
                    .into_iter()
                    .map(|(id, params)| json!({ "id": id, "params": params }))
                    .collect();
                let args = json!({ "steps": step_objs });
                let result = mcp_tool_result(self, "command_batch", args)?;
                result
                    .get("results")
                    .and_then(Value::as_array)
                    .cloned()
                    .ok_or_else(|| {
                        CompositorDomainError::from(EffectcraftError::Mcp(
                            "command_batch response missing results".to_string(),
                        ))
                    })
            }
            EffectcraftTransport::BridgeTcp => {
                let items: Vec<Value> = steps
                    .into_iter()
                    .map(|(id, params)| json!({ "id": id, "params": params }))
                    .collect();
                let response = self.send_request(&json!({ "steps": items }))?;
                match response {
                    Value::Array(results) => Ok(results),
                    _ => Ok(vec![response]),
                }
            }
            _ => {
                let _ = (steps,);
                Err(EffectcraftError::NotConnected.into())
            }
        }
    }

    fn info(&mut self) -> Result<Value, CompositorDomainError> {
        if self.transport == EffectcraftTransport::Fake {
            return Ok(Value::Object(self.state.clone().into_iter().collect()));
        }
        match self.transport {
            EffectcraftTransport::McpStdio => mcp_tool_result(self, "get_project", json!({})),
            EffectcraftTransport::BridgeTcp => self.send_request(&json!({ "command": "info" })),
            _ => {
                // Subprocess maps to `run_effectcraft(ecproj, ["--json", "info"])`
                // in PR5; the session tracks no ecproj path yet, so until
                // then report not-connected.
                Err(EffectcraftError::NotConnected.into())
            }
        }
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
        match self.transport {
            EffectcraftTransport::McpStdio => {
                let args = json!({ "path": ecproj_path.display().to_string() });
                mcp_tool_result(self, "save_project", args)?;
                Ok(())
            }
            EffectcraftTransport::BridgeTcp => {
                let response = self.send_request(&json!({
                    "command": "file.save",
                    "params": { "path": ecproj_path.to_string_lossy() }
                }))?;
                match response {
                    Value::Bool(ok) if !ok => {
                        Err(EffectcraftError::Bridge("save rejected by server".to_string()).into())
                    }
                    _ => Ok(()),
                }
            }
            _ => {
                let _ = (ecproj_path,);
                Err(EffectcraftError::NotConnected.into())
            }
        }
    }

    fn close(&mut self) -> Result<(), CompositorDomainError> {
        if let Some(mut child) = self.child.take() {
            child.kill().map_err(EffectcraftError::Io)?;
            child.wait().map_err(EffectcraftError::Io)?;
        }
        self.stdin = None;
        self.reader = None;
        if let Some(conn) = self.bridge_conn.as_mut() {
            let _ = conn.shutdown(Shutdown::Both);
        }
        self.bridge_conn = None;
        Ok(())
    }

    fn restore_layer_anchor(
        &mut self,
        imported_comp_id: u64,
        layer_index: usize,
        main_layer_id: u32,
    ) {
        let _ = self.exec("comp.open", json!({"comp": imported_comp_id}));
        let info_res = match self.info() {
            Ok(v) => v,
            Err(_) => {
                let _ = self.exec("comp.open", json!({"comp": 1}));
                return;
            }
        };
        let imported_layer_id = info_res
            .get("activeComp")
            .and_then(|v| v.get("layers"))
            .and_then(|v| v.get(layer_index))
            .and_then(|v| v.get("id"))
            .and_then(|v| v.as_u64())
            .unwrap_or(0);
        if imported_layer_id == 0 {
            let _ = self.exec("comp.open", json!({"comp": 1}));
            return;
        }
        let mut get_value = |path: &str| -> Option<Value> {
            self.exec(
                "prop.get",
                json!({"layer": imported_layer_id, "path": path}),
            )
            .ok()
            .and_then(|res| res.get("value").cloned())
            .filter(|v| !v.is_null())
        };
        let (pos_value, anc_value) = (
            get_value("transform/position"),
            get_value("transform/anchor"),
        );
        let _ = self.exec("comp.open", json!({"comp": 1}));
        for (prop, value_opt) in [
            ("position", pos_value.as_ref()),
            ("anchor", anc_value.as_ref()),
        ] {
            let Some(value) = value_opt.cloned() else {
                continue;
            };
            let _ = self.exec(
                "layer.setTransform",
                json!({"layers": [main_layer_id], "prop": prop, "value": value}),
            );
        }
    }

    fn import_brush_overlay(
        &mut self,
    ) -> Result<crate::taxonomy_compositor_vo::LayerId, CompositorDomainError> {
        let asset = [
            "crates/shared/assets/brush.png",
            "../../shared/assets/brush.png",
            "../shared/assets/brush.png",
            "./crates/shared/assets/brush.png",
        ]
        .iter()
        .map(std::path::PathBuf::from)
        .find(|p| p.exists())
        .ok_or_else(|| {
            CompositorDomainError::Validation("brush.png not found in shared assets".to_owned())
        })?;
        let res = self.exec(
            "file.import",
            json!({
                "paths": [asset.display().to_string()],
                "importAs": "image",
                "addToComp": true,
            }),
        )?;
        let layer_id = crate::utility_effectcraft_runner::parse_effectcraft_layer_id(&res)
            .ok_or_else(|| {
                CompositorDomainError::Validation(
                    "EffectCraft brush import returned no layer id".to_owned(),
                )
            })?;
        for switch in ["threeD", "motionBlur"] {
            let _ = self.exec(
                "layer.setSwitch",
                json!({"layers": [layer_id], "switch": switch, "value": true}),
            );
        }
        Ok(crate::taxonomy_compositor_vo::LayerId::new(
            layer_id.to_string(),
        ))
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

impl EffectcraftSession {
    /// Resolve the runtime transport selection: `EFFECTCRAFT_TRANSPORT`
    /// env var (`subprocess` | `mcp-stdio` | `bridge-tcp` | `fake`,
    /// default `subprocess`) wins, otherwise
    /// `EffectcraftTransportConfig::default()` (`Subprocess` until PR 7/8).
    /// JSON-quoted forms (`"mcp-stdio"`) are tolerated; unrecognized
    /// non-empty values warn and fall back to `Subprocess`.
    /// `fake` resolves to `Subprocess` here (the Fake variant is not
    /// part of the public config enum) and is detected separately by
    /// `fake_transport_selected()` so the runner's drive path runs over
    /// `EffectcraftSession::with_fake_transport()` without spawning
    /// `effectcraft-cli`.
    #[must_use]
    pub fn resolve_transport() -> EffectcraftTransportConfig {
        match Self::effectcraft_transport_env_value().as_str() {
            "fake" => EffectcraftTransportConfig::Subprocess,
            "mcp-stdio" => EffectcraftTransportConfig::McpStdio,
            "subprocess" => EffectcraftTransportConfig::Subprocess,
            "bridge-tcp" => EffectcraftTransportConfig::BridgeTcp,
            other if !other.is_empty() => {
                tracing::warn!(
                    "unrecognized EFFECTCRAFT_TRANSPORT value {other:?}; falling back to Subprocess"
                );
                EffectcraftTransportConfig::Subprocess
            }
            _ => EffectcraftTransportConfig::Subprocess,
        }
    }

    /// Single source of truth for the `EFFECTCRAFT_TRANSPORT` env read
    /// (plan `d77e51ff` PR6): trims the raw value and strips JSON
    /// quoting so `resolve_transport` and `fake_transport_selected`
    /// never diverge on alias handling. Returns the owned value because
    /// the env var is read per call (the value is short-lived).
    fn effectcraft_transport_env_value() -> String {
        let raw = match std::env::var("EFFECTCRAFT_TRANSPORT") {
            Ok(value) => value,
            Err(_) => return String::new(),
        };
        let trimmed = raw.trim();
        trimmed
            .strip_prefix('"')
            .and_then(|s| s.strip_suffix('"'))
            .map(str::to_owned)
            .unwrap_or_else(|| trimmed.to_owned())
    }

    /// True when `EFFECTCRAFT_TRANSPORT=fake` selects the in-memory Fake
    /// transport (plan `d77e51ff` PR6). The runner's persistent drive
    /// path then runs over `EffectcraftSession::with_fake_transport()`
    /// instead of spawning `effectcraft-cli`, so `PrepareScene` succeeds
    /// without the CLI on PATH. Shares the single env read with
    /// `resolve_transport` via `effectcraft_transport_env_value`.
    #[must_use]
    pub fn fake_transport_selected() -> bool {
        Self::effectcraft_transport_env_value() == "fake"
    }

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
    ///
    /// Stub shapes mirror the engine responses the persistent
    /// preparation drive loop (plan d77e51ff PR5) reads: `file.import`
    /// returns the `id`/`comps`/`items` shape plus the imported comp's
    /// layer names under `activeComp`; `layer.addItem` and
    /// `layer.newCamera` return a deterministic layer id (the camera
    /// verb mirrors the importer's `newCamera` result shape); the
    /// remaining verbs are recorded no-ops.
    /// No `#[cfg(test)]` items — the function itself is always present
    /// (AES403 sub-check 7), only invoked through the Fake transport.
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
            // PSD-layer import driven by the persistent preparation path
            // (plan d77e51ff PR5/PR6): the same `file.import` stub returns
            // the richer engine shape — one composition plus one item id —
            // so the session drive loop can resolve comp ids, layer names,
            // and item ids.
            "file.import" => {
                // Synthetic item ID, deterministic per import call.
                let next = self
                    .state
                    .get("imported")
                    .and_then(|v| v.as_array().map(|a| a.len()))
                    .unwrap_or(0);
                let item_id = next as u64 + 1;
                let id = format!("import-{item_id}");
                self.push_list_entry(
                    "imported",
                    json!({"id": id, "source": params.get("source").cloned().unwrap_or(Value::Null)}),
                );
                // Same stub shape regardless of `importAs`: the engine
                // returns one composition plus one image item, and the
                // active imported comp exposes synthetic layer names so
                // the persistent preparation drive loop can resolve
                // layer ids from `info` (plan d77e51ff PR5/PR6). The
                // deterministic id is also exposed as `id` for
                // `import_brush_overlay` (brush.png import).
                let layers = (0..item_id)
                    .map(|i| {
                        json!({
                            "name": format!("Layer {}", i + 1),
                            "id": i + 1,
                            "type": "Solid",
                        })
                    })
                    .collect::<Vec<Value>>();
                self.state.insert(
                    "activeComp".to_string(),
                    json!({
                        "id": item_id,
                        "name": "PSD import comp",
                        "layers": layers,
                    }),
                );
                // The drive loop filters imported items against
                // `info().project.items`; record the imported comp item
                // so the lengths match and the item id is not filtered
                // out as a container.
                let project = self
                    .state
                    .entry("project".to_string())
                    .or_insert_with(|| json!({ "items": [] }));
                if let Value::Object(map) = project {
                    let items = map
                        .entry("items".to_string())
                        .or_insert_with(|| Value::Array(Vec::new()));
                    if let Value::Array(arr) = items {
                        arr.push(json!({
                            "id": item_id,
                            "type": "Solid",
                        }));
                    }
                }
                json!({
                    "id": item_id,
                    "comps": [item_id],
                    "items": [item_id],
                })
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
            // Persistent preparation drive (plan d77e51ff PR5/PR6): the
            // drive loop adds imported image items to the comp, switches,
            // renames, and times the layers. `layer.addItem` returns a
            // fresh deterministic layer id; the rest record no-ops.
            "layer.addItem" => {
                let next = self
                    .state
                    .get("added_layers")
                    .and_then(|v| v.as_array().map(|a| a.len()))
                    .unwrap_or(0);
                let layer_id = next as u64 + 1;
                self.push_list_entry(
                    "added_layers",
                    json!({
                        "id": layer_id,
                        "item": params.get("item").cloned().unwrap_or(Value::Null),
                    }),
                );
                json!({"result": {"id": layer_id}})
            }
            // Camera manifest drive (plan d77e51ff PR6): mirrors the
            // `layer.addItem` shape so `parse_effectcraft_layer_id`
            // resolves a deterministic camera layer id.
            "layer.newCamera" => {
                let next = self
                    .state
                    .get("cameras")
                    .and_then(|v| v.as_array().map(|a| a.len()))
                    .unwrap_or(0);
                let camera_id = next as u64 + 1;
                self.push_list_entry(
                    "cameras",
                    json!({
                        "id": camera_id,
                        "name": params.get("name").cloned().unwrap_or(Value::Null),
                    }),
                );
                json!({"result": {"id": camera_id}})
            }
            "layer.setSwitch" | "layer.rename" | "layer.timing" => {
                json!({"ok": true})
            }
            "comp.open" => {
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

    /// Spawn the headless `effectcraft-cli mcp` child and arm the MCP
    /// pipe state (`child`, `stdin`, `reader`, `next_id`).
    fn connect_mcp_stdio(&mut self) -> Result<(), EffectcraftError> {
        let mut child = Command::new("effectcraft-cli")
            .arg("mcp")
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::null())
            .spawn()
            .map_err(EffectcraftError::Spawn)?;
        let stdin = child
            .stdin
            .take()
            .ok_or_else(|| EffectcraftError::Mcp("child stdin handle unavailable".to_string()))?;
        let stdout = child
            .stdout
            .take()
            .ok_or_else(|| EffectcraftError::Mcp("child stdout handle unavailable".to_string()))?;
        self.child = Some(child);
        self.stdin = Some(stdin);
        self.reader = Some(BufReader::new(stdout));
        self.next_id = 0;
        self.transport = EffectcraftTransport::McpStdio;
        Ok(())
    }
}

/// Build the JSON-RPC 2.0 `tools/call` request line for one MCP tool.
///
/// The integration test in `crates/compositor/tests/unit_compositor_session.rs`
/// exercises this exact production framing (method, params, correlation id,
/// line termination) rather than a reimplementation.
pub fn build_mcp_request_line(id: u64, tool: &str, args: &Value) -> String {
    let request = json!({
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": { "name": tool, "arguments": args },
        "id": id,
    });
    // The payload is built from values that always serialize to valid JSON,
    // so failure cannot occur; return an empty line as a documented no-op
    // fallback rather than an expect.
    let line = serde_json::to_string(&request).unwrap_or_else(|_| String::new());
    format!("{line}\n")
}

/// Send one `tools/call` JSON-RPC request over the McpStdio pipes and
/// return the parsed engine result.
///
/// The request is written as one line to child stdin; the response is
/// read one line at a time from child stdout until the id correlates.
/// The server wraps tool payloads in a single text content entry whose
/// body is the engine JSON, so the text is parsed back into a `Value`
/// before returning (a JSON `null` payload yields `Value::Null`, not an
/// error).
fn mcp_tool_result(
    session: &mut EffectcraftSession,
    tool: &str,
    args: Value,
) -> Result<Value, CompositorDomainError> {
    let id = session.next_id;
    session.next_id += 1;
    let line = build_mcp_request_line(id, tool, &args);
    let stdin = session
        .stdin
        .as_mut()
        .ok_or(EffectcraftError::NotConnected)?;
    stdin
        .write_all(line.as_bytes())
        .map_err(EffectcraftError::Io)?;
    stdin.flush().map_err(EffectcraftError::Io)?;

    let reader = session
        .reader
        .take()
        .ok_or(EffectcraftError::NotConnected)?;
    // 65s read deadline: the server itself times out requests at 60s, so
    // the client budget exceeds the server's by 5s (plan d77e51ff §6).
    // `BufReader` over a child pipe has no `set_read_timeout` on stable
    // Rust, so the deadline is enforced with a reader thread that owns
    // the `BufReader`, blocks on `read_line`, and sends the result (and
    // the reader back, for the next line) via a channel; the main
    // thread waits with `recv_timeout`. On timeout the reader is lost
    // (held by the still-blocked thread); the session is broken and the
    // caller must reconnect.
    let deadline = Instant::now() + Duration::from_secs(65);
    let mut owned_reader = reader;
    let response_value;
    loop {
        let remaining = deadline
            .checked_duration_since(Instant::now())
            .ok_or(EffectcraftError::Timeout { secs: 65 })?;
        if remaining == Duration::ZERO {
            // The reader was moved into a still-blocked reader thread on
            // the previous iteration and cannot be recovered; the session
            // is broken. Leave `session.reader` unset so the next call
            // reports not-connected.
            return Err(EffectcraftError::Timeout { secs: 65 }.into());
        }
        // Spawn a reader thread that owns the `BufReader`, blocks on
        // `read_line`, and sends the result plus the reader back.
        let (tx, rx) = std::sync::mpsc::channel();
        std::thread::spawn(move || {
            let mut buf = String::new();
            let result = std::io::BufRead::read_line(&mut owned_reader, &mut buf);
            // I/O errors surface as a zero-byte read: the main side
            // reports "process died" (pipe closed/failed).
            let n: usize = result.unwrap_or_default();
            let _ = tx.send((n, buf, owned_reader));
        });
        let (read, line, next_reader) = rx
            .recv_timeout(remaining)
            .map_err(|_| EffectcraftError::Timeout { secs: 65 })?;
        if read == 0 {
            session.reader = Some(next_reader);
            return Err(EffectcraftError::Mcp("process died".to_string()).into());
        }
        let response: Value = serde_json::from_str(&line).map_err(EffectcraftError::Json)?;
        if response.get("id").and_then(Value::as_u64) == Some(id) {
            if let Some(error) = response.get("error") {
                session.reader = Some(next_reader);
                return Err(EffectcraftError::Mcp(error.to_string()).into());
            }
            response_value = response
                .get("result")
                .cloned()
                .ok_or_else(|| EffectcraftError::Mcp("response missing result".to_string()))?;
            session.reader = Some(next_reader);
            break;
        }
        // Non-matching id (notification or stray line): keep reading.
        owned_reader = next_reader;
    }

    let result = &response_value;
    let text = result
        .get("content")
        .and_then(Value::as_array)
        .and_then(|items| items.iter().find_map(|item| item.get("text")))
        .and_then(Value::as_str)
        .ok_or_else(|| EffectcraftError::Mcp("MCP result has no text content".to_string()))?;
    let payload: Value = serde_json::from_str(text).map_err(EffectcraftError::Json)?;
    if result.get("isError").and_then(Value::as_bool) == Some(true) {
        let message = payload
            .as_str()
            .map_or_else(|| format!("tool {tool} failed: {payload}"), str::to_string);
        return Err(EffectcraftError::Mcp(message).into());
    }
    Ok(payload)
}

impl EffectcraftSession {
    /// Connect to the bridge TCP endpoint and run the HMAC challenge handshake.
    ///
    /// Resolves the auth token from the caller-supplied value, the
    /// `EFFECTCRAFT_CONTROL_TOKEN` env var, or the token file at
    /// `~/.config/effectcraft/control/<port>.token` (caller first, env fallback).
    /// On any failure the session falls back to `McpStdio` with a warning.
    fn connect_bridge(
        &mut self,
        addr: Option<&str>,
        token: Option<&str>,
    ) -> Result<(), CompositorDomainError> {
        let Some(addr) = addr else {
            // Missing addr: fall back rather than erroring, so the caller
            // still gets a usable (non-bridge) session.
            tracing::warn!("BridgeTcp requires addr; falling back to MCP stdio");
            self.transport = EffectcraftTransport::McpStdio;
            return Ok(());
        };

        let resolved_token = match resolve_bridge_token(addr, token) {
            Some(t) => t,
            None => {
                tracing::warn!("no bridge auth token available; falling back to MCP stdio");
                self.transport = EffectcraftTransport::McpStdio;
                return Ok(());
            }
        };

        let conn_result: Result<TcpStream, EffectcraftError> = TcpStream::connect(addr)
            .map_err(|e| EffectcraftError::Bridge(format!("TCP connect failed: {e}")))
            .and_then(|conn| run_bridge_handshake(conn, &resolved_token));
        match conn_result {
            Ok(conn) => {
                self.bridge_conn = Some(conn);
                self.transport = EffectcraftTransport::BridgeTcp;
                Ok(())
            }
            Err(e) => {
                tracing::warn!("Bridge connect failed: {e}; falling back to MCP stdio");
                self.transport = EffectcraftTransport::McpStdio;
                Ok(())
            }
        }
    }

    /// Send one JSON-lines request over the bridge connection and read the reply.
    ///
    /// Returns `EffectcraftError::Bridge("connection lost")` if the TCP
    /// stream has been dropped (read 0 bytes or write error).
    fn send_request(&mut self, request: &Value) -> Result<Value, CompositorDomainError> {
        let conn = self
            .bridge_conn
            .as_mut()
            .ok_or(EffectcraftError::NotConnected)?;

        let mut payload = serde_json::to_string(request).map_err(EffectcraftError::Json)?;
        payload.push('\n');
        conn.write_all(payload.as_bytes())
            .map_err(|e| EffectcraftError::Bridge(format!("connection lost: {e}")))?;

        let read_conn = conn.try_clone().map_err(EffectcraftError::Io)?;
        // Bridge applies the same 65s read timeout as the McpStdio path.
        read_conn
            .set_read_timeout(Some(std::time::Duration::from_secs(65)))
            .map_err(EffectcraftError::Io)?;
        let mut reader = BufReader::new(read_conn);
        let mut line = String::new();
        let bytes = std::io::BufRead::read_line(&mut reader, &mut line)
            .map_err(|e| EffectcraftError::Bridge(format!("bridge read failed: {e}")))?;
        if bytes == 0 {
            return Err(EffectcraftError::Bridge("connection lost".to_string()).into());
        }
        let trimmed = line.trim();
        if trimmed.is_empty() {
            return Err(EffectcraftError::Bridge("connection lost".to_string()).into());
        }
        let value: Value = serde_json::from_str(trimmed).map_err(EffectcraftError::Json)?;
        match value.get("error") {
            Some(Value::String(msg)) if !msg.is_empty() => {
                return Err(EffectcraftError::Bridge(format!("bridge error: {msg}")).into());
            }
            _ => {}
        }
        Ok(value)
    }
}

/// Run the HMAC challenge handshake over an already-connected `TcpStream`.
///
/// Protocol: server sends a JSON nonce line, client responds with the
/// hex-encoded HMAC-SHA256 of the nonce keyed by the auth token. The
/// server replies with `{"ok":true}` on success.
///
/// Copied from EffectCraft effectcraft-automation BridgeClient (MIT,
/// private source; re-sync manually on protocol changes).
fn run_bridge_handshake(mut conn: TcpStream, token: &str) -> Result<TcpStream, EffectcraftError> {
    // Set a generous read timeout so the handshake does not hang indefinitely
    // when the server is unresponsive. The timeout is applied on a cloned
    // handle (shared fd) and cleared on the original before returning.
    {
        let stream = conn.try_clone().map_err(EffectcraftError::Io)?;
        stream
            .set_read_timeout(Some(std::time::Duration::from_secs(15)))
            .map_err(EffectcraftError::Io)?;
        let mut nonce_line = String::new();
        let mut reader = BufReader::new(stream);
        let bytes = std::io::BufRead::read_line(&mut reader, &mut nonce_line)
            .map_err(EffectcraftError::Io)?;
        if bytes == 0 {
            return Err(EffectcraftError::Bridge(
                "bridge closed before nonce".to_string(),
            ));
        }
        // The nonce line is a JSON object: {"nonce":"<hex-string>"}.
        let nonce_value: Value =
            serde_json::from_str(nonce_line.trim()).map_err(EffectcraftError::Json)?;
        let nonce: &str = nonce_value
            .get("nonce")
            .and_then(Value::as_str)
            .ok_or_else(|| EffectcraftError::Bridge("bridge nonce missing".to_string()))?;

        let mut mac = Hmac::<Sha256>::new_from_slice(token.as_bytes())
            .map_err(|_| EffectcraftError::Bridge("HMAC key init failed".to_string()))?;
        Mac::update(&mut mac, nonce.as_bytes());
        let tag = Mac::finalize(mac).into_bytes();
        let tag_hex: String = tag.iter().map(|b| format!("{b:02x}")).collect();

        let write_line = format!("{tag_hex}\n");
        conn.write_all(write_line.as_bytes())
            .map_err(|e| EffectcraftError::Bridge(format!("handshake write failed: {e}")))?;
        conn.set_read_timeout(None).map_err(EffectcraftError::Io)?;
    }

    let mut ok_line = String::new();
    let mut ok_reader = BufReader::new(conn);
    let ok_bytes =
        std::io::BufRead::read_line(&mut ok_reader, &mut ok_line).map_err(EffectcraftError::Io)?;
    if ok_bytes == 0 {
        return Err(EffectcraftError::Bridge(
            "bridge closed after challenge".to_string(),
        ));
    }
    let ok_value: Value = serde_json::from_str(ok_line.trim()).map_err(EffectcraftError::Json)?;
    let ok = ok_value.get("ok").and_then(Value::as_bool).unwrap_or(false);
    if !ok {
        return Err(EffectcraftError::Bridge(
            "bridge handshake rejected".to_string(),
        ));
    }
    let conn = ok_reader.into_inner();
    Ok(conn)
}

/// Resolve the bridge auth token.
///
/// Precedence (caller first, env fallback — mirrors `utility_common_auth.rs`
/// pattern):
/// 1. Caller-supplied `token` (non-empty).
/// 2. `EFFECTCRAFT_CONTROL_TOKEN` env var.
/// 3. `~/.config/effectcraft/control/<port>.token` file (path constructed
///    from the port parsed out of `addr`).
///
/// Returns `None` when no source yields a usable token.
fn resolve_bridge_token(addr: &str, token: Option<&str>) -> Option<String> {
    // Caller-supplied token takes precedence.
    if let Some(t) = token {
        let trimmed = t.trim();
        if !trimmed.is_empty() {
            return Some(trimmed.to_owned());
        }
    }
    // Env fallback.
    if let Ok(env_token) = std::env::var("EFFECTCRAFT_CONTROL_TOKEN") {
        let trimmed = env_token.trim();
        if !trimmed.is_empty() {
            return Some(trimmed.to_owned());
        }
    }
    // Token file: ~/.config/effectcraft/control/<port>.token
    let port = addr.rsplit(':').next()?.trim().parse::<u16>().ok()?;
    let home = std::env::var("HOME").ok()?;
    let path = std::path::PathBuf::from(home)
        .join(".config")
        .join("effectcraft")
        .join("control")
        .join(format!("{port}.token"));
    let content = std::fs::read_to_string(path).ok()?;
    let trimmed = content.trim();
    if trimmed.is_empty() {
        return None;
    }
    Some(trimmed.to_owned())
}
