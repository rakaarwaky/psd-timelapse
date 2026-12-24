//! EffectCraft runner utility for compositor capabilities.
//!
//! Stateless helper function for invoking `effectcraft-cli` from compositor
//! capabilities. All capabilities use this to avoid duplicate
//! `run_effectcraft` implementations.
//!
//! Keyframe planning / session appliers live in
//! `utility_effectcraft_keyframes` and shared manifest parsing / window
//! coalescing live in `taxonomy_effectcraft_keyframes_vo` (AES301 size
//! split). The public items below are re-exported (`pub use`) so
//! existing imports keep working.

use crate::taxonomy_compositor_error::CompositorDomainError;
use serde_json::{Value, json};
use std::path::Path;

// AES301 size split: keyframe planning / session appliers moved to
// `utility_effectcraft_keyframes` (still utility layer; contract refs
// stay fully-qualified there). Shared pure parsing / window helpers
// moved to `taxonomy_effectcraft_keyframes_vo` so no utility→utility
// imports remain. Re-exported below.
pub use crate::taxonomy_effectcraft_keyframes_vo::{
    coalesce_drag_windows, merge_active_frame_windows, parse_brush_manifest,
    parse_brush_manifest_value, parse_drag_manifest_layers,
};
pub use crate::utility_effectcraft_keyframes::{
    bind_fake_manifest_layer_fallback, bind_manifest_layer_by_name, keyframe_scalar_params,
    keyframe_vec3_params, mask_reveal_config_for_layer, plan_brush_keyframes,
    session_apply_brush_manifest, session_apply_camera_manifest, session_apply_drag_manifest,
    session_apply_scalar_keyframe, session_apply_vec3_keyframe,
};

/// Execute effectcraft-cli with given arguments and return parsed JSON result.
///
/// # Arguments
/// * `ecproj_path` - Path to EffectCraft project file
/// * `args` - Command-line arguments to pass to `effectcraft-cli`
///
/// # Returns
/// * `Ok(serde_json::Value)` on success
/// * `Err(CompositorDomainError)` on failure
pub fn run_effectcraft(
    ecproj_path: &Path,
    args: &[&str],
) -> Result<serde_json::Value, CompositorDomainError> {
    let mut cmd = std::process::Command::new("effectcraft-cli");
    cmd.arg("--project").arg(ecproj_path);
    cmd.args(args);
    if args.first().copied() == Some("exec") {
        cmd.arg("--save-as").arg(ecproj_path);
    }
    let output = cmd
        .stdout(std::process::Stdio::piped())
        .stderr(std::process::Stdio::piped())
        .output()
        .map_err(|e| {
            if e.kind() == std::io::ErrorKind::NotFound {
                CompositorDomainError::Io(
                    "effectcraft-cli not found on PATH; install EffectCraft CLI or add it to PATH"
                        .to_owned(),
                )
            } else {
                CompositorDomainError::Validation(format!("Failed to spawn effectcraft-cli: {e}"))
            }
        })?;
    if !output.status.success() {
        let stderr = String::from_utf8_lossy(&output.stderr);
        let cmd_label = args.iter().take(2).copied().collect::<Vec<_>>().join(" ");
        return Err(CompositorDomainError::Validation(format!(
            "effectcraft-cli ({cmd_label}) failed: {stderr}"
        )));
    }
    let stdout = String::from_utf8_lossy(&output.stdout);
    let trimmed = stdout.trim();
    if trimmed.is_empty() {
        return Ok(serde_json::Value::Null);
    }
    serde_json::from_str(trimmed).map_err(|e| {
        CompositorDomainError::Validation(format!(
            "Failed to parse effectcraft-cli JSON output: {e}; stdout: {trimmed}"
        ))
    })
}

/// Compute uniform scale and center offset to fit a PSD canvas `(psd_w, psd_h)`
/// inside the target EffectCraft composition `(comp_w, comp_h)`.
///
/// Returns `(fit_scale, offset_x, offset_y)`. When any dimension is non-finite
/// or `<= 0.0`, returns `(1.0, 0.0, 0.0)`.
#[must_use]
pub fn compute_psd_fit_transform(
    psd_w: f64,
    psd_h: f64,
    comp_w: f64,
    comp_h: f64,
) -> (f64, f64, f64) {
    if !psd_w.is_finite()
        || !psd_h.is_finite()
        || !comp_w.is_finite()
        || !comp_h.is_finite()
        || psd_w <= 0.0
        || psd_h <= 0.0
        || comp_w <= 0.0
        || comp_h <= 0.0
    {
        return (1.0, 0.0, 0.0);
    }
    let scale = (comp_w / psd_w).min(comp_h / psd_h);
    let offset_x = (comp_w - psd_w * scale) * 0.5;
    let offset_y = (comp_h - psd_h * scale) * 0.5;
    (scale, offset_x, offset_y)
}

/// Strip a trailing `/<file>.psd` or `\<file>.psd` (or `.psb`) suffix from an
/// imported EffectCraft layer name while preserving legitimate `/` in layer
/// names like `"BG / Sky"`.
#[must_use]
pub fn clean_imported_layer_name(name: &str) -> String {
    let trimmed = name.trim();
    if let Some((prefix, suffix)) = trimmed.rsplit_once(['/', '\\']) {
        let lower = suffix.trim().to_ascii_lowercase();
        if lower.ends_with(".psd") || lower.ends_with(".psb") {
            let cleaned = prefix.trim();
            if !cleaned.is_empty() {
                return cleaned.to_owned();
            }
        }
    }
    trimmed.to_owned()
}

