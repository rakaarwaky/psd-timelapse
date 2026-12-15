//! Map PSD extraction artifacts into independent 2.5D design mockup planes.
//!
//! Mirrors `modules/compositor/src/capabilities_design_mockup.py`.

use std::collections::HashMap;
use std::path::Path;

use serde_json::Value;

use crate::contract_compositor_protocol::IDesignMockupProtocol;
use crate::taxonomy_compositor_cache_vo::{
    SilhouetteAlphaCache, animation_type_of, as_float, is_layer_active_at_frame,
};
use crate::taxonomy_compositor_constant::{SAFE_ZONE_FIT_FACTOR, SCENE_DEPTH_STEP};
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_scene_vo::{
    Scale3, SceneLayer, SceneLayerKind, SceneTransform, Vector3,
};
use crate::taxonomy_compositor_vo::{ScreenSpaceTransform, clean_layer_name};
use crate::taxonomy_design_mockup_vo::{
    DesignMockupFrameRequest, LayerImageMap, SceneSpaceVO, keyframe_from_index, texture_path_for,
    validated_motion_keyframe_index,
};
use crate::utility_brush_reveal::{
    apply_brush_reveal, clip_brush_to_silhouette, manifest_brush_progress, manifest_clip_progress,
};
use crate::utility_camera_framing::{anchor_scene_layers, scale_scene_layers};
use crate::utility_psd_loader::load_psd_root_layers as load_root_layers;
use crate::utility_texture_registry::store_texture;

/// Return the union of every extracted layer bounding box.
#[must_use]
pub fn union_layer_bounds(layer_images: &LayerImageMap) -> (u32, u32, u32, u32) {
    let mut left = u32::MAX;
    let mut top = u32::MAX;
    let mut right = 0u32;
    let mut bottom = 0u32;
    for ((l, t, r, b), _) in layer_images.values() {
        left = left.min(*l);
        top = top.min(*t);
        right = right.max(*r);
        bottom = bottom.max(*b);
    }
    if left == u32::MAX {
        (0, 0, 0, 0)
    } else {
        (left, top, right, bottom)
    }
}

