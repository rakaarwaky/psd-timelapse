//! Session-driving capability for the EffectCraft preparation pipeline.
//!
//! Lives in the capabilities layer because the drive loop takes contract
//! handles (`ICompositorEffectcraftSessionProtocol`,
//! `ICompositorEffectcraftMaskRevealProtocol`) — the utility layer may not
//! depend on contract traits (AES201). The runner delegates to
//! [`SessionPreparationDriver::drive`] and owns the session lock.

use serde_json::{Value, json};
use std::str::FromStr;

use crate::contract_compositor_protocol::{
    ICompositorEffectcraftCameraProtocol, ICompositorEffectcraftMaskRevealProtocol,
    ICompositorEffectcraftSessionDriveProtocol, ICompositorEffectcraftSessionProtocol,
};
use crate::taxonomy_compositor_constant::{COMP_HEIGHT_F64, COMP_WIDTH_F64};
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_vo::{EffectcraftKeyframes, SessionPreparationParams};
use crate::utility_effectcraft_runner::{
    bind_fake_manifest_layer_fallback, bind_manifest_layer_by_name, clamp_brush_keyframes,
    clean_imported_layer_name, layer_manifest_key, mask_reveal_config_for_stroke,
    parse_effectcraft_layer_id, session_apply_drag_manifest, session_apply_ranged_brush_manifest,
    session_comp_new_params, session_timing_params,
};
use crate::utility_fit_transform::compute_psd_fit_transform;
use psd_shared::taxonomy_effectcraft_constant::MAIN_COMP_ID;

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
        // top-most lands on top), restoring names, 3D/motion-blur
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
        // camera manifest. Every name in the list gets threeD + motionBlur.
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

/// Result of the PSD-import phase: comp id, image item ids, layer
/// names, and the canvas-space fit transform the later phases use.
struct PsdImport {
    comp_id: u64,
    image_item_ids: Vec<u64>,
    psd_layer_names: Vec<String>,
    fit_scale: f64,
    offset_x: f64,
    offset_y: f64,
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
            "motionBlurSamples": 16,
            "renderer": "advanced3D",
        }),
    )?;
    session.exec(
        "comp.setSwitch",
        json!({"comp": comp_name, "switch": "motionBlur", "value": true}),
    )?;
    session.exec("comp.open", json!({"comp": comp_name}))?;
    Ok(())
}

/// Import phase: bring the PSD in as a temporary composition, read
/// its layer names / item ids / canvas, open the main comp, and close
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
        compute_psd_fit_transform(canvas_w, canvas_h, COMP_WIDTH_F64, COMP_HEIGHT_F64);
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
        psd_layer_names,
        fit_scale,
        offset_x,
        offset_y,
    })
}

