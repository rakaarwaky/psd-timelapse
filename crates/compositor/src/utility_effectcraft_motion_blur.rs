//! THE single home for motion-blur switch-on logic.
//!
//! Every layer in the compositor must have `motionBlur` enabled so the 3D camera
//! renders the design correctly. No other file may set this switch directly —
//! all switch-on logic flows through this module.
//!
//! Two executor variants are provided:
//! * [`enable_motion_blur_switches`] — session-executor path
//!   (`&mut dyn ICompositorEffectcraftSessionProtocol`).
//! * [`enable_motion_blur_switches_cli`] — CLI `run_cmd` path
//!   (effectcraft `exec` subprocess).
//!
//! Both variants are thin wrappers over the shared
//! [`MOTION_BLUR_SWITCHES`] constant, so the list of switches can never drift
//! between paths.

use serde_json::{Value, json};

use crate::taxonomy_compositor_error::CompositorDomainError;

/// The single switch that makes a layer participate in the motion-blur effect.
///
/// This is the single source of truth for *which* motion-blur switch is enabled.
pub const MOTION_BLUR_SWITCHES: [&str; 1] = ["motionBlur"];

/// Enable the motion-blur switch on a layer through a session executor.
///
/// # Arguments
/// * `layer_id` — the EffectCraft numeric layer id.
/// * `exec_fn` — a `FnMut(&str, Value) -> Result<Value, _>` that executes an
///   EffectCraft command (typically `session.exec`).
pub fn enable_motion_blur_switches<F>(
    layer_id: u32,
    exec_fn: F,
) -> Result<(), CompositorDomainError>
where
    F: FnMut(&str, Value) -> Result<Value, CompositorDomainError>,
{
    let mut exec_fn = exec_fn;
    for switch in MOTION_BLUR_SWITCHES {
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

/// Enable the motion-blur switch on a layer through a CLI `run_cmd` executor.
///
/// Errors are swallowed (best-effort) to match the pre-existing behaviour of
/// `enable_brush_switches_with_runner` and `enable_cursor_switches` in the brush/drag capabilities.
pub fn enable_motion_blur_switches_cli<F>(
    ecproj_path: &std::path::Path,
    layer_id: u32,
    run_cmd: &mut F,
) -> Result<(), CompositorDomainError>
where
    F: FnMut(&std::path::Path, &[&str]) -> Result<Value, CompositorDomainError>,
{
    for switch in MOTION_BLUR_SWITCHES {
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
