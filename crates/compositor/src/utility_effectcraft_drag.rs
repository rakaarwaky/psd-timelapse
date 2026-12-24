//! EffectCraft drag-manifest helpers.
//!
//! Parses `drag-manifest.json`, merges/coalesces active drag frame
//! windows, and applies drag keyframes plus the shared cursor overlay
//! (position + opacity) to a persistent EffectCraft session.

use std::path::Path;

use crate::taxonomy_compositor_error::CompositorDomainError;
use serde_json::Value;

/// Merge overlapping or adjacent inclusive non-negative frame windows `[start, end]`.
pub(crate) fn merge_active_frame_windows(windows: &[(i64, i64)]) -> Vec<(i64, i64)> {
    let mut sorted: Vec<(i64, i64)> = windows
        .iter()
        .copied()
        .map(|(a, b)| if a <= b { (a, b) } else { (b, a) })
        .filter(|&(_, end)| end >= 0)
        .map(|(start, end)| (start.max(0), end))
        .collect();
    sorted.sort_unstable();
    let mut merged: Vec<(i64, i64)> = Vec::with_capacity(sorted.len());
    for (start, end) in sorted {
        if let Some(last) = merged.last_mut()
            && start <= last.1.saturating_add(1)
        {
            last.1 = last.1.max(end);
            continue;
        }
        merged.push((start, end));
    }
    merged
}

/// Parse `drag-manifest.json` with strict field validation.
pub(crate) fn parse_drag_manifest_layers(
    path: &Path,
) -> Result<Vec<crate::taxonomy_compositor_vo::ParsedDragLayer>, CompositorDomainError> {
    let content = std::fs::read_to_string(path).map_err(|e| {
        CompositorDomainError::Validation(format!("Failed to read drag manifest: {e}"))
    })?;
    let value: Value = serde_json::from_str(&content).map_err(|e| {
        CompositorDomainError::Validation(format!("Invalid drag manifest JSON: {e}"))
    })?;
    let drag_layers = value
        .get("drag_layers")
        .and_then(|v| v.as_array())
        .ok_or_else(|| {
            CompositorDomainError::Validation("drag_layers array not found".to_owned())
        })?;

    drag_layers
        .iter()
        .map(|layer| {
            let layer_id = layer
                .get("layer_id")
                .and_then(|v| v.as_str())
                .ok_or_else(|| {
                    CompositorDomainError::Validation("drag layer missing layer_id".to_owned())
                })?
                .to_owned();
            let drag_keyframes = layer
                .get("drag_keyframes")
                .and_then(|v| v.as_array())
                .ok_or_else(|| {
                    CompositorDomainError::Validation("drag_keyframes array not found".to_owned())
                })?
                .iter()
                .map(|kf| {
                    let frame = kf.get("frame").and_then(|v| v.as_u64()).ok_or_else(|| {
                        CompositorDomainError::Validation("invalid drag keyframe frame".to_owned())
                    })?;
                    let x = kf.get("x").and_then(|v| v.as_f64()).ok_or_else(|| {
                        CompositorDomainError::Validation("invalid drag keyframe x".to_owned())
                    })?;
                    let y = kf.get("y").and_then(|v| v.as_f64()).ok_or_else(|| {
                        CompositorDomainError::Validation("invalid drag keyframe y".to_owned())
                    })?;
                    Ok(crate::taxonomy_compositor_vo::ParsedDragKeyframe { frame, x, y })
                })
                .collect::<Result<Vec<_>, CompositorDomainError>>()?;
            Ok(crate::taxonomy_compositor_vo::ParsedDragLayer {
                layer_id,
                drag_keyframes,
            })
        })
        .collect()
}

/// Coalesce overlapping or adjacent `[first_frame, last_frame]` drag windows
/// so consecutive/overlapping drags do not overwrite each other's opacity
/// keyframes on the shared cursor layer.
pub(crate) fn coalesce_drag_windows(windows: &[(u64, u64)]) -> Vec<(u64, u64)> {
    if windows.is_empty() {
        return Vec::new();
    }
    let mut sorted = windows.to_vec();
    sorted.sort_unstable();
    let mut merged: Vec<(u64, u64)> = Vec::with_capacity(sorted.len());
    for (start, end) in sorted {
        if let Some(last) = merged.last_mut()
            && start <= last.1.saturating_add(1)
        {
            last.1 = last.1.max(end);
        } else {
            merged.push((start, end));
        }
    }
    merged
}

