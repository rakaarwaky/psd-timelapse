//! EffectCraft session capability.
//!
//! Two transports: `McpStdio` (persistent `effectcraft-cli mcp` over
//! headless JSON-RPC 2.0 over stdio, 65 s read deadline, the only
//! production transport) and `Fake` (in-memory simulator, no process,
//! no network; selected via `EffectcraftSession::with_fake_transport()`).
//!
//! The 65 s deadline is enforced with a reader thread + channel: each
//! blocking `read_line` happens on a spawned thread that owns the
//! `BufReader`, and the main thread waits with `recv_timeout` (chosen
//! over `set_read_timeout`, which is unavailable on child pipes in
//! stable Rust, and over a persistent reader loop). The reader is
//! returned to the session after each correlated read; a timeout
//! loses the reader and the caller must reconnect.
//!
//! Implements `ICompositorEffectcraftSessionProtocol` (AES403).

use crate::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol;
use crate::taxonomy_compositor_constant::{COMP_HEIGHT_F64, COMP_WIDTH_F64};
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::utility_effectcraft_fake::fake_exec;
use crate::utility_effectcraft_transport::{
    build_mcp_request_line, mcp_spawn_args, parse_mcp_tool_payload,
};
use psd_shared::taxonomy_effectcraft_constant::MAIN_COMP_ID;
use psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig;
use serde_json::{Value, json};
use std::collections::HashMap;
use std::io::{BufReader, Write};
use std::path::Path;
use std::process::{Child, Command, Stdio};
use std::time::{Duration, Instant};

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Internal runtime transport enum (owned by `EffectcraftSession`).
///
/// `Fake` is an explicitly selected in-memory simulator.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub enum EffectcraftTransport {
    /// Persistent `effectcraft-cli mcp` over stdio (headless).
    #[default]
    McpStdio,
    /// In-memory transport for tests; no process, no network.
    Fake,
}

/// Persistent EffectCraft session.
///
/// Implements `ICompositorEffectcraftSessionProtocol`. `connect`
/// resolves `EffectcraftTransportConfig` to `EffectcraftTransport`
/// and, for `McpStdio`, spawns the child MCP process. `Fake` keeps
/// an in-memory `state` map; other transports keep it empty.
/// `Default` means not connected; command methods report
/// not-connected until `connect` is called.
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
    /// In-memory project state, active only for the fake transport.
    state: HashMap<String, Value>,
}

