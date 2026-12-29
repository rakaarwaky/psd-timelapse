//! Apply a drag manifest to a persistent EffectCraft session.
//!
//! Lives in the capabilities layer because it drives the session protocol
//! (`ICompositorEffectcraftSessionProtocol`): each dragged PSD layer's
//! `transform/position`, the shared cursor overlay, and its drag windows.

use std::collections::HashMap;
use std::path::Path;

use crate::contract_compositor_protocol::{
    ICompositorEffectcraftDragApplyProtocol, ICompositorEffectcraftSessionProtocol,
};
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_vo::EffectcraftKeyframes;
use crate::utility_effectcraft_params::{
    clamp_key_time, linear_position_keys, session_apply_scalar_keyframe,
    session_apply_vec3_keyframe,
};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability that applies the drag manifest to a persistent session.
#[derive(Debug, Default)]
pub struct CapabilitiesCompositorEffectcraftDragApply;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl ICompositorEffectcraftDragApplyProtocol for CapabilitiesCompositorEffectcraftDragApply {
    fn apply_drag_manifest(
        &self,
        session: &mut dyn ICompositorEffectcraftSessionProtocol,
        layer_mapping: &HashMap<String, u32>,
        drag_manifest_path: &Path,
        fps_f64: f64,
        fit_transform: (f64, f64, f64),
        layer_active_ranges: &HashMap<String, (f64, f64)>,
    ) -> Result<(), CompositorDomainError> {
        session_apply_drag_manifest(
            session,
            layer_mapping,
            drag_manifest_path,
            fps_f64,
            fit_transform,
            layer_active_ranges,
        )
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl CapabilitiesCompositorEffectcraftDragApply {
    /// Construct the capability.
    #[must_use]
    pub fn new() -> Self {
        Self
    }
}

/// Apply the drag-manifest keyframes to a persistent session: animate each
/// dragged PSD layer's `transform/position`, import `cursor.png` once when any
/// drag entry has keyframes, and keyframe the cursor overlay's
/// `transform/position` and `transform/opacity` across coalesced drag windows.
pub fn session_apply_drag_manifest(
    session: &mut dyn ICompositorEffectcraftSessionProtocol,
    layer_mapping: &HashMap<String, u32>,
    drag_manifest_path: &Path,
    fps_f64: f64,
    fit_transform: (f64, f64, f64),
    layer_active_ranges: &HashMap<String, (f64, f64)>,
) -> Result<(), CompositorDomainError> {
    if !drag_manifest_path.is_file() {
        return Ok(());
    }
    let (fit_scale, offset_x, offset_y) = fit_transform;
    let drag_layers = EffectcraftKeyframes::parse_drag_manifest_layers(drag_manifest_path)?;

    // Per-layer active range `[in_sec, out_sec]` (layer time), the same values the
    // `layer.timing` call uses; keys outside the range are clamped to stay in-span.
    let mut clamp_times = Vec::with_capacity(drag_layers.len());
    let mut resolved_targets = Vec::with_capacity(drag_layers.len());
    for entry in drag_layers {
        let Some(ec_layer) = layer_mapping.get(&entry.layer_id) else {
            return Err(CompositorDomainError::Validation(format!(
                "drag manifest references unknown layer id: {}",
                entry.layer_id
            )));
        };
        let range = layer_active_ranges
            .get(&entry.layer_id)
            .copied()
            .unwrap_or((0.0, f64::INFINITY));
        clamp_times.push(range);
        resolved_targets.push((*ec_layer, entry));
    }

    if !resolved_targets
        .iter()
        .any(|(_, entry)| !entry.drag_keyframes.is_empty())
    {
        return Ok(());
    }

    let cursor_vo = session.import_cursor_overlay()?;
    let cursor_layer = cursor_vo.value;

    let mut raw_windows: Vec<(u64, u64)> = Vec::new();
    let mut cursor_times = Vec::new();
    for i in 0..resolved_targets.len() {
        let (ec_layer, entry) = &resolved_targets[i];
        let (in_sec, out_sec) = clamp_times[i];
        let layer_ref = entry.layer_id.as_str();
        if entry.drag_keyframes.is_empty() {
            continue;
        }
        let mut min_frame = u64::MAX;
        let mut max_frame = 0_u64;

        let mut target_times = Vec::new();
        for kf in &entry.drag_keyframes {
            let x = offset_x + kf.x * fit_scale;
            let y = offset_y + kf.y * fit_scale;
            let layer_time =
                clamp_key_time(kf.frame as f64 / fps_f64, in_sec, out_sec, Some(layer_ref));

            session_apply_vec3_keyframe(
                session,
                *ec_layer,
                "transform/position",
                layer_time,
                [x, y, 0.0],
            )?;
            session_apply_vec3_keyframe(
                session,
                cursor_layer,
                "transform/position",
                layer_time,
                [x, y, 0.0],
            )?;

            target_times.push(layer_time);
            let frame = (layer_time * fps_f64).round() as u64;
            min_frame = min_frame.min(frame);
            max_frame = max_frame.max(frame);
        }
        session.exec(
            "keys.interpolation",
            linear_position_keys(*ec_layer, target_times.iter().copied()),
        )?;
        cursor_times.extend(target_times);
        raw_windows.push((min_frame, max_frame));
    }

    session.exec(
        "keys.interpolation",
        linear_position_keys(cursor_layer, cursor_times),
    )?;

    for (first_frame, last_frame) in EffectcraftKeyframes::coalesce_drag_windows(&raw_windows) {
        if first_frame > 0 {
            session_apply_scalar_keyframe(
                session,
                cursor_layer,
                "transform/opacity",
                (first_frame - 1) as f64 / fps_f64,
                0.0,
            )?;
        }
        session_apply_scalar_keyframe(
            session,
            cursor_layer,
            "transform/opacity",
            first_frame as f64 / fps_f64,
            100.0,
        )?;
        if last_frame > first_frame {
            session_apply_scalar_keyframe(
                session,
                cursor_layer,
                "transform/opacity",
                last_frame as f64 / fps_f64,
                100.0,
            )?;
        }
        session_apply_scalar_keyframe(
            session,
            cursor_layer,
            "transform/opacity",
            (last_frame + 1) as f64 / fps_f64,
            0.0,
        )?;
    }

    Ok(())
}