/// Bind phase: add every image item to the main comp (reverse so the
/// top-most PSD layer lands on top), enable 3D + motion-blur, rename,
/// restore anchors, and build the name → layer-id mapping used by the
/// keyframe phases.
fn drive_phase_bind_layers(
    session: &mut dyn ICompositorEffectcraftSessionProtocol,
    cancel_check: &dyn Fn() -> Result<(), CompositorDomainError>,
    import: &PsdImport,
    manifest_layers: &[Value],
) -> Result<std::collections::HashMap<String, u32>, CompositorDomainError> {
    let mut layer_mapping: std::collections::HashMap<String, u32> =
        std::collections::HashMap::new();
    let count = import
        .psd_layer_names
        .len()
        .min(import.image_item_ids.len());
    for i in (0..count).rev() {
        let item_id = import.image_item_ids[i];
        let add_res = session.exec("layer.addItem", json!({"item": item_id}))?;
        let layer_id = parse_effectcraft_layer_id(&add_res).ok_or_else(|| {
            CompositorDomainError::Validation(format!(
                "EffectCraft layer.addItem returned no layer id for item {item_id}"
            ))
        })?;
        // Enable threeD and motionBlur via the single shared modules.
        crate::utility_effectcraft_three_d_camera::enable_three_d_camera_switches(
            layer_id,
            |cmd, params| session.exec(cmd, params),
        )?;
        crate::utility_effectcraft_motion_blur::enable_motion_blur_switches(
            layer_id,
            |cmd, params| session.exec(cmd, params),
        )?;
        let raw_name = &import.psd_layer_names[i];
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
        );
        // Restore the PSD layer's anchor/position/scale from the imported
        // composition (mirrors `set_layer_anchor_from_imported` in the
        // importer; unresolvable ids skipped, command errors propagate).
        session.restore_layer_anchor(import.comp_id, i, layer_id)?;
        // Apply the PSD blend mode from the scripting manifest. The layer is
        // re-created in the main comp via layer.addItem (which defaults to
        // Normal), so the imported PSD comp's blend does NOT carry over.
        // Match by the same name key `layer_mapping` uses (manifest name
        // vs. raw / cleaned import name), not by canonical `id`, which is
        // `layer_<n>` in the scripting manifest and never the import name.
        // A non-Normal mode is applied; Normal is the default and skipped.
        let manifest_blend_mode = manifest_layers.iter().find_map(|layer_value| {
            let name = layer_value.get("name").and_then(|v| v.as_str())?;
            if name == raw_name || name == layer_name.as_str() {
                layer_value
                    .get("blend_mode")
                    .and_then(|v| v.as_str())
                    .map(str::to_owned)
            } else {
                None
            }
        });
        if let Some(blend_mode) = manifest_blend_mode {
            // Parse through the shared VO so the snake_case → PascalCase
            // mapping lives in exactly one place (`BlendMode`).
            let blend = psd_shared::BlendMode::from_str(&blend_mode).unwrap_or_default();
            let ec_mode = blend.effectcraft_name();
            if !matches!(blend, psd_shared::BlendMode::Normal) {
                session.exec(
                    "layer.setBlendMode",
                    json!({"layers": [layer_id], "mode": ec_mode}),
                )?;
            }
        }
        cancel_check()?;
    }
    if session.is_fake() {
        bind_fake_manifest_layer_fallback(&mut layer_mapping, manifest_layers);
    }
    Ok(layer_mapping)
}

/// Timeline phase: set per-layer in/out points (revealed layers stay
/// visible until comp end) and record each layer's active range
/// `[in_sec, out_sec]` for keyframe clamping.
fn drive_phase_apply_layer_timings(
    session: &mut dyn ICompositorEffectcraftSessionProtocol,
    manifest_layers: &[Value],
    layer_mapping: &std::collections::HashMap<String, u32>,
    fps_f64: f64,
    duration_sec: f64,
) -> Result<std::collections::HashMap<String, (f64, f64)>, CompositorDomainError> {
    let mut layer_active_ranges: std::collections::HashMap<String, (f64, f64)> =
        std::collections::HashMap::new();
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
    manifest_layers: &'a [Value],
    fps_f64: f64,
    fit_transform: (f64, f64, f64),
}

/// Keyframe phase: apply the drag manifest, then — when present — the
/// brush manifest (clamped to layer active ranges) plus the per-stroke
/// mask-reveal capsules.
fn drive_phase_apply_keyframes(
    session: &mut dyn ICompositorEffectcraftSessionProtocol,
    mask_reveal: &dyn ICompositorEffectcraftMaskRevealProtocol,
    layer_mapping: &mut std::collections::HashMap<String, u32>,
    keyframes: KeyframePhaseParams<'_>,
) -> Result<(), CompositorDomainError> {
    let (fit_scale, offset_x, offset_y) = keyframes.fit_transform;
    let layer_active_ranges = keyframes.layer_active_ranges;
    let drag_manifest_path = keyframes.drag_manifest_path;
    let brush_manifest_path = keyframes.brush_manifest_path;
    let manifest_layers = keyframes.manifest_layers;
    let fps_f64 = keyframes.fps_f64;
    session_apply_drag_manifest(
        session,
        layer_mapping,
        drag_manifest_path,
        fps_f64,
        (fit_scale, offset_x, offset_y),
        layer_active_ranges,
    )?;
    if brush_manifest_path.is_file() {
        let mut layers = EffectcraftKeyframes::parse_brush_manifest(brush_manifest_path)?;
        clamp_brush_keyframes(&mut layers, fps_f64, layer_active_ranges);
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
        session_apply_ranged_brush_manifest(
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
            // Capsule already carries threeD + motionBlur from
            // `apply_mask_reveal_session`; re-issue below is
            // idempotent (re-setting an already-true switch has no
            // visible effect), kept for the authoritative-list contract.
            layer_mapping.insert(c.shape_name.clone(), shape_id);
        }
    }
    Ok(())
}

