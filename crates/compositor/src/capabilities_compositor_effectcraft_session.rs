//! EffectCraft session capability.
//!
//! Two transports: `McpStdio` (persistent `effectcraft-cli mcp` over
//! headless JSON-RPC 2.0 over stdio, 65 s read deadline, the only
//! production transport) and `Fake` (in-memory test session, no process,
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
use crate::utility_effectcraft_transport::{
    build_mcp_request_line, mcp_spawn_args, parse_mcp_tool_payload,
};
use psd_shared::taxonomy_effectcraft_names::MAIN_COMP_ID;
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
/// `Fake` is test-only; tests select it via `with_fake_transport()`.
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
    /// In-memory project state, active when `transport == Fake`.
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
                    "effectcraft-cli not found on PATH; install EffectCraft CLI or add it to PATH"
                        .to_owned(),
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
            EffectcraftTransport::Fake => self.fake_exec(command, params),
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
                    results.push(self.fake_exec(&command, params)?);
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
                CompositorDomainError::Validation(
                    "EffectCraft brush import returned no item id".to_owned(),
                )
            })?;
        let add_res = self.exec("layer.addItem", json!({"item": item_id}))?;
        let layer_id = crate::utility_effectcraft_runner::parse_effectcraft_layer_id(&add_res)
            .ok_or_else(|| {
                CompositorDomainError::Validation(
                    "EffectCraft brush layer.addItem returned no layer id".to_owned(),
                )
            })?;
        crate::utility_effectcraft_three_d_camera::enable_three_d_camera_switches(
            layer_id,
            |cmd, params| self.exec(cmd, params),
        )?;
        crate::utility_effectcraft_motion_blur::enable_motion_blur_switches(
            layer_id,
            |cmd, params| self.exec(cmd, params),
        )?;
        Ok(crate::taxonomy_compositor_vo::LayerId::new(
            layer_id.to_string(),
        ))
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
        )?;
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

    /// Arm the fake's `layer.rename` handler to fail its next call, so the
    /// production best-effort rename branch (warn + continue) in
    /// `import_overlay_asset` can be exercised. Test-only.
    pub fn arm_fake_rename_failure(&mut self) {
        self.state
            .insert("fake_rename_fail_armed".to_string(), json!(true));
    }

    /// Fake dispatch: mutate `state` and return the step result.
    /// Stub shapes mirror the engine responses the persistent
    /// preparation drive loop reads. A response carrying an `error` key
    /// is mapped to `Err` on the protocol path (see `exec`), so the fake
    /// can exercise production failure branches (e.g. the best-effort
    /// rename path in `import_overlay_asset`).
    fn fake_exec(&mut self, command: &str, params: Value) -> Result<Value, CompositorDomainError> {
        let result: Value = match command {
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
            // PSD-layer import: one composition plus one item id, so the
            // drive loop can resolve comp ids, layer names, and item ids.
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
                // The engine returns one composition plus one image item;
                // the active imported comp exposes synthetic layer names so
                // the drive loop can resolve layer ids from `info`.
                // Blend modes come from the `paths` import hint when present;
                // the drive loop reads `blend_mode` off the same layer objects
                // that it later re-creates via `layer.addItem`.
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
                // Record the imported comp item so the drive loop
                // filter against `info().project.items` keeps it.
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
                let time = params.get("time").cloned().unwrap_or(Value::Null);
                let path = params.get("path").cloned().unwrap_or(Value::Null);
                let value = params.get("value").cloned().unwrap_or(Value::Null);
                self.push_list_entry(
                    "keyframes",
                    json!({"layer": layer, "frame": frame, "time": time, "path": path, "value": value}),
                );
                json!({"ok": true})
            }
            "prop.toggleAnimation" => json!({"ok": true}),
            "layer.newShape" => {
                // First shape id is always 100 (base + 0).
                let next = self
                    .state
                    .get("shapes")
                    .and_then(|v| v.as_array().map(|a| a.len()))
                    .unwrap_or(0);
                let shape_id = next as u64 + 100;
                self.push_list_entry(
                    "shapes",
                    json!({
                        "id": shape_id,
                        "name": params.get("name").cloned().unwrap_or(Value::Null),
                        "size": params.get("size").cloned().unwrap_or(Value::Null),
                        "position": params.get("position").cloned().unwrap_or(Value::Null),
                    }),
                );
                json!({"layer": shape_id})
            }
            // Anchor pinning for mask-reveal capsules: the shape layer's
            // transform/anchor is set so its scale keyframes grow the capsule
            // from its corner instead of its centre.
            "layer.setTransform" => {
                if let Some(prop) = params.get("prop").and_then(|v| v.as_str())
                    && prop == "anchor"
                {
                    self.push_list_entry(
                        "anchors",
                        json!({
                            "layer": params.get("layer").cloned().unwrap_or(Value::Null),
                            "value": params.get("value").cloned().unwrap_or(Value::Null),
                        }),
                    );
                }
                json!({"ok": true})
            }
            "layer.setTrackMatte" => {
                self.push_list_entry("track_mattes", params);
                json!({"ok": true})
            }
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
            // Mirrors the `layer.addItem` shape for camera layer ids.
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
            // Mirrors the `layer.newCamera` shape for null layer ids.
            "layer.newNull" => {
                let next = self
                    .state
                    .get("nulls")
                    .and_then(|v| v.as_array().map(|a| a.len()))
                    .unwrap_or(0);
                let null_id = next as u64 + 1;
                self.push_list_entry(
                    "nulls",
                    json!({
                        "id": null_id,
                        "name": params.get("name").cloned().unwrap_or(Value::Null),
                    }),
                );
                json!({"result": {"id": null_id}})
            }
            // Parent & link: attach the listed layers to the given parent
            // layer. Records the link for regression visibility.
            "layer.setParent" => {
                let layers = params
                    .get("layers")
                    .and_then(Value::as_array)
                    .cloned()
                    .unwrap_or_default();
                let parent = params.get("parent").cloned().unwrap_or(Value::Null);
                self.push_list_entry("parent_links", json!({"layers": layers, "parent": parent}));
                json!({"ok": true})
            }
            "layer.rename" => {
                // Test-only escape hatch: when `arm_fake_rename_failure` has
                // armed this call to fail once, so the production
                // best-effort rename branch (warn + continue) can be exercised.
                // `fake_exec` maps the `error` key to `Err` on the protocol
                // path; the armed flag is consumed here (fail-once).
                let armed = self
                    .state
                    .get("fake_rename_fail_armed")
                    .and_then(Value::as_bool)
                    .unwrap_or(false);
                if armed {
                    self.state.remove("fake_rename_fail_armed");
                    self.state
                        .insert("last_rename_failed".to_string(), json!(true));
                    json!({
                        "error": "fake layer.rename failure (armed via arm_fake_rename_failure)"
                    })
                } else {
                    json!({
                        "ok": true,
                        "layer": params.get("layer").cloned().unwrap_or(Value::Null),
                        "name": params.get("name").cloned().unwrap_or(Value::Null),
                    })
                }
            }
            // Accepts both `layers` (documented) and legacy singular `layer`; records shape for regression visibility
            "layer.setSwitch" => {
                // Recorded `shape` is one of: `"layers"` (plural),
                // `"layer"` (legacy singular), or `"missing"` (neither
                // target present — also covers a wrong param name).
                let shape = if params
                    .get("layers")
                    .and_then(Value::as_array)
                    .is_some_and(|a| !a.is_empty() && a.iter().all(Value::is_number))
                {
                    "layers"
                } else if params.get("layer").is_some() {
                    "layer"
                } else {
                    "missing"
                };
                let switch = params.get("switch").cloned().unwrap_or(Value::Null);
                let value = params.get("value").cloned().unwrap_or(Value::Null);
                self.push_list_entry(
                    "switch_calls",
                    json!({
                        "shape": shape,
                        "layer": params.get("layer").cloned().unwrap_or(Value::Null),
                        "layers": params.get("layers").cloned().unwrap_or(Value::Null),
                        "switch": switch,
                        "value": value,
                    }),
                );
                if shape == "missing" {
                    // Test-diagnostic only: this warn emits only if the host
                    // installs a `tracing` subscriber; the recorded `missing`
                    // shape in state is the asserted regression marker.
                    tracing::warn!(
                        "layer.setSwitch received neither `layers` nor `layer` param; switch {switch} not applied"
                    );
                }
                json!({
                    "ok": true,
                    "shape": shape,
                    "switch": switch,
                    "value": value,
                })
            }
            "layer.timing" => {
                self.push_list_entry("timings", params);
                json!({"ok": true})
            }
            "layer.setBlendMode" => {
                self.push_list_entry("blend_calls", params);
                json!({"ok": true})
            }
            "comp.open" => {
                json!({"ok": true})
            }
            _ => json!({}),
        };
        match result.get("error") {
            Some(msg) => Err(CompositorDomainError::Validation(msg.to_string())),
            None => Ok(result),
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
            .args(mcp_spawn_args())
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
