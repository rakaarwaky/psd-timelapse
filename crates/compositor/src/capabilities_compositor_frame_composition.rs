//! Frame-composition capability: one ordered plane stack per scene frame.
//!
//! Mirrors `modules/compositor/src/capabilities_compositor_frame_composition.py`:
//! resolve per-frame camera + design planes, rescale the static background,
//! lock the document canvas to the camera, wrap interaction overlays, and
//! assemble the immutable `SceneFrame`.

use std::sync::Arc;

use crate::contract_compositor_protocol::{
    ICompositorFrameCompositionProtocol, IDesignMockupProtocol, IInteractionUIProtocol,
};
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_scene_vo::{
    CameraState, SceneFrame, SceneLayer, SceneLayerKind, SceneTransform,
};
use crate::taxonomy_compositor_vo::{CameraTimeline, CompositedSceneVO, InteractionFrameContext};
use crate::taxonomy_design_mockup_vo::DesignMockupFrameRequest;
use crate::utility_texture_registry::with_inline_pixels;

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

type TimelineCacheKey = (std::path::PathBuf, usize, u32);

/// Resolve a frame's planes and assemble the immutable SceneFrame.
pub struct CapabilitiesCompositorFrameComposition {
    interaction_ui: Arc<dyn IInteractionUIProtocol>,
    design_mockup: Arc<dyn IDesignMockupProtocol>,
    camera_projection: Arc<dyn crate::contract_compositor_protocol::ICameraProjectionProtocol>,
    timeline_cache: std::sync::Mutex<Option<(TimelineCacheKey, CameraTimeline)>>,
}

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl ICompositorFrameCompositionProtocol for CapabilitiesCompositorFrameComposition {
    fn build_scene_frame(
        &self,
        scene: &CompositedSceneVO,
        frame_index: usize,
    ) -> Result<SceneFrame, CompositorDomainError> {
        // Step 1: Resolve the per-frame camera and design planes.
        let (camera_state, mut frame_layers) =
            self.resolve_camera_and_design_planes(scene, frame_index);
        // Step 2: Rescale the static background plane for animated framing.
        let background_plane = scaled_background_plane(scene, &camera_state);
        // Step 3: Camera-locked document canvas plane.
        let canvas_plane = scaled_camera_locked_plane(&scene.canvas_plane, scene, -100.0);
        // Step 4: Interaction overlay planes attached to the argument stack.
        let interaction_layers =
            self.build_frame_overlays(scene, frame_index, &camera_state, &frame_layers);
        // Step 5: Assemble the ordered plane stack.
        let mut stack = vec![background_plane, canvas_plane];
        stack.append(&mut frame_layers);
        stack.extend(with_inline_pixels(&interaction_layers));
        SceneFrame::new(stack, camera_state, scene.output_size, frame_index as u32)
            .map_err(CompositorDomainError::from)
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

impl CapabilitiesCompositorFrameComposition {
    /// Construct with the three injected collaborators.
    #[must_use]
    pub fn new(
        interaction_ui: Arc<dyn IInteractionUIProtocol>,
        design_mockup: Arc<dyn IDesignMockupProtocol>,
        camera_projection: Arc<dyn crate::contract_compositor_protocol::ICameraProjectionProtocol>,
    ) -> Self {
        Self {
            interaction_ui,
            design_mockup,
            camera_projection,
            timeline_cache: std::sync::Mutex::new(None),
        }
    }

    fn resolve_camera_and_design_planes(
        &self,
        scene: &CompositedSceneVO,
        frame_index: usize,
    ) -> (CameraState, Vec<SceneLayer>) {
        let cache_key = (
            scene.source_path.clone(),
            scene.manifest_layers.len(),
            scene.total_frames,
        );
        let timeline = if let Ok(mut guard) = self.timeline_cache.lock() {
            let cached = guard.as_ref().filter(|(key, _)| *key == cache_key);
            match cached {
                Some((_, timeline)) => timeline.clone(),
                None => {
                    let timeline = CameraTimeline::from_manifest_layers(&scene.manifest_layers);
                    *guard = Some((cache_key, timeline.clone()));
                    timeline
                }
            }
        } else {
            CameraTimeline::from_manifest_layers(&scene.manifest_layers)
        };
        let framing = crate::taxonomy_compositor_vo::CameraFramingConfig {
            scene_size: scene.canvas_size,
            scene_origin: scene.scene_origin,
            scene_scale: scene.scene_fit_scale,
            camera_distance: scene.camera_distance,
            target_center: (
                crate::taxonomy_compositor_constant::CANVAS_CENTER_X,
                crate::taxonomy_compositor_constant::CANVAS_CENTER_Y,
            ),
            output_size: scene.output_size,
            focal_length: crate::taxonomy_compositor_constant::DEFAULT_FOCAL_LENGTH,
        };
        let camera_state = self
            .camera_projection
            .compute_frame_camera_state(
                &scene.manifest_layers,
                &scene.layer_images,
                &scene.animator_layers,
                frame_index,
                &framing,
                Some(&timeline),
            )
            .unwrap_or_else(|_| CameraState::canonical());

        let request = DesignMockupFrameRequest {
            base_layers: scene.design_mockup_layers.clone(),
            layer_images: scene.layer_images.clone(),
            manifest_layers: scene.manifest_layers.clone(),
            animator_layers: scene.animator_layers.clone(),
            frame_index: frame_index as u32,
            canvas_size: scene.canvas_size,
            texture_dir: scene.scene_tex_dir.clone(),
            scene_origin: scene.scene_origin,
            screen_transform: scene.screen_transform,
            camera_state,
            output_size: scene.output_size,
            mapping: scene.mapping.clone(),
        };
        let layers = self
            .design_mockup
            .generate_design_mockup(&request)
            .unwrap_or_default();
        (camera_state, layers)
    }

    fn build_frame_overlays(
        &self,
        scene: &CompositedSceneVO,
        frame_index: usize,
        camera_state: &CameraState,
        frame_layers: &[SceneLayer],
    ) -> Vec<SceneLayer> {
        let context = InteractionFrameContext {
            output_size: scene.output_size,
            scene_size: scene.canvas_size,
            scene_origin: scene.scene_origin,
            document_rect: scene.runtime_document_rect,
            texture_dir: scene.scene_tex_dir.clone(),
            layer_images: scene.layer_images.clone(),
            manifest_layers: scene.manifest_layers.clone(),
            animator_layers: scene.animator_layers.clone(),
            screen_transform: Some(scene.screen_transform),
            canvas_mapping: Some(scene.mapping.clone()),
            camera_state: Some(*camera_state),
            frame_planes: Some(
                frame_layers
                    .iter()
                    .map(|layer| (layer.layer_id.clone(), layer.clone()))
                    .collect(),
            ),
        };
        match self
            .interaction_ui
            .generate_interaction_ui(&context, frame_index)
        {
            Ok(sprite) => interaction_sprite_planes(&sprite),
            Err(_) => Vec::new(),
        }
    }
}

/// Rescale the static background plane to the animated framing at the camera.
fn scaled_background_plane(scene: &CompositedSceneVO, camera_state: &CameraState) -> SceneLayer {
    let mut plane = scene.background_plane.clone();
    let scale = scene.mapping.safe_zone_world_scale(
        scene.screen_transform.pixels_per_scene,
        camera_state,
        -137.5,
    );
    plane.transform.scale = crate::taxonomy_compositor_scene_vo::Scale3::new(scale, scale, 1.0);
    plane.visible = true;
    plane
}

/// Rescale and position the document canvas plane locked to the camera.
fn scaled_camera_locked_plane(
    canvas_plane: &SceneLayer,
    scene: &CompositedSceneVO,
    plane_z: f32,
) -> SceneLayer {
    let mut plane = canvas_plane.clone();
    plane.transform = SceneTransform::new(
        plane.transform.position,
        plane.transform.rotation,
        crate::taxonomy_compositor_scene_vo::Scale3::new(
            scene.mapping.scene_fit_scale,
            scene.mapping.scene_fit_scale,
            1.0,
        ),
    );
    plane.transform.position.z = plane_z;
    plane.visible = true;
    plane
}

fn interaction_sprite_planes(
    sprite: &crate::taxonomy_compositor_vo::InteractionSpriteVO,
) -> Vec<SceneLayer> {
    // The raster composite path draws interaction sprites directly on the
    // canvas (`composite_interaction_sprites`); frame composition carries
    // them as overlay UI planes so the GPU backend sees the same stack.
    let mut planes = Vec::new();
    if let Some(cursor) = &sprite.cursor_image {
        let mut layer = SceneLayer::new(
            "interaction-cursor",
            "Interaction Cursor",
            SceneLayerKind::Ui,
            String::new(),
        )
        .unwrap_or_else(|_| SceneLayer::default());
        layer.shared_image_data = Some(Arc::new(cursor.clone()));
        layer.transform.position.z = crate::taxonomy_compositor_constant::INTERACTION_PLANE_Z;
        planes.push(layer);
    }
    if let Some(brush) = &sprite.brush_image {
        let mut layer = SceneLayer::new(
            "interaction-brush",
            "Interaction Brush",
            SceneLayerKind::Ui,
            String::new(),
        )
        .unwrap_or_else(|_| SceneLayer::default());
        layer.shared_image_data = Some(Arc::new(brush.clone()));
        layer.transform.position.z = crate::taxonomy_compositor_constant::INTERACTION_PLANE_Z;
        planes.push(layer);
    }
    planes
}
