//! Static scene-assembly capability: resolve run-static layout and assemble
//! the immutable `CompositedSceneVO` that `iter_frames` streams.
//!
//! Mirrors `modules/compositor/src/capabilities_compositor_scene_assembly.py`.

use std::sync::Arc;

use crate::contract_compositor_protocol::{
    ICanvasMappingProtocol, ICompositorSceneAssemblyProtocol, IDesignMockupProtocol,
};
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_preparation_vo::{
    CompositorManifestsVO, CompositorRunPathsVO, CompositorTimingVO, SceneLayoutVO,
};
use crate::taxonomy_compositor_vo::CompositedSceneVO;
use crate::utility_scene_planes::{build_document_canvas_plane, build_workspace_background_plane};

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
        _paths: &CompositorRunPathsVO,
        _manifests: &CompositorManifestsVO,
        _config: &psd_shared::taxonomy_pipeline_state_vo::PsdToMp4Config,
    ) -> Result<SceneLayoutVO, CompositorDomainError> {
        Err(CompositorDomainError::Validation(
            "resolve_layout: PSD extraction not yet ported to Rust (see BACKLOG AES404)".into(),
        ))
    }

    fn assemble_scene(
        &self,
        paths: &CompositorRunPathsVO,
        manifests: &CompositorManifestsVO,
        timing: &CompositorTimingVO,
        layout: &SceneLayoutVO,
        config: &psd_shared::taxonomy_pipeline_state_vo::PsdToMp4Config,
    ) -> Result<CompositedSceneVO, CompositorDomainError> {
        let scene = CompositedSceneVO {
            source_path: paths.source_path.clone(),
            scripting_manifest_path: paths.scripting_manifest_path.clone(),
            animator_manifest_path: paths.animator_manifest_path.clone(),
            total_frames: timing.total_frames,
            fps: timing.fps,
            output_size: (config.width, config.height),
            scene_tex_dir: paths.scene_tex_dir.clone(),
            manifest_layers: manifests.scripting_layers.clone(),
            animator_layers: manifests.animator_layers.clone(),
            layer_images: layout.layer_images.clone(),
            canvas_size: layout.canvas_size,
            scene_origin: layout.scene_origin,
            design_mockup_layers: layout.design_mockup_layers.clone(),
            background_plane: build_workspace_background_plane(
                &paths.scene_tex_dir,
                (config.width, config.height),
                crate::taxonomy_compositor_constant::PANEL_COLOR,
            ),
            canvas_plane: build_document_canvas_plane(
                &paths.scene_tex_dir,
                (config.width, config.height),
                1.0,
                crate::taxonomy_compositor_constant::CANVAS_COLOR,
            ),
            runtime_document_rect: layout.runtime_document_rect,
            doc_canvas_rect: layout.frame_mapping.document_rect,
            screen_transform: layout.screen_transform,
            mapping: layout.frame_mapping.clone(),
            camera_distance: crate::taxonomy_compositor_constant::DEFAULT_CAMERA_DISTANCE,
            scene_fit_scale: layout.frame_mapping.scene_fit_scale,
            ui_scale: 1.0,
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
}
