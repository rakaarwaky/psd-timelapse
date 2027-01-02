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

use crate::contract_compositor_protocol::{
    ICompositorEffectcraftMcpTransportProtocol, ICompositorEffectcraftSessionProtocol,
};
use crate::taxonomy_compositor_constant::{COMP_HEIGHT_F64, COMP_WIDTH_F64};
use crate::taxonomy_compositor_error::CompositorDomainError;
pub use crate::taxonomy_compositor_error::EffectcraftError;
use psd_shared::taxonomy_effectcraft_constant::MAIN_COMP_ID;
use psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig;
use serde_json::{Value, json};
use std::collections::HashMap;
use std::io::Write;
use std::path::Path;

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Persistent EffectCraft session.
///
/// Implements `ICompositorEffectcraftSessionProtocol`. `connect`
/// installs the `EffectcraftTransportConfig` selection: for `McpStdio`
/// it spawns the child MCP process, for `Fake` it keeps an in-memory
/// `state` map. `Default` means not connected; command methods report
/// not-connected until `connect` is called.
#[derive(Default)]
pub struct EffectcraftSession {
    /// Selected transport kind; read by every command method.
    transport: EffectcraftTransportConfig,
    /// Process-backed MCP stdio transport seam (McpStdio only), injected by
    /// the composition root (`root_compositor_container`). `None` means no
    /// transport was wired: McpStdio commands report not-connected.
    mcp: Option<Box<dyn ICompositorEffectcraftMcpTransportProtocol>>,
    /// In-memory project state, active only for the fake transport.
    state: HashMap<String, Value>,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

/// Manual `Debug`: the injected transport seam is a trait object, so report
/// whether it is wired instead of its internals.
impl std::fmt::Debug for EffectcraftSession {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("EffectcraftSession")
            .field("transport", &self.transport)
            .field("mcp_wired", &self.mcp.is_some())
            .field("state_entries", &self.state.len())
            .finish()
    }
}

impl ICompositorEffectcraftSessionProtocol for EffectcraftSession {
    fn connect(&mut self, config: EffectcraftTransportConfig) -> Result<(), CompositorDomainError> {
        if let Err(close_err) = self.close() {
            tracing::warn!("EffectCraft session close before reconnect failed: {close_err}");
        }
        match config {
            EffectcraftTransportConfig::McpStdio => {
                self.mcp()?.spawn()?;
                self.transport = EffectcraftTransportConfig::McpStdio;
            }
            EffectcraftTransportConfig::Fake => {
                self.state.clear();
                self.transport = EffectcraftTransportConfig::Fake;
            }
        }
        Ok(())
    }

    fn exec(&mut self, command: &str, params: Value) -> Result<Value, CompositorDomainError> {
        match self.transport {
            EffectcraftTransportConfig::Fake => fake_exec_call(&mut self.state, command, params),
            EffectcraftTransportConfig::McpStdio => {
                // 1:1 mapping: the engine command id and params feed
                // the MCP `command_run` tool.
                let args = json!({ "id": command, "params": params });
                self.mcp()?.call("command_run", args)
            }
        }
    }

