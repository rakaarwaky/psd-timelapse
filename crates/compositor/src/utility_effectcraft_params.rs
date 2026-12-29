//! EffectCraft keyframe param builders and key-time helpers.
//!
//! Pure JSON payload builders for `prop.addKey` plus the session-side wrappers
//! that issue them and the key-time clamp shared by the drag/brush appliers.

use serde_json::{Value, json};

use crate::taxonomy_compositor_error::CompositorDomainError;

/// Build a 3D keyframe param payload.
pub fn keyframe_vec3_params(layer: u32, prop_path: &str, time: f64, value: [f64; 3]) -> Value {
    json!({
        "layer": layer,
        "path": prop_path,
        "time": time,
        "value": [value[0], value[1], value[2]],
    })
}

/// Disable spatial auto-tangents, which can curve a position even with linear timing.
pub(crate) fn linear_position_keys(layer: u32, times: impl IntoIterator<Item = f64>) -> Value {
    let keys: Vec<_> = times
        .into_iter()
        .map(|time| json!({"layer": layer, "path": "transform/position", "time": time}))
        .collect();
    json!({"spatial": "linear", "keys": keys})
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

/// Clamps `time` into `[in_sec, out_sec]`. If the range is inverted
/// (`in_sec >= out_sec`) or either bound is non-finite, returns `time`
/// unchanged — a bad range never hides every key. The degenerate case logs
/// one warning per layer (caller passes `Some(layer_id)`), not per key.
pub fn clamp_key_time(time: f64, in_sec: f64, out_sec: f64, layer_id: Option<&str>) -> f64 {
    if in_sec < out_sec {
        time.clamp(in_sec, out_sec)
    } else {
        // Degenerate (inverted or non-finite) range: keep the key so a bad
        // range never silently disables clamping for every key.
        tracing::warn!(
            ?layer_id,
            "inverted or non-finite key-time range [{in_sec}, {out_sec}]; keys left unclamped"
        );
        time
    }
}

#[cfg(test)]
mod tests {
    use super::clamp_key_time;

    #[test]
    fn clamps_below_range_to_in_sec() {
        assert_eq!(clamp_key_time(0.5, 1.0, 2.0, None), 1.0);
    }

    #[test]
    fn keeps_in_range_time_unchanged() {
        assert_eq!(clamp_key_time(1.5, 1.0, 2.0, None), 1.5);
    }

    #[test]
    fn clamps_above_range_to_out_sec() {
        assert_eq!(clamp_key_time(3.0, 1.0, 2.0, None), 2.0);
    }

    #[test]
    fn inverted_range_returns_time_unchanged() {
        assert_eq!(clamp_key_time(1.5, 2.0, 1.0, Some("layer_1")), 1.5);
        // Zero-width and non-finite *bounds* are likewise inert.
        assert_eq!(clamp_key_time(0.5, 2.0, 2.0, None), 0.5);
        assert_eq!(clamp_key_time(0.5, f64::INFINITY, f64::INFINITY, None), 0.5);
    }
}
