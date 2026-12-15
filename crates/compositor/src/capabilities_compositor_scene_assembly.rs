//! Static scene-assembly capability: resolve run-static layout and assemble
//! the immutable `CompositedSceneVO` that `iter_frames` streams.
//!
//! Mirrors `modules/compositor/src/capabilities_compositor_scene_assembly.py`.

use std::sync::Arc;

use crate::contract_compositor_protocol::{
    ICanvasMappingProtocol, ICompositorSceneAssemblyProtocol, IDesignMockupProtocol,
};
use crate::taxonomy_compositor_constant::{
    DEFAULT_CAMERA_DISTANCE, DOCUMENT_CANVAS_PLANE_Z, DOCUMENT_SAFE_INSET_PX,
};
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_preparation_vo::{
    CompositorManifestsVO, CompositorRunPathsVO, CompositorTimingVO, SceneLayoutVO,
};
use crate::taxonomy_compositor_vo::{CanvasRect, CompositedSceneVO, ScreenSpaceTransform};
use crate::utility_psd_loader::write_fx_clip_sidecar;
use crate::utility_scene_geometry::document_viewport_rect;
use crate::utility_scene_planes::{
    build_document_canvas_plane, build_workspace_background_plane, resolve_background_color,
};
use psd_shared::is_fx_layer;

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Resolve the run-static layout and assemble the scene it composites.
pub struct CapabilitiesCompositorSceneAssembly {
    design_mockup: Arc<dyn IDesignMockupProtocol>,
    canvas_mapping: Arc<dyn ICanvasMappingProtocol>,
}

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl ICompositorSceneAssemblyProtocol for CapabilitiesCompositorSceneAssembly {
    fn resolve_layout(
        &self,
        paths: &CompositorRunPathsVO,
        manifests: &CompositorManifestsVO,
        config: &psd_shared::taxonomy_pipeline_state_vo::PsdToMp4Config,
    ) -> Result<SceneLayoutVO, CompositorDomainError> {
        let output_size = (config.width, config.height);
        if output_size.0 * 16 != output_size.1 * 9 {
            return Err(CompositorDomainError::Validation(format!(
                "Output size {}x{} does not match the configured 9:16 ratio",
                output_size.0, output_size.1
            )));
        }

        let layer_images = self
            .design_mockup
            .load_psd_root_layers(&paths.source_path)?;
        let scene_space = self.design_mockup.infer_scene_space(&layer_images);
        let canvas_size = scene_space.size;
        let scene_origin = scene_space.origin;

        let mut tagged_scripting_layers = manifests.scripting_layers.clone();
        self._write_fx_clip_sidecars(
            &layer_images,
            &mut tagged_scripting_layers,
            &paths.scene_tex_dir,
        )?;

        let design_mockup_layers = self.design_mockup.map_layers(
            &layer_images,
            &tagged_scripting_layers,
            canvas_size,
            &paths.scene_tex_dir,
            scene_origin,
        );

        let runtime_document_rect = document_viewport_rect(output_size)?;
        let frame_mapping = self.canvas_mapping.build_canvas_mapping(
            output_size,
            canvas_size,
            scene_origin,
            Some(CanvasRect::new(
                runtime_document_rect.0 as f32,
                runtime_document_rect.1 as f32,
                runtime_document_rect.2 as f32,
                runtime_document_rect.3 as f32,
            )),
        );

        let screen_transform = self._safe_zone_transform(
            output_size,
            runtime_document_rect,
            &layer_images,
            &tagged_scripting_layers,
        )?;

        Ok(SceneLayoutVO {
            layer_images,
            canvas_size,
            scene_origin,
            design_mockup_layers,
            runtime_document_rect,
            frame_mapping,
            screen_transform,
            tagged_scripting_layers,
        })
    }

    fn assemble_scene(
        &self,
        paths: &CompositorRunPathsVO,
        manifests: &CompositorManifestsVO,
        timing: &CompositorTimingVO,
        layout: &SceneLayoutVO,
        config: &psd_shared::taxonomy_pipeline_state_vo::PsdToMp4Config,
    ) -> Result<CompositedSceneVO, CompositorDomainError> {
        let output_size = (config.width, config.height);
        let mapping = &layout.frame_mapping;
        let canvas_scale = mapping.output_plane_world_scale(None, DOCUMENT_CANVAS_PLANE_Z);
        let (background_plane, canvas_plane) = self._store_base_planes(
            &paths.scene_tex_dir,
            output_size,
            canvas_scale,
            resolve_background_color(None),
        )?;

        let scene = CompositedSceneVO {
            source_path: paths.source_path.clone(),
            scripting_manifest_path: paths.scripting_manifest_path.clone(),
            animator_manifest_path: paths.animator_manifest_path.clone(),
            total_frames: timing.total_frames,
            fps: timing.fps,
            output_size,
            scene_tex_dir: paths.scene_tex_dir.clone(),
            manifest_layers: layout.tagged_scripting_layers.clone(),
            animator_layers: manifests.animator_layers.clone(),
            layer_images: layout.layer_images.clone(),
            canvas_size: layout.canvas_size,
            scene_origin: layout.scene_origin,
            design_mockup_layers: layout.design_mockup_layers.clone(),
            background_plane,
            canvas_plane,
            runtime_document_rect: layout.runtime_document_rect,
            doc_canvas_rect: CanvasRect::new(
                layout.runtime_document_rect.0 as f32,
                layout.runtime_document_rect.1 as f32,
                layout.runtime_document_rect.2 as f32,
                layout.runtime_document_rect.3 as f32,
            ),
            screen_transform: layout.screen_transform,
            mapping: layout.frame_mapping.clone(),
            camera_distance: DEFAULT_CAMERA_DISTANCE,
            scene_fit_scale: mapping.scene_fit_scale,
            ui_scale: mapping.ui_scale(),
        };
        scene.validate()?;
        Ok(scene)
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

impl CapabilitiesCompositorSceneAssembly {
    /// Construct with the two injected collaborators.
    #[must_use]
    pub fn new(
        design_mockup: Arc<dyn IDesignMockupProtocol>,
        canvas_mapping: Arc<dyn ICanvasMappingProtocol>,
    ) -> Self {
        Self {
            design_mockup,
            canvas_mapping,
        }
    }

    /// Return the injected design-mockup capability.
    #[must_use]
    pub fn design_mockup(&self) -> &Arc<dyn IDesignMockupProtocol> {
        &self.design_mockup
    }

    /// Return the injected canvas-mapping capability.
    #[must_use]
    pub fn canvas_mapping(&self) -> &Arc<dyn ICanvasMappingProtocol> {
        &self.canvas_mapping
    }

    fn _write_fx_clip_sidecars(
        &self,
        layer_images: &crate::taxonomy_design_mockup_vo::LayerImageMap,
        manifest_layers: &mut [serde_json::Value],
        texture_dir: &std::path::Path,
    ) -> Result<(), CompositorDomainError> {
        let base = manifest_layers.iter().find_map(|layer| {
            let animation_type = layer
                .get("animation_type")
                .and_then(serde_json::Value::as_str)
                .unwrap_or("none")
                .to_lowercase();
            if animation_type != "none" {
                return None;
            }
            if layer.get("visible").and_then(serde_json::Value::as_bool) == Some(false) {
                return None;
            }
            if is_fx_layer(
                layer
                    .get("name")
                    .and_then(serde_json::Value::as_str)
                    .unwrap_or(""),
            ) {
                return None;
            }
            let layer_id = layer
                .get("id")
                .and_then(serde_json::Value::as_str)
                .unwrap_or("");
            if layer_images.contains_key(layer_id) {
                Some(layer_id.to_owned())
            } else {
                None
            }
        });

        let Some(base_id) = base else {
            return Ok(());
        };

        let Some((bounds, _)) = layer_images.get(&base_id) else {
            return Ok(());
        };
        let (left, top, right, bottom) = (bounds.0, bounds.1, bounds.2, bounds.3);
        if right <= left || bottom <= top {
            return Ok(());
        }

        let marker = format!("fx-clip-{base_id}.png");
        let marker_path = texture_dir.join(&marker);

        // Build a RootLayerRecordMap from LayerImageMap for the sidecar writer.
        let root_layer_map: crate::taxonomy_compositor_vo::RootLayerRecordMap = layer_images
            .iter()
            .map(|(id, (bbox, img))| {
                (
                    id.clone(),
                    (
                        *bbox,
                        crate::taxonomy_compositor_vo::RootLayerRecord {
                            layer_id: id.clone(),
                            bbox: *bbox,
                            image: (**img).clone(),
                            is_visible: true,
                            display_name: String::new(),
                        },
                    ),
                )
            })
            .collect();

        write_fx_clip_sidecar(&marker_path, (left, top, right, bottom), &root_layer_map)?;

        // Tag FX layers with the sidecar marker.
        let mut tagged = false;
        for layer in manifest_layers.iter_mut() {
            let name = layer
                .get("name")
                .and_then(serde_json::Value::as_str)
                .unwrap_or("");
            let has_mask = layer.get("mask_texture_path").is_some();
            if is_fx_layer(name) && !has_mask {
                layer["mask_texture_path"] = serde_json::Value::String(marker.clone());
                tagged = true;
            }
        }

        if !tagged {
            // No FX layer consumed the sidecar: remove the dangling file.
            let _ = std::fs::remove_file(&marker_path);
        }

        Ok(())
    }

    fn _safe_zone_transform(
        &self,
        output_size: (u32, u32),
        runtime_document_rect: (u32, u32, u32, u32),
        layer_images: &crate::taxonomy_design_mockup_vo::LayerImageMap,
        manifest_layers: &[serde_json::Value],
    ) -> Result<ScreenSpaceTransform, CompositorDomainError> {
        let safe_inset = DOCUMENT_SAFE_INSET_PX as f32;
        let document_safe_rect = (
            runtime_document_rect.0 as f32 + safe_inset,
            runtime_document_rect.1 as f32 + safe_inset,
            runtime_document_rect.2 as f32 - safe_inset,
            runtime_document_rect.3 as f32 - safe_inset,
        );
        let document_viewport = (
            runtime_document_rect.0 as f32,
            runtime_document_rect.1 as f32,
            runtime_document_rect.2 as f32,
            runtime_document_rect.3 as f32,
        );
        Ok(self.design_mockup.adaptive_safe_zone_transform(
            output_size,
            runtime_document_rect,
            layer_images,
            manifest_layers,
            document_safe_rect,
            document_viewport,
        ))
    }

    fn _store_base_planes(
        &self,
        texture_dir: &std::path::Path,
        output_size: (u32, u32),
        canvas_scale: f32,
        background_color: [u8; 4],
    ) -> Result<
        (
            crate::taxonomy_compositor_scene_vo::SceneLayer,
            crate::taxonomy_compositor_scene_vo::SceneLayer,
        ),
        CompositorDomainError,
    > {
        let background_plane =
            build_workspace_background_plane(texture_dir, output_size, background_color);
        let canvas_plane =
            build_document_canvas_plane(texture_dir, output_size, canvas_scale, background_color);
        Ok((background_plane, canvas_plane))
    }
}