/// Convert a PSD layer name to the manifest's canonical layer id.
pub fn layer_manifest_key(name: &str) -> String {
    let base = clean_imported_layer_name(name);
    let Some(num) = base
        .rsplit_once(' ')
        .and_then(|(_, rest)| rest.parse::<usize>().ok())
    else {
        return String::new();
    };
    format!("layer_{num}")
}

/// Build the `comp.new` params JSON for a PSD timelapse composition.
pub fn session_comp_new_params(name: &str, fps: f64, duration_sec: f64) -> Value {
    let effective_fps = if fps > 0.0 { (fps as u32).max(1) } else { 30 };
    json!({
        "name": name,
        "width": 1080,
        "height": 1920,
        "duration": duration_sec,
        "frameRate": effective_fps,
        "background": [0, 0, 0],
    })
}

/// Build a `layer.timing` params JSON.
pub fn session_timing_params(
    layer_id: u32,
    start_sec: f64,
    end_sec: f64,
    duration_sec: f64,
) -> Value {
    json!({
        "layers": [layer_id],
        "in": start_sec,
        "out": end_sec.min(duration_sec),
        "start": 0.0,
    })
}

/// Locate a shared asset file in `crates/shared/assets`.
///
/// Searches CWD-relative repo paths, the executable's directory tree, and the
/// build-tree `CARGO_MANIFEST_DIR` fallback; returns the canonicalized path
/// of the first existing candidate.
fn locate_shared_asset(file_name: &str) -> Result<std::path::PathBuf, CompositorDomainError> {
    let mut candidates: Vec<std::path::PathBuf> = [
        format!("crates/shared/assets/{file_name}"),
        format!("../../shared/assets/{file_name}"),
        format!("../shared/assets/{file_name}"),
        format!("./crates/shared/assets/{file_name}"),
    ]
    .into_iter()
    .map(std::path::PathBuf::from)
    .collect();
    if let Ok(exe) = std::env::current_exe()
        && let Some(dir) = exe.parent()
    {
        candidates.push(dir.join("crates/shared/assets").join(file_name));
        candidates.push(dir.join("assets").join(file_name));
    }
    candidates.push(
        std::path::PathBuf::from(env!("CARGO_MANIFEST_DIR"))
            .join("../shared/assets")
            .join(file_name),
    );

    for candidate in &candidates {
        if candidate.exists() {
            return candidate
                .canonicalize()
                .map_err(|e| CompositorDomainError::Io(e.to_string()));
        }
    }

    let searched = candidates
        .iter()
        .map(|p| p.display().to_string())
        .collect::<Vec<_>>()
        .join(", ");
    Err(CompositorDomainError::Validation(format!(
        "{file_name} not found in shared assets (searched: {searched}; place {file_name} in <exe_dir>/assets/{file_name} or crates/shared/assets/{file_name})"
    )))
}

/// Locate `brush.png` in shared assets.
pub fn locate_brush_asset() -> Result<std::path::PathBuf, CompositorDomainError> {
    locate_shared_asset("brush.png")
}

/// Locate `cursor.png` in shared assets.
pub fn locate_cursor_asset() -> Result<std::path::PathBuf, CompositorDomainError> {
    locate_shared_asset("cursor.png")
}

/// Parse a layer id from an EffectCraft `layer.addItem`/`layer.newCamera`
/// result. Supported shapes: `{"result": {"id": N}}` (subprocess), `{"id": N}`
/// (MCP), `{"result": N}`, `{"layer": N}`, `{"result": {"layer": N}}`, and a
/// bare number. Returns `None` when no shape matches.
pub fn parse_effectcraft_layer_id(v: &Value) -> Option<u32> {
    v.get("result")
        .and_then(|r| r.get("id"))
        .and_then(|x| x.as_u64())
        .or_else(|| v.get("id").and_then(|x| x.as_u64()))
        .or_else(|| v.get("result").and_then(|x| x.as_u64()))
        .or_else(|| v.get("layer").and_then(|x| x.as_u64()))
        .or_else(|| {
            v.get("result")
                .and_then(|r| r.get("layer"))
                .and_then(|x| x.as_u64())
        })
        .or_else(|| v.as_u64())
        .map(|n| n as u32)
}

/// Compute non-negative frame indices where `brush.png` must be hidden
/// (`transform/opacity = 0.0`) outside active brush stroke windows.
///
/// Emits frame `0` (if the first window starts after frame `1`), `start - 1`
/// before each window when `start > 0`, and `end + 1` after each window,
/// deduplicating shared 1-frame gap boundaries.
#[must_use]
pub fn brush_hide_opacity_frames(windows: &[(i64, i64)]) -> Vec<i64> {
    let merged = crate::taxonomy_effectcraft_keyframes_vo::merge_active_frame_windows(windows);
    let mut frames = Vec::new();
    for (idx, &(start, end)) in merged.iter().enumerate() {
        if idx == 0 && start > 1 {
            frames.push(0);
        }
        if start > 0 {
            let pre = start - 1;
            if frames.last().copied() != Some(pre) {
                frames.push(pre);
            }
        }
        frames.push(end.saturating_add(1));
    }
    frames
}
