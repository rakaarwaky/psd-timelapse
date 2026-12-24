//! EffectCraft keyframe param payloads and session appliers.
//!
//! Stateless helpers that build `prop.addKey` JSON payloads (vec3 and
//! scalar) and apply them through a persistent EffectCraft session.

use crate::taxonomy_compositor_error::CompositorDomainError;
use serde_json::{Value, json};

/// Build a 3D keyframe param payload.
pub fn keyframe_vec3_params(layer: u32, prop_path: &str, time: f64, value: [f64; 3]) -> Value {
    json!({
        "layer": layer,
        "path": prop_path,
        "time": time,
        "value": [value[0], value[1], value[2]],
    })
}

/// Apply one animated vec3 keyframe.
pub fn session_apply_vec3_keyframe(
    session: &mut dyn crate::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol,
    layer: u32,
    prop_path: &str,
    time: f64,
    value: [f64; 3],
) -> Result<(), CompositorDomainError> {
    let params = keyframe_vec3_params(layer, prop_path, time, value);
    session.exec("prop.addKey", params)?;
    Ok(())
}

/// Apply one animated scalar keyframe.
pub fn session_apply_scalar_keyframe(
    session: &mut dyn crate::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol,
    layer: u32,
    prop_path: &str,
    time: f64,
    value: f64,
) -> Result<(), CompositorDomainError> {
    let params = keyframe_scalar_params(layer, prop_path, time, value);
    session.exec("prop.addKey", params)?;
    Ok(())
}

/// Build a scalar keyframe param payload.
pub fn keyframe_scalar_params(layer: u32, prop_path: &str, time: f64, value: f64) -> Value {
    json!({"layer": layer, "path": prop_path, "time": time, "value": value})
}
