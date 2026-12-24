//! EffectCraft runner utility for compositor capabilities.
//!
//! Stateless helpers for invoking `effectcraft-cli` from compositor
//! capabilities: running the CLI, locating shared overlay assets, and
//! parsing EffectCraft JSON result payloads.

use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_vo::ScriptingManifestData;
use serde_json::Value;
use std::path::Path;

/// Parse the raw scripting manifest JSON into [`ScriptingManifestData`].
///
/// # Errors
///
/// Returns [`CompositorDomainError::Validation`] when the manifest is not
/// valid JSON.
pub fn parse_scripting_manifest_json(
    raw: &str,
) -> Result<ScriptingManifestData, CompositorDomainError> {
    let v: Value = serde_json::from_str(raw).map_err(|e| {
        CompositorDomainError::Validation(format!("invalid scripting manifest JSON: {e}"))
    })?;
    Ok(derive_scripting_manifest_data(&v))
}

/// Derive the manifest values from a parsed scripting manifest JSON value.
pub fn derive_scripting_manifest_data(v: &Value) -> ScriptingManifestData {
    let fps_f64 = v
        .get("fps")
        .and_then(|x| x.as_f64())
        .filter(|f| *f > 0.0)
        .unwrap_or(30.0);
    let total_frames_u64 = v
        .get("total_frames")
        .and_then(|x| x.as_u64())
        .filter(|n| *n > 0)
        .unwrap_or(1);
    let duration_sec = total_frames_u64 as f64 / fps_f64;
    let manifest_layers = v
        .get("layers")
        .and_then(|x| x.as_array())
        .cloned()
        .unwrap_or_default();
    let canvas = v.get("canvas");
    let psd_w = canvas
        .and_then(|c| c.get("width"))
        .and_then(|x| x.as_f64())
        .unwrap_or(1080.0);
    let psd_h = canvas
        .and_then(|c| c.get("height"))
        .and_then(|x| x.as_f64())
        .unwrap_or(1920.0);
    ScriptingManifestData {
        fps_f64,
        duration_sec,
        total_frames_u64,
        manifest_layers,
        psd_w,
        psd_h,
    }
}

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