/// Convert native bounds into a centered scene-space position.
#[must_use]
pub fn scene_position_for_bounds(
    bounds: (u32, u32, u32, u32),
    z_index: i32,
    canvas_size: (u32, u32),
    scene_origin: (u32, u32),
) -> Vector3 {
    let center_x = (bounds.0 + bounds.2) as f32 / 2.0;
    let center_y = (bounds.1 + bounds.3) as f32 / 2.0;
    Vector3::new(
        center_x - scene_origin.0 as f32 - canvas_size.0 as f32 / 2.0,
        canvas_size.1 as f32 / 2.0 - (center_y - scene_origin.1 as f32),
        z_index as f32 * SCENE_DEPTH_STEP,
    )
}

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Map PSD extraction artifacts into independent 2.5D design mockup planes.
#[derive(Debug, Default)]
pub struct CapabilitiesDesignMockup {
    silhouette_cache: std::sync::Mutex<SilhouetteAlphaCache>,
}

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl IDesignMockupProtocol for CapabilitiesDesignMockup {
    fn infer_scene_space(&self, layer_images: &LayerImageMap) -> SceneSpaceVO {
        let (left, top, right, bottom) = union_layer_bounds(layer_images);
        let size = (right.saturating_sub(left), bottom.saturating_sub(top));
        SceneSpaceVO {
            size,
            origin: (left, top),
        }
    }

    fn map_layers(
        &self,
        layer_images: &LayerImageMap,
        manifest_layers: &[Value],
        canvas_size: (u32, u32),
        texture_dir: &Path,
        scene_origin: (u32, u32),
    ) -> Vec<SceneLayer> {
        let total = manifest_layers.len() as i32;
        let mut layers = Vec::new();
        for (index, manifest_layer) in manifest_layers.iter().enumerate() {
            let layer_id = manifest_layer
                .get("id")
                .and_then(Value::as_str)
                .unwrap_or("")
                .to_owned();
            let Some((bounds, image)) = layer_images.get(&layer_id) else {
                continue;
            };
            let name = clean_layer_name(
                manifest_layer
                    .get("name")
                    .and_then(Value::as_str)
                    .unwrap_or(""),
            );
            let texture_path = texture_path_for(texture_dir, &layer_id);
            image.save(&texture_path).ok();
            store_texture(&texture_path.to_string_lossy(), image);
            let z_index = total - index as i32 - 1;
            let position = scene_position_for_bounds(*bounds, z_index, canvas_size, scene_origin);
            let mut layer = SceneLayer::new(
                layer_id.clone(),
                name,
                SceneLayerKind::Design,
                texture_path.to_string_lossy(),
            )
            .unwrap_or_else(|_| SceneLayer::default());
            layer.transform = SceneTransform::new(
                position,
                Default::default(),
                Scale3::new(1.0, 1.0, 1.0),
            );
            layer.opacity = as_float(manifest_layer.get("opacity"), 1.0).clamp(0.0, 1.0);
            layer.blend_mode = manifest_layer
                .get("blend_mode")
                .and_then(Value::as_str)
                .unwrap_or("normal")
                .to_lowercase();
            layer.shared_image_data = Some(std::sync::Arc::new(image.clone()));
            layer.visible = manifest_layer
                .get("visible")
                .and_then(Value::as_bool)
                .unwrap_or(true);
            layer.mask_texture_path = resolve_mask_texture_path(manifest_layer, texture_dir);
            layers.push(layer);
        }
        layers
    }

    fn adaptive_safe_zone_transform(
        &self,
        output_size: (u32, u32),
        document_rect: (u32, u32, u32, u32),
        layer_images: &LayerImageMap,
        _manifest_layers: &[Value],
        document_safe_rect: (f32, f32, f32, f32),
        _document_viewport: (f32, f32, f32, f32),
    ) -> ScreenSpaceTransform {
        let (left, top, right, bottom) = union_layer_bounds(layer_images);
        let source_bounds = (left as f32, top as f32, right as f32, bottom as f32);
        let _ = (output_size, document_rect);
        ScreenSpaceTransform::from_source_bounds(
            source_bounds,
            document_safe_rect,
            SAFE_ZONE_FIT_FACTOR,
        )
        .unwrap_or(ScreenSpaceTransform {
            source_bounds,
            safe_rect: document_safe_rect,
            pixels_per_scene: 1.0,
        })
    }

    fn generate_design_mockup(
        &self,
        request: &DesignMockupFrameRequest,
    ) -> Result<Vec<SceneLayer>, CompositorDomainError> {
        let mut planes = Vec::new();
        let frame_index = request.frame_index as usize;
        let silhouette = request.manifest_layers.iter().find_map(|layer| {
            let animation_type = layer
                .get("animation_type")
                .and_then(Value::as_str)
                .unwrap_or("none")
                .to_lowercase();
            if animation_type != "none" {
                return None;
            }
            if layer.get("visible").and_then(Value::as_bool) == Some(false) {
                return None;
            }
            let id = layer.get("id").and_then(Value::as_str).unwrap_or("");
            request
                .layer_images
                .get(id)
                .map(|(bbox, img)| (*bbox, img.clone()))
        });

        for manifest_layer in &request.manifest_layers {
            let layer_id = manifest_layer
                .get("id")
                .and_then(Value::as_str)
                .unwrap_or("")
                .to_owned();
            let Some(base_layer) = request
                .base_layers
                .iter()
                .find(|layer| layer.layer_id == layer_id)
            else {
                continue;
            };
            if !is_layer_active_at_frame(manifest_layer, frame_index)
                && animation_type_of(manifest_layer) != "none"
            {
                continue;
            }

            let mut plane = base_layer.clone();
            let animation_type = animation_type_of(manifest_layer);
            if animation_type == "brush" {
                let animator_layer = request
                    .animator_layers
                    .get(&layer_id)
                    .cloned()
                    .unwrap_or(Value::Object(Default::default()));
                let progress = manifest_brush_progress(&animator_layer, frame_index);
                let direction = manifest_layer
                    .get("source_direction")
                    .and_then(Value::as_str)
                    .unwrap_or("top");
                if progress < 1.0
                    && let Some(image_data) = plane.pixels_ref()
                {
                    plane.shared_image_data = Some(std::sync::Arc::new(apply_brush_reveal(
                        image_data, progress, direction, 16.0, None,
                    )));
                    plane.image_data = None;
                }
                let clip_progress = manifest_clip_progress(manifest_layer, frame_index, 30.0);
                if clip_progress < 1.0
                    && let (Some(image_data), Some((sil_bbox, sil_image))) =
                        (plane.pixels_ref().cloned(), silhouette.as_ref())
                    && let Ok(mut cache) = self.silhouette_cache.lock()
                {
                    plane.shared_image_data = Some(std::sync::Arc::new(clip_brush_to_silhouette(
                        &image_data,
                        (request.scene_origin.0 as i64, request.scene_origin.1 as i64),
                        Some((*sil_bbox, sil_image)),
                        clip_progress,
                        direction,
                        &mut cache,
                    )));
                    plane.image_data = None;
                }
            } else if animation_type == "drag" {
                let animator_layer = request
                    .animator_layers
                    .get(&layer_id)
                    .cloned()
                    .unwrap_or(Value::Object(Default::default()));
                if let Ok(index) = validated_motion_keyframe_index(&animator_layer)
                    && let Some(keyframe) = keyframe_from_index(&index, frame_index)
                {
                    let bounds = manifest_layer.pointer("/bounds").and_then(Value::as_object);
                    let (cx, cy) = bounds.map_or((0.0, 0.0), |_bounds| {
                        (
                            as_float(manifest_layer.pointer("/bounds/x"), 0.0)
                                + as_float(manifest_layer.pointer("/bounds/width"), 0.0) / 2.0,
                            as_float(manifest_layer.pointer("/bounds/y"), 0.0)
                                + as_float(manifest_layer.pointer("/bounds/height"), 0.0) / 2.0,
                        )
                    });
                    let dx = as_float(keyframe.get("x"), cx) - cx;
                    let dy = as_float(keyframe.get("y"), cy) - cy;
                    plane.transform.position.x += dx * request.mapping.scene_fit_scale;
                    plane.transform.position.y -= dy * request.mapping.scene_fit_scale;
                }
            }
            planes.push(plane);
        }

        let scaled = scale_scene_layers(&planes, request.mapping.scene_fit_scale);
        let anchors: HashMap<u32, Vector3> = planes
            .iter()
            .map(|layer| (layer.transform.position.z.to_bits(), Vector3::default()))
            .collect();
        let anchored = anchor_scene_layers(&scaled, &anchors)?;
        Ok(anchored)
    }

    fn load_psd_root_layers(
        &self,
        psd_path: &Path,
    ) -> Result<LayerImageMap, CompositorDomainError> {
        let records = load_root_layers(psd_path, None)?;
        Ok(records
            .into_iter()
            .map(|(id, (bbox, record))| (id, (bbox, record.image)))
            .collect())
    }

    fn render_photoshop_chrome(&self, request: &DesignMockupFrameRequest) -> Vec<SceneLayer> {
        crate::utility_photoshop_chrome::build_photoshop_chrome_planes(request.output_size)
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

/// Resolve a manifest-relative mask marker against the scene texture dir.
///
/// The Scripting manifest carries PSD masks as an absolute path while the
/// compositor re-tags FX layers with a bare sidecar filename, so resolve
/// the marker against `texture_dir` only when it is not already absolute
/// (mirrors the Python `_resolve_mask_texture_path`).
fn resolve_mask_texture_path(manifest_layer: &Value, texture_dir: &Path) -> Option<String> {
    let marker = manifest_layer.get("mask_texture_path")?.as_str()?;
    if marker.is_empty() {
        return None;
    }
    let path = Path::new(marker);
    if path.is_absolute() {
        Some(marker.to_owned())
    } else {
        Some(texture_dir.join(marker).to_string_lossy().into_owned())
    }
}

impl CapabilitiesDesignMockup {
    /// Construct the capability.
    #[must_use]
    pub fn new() -> Self {
        Self {
            silhouette_cache: std::sync::Mutex::new(SilhouetteAlphaCache::new()),
        }
    }
}