    fn batch(&mut self, steps: Vec<(String, Value)>) -> Result<Vec<Value>, CompositorDomainError> {
        match self.transport {
            EffectcraftTransportConfig::Fake => {
                let mut results = Vec::with_capacity(steps.len());
                for (command, params) in steps {
                    results.push(fake_exec_call(&mut self.state, &command, params)?);
                }
                Ok(results)
            }
            EffectcraftTransportConfig::McpStdio => {
                // One MCP request carries every step; the server runs it
                // as a single engine.batch undo step.
                let step_objs: Vec<Value> = steps
                    .into_iter()
                    .map(|(id, params)| json!({ "id": id, "params": params }))
                    .collect();
                let args = json!({ "steps": step_objs });
                let result = self.mcp()?.call("command_batch", args)?;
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
            EffectcraftTransportConfig::Fake => {
                Ok(Value::Object(self.state.clone().into_iter().collect()))
            }
            EffectcraftTransportConfig::McpStdio => {
                let project = self.mcp()?.call("get_project", json!({}))?;
                let active_comp = match project.get("activeComp") {
                    Some(Value::Number(id)) => match id.as_u64() {
                        Some(comp_id) => {
                            self.mcp()?.call("get_comp", json!({ "comp": comp_id }))?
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
            EffectcraftTransportConfig::Fake => {
                let json = serde_json::to_string_pretty(&Value::Object(
                    self.state.clone().into_iter().collect(),
                ))
                .map_err(EffectcraftError::Json)?;
                let mut file = std::fs::File::create(ecproj_path).map_err(EffectcraftError::Io)?;
                file.write_all(json.as_bytes())
                    .map_err(EffectcraftError::Io)?;
                Ok(())
            }
            EffectcraftTransportConfig::McpStdio => {
                let args = json!({ "path": ecproj_path.display().to_string() });
                self.mcp()?.call("save_project", args)?;
                Ok(())
            }
        }
    }

    fn close(&mut self) -> Result<(), CompositorDomainError> {
        // A session without an injected transport (fake/default) closes as a
        // no-op; only a wired MCP seam can fail.
        if let Some(mcp) = self.mcp.as_deref_mut() {
            mcp.close()?;
        }
        if self.transport != EffectcraftTransportConfig::Fake {
            self.transport = EffectcraftTransportConfig::McpStdio;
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
        let info = self.info();
        let info_res = match self.with_comp_restored("after info failure", info) {
            Ok(v) => v,
            Err(e) => {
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
        let (fit_scale, offset_x, offset_y) = psd_shared::utility_common_canvas::fit_canvas(
            (psd_w, psd_h),
            (COMP_WIDTH_F64, COMP_HEIGHT_F64),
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
        let pos_res =
            self.read_imported_prop_value(imported_layer_id, main_layer_id, "transform/position");
        let pos_value = self.with_comp_restored("after prop.get failure", pos_res)?;
        let anc_res =
            self.read_imported_prop_value(imported_layer_id, main_layer_id, "transform/anchor");
        let anc_value = self.with_comp_restored("after prop.get failure", anc_res)?;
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
        let asset = crate::utility_effectcraft_assets::locate_brush_asset()?;
        // Every overlay gets its threeD and motion-blur switches enabled in
        // `import_overlay_asset`.
        self.import_overlay_asset(&asset, "brush")
    }

    fn import_cursor_overlay(
        &mut self,
    ) -> Result<crate::taxonomy_compositor_vo::LayerId, CompositorDomainError> {
        let asset = crate::utility_effectcraft_assets::locate_cursor_asset()?;
        self.import_overlay_asset(&asset, "cursor")
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

impl EffectcraftSession {
    /// Construct a session with an injected MCP stdio transport seam
    /// (the composition root wires `McpStdioTransport`).
    #[must_use]
    pub fn new(mcp: Box<dyn ICompositorEffectcraftMcpTransportProtocol>) -> Self {
        Self {
            mcp: Some(mcp),
            ..Self::default()
        }
    }

    /// Attach an MCP stdio transport seam (builder form). The composition
    /// root wires the seam even into fake sessions so an explicit `McpStdio`
    /// override can still spawn the engine.
    #[must_use]
    pub fn with_mcp_transport(
        mut self,
        mcp: Box<dyn ICompositorEffectcraftMcpTransportProtocol>,
    ) -> Self {
        self.mcp = Some(mcp);
        self
    }

    /// Borrow the injected MCP transport, or report not-connected.
    fn mcp(
        &mut self,
    ) -> Result<&mut dyn ICompositorEffectcraftMcpTransportProtocol, EffectcraftError> {
        match self.mcp.as_deref_mut() {
            Some(mcp) => Ok(mcp),
            None => Err(EffectcraftError::NotConnected),
        }
    }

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
        Ok(crate::taxonomy_compositor_vo::LayerId::new(layer_id))
    }

    /// Run a step that may fail; on failure, reopen the main comp (best
    /// effort, warn on failure) and hand the original error back.
    fn with_comp_restored<T>(
        &mut self,
        context: &str,
        result: Result<T, CompositorDomainError>,
    ) -> Result<T, CompositorDomainError> {
        if result.is_err()
            && let Err(open_err) = self.reopen_main_comp(context)
        {
            tracing::warn!("{open_err}");
        }
        result
    }

    /// Read one property value off an imported layer inside the currently
    /// open imported comp.
    fn read_imported_prop_value(
        &mut self,
        imported_layer_id: u64,
        main_layer_id: u32,
        path: &str,
    ) -> Result<Option<Value>, CompositorDomainError> {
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
    }

    fn reopen_main_comp(&mut self, context: &str) -> Result<(), CompositorDomainError> {
        self.exec("comp.open", json!({"comp": MAIN_COMP_ID})).map_err(|e| {
            CompositorDomainError::Validation(format!(
                "failed to reopen main comp {MAIN_COMP_ID} ({context}; active composition may no longer be main comp {MAIN_COMP_ID}): {e}"
            ))
        })?;
        Ok(())
    }

    /// Resolve the runtime transport selection.
    ///
    /// Precedence: CLI value > `EFFECTCRAFT_TRANSPORT` env var > default
    /// (`McpStdio`). The CLI value is the raw `--effectcraft-transport`
    /// token and is parsed via `EffectcraftTransportConfig::parse_cli_value`;
    /// an unrecognized CLI value warns and falls back to the env/default
    /// path.
    #[must_use]
    pub fn resolve_transport(cli_value: Option<&str>) -> EffectcraftTransportConfig {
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
        Self::resolve_transport(None) == EffectcraftTransportConfig::Fake
    }

    /// Return the resolved transport kind (observable after `connect`).
    #[must_use]
    pub fn transport(&self) -> EffectcraftTransportConfig {
        self.transport
    }

    /// Return a ready-to-use session backed by
    /// `EffectcraftTransportConfig::Fake`. Bypasses the public `connect`
    /// entry point and needs no `effectcraft-cli` on PATH; production
    /// callers use `connect(EffectcraftTransportConfig, ...)` only.
    #[cfg(any(test, feature = "fake"))]
    #[must_use]
    pub fn with_fake_transport() -> Self {
        Self {
            transport: EffectcraftTransportConfig::Fake,
            ..Self::default()
        }
    }

    /// Seed the fake importer from the manifest rather than fabricating bindings in the drive.
    #[cfg(any(test, feature = "fake"))]
    pub(crate) fn configure_fake_layers(
        &mut self,
        layers: &[psd_scripting::taxonomy_scripting_vo::LayerManifest],
    ) {
        let names: Vec<&str> = layers.iter().map(|layer| layer.name.as_str()).collect();
        self.state
            .insert("manifest_layer_names".to_owned(), json!(names));
    }

    /// Arm the fake's `layer.rename` handler to fail its next call, so the
    /// production best-effort rename branch (warn + continue) in
    /// `import_overlay_asset` can be exercised. Test-only.
    #[cfg(any(test, feature = "fake"))]
    pub fn arm_fake_rename_failure(&mut self) {
        self.state
            .insert("fake_rename_fail_armed".to_string(), json!(true));
    }

    /// Arm the fake's `effect.apply` handler to fail its next call, so the
    /// production hard-error branch in `apply_mask_reveal_with` (abort
    /// before the track matte is installed) can be exercised. Test-only.
    #[cfg(any(test, feature = "fake"))]
    pub fn arm_fake_effect_apply_failure(&mut self) {
        self.state
            .insert("fake_effect_apply_fail_armed".to_string(), json!(true));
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
}

/// Execute a command against the in-memory fake simulator when the `fake`
/// feature (or unit-test cfg) is enabled.
#[cfg(any(test, feature = "fake"))]
fn fake_exec_call(
    state: &mut HashMap<String, Value>,
    command: &str,
    params: Value,
) -> Result<Value, CompositorDomainError> {
    crate::utility_effectcraft_fake::fake_exec(state, command, params)
}

/// Fake transport fallback for builds without the `fake` feature: the env
/// var can still select `Fake`, but the simulator is compiled out, so the
/// command fails with an actionable message instead of a silent no-op.
#[cfg(not(any(test, feature = "fake")))]
fn fake_exec_call(
    state: &mut HashMap<String, Value>,
    command: &str,
    params: Value,
) -> Result<Value, CompositorDomainError> {
    let _ = (state, command, params);
    Err(CompositorDomainError::Validation(
        "fake EffectCraft transport is unavailable in this build (enable the `fake` cargo feature)"
            .to_owned(),
    ))
}
