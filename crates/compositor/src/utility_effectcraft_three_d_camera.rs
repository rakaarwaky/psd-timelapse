//! THE single home for 3D-camera (threeD) switch-on logic.
//!
//! Every layer in the compositor (PSD layers, brush/cursor overlays,
//! mask-reveal capsule shapes, and every other imported element) must have
//! `threeD` enabled so the 3D camera frames the design correctly. No other
//! file may set this switch directly — all switch-on logic flows through this
//! module. The `motionBlur` switch is enabled by the sibling
//! [`crate::utility_effectcraft_motion_blur`] module.
//!
//! Two executor variants are provided:
//! * [`enable_three_d_camera_switches`] — session-executor path
//!   (`&mut dyn ICompositorEffectcraftSessionProtocol`).
//! * [`enable_three_d_camera_switches_cli`] — CLI `run_cmd` path
//!   (effectcraft `exec` subprocess).
//!
//! Both variants are thin wrappers over the shared
//! [`THREE_D_CAMERA_SWITCHES`] constant, so the list of switches can never
//! drift between paths.

use serde_json::{Value, json};

use crate::taxonomy_compositor_error::CompositorDomainError;

/// The single switch that makes a layer participate in the 3D camera.
///
/// This is the single source of truth for *which* threeD switch is enabled.
pub const THREE_D_CAMERA_SWITCHES: [&str; 1] = ["threeD"];

/// Enable the 3D-camera switch on a layer through a session executor.
///
/// # Arguments
/// * `layer_id` — the EffectCraft numeric layer id.
/// * `exec_fn` — a `FnMut(&str, Value) -> Result<Value, _>` that executes an
///   EffectCraft command (typically `session.exec`).
pub fn enable_three_d_camera_switches<F>(
    layer_id: u32,
    exec_fn: F,
) -> Result<(), CompositorDomainError>
where
    F: FnMut(&str, Value) -> Result<Value, CompositorDomainError>,
{
    let mut exec_fn = exec_fn;
    for switch in THREE_D_CAMERA_SWITCHES {
        exec_fn(
            "layer.setSwitch",
            json!({
                "layer": layer_id,
                "switch": switch,
                "value": true,
            }),
        )?;
    }
    Ok(())
}

/// Enable the 3D-camera switch on a layer through a CLI `run_cmd` executor.
///
/// Errors are swallowed (best-effort) to match the pre-existing behaviour of
/// `enable_brush_switches_with_runner` and `enable_cursor_switches` in the brush/drag capabilities.
pub fn enable_three_d_camera_switches_cli<F>(
    ecproj_path: &std::path::Path,
    layer_id: u32,
    run_cmd: &mut F,
) -> Result<(), CompositorDomainError>
where
    F: FnMut(&std::path::Path, &[&str]) -> Result<Value, CompositorDomainError>,
{
    for switch in THREE_D_CAMERA_SWITCHES {
        let params = format!(
            "{{\"layer\": {layer_id}, \"switch\": \"{switch}\", \"value\": true}}"
        );
        let _ = run_cmd(
            ecproj_path,
            &["exec", "layer.setSwitch", "--params", &params],
        );
    }
    Ok(())
}