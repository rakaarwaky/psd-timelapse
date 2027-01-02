//! Session-driving capability for the EffectCraft preparation pipeline.
//!
//! Lives in the capabilities layer because the drive loop takes contract
//! handles (`ICompositorEffectcraftSessionProtocol`,
//! `ICompositorEffectcraftMaskRevealProtocol`) — the utility layer may not
//! depend on contract traits (AES201). The runner delegates to
//! [`SessionPreparationDriver::drive`] and owns the session lock.

use serde_json::{Value, json};
use std::str::FromStr;

use crate::contract_compositor_protocol::EffectcraftManifestApplySeams;
use crate::contract_compositor_protocol::{
    ICompositorEffectcraftBrushApplyProtocol, ICompositorEffectcraftCameraProtocol,
    ICompositorEffectcraftDragApplyProtocol, ICompositorEffectcraftMaskRevealProtocol,
    ICompositorEffectcraftSessionDriveProtocol, ICompositorEffectcraftSessionProtocol,
};
use crate::taxonomy_compositor_constant::{COMP_HEIGHT_F64, COMP_WIDTH_F64};
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_vo::{
    EffectcraftKeyframes, ImportedPsdLayer, PsdImport, SessionPreparationParams,
};
use crate::utility_effectcraft_mask_reveal::mask_reveal_config_for_stroke;
use crate::utility_effectcraft_runner::{
    bind_manifest_layer_by_name, clean_imported_layer_name, layer_manifest_key,
    parse_effectcraft_layer_id, session_comp_new_params, session_timing_params,
};
use psd_scripting::taxonomy_scripting_vo::LayerManifest;
use psd_shared::taxonomy_effectcraft_constant::MAIN_COMP_ID;
use psd_shared::utility_common_canvas::fit_canvas;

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
        camera: &dyn ICompositorEffectcraftCameraProtocol,
        apply: EffectcraftManifestApplySeams<'_>,
        params: SessionPreparationParams<'_>,
    ) -> Result<(), CompositorDomainError> {
        // Setup: fresh project + 1080×1920 vertical comp, mirroring the
        // `create_effectcraft_comp` capability step (setup.rs).
        drive_phase_setup_comp(
            session,
            params.source_path,
            params.fps_f64,
            params.duration_sec,
        )?;
        cancel_check()?;

        // Import: PSD layers + shared overlay assets.
        let import = drive_phase_import_psd_layers(session, &params)?;
        cancel_check()?;

        // Bind: re-create PSD layers in the main comp (reverse so the
        // top-most lands on top), restoring names, 3D and disabled motion-blur
        // switches, and anchors, and record the name → layer-id mapping.
        let mut layer_mapping =
            drive_phase_bind_layers(session, cancel_check, &import, params.manifest_layers)?;
        cancel_check()?;

        // Timeline: per-layer in/out points (revealed layers stay visible
        // until comp end) plus the active ranges used for keyframe clamping.
        let layer_active_ranges = drive_phase_apply_layer_timings(
            session,
            params.manifest_layers,
            &layer_mapping,
            params.fps_f64,
            params.duration_sec,
        )?;
        cancel_check()?;

        // Keyframes: drag + brush manifests (times clamped to layer active range).
        drive_phase_apply_keyframes(
            session,
            mask_reveal,
            apply.drag_apply,
            apply.brush_apply,
            &mut layer_mapping,
            KeyframePhaseParams {
                layer_active_ranges: &layer_active_ranges,
                drag_manifest_path: params.drag_manifest_path,
                brush_manifest_path: params.brush_manifest_path,
                manifest_layers: params.manifest_layers,
                fps_f64: params.fps_f64,
                fit_transform: (import.fit_scale, import.offset_x, import.offset_y),
            },
        )?;
        cancel_check()?;

        // Camera: 3D camera + manifest keyframes. The camera capability is a
        // separate object from this drive capability, so its `&mut session`
        // borrow while this call holds `&mut session` is safe (no aliasing).
        camera.apply_camera_keyframes_from_manifest_session(
            session,
            params.camera_manifest_path,
            params.fps_f64,
        )?;

        // Enforce the animator's authoritative three_d_layers list from the
        // camera manifest. Every name in the list gets threeD enabled and motionBlur disabled.
        // This covers PSD layers, brush-reveal capsule shapes, and any other
        // layer the animator deems 3D-participating. The switch lists and exec
        // logic live in the single shared `utility_effectcraft_three_d_camera`
        // and `utility_effectcraft_motion_blur` modules — no other file sets
        // these switches.
        drive_phase_enable_three_d_layers(session, params.camera_manifest_path, &layer_mapping)?;

        // Persist once at the end (one save, not 39).
        session.save(params.ecproj_path)?;
        session.close()
    }
}