/// Effect type unifying McpStdio and test-transport failures.
///
/// Carries infrastructure payloads (`io::Error`, `serde_json::Error`,
/// `String`). Mapped to `CompositorDomainError` at the protocol
/// boundary. `Spawn`/`Io` from McpStdio pipes; `Mcp`/`Timeout` from
/// the JSON-RPC loop; `NotConnected`
/// when a command runs before `connect`.
#[derive(Debug, thiserror::Error)]
pub enum EffectcraftError {
    #[error("spawn failed: {0}")]
    Spawn(std::io::Error),
    #[error("transport not connected")]
    NotConnected,
    #[error("MCP error: {0}")]
    Mcp(String),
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
            EffectcraftError::Spawn(err) if err.kind() == std::io::ErrorKind::NotFound => {
                CompositorDomainError::Io(
                    crate::utility_effectcraft_spawn::EFFECTCRAFT_CLI_NOT_FOUND.to_owned(),
                )
            }
            EffectcraftError::Spawn(err) | EffectcraftError::Io(err) => {
                CompositorDomainError::Io(err.to_string())
            }
            other => CompositorDomainError::Validation(other.to_string()),
        }
    }
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl ICompositorEffectcraftSessionProtocol for EffectcraftSession {
    fn connect(&mut self, config: EffectcraftTransportConfig) -> Result<(), CompositorDomainError> {
        let _ = self.close();
        match config {
            EffectcraftTransportConfig::McpStdio => {
                self.connect_mcp_stdio()?;
            }
            EffectcraftTransportConfig::Fake => {
                self.transport = EffectcraftTransport::Fake;
            }
        }
        Ok(())
    }

    fn exec(&mut self, command: &str, params: Value) -> Result<Value, CompositorDomainError> {
        match self.transport {
            EffectcraftTransport::Fake => fake_exec(&mut self.state, command, params),
            EffectcraftTransport::McpStdio => {
                // 1:1 mapping: the engine command id and params feed
                // the MCP `command_run` tool.
                let args = json!({ "id": command, "params": params });
                mcp_tool_result(self, "command_run", args)
            }
        }
    }

    fn batch(&mut self, steps: Vec<(String, Value)>) -> Result<Vec<Value>, CompositorDomainError> {
        match self.transport {
            EffectcraftTransport::Fake => {
                let mut results = Vec::with_capacity(steps.len());
                for (command, params) in steps {
                    results.push(fake_exec(&mut self.state, &command, params)?);
                }
                Ok(results)
            }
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
        }
    }

    fn info(&mut self) -> Result<Value, CompositorDomainError> {
        match self.transport {
            EffectcraftTransport::Fake => {
                Ok(Value::Object(self.state.clone().into_iter().collect()))
            }
            EffectcraftTransport::McpStdio => {
                let project = mcp_tool_result(self, "get_project", json!({}))?;
                let active_comp = match project.get("activeComp") {
                    Some(Value::Number(id)) => match id.as_u64() {
                        Some(comp_id) => {
                            mcp_tool_result(self, "get_comp", json!({ "comp": comp_id }))?
                        }
                        None => Value::Null,
                    },
                    Some(obj @ Value::Object(_)) => obj.clone(),
                    _ => Value::Null,
                };
                Ok(json!({
                    "activeComp": active_comp,
                    "project": project,
                }))
            }
        }
    }

    fn save(&mut self, ecproj_path: &Path) -> Result<(), CompositorDomainError> {
        match self.transport {
            EffectcraftTransport::Fake => {
                let json = serde_json::to_string_pretty(&Value::Object(
                    self.state.clone().into_iter().collect(),
                ))
                .map_err(EffectcraftError::Json)?;
                let mut file = std::fs::File::create(ecproj_path).map_err(EffectcraftError::Io)?;
                file.write_all(json.as_bytes())
                    .map_err(EffectcraftError::Io)?;
                Ok(())
            }
            EffectcraftTransport::McpStdio => {
                let args = json!({ "path": ecproj_path.display().to_string() });
                mcp_tool_result(self, "save_project", args)?;
                Ok(())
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
        if self.transport != EffectcraftTransport::Fake {
            self.transport = EffectcraftTransport::McpStdio;
        }
        Ok(())
    }

    fn restore_layer_anchor(
        &mut self,
        imported_comp_id: u64,
        layer_index: usize,
        main_layer_id: u32,
    ) -> Result<(), CompositorDomainError> {
        self.exec("comp.open", json!({"comp": imported_comp_id}))
            .map_err(|e| {
                CompositorDomainError::Validation(format!(
                    "failed to open imported comp {imported_comp_id} for layer {main_layer_id}: {e}"
                ))
            })?;
        let info_res = match self.info() {
            Ok(v) => v,
            Err(e) => {
                if let Err(open_err) = self.reopen_main_comp("after info failure") {
                    tracing::warn!("{open_err}");
                }
                return Err(CompositorDomainError::Validation(format!(
                    "failed to read info for imported comp {imported_comp_id} (layer {main_layer_id}): {e}"
                )));
            }
        };
        let active_comp = info_res.get("activeComp");
        let psd_w = active_comp
            .and_then(|v| v.get("width"))
            .and_then(|v| v.as_f64())
            .unwrap_or(COMP_WIDTH_F64);
        let psd_h = active_comp
            .and_then(|v| v.get("height"))
            .and_then(|v| v.as_f64())
            .unwrap_or(COMP_HEIGHT_F64);
        let (fit_scale, offset_x, offset_y) =
            crate::utility_fit_transform::compute_psd_fit_transform(
                psd_w,
                psd_h,
                COMP_WIDTH_F64,
                COMP_HEIGHT_F64,
            );
        let imported_layer_id = active_comp
            .and_then(|v| v.get("layers"))
            .and_then(|v| v.get(layer_index))
            .and_then(|v| v.get("id"))
            .and_then(|v| v.as_u64())
            .unwrap_or(0);
        if imported_layer_id == 0 {
            self.reopen_main_comp(&format!("after unresolved layer {layer_index}"))?;
            return Ok(());
        }
        let mut get_value = |path: &str| -> Result<Option<Value>, CompositorDomainError> {
            let res = self
                .exec("prop.get", json!({"layer": imported_layer_id, "path": path}))
                .map_err(|e| {
                    CompositorDomainError::Validation(format!(
                        "failed to read {path} for imported layer {imported_layer_id} (main layer {main_layer_id}): {e}"
                    ))
                })?;
            Ok(res
                .get("result")
                .unwrap_or(&res)
                .get("value")
                .cloned()
                .filter(|v| !v.is_null()))
        };
        let pos_value = match get_value("transform/position") {
            Ok(v) => v,
            Err(e) => {
                if let Err(open_err) = self.reopen_main_comp("after prop.get failure") {
                    tracing::warn!("{open_err}");
                }
                return Err(e);
            }
        };
        let anc_value = match get_value("transform/anchor") {
            Ok(v) => v,
            Err(e) => {
                if let Err(open_err) = self.reopen_main_comp("after prop.get failure") {
                    tracing::warn!("{open_err}");
                }
                return Err(e);
            }
        };
        self.reopen_main_comp(&format!(
            "before restoring transform on layer {main_layer_id}"
        ))?;
        let fitted_pos = pos_value.map(|pos| {
            if let Some(arr) = pos.as_array()
                && arr.len() >= 2
                && let (Some(px), Some(py)) = (arr[0].as_f64(), arr[1].as_f64())
            {
                let pz = arr.get(2).and_then(|v| v.as_f64()).unwrap_or(0.0);
                json!([offset_x + px * fit_scale, offset_y + py * fit_scale, pz])
            } else {
                pos
            }
        });
        let scale_pct = fit_scale * 100.0;
        let fitted_scale =
            ((fit_scale - 1.0).abs() > 1e-6).then(|| json!([scale_pct, scale_pct, scale_pct]));
        for (prop, value_opt) in [
            ("position", fitted_pos.as_ref()),
            ("anchor", anc_value.as_ref()),
            ("scale", fitted_scale.as_ref()),
        ] {
            let Some(value) = value_opt.cloned() else {
                continue;
            };
            self.exec(
                "layer.setTransform",
                json!({"layers": [main_layer_id], "prop": prop, "value": value}),
            )
            .map_err(|e| {
                CompositorDomainError::Validation(format!(
                    "layer.setTransform {prop} failed for layer {main_layer_id}: {e}"
                ))
            })?;
        }
        Ok(())
    }

    fn import_brush_overlay(
        &mut self,
    ) -> Result<crate::taxonomy_compositor_vo::LayerId, CompositorDomainError> {
        let asset = crate::utility_effectcraft_runner::locate_brush_asset()?;
        // Every overlay gets its threeD and motion-blur switches enabled in
        // `import_overlay_asset`.
        self.import_overlay_asset(&asset, "brush")
    }

    fn import_cursor_overlay(
        &mut self,
    ) -> Result<crate::taxonomy_compositor_vo::LayerId, CompositorDomainError> {
        let asset = crate::utility_effectcraft_runner::locate_cursor_asset()?;
        self.import_overlay_asset(&asset, "cursor")
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

impl EffectcraftSession {
    fn import_overlay_asset(
        &mut self,
        asset: &std::path::Path,
        label: &str,
    ) -> Result<crate::taxonomy_compositor_vo::LayerId, CompositorDomainError> {
        let res = self.exec(
            "file.import",
            json!({
                "paths": [asset.display().to_string()],
                "importAs": "footage",
                "addToComp": false,
            }),
        )?;
        let item_id = res
            .get("items")
            .and_then(|v| v.as_array())
            .and_then(|a| a.first())
            .and_then(|v| v.as_u64())
            .ok_or_else(|| {
                CompositorDomainError::Validation(format!(
                    "EffectCraft {label} import returned no item id"
                ))
            })?;
        let add_res = self.exec("layer.addItem", json!({"item": item_id}))?;
        let layer_id = crate::utility_effectcraft_runner::parse_effectcraft_layer_id(&add_res)
            .ok_or_else(|| {
                CompositorDomainError::Validation(format!(
                    "EffectCraft {label} layer.addItem returned no layer id"
                ))
            })?;
        crate::utility_effectcraft_three_d_camera::enable_three_d_camera_switches(
            layer_id,
            |cmd, params| self.exec(cmd, params),
        )
        .map_err(|e| {
            CompositorDomainError::Validation(format!(
                "EffectCraft {label} overlay: layer.setSwitch (threeD) failed for layer {layer_id}: {e}"
            ))
        })?;
        // overlays participate in motion blur; no caller may skip it
        crate::utility_effectcraft_motion_blur::enable_motion_blur_switches(
            layer_id,
            |cmd, params| self.exec(cmd, params),
        )
        .map_err(|e| {
            CompositorDomainError::Validation(format!(
                "EffectCraft {label} overlay: layer.setSwitch (motionBlur) failed for layer {layer_id}: {e}"
            ))
        })?;
        tracing::debug!(
            "overlay {label}: threeD + motionBlur switches enabled on layer {layer_id}"
        );
        // Best-effort rename: a failing rename must not abort the overlay
        // import (see `fake_rename_is_best_effort_in_overlay_import_path`).
        if let Err(e) = self.exec("layer.rename", json!({ "layer": layer_id, "name": label })) {
            tracing::warn!(
                "overlay {label}: layer.rename failed (best-effort, import continues): {e}"
            );
        }
        Ok(crate::taxonomy_compositor_vo::LayerId::new(
            layer_id.to_string(),
        ))
    }

    fn reopen_main_comp(&mut self, context: &str) -> Result<(), CompositorDomainError> {
        self.exec("comp.open", json!({"comp": MAIN_COMP_ID})).map_err(|e| {
            CompositorDomainError::Validation(format!(
                "failed to reopen main comp {MAIN_COMP_ID} ({context}; active composition may no longer be main comp {MAIN_COMP_ID}): {e}"
            ))
        })?;
        Ok(())
    }

    /// Resolve the runtime transport selection: `EFFECTCRAFT_TRANSPORT`
    /// env var (`mcp-stdio` | `fake`);
    /// when unset or empty, defaults to `McpStdio`
    /// (`EffectcraftTransportConfig::default()`). JSON-quoted forms are
    /// tolerated; unrecognized non-empty values warn and fall back to
    /// `McpStdio`.
    #[must_use]
    pub fn resolve_transport() -> EffectcraftTransportConfig {
        Self::resolve_transport_override(None)
    }

    /// Resolve the transport given an already-parsed CLI override.
    /// Precedence: CLI > `EFFECTCRAFT_TRANSPORT` env > default (`McpStdio`).
    #[must_use]
    pub fn resolve_transport_override(
        cli_transport: Option<EffectcraftTransportConfig>,
    ) -> EffectcraftTransportConfig {
        if let Some(config) = cli_transport {
            return config;
        }
        Self::resolve_transport_from_env()
    }

    /// Resolve the transport with an optional raw CLI flag value.
    /// Precedence: CLI > env > default (`McpStdio`). The CLI value is
    /// parsed via `EffectcraftTransportConfig::parse_cli_value`.
    #[must_use]
    pub fn resolve_transport_cli(cli_value: Option<&str>) -> EffectcraftTransportConfig {
        if let Some(cli_value) = cli_value {
            if let Ok(config) = EffectcraftTransportConfig::parse_cli_value(cli_value, false) {
                return config;
            }
            tracing::warn!(
                "unrecognized --effectcraft-transport value {cli_value:?}; falling back to default"
            );
        }
        Self::resolve_transport_from_env()
    }

    fn resolve_transport_from_env() -> EffectcraftTransportConfig {
        let default = EffectcraftTransportConfig::default();
        let Ok(raw) = std::env::var("EFFECTCRAFT_TRANSPORT") else {
            return default;
        };
        let trimmed = raw.trim();
        if trimmed.is_empty() {
            return default;
        }
        match EffectcraftTransportConfig::parse_cli_value(trimmed, true) {
            Ok(config) => config,
            Err(other) => {
                tracing::warn!(
                    "unrecognized EFFECTCRAFT_TRANSPORT value {other:?}; falling back to default"
                );
                default
            }
        }
    }

    /// True when `EFFECTCRAFT_TRANSPORT=fake` selects the in-memory
    /// Fake transport.
    #[must_use]
    pub fn fake_transport_selected() -> bool {
        Self::resolve_transport() == EffectcraftTransportConfig::Fake
    }

    /// Return the resolved transport kind (observable after `connect`).
    #[must_use]
    pub fn transport(&self) -> EffectcraftTransport {
        self.transport
    }

    /// Return a ready-to-use session backed by
    /// `EffectcraftTransport::Fake`. Bypasses the public `connect`
    /// entry point and needs no `effectcraft-cli` on PATH; production
    /// callers use `connect(EffectcraftTransportConfig, ...)` only.
    #[must_use]
    pub fn with_fake_transport() -> Self {
        Self {
            transport: EffectcraftTransport::Fake,
            ..Self::default()
        }
    }

    /// Seed the fake importer from the manifest rather than fabricating bindings in the drive.
    pub(crate) fn configure_fake_layers(&mut self, layers: &[Value]) {
        let names: Vec<&str> = layers
            .iter()
            .filter_map(|layer| layer.get("name").and_then(Value::as_str))
            .collect();
        self.state
            .insert("manifest_layer_names".to_owned(), json!(names));
    }

    /// Arm the fake's `layer.rename` handler to fail its next call, so the
    /// production best-effort rename branch (warn + continue) in
    /// `import_overlay_asset` can be exercised. Test-only.
    pub fn arm_fake_rename_failure(&mut self) {
        self.state
            .insert("fake_rename_fail_armed".to_string(), json!(true));
    }

    /// Arm the fake's `layer.setSwitch` to fail its next call for `switch_name`
    /// (e.g. `"motionBlur"`); other switches still succeed. Test-only.
    pub fn arm_fake_set_switch_failure(&mut self, switch_name: &str) {
        self.state
            .insert("fake_set_switch_fail_armed".to_string(), json!(true));
        self.state.insert(
            "fake_set_switch_fail_target".to_string(),
            json!(switch_name),
        );
    }

    /// Spawn the headless `effectcraft-cli mcp` child and arm the MCP
    /// pipe state (`child`, `stdin`, `reader`, `next_id`).
    fn connect_mcp_stdio(&mut self) -> Result<(), EffectcraftError> {
        let mut child = crate::utility_effectcraft_spawn::spawn_effectcraft(
            Command::new(crate::utility_effectcraft_spawn::EFFECTCRAFT_CLI)
                .args(mcp_spawn_args())
                .stdin(Stdio::piped())
                .stdout(Stdio::piped())
                .stderr(Stdio::null()),
        )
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
    // 65 s read deadline: the server itself times out requests at 60 s,
    // so the client budget exceeds the server's by 5 s.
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
    parse_mcp_tool_payload(result)
}
