//! Session-driving capability for the EffectCraft preparation pipeline.
//!
//! Lives in the capabilities layer because the drive loop takes contract
//! handles (`ICompositorEffectcraftSessionProtocol`,
//! `ICompositorEffectcraftMaskRevealProtocol`) — the utility layer may not
//! depend on contract traits (AES201). The runner delegates to
//! [`SessionPreparationDriver::drive`] and owns the session lock.

use serde_json::{Value, json};

use crate::contract_compositor_protocol::{
    ICompositorEffectcraftMaskRevealProtocol, ICompositorEffectcraftSessionDriveProtocol,
    ICompositorEffectcraftSessionProtocol,
};
use crate::taxonomy_compositor_constant::BRUSH_ASSET_SIZE_PX;
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_vo::SessionPreparationParams;
use crate::utility_effectcraft_runner::{
    EffectcraftKeyframes, bind_fake_manifest_layer_fallback, bind_manifest_layer_by_name,
    clean_imported_layer_name, layer_manifest_key, mask_reveal_config_for_layer,
    parse_effectcraft_layer_id, session_apply_camera_manifest, session_apply_drag_manifest,
    session_apply_scalar_keyframe, session_apply_vec3_keyframe, session_comp_new_params,
    session_timing_params,
};
use crate::utility_fit_transform::compute_psd_fit_transform;

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Drives an already-connected EffectCraft session through the full
/// preparation pipeline.
#[derive(Debug, Default)]
pub struct CapabilitiesCompositorEffectcraftSessionDrive;

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl ICompositorEffectcraftSessionDriveProtocol for CapabilitiesCompositorEffectcraftSessionDrive {
    fn drive_session_preparation(
        &self,
        session: &mut dyn ICompositorEffectcraftSessionProtocol,
        cancel_check: &dyn Fn() -> Result<(), CompositorDomainError>,
        mask_reveal: &dyn ICompositorEffectcraftMaskRevealProtocol,
        params: SessionPreparationParams<'_>,
        is_fake: bool,
    ) -> Result<(), CompositorDomainError> {
        let ecproj_path = params.ecproj_path;
        let source_path = params.source_path;
        let fps_f64 = params.fps_f64;
        let duration_sec = params.duration_sec;
        let manifest_layers = params.manifest_layers;
        let camera_manifest_path = params.camera_manifest_path;
        let brush_manifest_path = params.brush_manifest_path;
        let drag_manifest_path = params.drag_manifest_path;

        // Setup: fresh project + 1080×1920 vertical comp, mirroring the
        // `create_effectcraft_comp` capability step (setup.rs).
        let comp_name = format!(
            "PSD Timelapse {}",
            source_path
                .file_stem()
                .and_then(|s| s.to_str())
                .unwrap_or("untitled")
        );
        session.exec("file.newProject", json!({}))?;
        session.exec(
            "comp.new",
            session_comp_new_params(&comp_name, fps_f64, duration_sec),
        )?;
        session.exec(
            "comp.settings",
            json!({
                "comp": comp_name,
                "motionBlurSamples": 16,
                "renderer": "advanced3D",
            }),
        )?;
        session.exec(
            "comp.setSwitch",
            json!({"comp": comp_name, "switch": "motionBlur", "value": true}),
        )?;
        session.exec("comp.open", json!({"comp": comp_name}))?;

        cancel_check()?;

        // Import: PSD layers + shared overlay assets.
        let import_res = session.exec(
            "file.import",
            json!({
                "paths": [source_path.display().to_string()],
                "importAs": "compositionLayerSizes",
                "addToComp": false,
            }),
        )?;
        let comp_id = import_res
            .get("comps")
            .and_then(|v| v.as_array())
            .and_then(|a| a.first())
            .and_then(|v| v.as_u64())
            .ok_or_else(|| {
                CompositorDomainError::Validation(
                    "PSD import returned no composition ID".to_owned(),
                )
            })?;
        session.exec("comp.open", json!({"comp": comp_id}))?;
        let info = session.info()?;
        let imported_comp = info.get("activeComp");
        // The imported comp's width/height are authoritative when present
        // (real EffectCraft sessions surface them). When absent — the Fake
        // transport synthesizes an activeComp with no dimensions — fall back
        // to the scripting manifest's canvas (the PSD document size), so the
        // matte/brush/mask keyframes land in the same comp space the
        // importer used instead of an identity fit.
        let imported_w = imported_comp
            .and_then(|v| v.get("width"))
            .and_then(|v| v.as_f64());
        let imported_h = imported_comp
            .and_then(|v| v.get("height"))
            .and_then(|v| v.as_f64());
        let (canvas_w, canvas_h) = match (imported_w, imported_h) {
            (Some(w), Some(h)) if w.is_finite() && h.is_finite() && w > 0.0 && h > 0.0 => (w, h),
            _ => params.manifest_canvas.unwrap_or((1080.0, 1920.0)),
        };
        let (fit_scale, offset_x, offset_y) =
            compute_psd_fit_transform(canvas_w, canvas_h, 1080.0, 1920.0);
        let psd_layer_names: Vec<String> = imported_comp
            .and_then(|v| v.get("layers"))
            .and_then(|v| v.as_array())
            .ok_or_else(|| {
                CompositorDomainError::Validation(
                    "EffectCraft import returned no activeComp.layers".to_owned(),
                )
            })?
            .iter()
            .filter_map(|layer| {
                layer
                    .get("name")
                    .and_then(|v| v.as_str())
                    .map(|n| n.split('\0').next().unwrap_or(n).to_owned())
            })
            .collect();
        let imported_item_ids: Vec<u64> = import_res
            .get("items")
            .and_then(|v| v.as_array())
            .map(|arr| arr.iter().filter_map(|v| v.as_u64()).collect())
            .unwrap_or_default();
        let project_items: Vec<Value> = info
            .get("project")
            .and_then(|v| v.get("items"))
            .and_then(|v| v.as_array())
            .cloned()
            .unwrap_or_default();

        let image_item_ids: Vec<u64> = imported_item_ids
            .iter()
            .filter_map(|item_id| {
                let is_non_image_container = project_items.iter().any(|it| {
                    it.get("id").and_then(|v| v.as_u64()) == Some(*item_id)
                        && matches!(
                            it.get("type").and_then(|v| v.as_str()),
                            Some("Composition") | Some("Folder")
                        )
                });
                if is_non_image_container {
                    None
                } else {
                    Some(*item_id)
                }
            })
            .collect();

        session.exec("comp.open", json!({"comp": 1}))?;

        // Add image items in reverse so the top-most PSD layer lands on top;
        // each added layer gets 3D + motion-blur switches, its name, and
        // its PSD-placed anchor/position/scale restored from the imported comp.
        let mut layer_mapping: std::collections::HashMap<String, u32> =
            std::collections::HashMap::new();
        let count = psd_layer_names.len().min(image_item_ids.len());
        for i in (0..count).rev() {
            let item_id = image_item_ids[i];
            let add_res = session.exec("layer.addItem", json!({"item": item_id}))?;
            let layer_id = parse_effectcraft_layer_id(&add_res).ok_or_else(|| {
                CompositorDomainError::Validation(format!(
                    "EffectCraft layer.addItem returned no layer id for item {item_id}"
                ))
            })?;
            session.exec(
                "layer.setSwitch",
                json!({"layer": layer_id, "switch": "threeD", "value": true}),
            )?;
            session.exec(
                "layer.setSwitch",
                json!({"layer": layer_id, "switch": "motionBlur", "value": true}),
            )?;
            let raw_name = &psd_layer_names[i];
            let layer_name = clean_imported_layer_name(raw_name);
            session.exec(
                "layer.rename",
                json!({"layer": layer_id, "name": layer_name}),
            )?;
            layer_mapping.insert(raw_name.clone(), layer_id);
            layer_mapping.insert(layer_name.clone(), layer_id);
            let manifest_key = layer_manifest_key(raw_name);
            if !manifest_key.is_empty() {
                layer_mapping.insert(manifest_key, layer_id);
            }
            bind_manifest_layer_by_name(
                &mut layer_mapping,
                manifest_layers,
                raw_name,
                &layer_name,
                layer_id,
            );
            // Restore the PSD layer's anchor/position/scale from the imported
            // composition (mirrors `set_layer_anchor_from_imported` in the
            // importer; unresolvable ids skipped, command errors propagate).
            session.restore_layer_anchor(comp_id, i, layer_id)?;
        }
        if is_fake {
            bind_fake_manifest_layer_fallback(&mut layer_mapping, manifest_layers);
        }
        // Close the temporary imported PSD comp so openComps only holds main comp.
        if let Err(e) = session.exec("comp.close", json!({"comp": comp_id})) {
            tracing::warn!(
                "failed to close temporary imported PSD comp {comp_id} (non-fatal, temporary composition may remain open in .ecproj): {e}"
            );
        }
        session.exec("comp.open", json!({"comp": 1}))?;

        cancel_check()?;

        // Timeline: per-layer in/out points (revealed layers stay visible until comp end).
        for layer_value in manifest_layers {
            let layer_id = layer_value
                .get("id")
                .and_then(|v| v.as_str())
                .unwrap_or_default();
            let visible_range = layer_value.get("visible_range").and_then(|v| v.as_array());
            let start_frame = visible_range
                .and_then(|r| r.first())
                .and_then(|v| v.as_u64())
                .unwrap_or(0);
            if let Some(ec_layer_id) = layer_mapping.get(layer_id) {
                session.exec(
                    "layer.timing",
                    session_timing_params(
                        *ec_layer_id,
                        start_frame as f64 / fps_f64,
                        duration_sec,
                        duration_sec,
                    ),
                )?;
            }
        }

        cancel_check()?;

        // Keyframes: drag and brush manifests.
        session_apply_drag_manifest(
            session,
            &layer_mapping,
            drag_manifest_path,
            fps_f64,
            (fit_scale, offset_x, offset_y),
        )?;
        if brush_manifest_path.is_file() {
            let brush_layers = EffectcraftKeyframes::parse_brush_manifest(brush_manifest_path)?;
            let brush_layer_vo = session.import_brush_overlay()?;
            let brush_layer_id: u32 = brush_layer_vo.value.parse().map_err(|e| {
                CompositorDomainError::Validation(format!(
                    "invalid brush layer id '{}': {e}",
                    brush_layer_vo.value
                ))
            })?;
            for brush_layer in &brush_layers {
                if brush_layer.motion_keyframes.is_empty() && brush_layer.brush_keyframes.is_empty()
                {
                    continue;
                }
                for mk in &brush_layer.motion_keyframes {
                    let time = mk.frame as f64 / fps_f64;
                    session_apply_vec3_keyframe(
                        session,
                        brush_layer_id,
                        "transform/position",
                        time,
                        [
                            offset_x + mk.x * fit_scale,
                            offset_y + mk.y * fit_scale,
                            0.0,
                        ],
                    )?;
                }
                if brush_layer.brush_keyframes.is_empty()
                    && !brush_layer.motion_keyframes.is_empty()
                {
                    // Set a design-sized default ring scale at t=0.
                    let layer_cross = mask_reveal_config_for_layer(
                        &brush_layer.layer_id,
                        manifest_layers,
                        &brush_layer.motion_keyframes,
                        fps_f64,
                        (fit_scale, offset_x, offset_y),
                    )
                    .cross_axis_size;
                    let scale = layer_cross / BRUSH_ASSET_SIZE_PX * 100.0;
                    session_apply_vec3_keyframe(
                        session,
                        brush_layer_id,
                        "transform/scale",
                        0.0,
                        [scale, scale, 100.0],
                    )?;
                }
                for bk in &brush_layer.brush_keyframes {
                    let time = bk.frame as f64 / fps_f64;
                    // Design-scalable ring: the layer's cross-axis (perpendicular
                    // dimension in comp px) sets the base ring width; bk.size
                    // (PSD stroke size, ≈ 10–22) modulates it as a ratio around
                    // the base-10 value, so a larger design → larger brush.
                    let layer_cross = mask_reveal_config_for_layer(
                        &brush_layer.layer_id,
                        manifest_layers,
                        &brush_layer.motion_keyframes,
                        fps_f64,
                        (fit_scale, offset_x, offset_y),
                    )
                    .cross_axis_size;
                    let size_ratio = bk.size / 10.0;
                    let cross = layer_cross * size_ratio;
                    let scale = cross / BRUSH_ASSET_SIZE_PX * 100.0;
                    session_apply_vec3_keyframe(
                        session,
                        brush_layer_id,
                        "transform/scale",
                        time,
                        [scale, scale, 100.0],
                    )?;
                    session_apply_scalar_keyframe(
                        session,
                        brush_layer_id,
                        "transform/opacity",
                        time,
                        bk.opacity * 100.0,
                    )?;
                }
                if !brush_layer.motion_keyframes.is_empty() {
                    let Some(&ec_layer_id) = layer_mapping.get(&brush_layer.layer_id) else {
                        tracing::warn!(
                            "brush layer '{}' missing from layer_mapping; skipping mask reveal",
                            brush_layer.layer_id
                        );
                        continue;
                    };
                    let reveal_config = mask_reveal_config_for_layer(
                        &brush_layer.layer_id,
                        manifest_layers,
                        &brush_layer.motion_keyframes,
                        fps_f64,
                        (fit_scale, offset_x, offset_y),
                    );
                    mask_reveal.apply_mask_reveal_session(
                        session,
                        &ec_layer_id.to_string(),
                        &brush_layer.motion_keyframes,
                        &brush_layer.brush_keyframes,
                        &reveal_config,
                    )?;
                }
            }
        }

        cancel_check()?;

        // Camera: 3D camera + manifest keyframes.
        session_apply_camera_manifest(session, camera_manifest_path, fps_f64)?;

        // Persist once at the end (plan d77e51ff: one save, not 39).
        session.save(ecproj_path)?;
        session.close()
    }
}

// ─── Block 3: Module Helpers ─────────────────────────────────────────────────

impl CapabilitiesCompositorEffectcraftSessionDrive {
    /// Construct the capability.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }
}