/// Setup phase: create a fresh project and the 1080×1920 vertical
/// composition with the run's frame rate / duration / work area.
fn drive_phase_setup_comp(
    session: &mut dyn ICompositorEffectcraftSessionProtocol,
    source_path: &std::path::Path,
    fps_f64: f64,
    duration_sec: f64,
) -> Result<(), CompositorDomainError> {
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
            "renderer": "advanced3D",
        }),
    )?;
    session.exec(
        "comp.setSwitch",
        json!({"comp": comp_name, "switch": "motionBlur", "value": false}),
    )?;
    session.exec("comp.open", json!({"comp": comp_name}))?;
    Ok(())
}

/// Import phase: bring the PSD in as a temporary composition, read
/// its layer metadata, item ids and canvas, open the main comp, and close
/// the temporary one.
fn drive_phase_import_psd_layers(
    session: &mut dyn ICompositorEffectcraftSessionProtocol,
    params: &SessionPreparationParams<'_>,
) -> Result<PsdImport, CompositorDomainError> {
    let import_res = session.exec(
        "file.import",
        json!({
            "paths": [params.source_path.display().to_string()],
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
            CompositorDomainError::Validation("PSD import returned no composition ID".to_owned())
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
        _ => params
            .manifest_canvas
            .unwrap_or((COMP_WIDTH_F64, COMP_HEIGHT_F64)),
    };
    let (fit_scale, offset_x, offset_y) =
        fit_canvas((canvas_w, canvas_h), (COMP_WIDTH_F64, COMP_HEIGHT_F64));
    let layers = imported_comp
        .and_then(|v| v.get("layers"))
        .and_then(|v| v.as_array())
        .ok_or_else(|| {
            CompositorDomainError::Validation(
                "EffectCraft import returned no activeComp.layers".to_owned(),
            )
        })?
        .iter()
        .filter_map(|layer| {
            let name = layer.get("name").and_then(Value::as_str)?;
            Some(ImportedPsdLayer {
                name: name.split('\0').next().unwrap_or(name).to_owned(),
                blend_mode: layer
                    .get("blendMode")
                    .and_then(Value::as_str)
                    .map(str::to_owned),
            })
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

    session.exec("comp.open", json!({"comp": MAIN_COMP_ID}))?;

    // Close the temporary imported PSD comp so openComps only holds main comp.
    if let Err(e) = session.exec("comp.close", json!({"comp": comp_id})) {
        tracing::warn!(
            "failed to close temporary imported PSD comp {comp_id} (non-fatal, temporary composition may remain open in .ecproj): {e}"
        );
    }
    session.exec("comp.open", json!({"comp": MAIN_COMP_ID}))?;

    Ok(PsdImport {
        comp_id,
        image_item_ids,
        layers,
        fit_scale,
        offset_x,
        offset_y,
    })
}

/// Bind phase: add every image item to the main comp (reverse so the
/// top-most PSD layer lands on top), enable 3D and disable motion-blur, rename,
/// restore anchors, and build the name → layer-id mapping used by the
/// keyframe phases.
fn drive_phase_bind_layers(
    session: &mut dyn ICompositorEffectcraftSessionProtocol,
    cancel_check: &dyn Fn() -> Result<(), CompositorDomainError>,
    import: &PsdImport,
    manifest_layers: &[LayerManifest],
) -> Result<std::collections::HashMap<String, u32>, CompositorDomainError> {
    let mut layer_mapping: std::collections::HashMap<String, u32> =
        std::collections::HashMap::new();
    // Precompute per-name occurrence indices in forward (PSD) order so the
    // reverse bind loop still binds the k-th same-named imported layer to the
    // k-th same-named manifest entry (SA-S2-001).
    let mut name_counts: std::collections::HashMap<String, usize> =
        std::collections::HashMap::new();
    let occurrences: Vec<usize> = import
        .layers
        .iter()
        .map(|layer| next_occurrence(&mut name_counts, &clean_imported_layer_name(&layer.name)))
        .collect();
    for (i, (imported_layer, &item_id)) in import
        .layers
        .iter()
        .zip(&import.image_item_ids)
        .enumerate()
        .rev()
    {
        let add_res = session.exec("layer.addItem", json!({"item": item_id}))?;
        let layer_id = parse_effectcraft_layer_id(&add_res).ok_or_else(|| {
            CompositorDomainError::Validation(format!(
                "EffectCraft layer.addItem returned no layer id for item {item_id}"
            ))
        })?;
        // Enable threeD and disable motionBlur via the single shared modules.
        crate::utility_effectcraft_three_d_camera::enable_three_d_camera_switches(
            layer_id,
            |cmd, params| session.exec(cmd, params),
        )?;
        crate::utility_effectcraft_motion_blur::disable_motion_blur_switches(
            layer_id,
            |cmd, params| session.exec(cmd, params),
        )?;
        let raw_name = &imported_layer.name;
        let layer_name = clean_imported_layer_name(raw_name);
        session.exec(
            "layer.rename",
            json!({"layer": layer_id, "name": layer_name}),
        )?;
        bind_imported_layer(
            &mut layer_mapping,
            manifest_layers,
            raw_name,
            &layer_name,
            layer_id,
            occurrences[i],
        );
        // Restore the PSD layer's anchor/position/scale from the imported
        // composition (mirrors `set_layer_anchor_from_imported` in the
        // importer; unresolvable ids skipped, command errors propagate).
        session.restore_layer_anchor(import.comp_id, i, layer_id)?;
        // layer.addItem defaults to Normal. Copy the imported layer's mode by
        // position; duplicate display names are disambiguated by occurrence
        // index in the manifest binding (SA-S2-001). Sessions that omit
        // blendMode still use the scripting manifest.
        let blend_mode = match imported_layer.blend_mode.as_deref() {
            Some(mode) => Some(mode),
            None => manifest_layers
                .iter()
                .find(|layer| layer.name == *raw_name || layer.name == layer_name)
                .map(|layer| {
                    let mode = layer.blend_mode_or_default();
                    psd_shared::BlendMode::from_str(mode)
                        .map(|mode| mode.effectcraft_name())
                        .map_err(|e| {
                            CompositorDomainError::Validation(format!(
                                "invalid scripting manifest blend_mode '{mode}': {e}"
                            ))
                        })
                })
                .transpose()?,
        };
        if let Some(mode) = blend_mode.filter(|mode| *mode != "Normal") {
            session.exec(
                "layer.setBlendMode",
                json!({"layers": [layer_id], "mode": mode}),
            )?;
        }
        cancel_check()?;
    }
    Ok(layer_mapping)
}

/// Timeline phase: set per-layer in/out points (revealed layers stay
/// visible until comp end) and record each layer's active range
/// `[in_sec, out_sec]` for keyframe clamping.
fn drive_phase_apply_layer_timings(
    session: &mut dyn ICompositorEffectcraftSessionProtocol,
    manifest_layers: &[LayerManifest],
    layer_mapping: &std::collections::HashMap<String, u32>,
    fps_f64: f64,
    duration_sec: f64,
) -> Result<std::collections::HashMap<String, (f64, f64)>, CompositorDomainError> {
    let mut layer_active_ranges: std::collections::HashMap<String, (f64, f64)> =
        std::collections::HashMap::new();
    for layer in manifest_layers {
        let layer_id = layer.id.as_str();
        let start_frame = layer.visible_range.0;
        if let Some(ec_layer_id) = layer_mapping.get(layer_id) {
            let in_sec = start_frame as f64 / fps_f64;
            // Reveal layers stay visible until the comp ends, so the
            // clamp upper bound equals the comp duration (the same cap
            // the `layer.timing` call below uses).
            let out_sec = duration_sec;
            layer_active_ranges.insert(layer_id.to_owned(), (in_sec, out_sec));
            session.exec(
                "layer.timing",
                session_timing_params(*ec_layer_id, in_sec, duration_sec, duration_sec),
            )?;
        }
    }
    Ok(layer_active_ranges)
}

/// Bundled keyframe-phase inputs: manifest paths, timing, and the
/// canvas-space fit transform the phase reads.
struct KeyframePhaseParams<'a> {
    layer_active_ranges: &'a std::collections::HashMap<String, (f64, f64)>,
    drag_manifest_path: &'a std::path::Path,
    brush_manifest_path: &'a std::path::Path,
    manifest_layers: &'a [LayerManifest],
    fps_f64: f64,
    fit_transform: (f64, f64, f64),
}

/// Keyframe phase: apply the drag manifest, then — when present — the
/// brush manifest (clamped to layer active ranges) plus the per-stroke
/// mask-reveal capsules.
fn drive_phase_apply_keyframes(
    session: &mut dyn ICompositorEffectcraftSessionProtocol,
    mask_reveal: &dyn ICompositorEffectcraftMaskRevealProtocol,
    drag_apply: &dyn ICompositorEffectcraftDragApplyProtocol,
    brush_apply: &dyn ICompositorEffectcraftBrushApplyProtocol,
    layer_mapping: &mut std::collections::HashMap<String, u32>,
    keyframes: KeyframePhaseParams<'_>,
) -> Result<(), CompositorDomainError> {
    let (fit_scale, offset_x, offset_y) = keyframes.fit_transform;
    let layer_active_ranges = keyframes.layer_active_ranges;
    let drag_manifest_path = keyframes.drag_manifest_path;
    let brush_manifest_path = keyframes.brush_manifest_path;
    let manifest_layers = keyframes.manifest_layers;
    let fps_f64 = keyframes.fps_f64;
    drag_apply.apply_drag_manifest(
        session,
        layer_mapping,
        drag_manifest_path,
        fps_f64,
        (fit_scale, offset_x, offset_y),
        layer_active_ranges,
    )?;
    if brush_manifest_path.is_file() {
        let mut layers = EffectcraftKeyframes::parse_brush_manifest(brush_manifest_path)?;
        brush_apply.clamp_brush_keyframes(&mut layers, fps_f64, layer_active_ranges);
        let configs: Vec<_> = layers
            .iter()
            .map(|l| {
                mask_reveal_config_for_stroke(
                    &l.layer_id,
                    manifest_layers,
                    &l.motion_keyframes,
                    fps_f64,
                    (fit_scale, offset_x, offset_y),
                    l.brush_stroke,
                )
            })
            .collect();
        let cross_axes: std::collections::HashMap<String, f64> = layers
            .iter()
            .zip(configs.iter())
            .map(|(l, c)| (l.layer_id.clone(), c.cross_axis_size))
            .collect();
        brush_apply.apply_ranged_brush_manifest(
            session,
            &layers,
            fps_f64,
            (fit_scale, offset_x, offset_y),
            &cross_axes,
        )?;
        for (l, c) in layers.iter().zip(configs.iter()) {
            // DF-001b: bind the capsule shape name so the animator's
            // `three_d_layers` list resolves it end-to-end. Gated on
            // motion_keyframes — motion-less layers create no capsule
            // and are not expected in `three_d_layers`.
            let Some(&ec_layer_id) = layer_mapping.get(&l.layer_id) else {
                continue;
            };
            if l.motion_keyframes.is_empty() {
                continue;
            }
            let shape_id = mask_reveal.apply_mask_reveal_session(
                session,
                &ec_layer_id.to_string(),
                &l.motion_keyframes,
                &l.brush_keyframes,
                c,
            )?;
            // Capsule already carries threeD enabled and motionBlur disabled from
            // `apply_mask_reveal_session`; re-issue below is
            // idempotent (re-setting an already-true switch has no
            // visible effect), kept for the authoritative-list contract.
            layer_mapping.insert(c.shape_name.clone(), shape_id);
        }
    }
    Ok(())
}

/// Camera-manifest three_d_layers enforcement: enable threeD +
/// disable motionBlur on every name the animator listed, warning for entries
/// that resolved to no layer.
fn drive_phase_enable_three_d_layers(
    session: &mut dyn ICompositorEffectcraftSessionProtocol,
    camera_manifest_path: &std::path::Path,
    layer_mapping: &std::collections::HashMap<String, u32>,
) -> Result<(), CompositorDomainError> {
    // DF-001b guard: the camera manifest is a required pipeline artifact, so a
    // missing/unreadable/malformed file fails the run rather than silently
    // disabling threeD and motionBlur enforcement (BE-S3-008). Warn (with
    // resolved/total counts and the full missing list) when `three_d_layers`
    // names resolve to no layer.
    let three_d_names = read_camera_manifest_three_d_layers(camera_manifest_path)?;
    let mut missing_three_d: Vec<String> = Vec::new();
    let mut resolved_three_d = 0usize;
    for name in &three_d_names {
        match layer_mapping.get(name) {
            Some(&ec_id) => {
                crate::utility_effectcraft_three_d_camera::enable_three_d_camera_switches(
                    ec_id,
                    |cmd, params| session.exec(cmd, params),
                )?;
                crate::utility_effectcraft_motion_blur::disable_motion_blur_switches(
                    ec_id,
                    |cmd, params| session.exec(cmd, params),
                )?;
                resolved_three_d += 1;
            }
            None => missing_three_d.push(name.clone()),
        }
    }
    if !missing_three_d.is_empty() {
        tracing::warn!(
            "three_d_layers entries without a matching layer in the \
             session-drive mapping ({resolved_three_d}/{} resolved): \
             missing [{}]; threeD and motionBlur switches not applied \
             for the missing entries (manifest: {camera_manifest_path:?})",
            resolved_three_d + missing_three_d.len(),
            missing_three_d.join(", ")
        );
    }
    Ok(())
}

// ─── Block 3: Module Helpers ─────────────────────────────────────────────────

/// Record display names and the corresponding canonical manifest ID.
///
/// `occurrence` selects which same-named manifest entry this imported layer
/// binds to (SA-S2-001 duplicate-name disambiguation).
fn bind_imported_layer(
    mapping: &mut std::collections::HashMap<String, u32>,
    manifest_layers: &[LayerManifest],
    raw_name: &str,
    layer_name: &str,
    layer_id: u32,
    occurrence: usize,
) {
    let manifest_entry = |key: &str| manifest_layers.iter().find(|layer| layer.id == key);
    for name in [raw_name, layer_name] {
        if manifest_entry(name).is_none() {
            mapping.insert(name.to_owned(), layer_id);
        }
    }
    // A generated display name is only a fallback when the manifest has no
    // name for that ID. It must never claim a different named PSD layer's ID.
    if let Some(fallback) = layer_manifest_key(raw_name)
        && manifest_entry(&fallback).is_none_or(|layer| layer.name.is_empty())
    {
        mapping.entry(fallback).or_insert(layer_id);
    }
    bind_manifest_layer_by_name(
        mapping,
        manifest_layers,
        raw_name,
        layer_name,
        layer_id,
        occurrence,
    );
}

/// Build the session's layer mapping for tests.
///
/// `raw_names` and `layer_ids` must be the same length; a mismatch
/// panics in debug builds.
pub fn build_session_drive_layer_mapping(
    raw_names: &[&str],
    layer_ids: &[u32],
    manifest_layers: &[LayerManifest],
) -> std::collections::HashMap<String, u32> {
    debug_assert_eq!(
        raw_names.len(),
        layer_ids.len(),
        "raw_names and layer_ids must be the same length"
    );
    let mut layer_mapping: std::collections::HashMap<String, u32> =
        std::collections::HashMap::new();
    let mut name_counts: std::collections::HashMap<String, usize> =
        std::collections::HashMap::new();
    for (i, raw_name) in raw_names.iter().enumerate() {
        let layer_id = layer_ids[i];
        let layer_name = clean_imported_layer_name(raw_name);
        let occurrence = next_occurrence(&mut name_counts, &layer_name);
        bind_imported_layer(
            &mut layer_mapping,
            manifest_layers,
            raw_name,
            &layer_name,
            layer_id,
            occurrence,
        );
    }
    layer_mapping
}

/// Return the zero-based occurrence index of `name` and advance its counter.
fn next_occurrence(
    name_counts: &mut std::collections::HashMap<String, usize>,
    name: &str,
) -> usize {
    let counter = name_counts.entry(name.to_owned()).or_insert(0);
    let occurrence = *counter;
    *counter += 1;
    occurrence
}

/// Read the `three_d_layers` array from a camera-manifest file.
///
/// The camera manifest is a required pipeline artifact: a missing, unreadable,
/// or malformed file is an error naming the file, not a silent skip (BE-S3-008).
fn read_camera_manifest_three_d_layers(
    path: &std::path::Path,
) -> Result<Vec<String>, CompositorDomainError> {
    let content = std::fs::read_to_string(path).map_err(|e| {
        CompositorDomainError::Io(format!(
            "camera manifest unreadable '{}': {e}",
            path.display()
        ))
    })?;
    let manifest: psd_animator::taxonomy_animator_vo::CameraManifestVO =
        serde_json::from_str(&content).map_err(|e| {
            CompositorDomainError::Validation(format!(
                "camera manifest invalid '{}': {e}",
                path.display()
            ))
        })?;
    Ok(manifest.three_d_layers.unwrap_or_default())
}

impl CapabilitiesCompositorEffectcraftSessionDrive {
    /// Construct the capability.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }
}