/// Apply the drag-manifest keyframes to a persistent session: animate each
/// dragged PSD layer's `transform/position`, import `cursor.png` once when any
/// drag entry has keyframes, and keyframe the cursor overlay's
/// `transform/position` and `transform/opacity` across coalesced drag windows.
pub fn session_apply_drag_manifest(
    session: &mut dyn crate::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol,
    layer_mapping: &std::collections::HashMap<String, u32>,
    drag_manifest_path: &Path,
    fps_f64: f64,
    fit_transform: (f64, f64, f64),
) -> Result<(), CompositorDomainError> {
    if !drag_manifest_path.is_file() {
        return Ok(());
    }
    let (fit_scale, offset_x, offset_y) = fit_transform;
    let drag_layers = parse_drag_manifest_layers(drag_manifest_path)?;

    let mut resolved_targets = Vec::with_capacity(drag_layers.len());
    for entry in drag_layers {
        let Some(ec_layer) = layer_mapping.get(&entry.layer_id) else {
            return Err(CompositorDomainError::Validation(format!(
                "drag manifest references unknown layer id: {}",
                entry.layer_id
            )));
        };
        resolved_targets.push((*ec_layer, entry));
    }

    if !resolved_targets
        .iter()
        .any(|(_, entry)| !entry.drag_keyframes.is_empty())
    {
        return Ok(());
    }

    let cursor_vo = session.import_cursor_overlay()?;
    let cursor_layer: u32 = cursor_vo.value.parse().map_err(|e| {
        CompositorDomainError::Validation(format!(
            "invalid cursor layer id '{}': {e}",
            cursor_vo.value
        ))
    })?;

    let mut raw_windows: Vec<(u64, u64)> = Vec::new();
    for (ec_layer, entry) in resolved_targets {
        if entry.drag_keyframes.is_empty() {
            continue;
        }
        let mut min_frame = u64::MAX;
        let mut max_frame = 0_u64;

        for kf in entry.drag_keyframes {
            let x = offset_x + kf.x * fit_scale;
            let y = offset_y + kf.y * fit_scale;
            let time = kf.frame as f64 / fps_f64;

            crate::utility_effectcraft_keyframes::session_apply_vec3_keyframe(
                session,
                ec_layer,
                "transform/position",
                time,
                [x, y, 0.0],
            )?;
            crate::utility_effectcraft_keyframes::session_apply_vec3_keyframe(
                session,
                cursor_layer,
                "transform/position",
                time,
                [x, y, 0.0],
            )?;

            min_frame = min_frame.min(kf.frame);
            max_frame = max_frame.max(kf.frame);
        }
        raw_windows.push((min_frame, max_frame));
    }

    for (first_frame, last_frame) in coalesce_drag_windows(&raw_windows) {
        if first_frame > 0 {
            crate::utility_effectcraft_keyframes::session_apply_scalar_keyframe(
                session,
                cursor_layer,
                "transform/opacity",
                (first_frame - 1) as f64 / fps_f64,
                0.0,
            )?;
        }
        crate::utility_effectcraft_keyframes::session_apply_scalar_keyframe(
            session,
            cursor_layer,
            "transform/opacity",
            first_frame as f64 / fps_f64,
            100.0,
        )?;
        if last_frame > first_frame {
            crate::utility_effectcraft_keyframes::session_apply_scalar_keyframe(
                session,
                cursor_layer,
                "transform/opacity",
                last_frame as f64 / fps_f64,
                100.0,
            )?;
        }
        crate::utility_effectcraft_keyframes::session_apply_scalar_keyframe(
            session,
            cursor_layer,
            "transform/opacity",
            (last_frame + 1) as f64 / fps_f64,
            0.0,
        )?;
    }

    Ok(())
}