/// Camera-manifest three_d_layers enforcement: enable threeD +
/// motionBlur on every name the animator listed, warning for entries
/// that resolved to no layer.
fn drive_phase_enable_three_d_layers(
    session: &mut dyn ICompositorEffectcraftSessionProtocol,
    camera_manifest_path: &std::path::Path,
    layer_mapping: &std::collections::HashMap<String, u32>,
) -> Result<(), CompositorDomainError> {
    // DF-001b guard: warn (with resolved/total counts and the full
    // missing list) when `three_d_layers` names resolve to no layer.
    if let Some(three_d_names) = read_camera_manifest_three_d_layers(camera_manifest_path) {
        let mut missing_three_d: Vec<String> = Vec::new();
        let mut resolved_three_d = 0usize;
        for name in &three_d_names {
            match layer_mapping.get(name) {
                Some(&ec_id) => {
                    crate::utility_effectcraft_three_d_camera::enable_three_d_camera_switches(
                        ec_id,
                        |cmd, params| session.exec(cmd, params),
                    )?;
                    crate::utility_effectcraft_motion_blur::enable_motion_blur_switches(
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
                 missing [{}]; threeD and motionBlur switches not enabled \
                 for the missing entries (manifest: {camera_manifest_path:?})",
                resolved_three_d + missing_three_d.len(),
                missing_three_d.join(", ")
            );
        }
    }
    Ok(())
}

// ─── Block 3: Module Helpers ─────────────────────────────────────────────────

/// Record display names and the corresponding canonical manifest ID.
fn bind_imported_layer(
    mapping: &mut std::collections::HashMap<String, u32>,
    manifest_layers: &[Value],
    raw_name: &str,
    layer_name: &str,
    layer_id: u32,
) {
    let manifest_entry = |key: &str| {
        manifest_layers
            .iter()
            .find(|layer| layer.get("id").and_then(Value::as_str) == Some(key))
    };
    for name in [raw_name, layer_name] {
        if manifest_entry(name).is_none() {
            mapping.insert(name.to_owned(), layer_id);
        }
    }
    // A generated display name is only a fallback when the manifest has no
    // name for that ID. It must never claim a different named PSD layer's ID.
    if let Some(fallback) = layer_manifest_key(raw_name)
        && manifest_entry(&fallback)
            .and_then(|layer| layer.get("name"))
            .and_then(Value::as_str)
            .is_none_or(str::is_empty)
    {
        mapping.entry(fallback).or_insert(layer_id);
    }
    bind_manifest_layer_by_name(mapping, manifest_layers, raw_name, layer_name, layer_id);
}

/// Build the session's layer mapping for tests with optional fake bindings.
///
/// `raw_names` and `layer_ids` must be the same length; a mismatch
/// panics in debug builds.
pub fn build_session_drive_layer_mapping(
    raw_names: &[&str],
    layer_ids: &[u32],
    manifest_layers: &[Value],
    bind_fake_fallback: bool,
) -> std::collections::HashMap<String, u32> {
    debug_assert_eq!(
        raw_names.len(),
        layer_ids.len(),
        "raw_names and layer_ids must be the same length"
    );
    let mut layer_mapping: std::collections::HashMap<String, u32> =
        std::collections::HashMap::new();
    for (i, raw_name) in raw_names.iter().enumerate() {
        let layer_id = layer_ids[i];
        let layer_name = clean_imported_layer_name(raw_name);
        bind_imported_layer(
            &mut layer_mapping,
            manifest_layers,
            raw_name,
            &layer_name,
            layer_id,
        );
    }
    if bind_fake_fallback {
        bind_fake_manifest_layer_fallback(&mut layer_mapping, manifest_layers);
    }
    layer_mapping
}

/// Read the `three_d_layers` array from a camera-manifest file.
///
/// Returns `None` if the file is missing, unreadable, or malformed;
/// returns `Some(vec)` with the layer names otherwise.
fn read_camera_manifest_three_d_layers(path: &std::path::Path) -> Option<Vec<String>> {
    if !path.is_file() {
        return None;
    }
    let content = std::fs::read_to_string(path).ok()?;
    let v: Value = serde_json::from_str(&content).ok()?;
    let arr = v.get("three_d_layers")?.as_array()?;
    Some(
        arr.iter()
            .filter_map(|v| v.as_str().map(String::from))
            .collect(),
    )
}

impl CapabilitiesCompositorEffectcraftSessionDrive {
    /// Construct the capability.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }
}
