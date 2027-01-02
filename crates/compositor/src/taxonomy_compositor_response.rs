//! Compositor response payloads.
//!
//! `CompositorResponseVO` wraps the concrete value each Compositor verb
//! returns; it carries the prepared scene (for `PrepareScene`), the active
//! flag (for `GetActive`), and the pipeline stage (for `GetStage`).

use psd_shared::taxonomy_pipeline_state_vo::PipelineStage;

use crate::taxonomy_compositor_request::CompositorOperationVO;
use crate::taxonomy_compositor_vo::CompositedSceneVO;

/// Envelope wrapping the concrete value each Compositor verb returns.
#[derive(Debug, Clone)]
pub struct CompositorResponseVO {
    /// Verb that produced this response.
    pub operation: CompositorOperationVO,
    /// Prepared scene for `PrepareScene`.
    pub scene: Option<CompositedSceneVO>,
    /// Whether a video is actively processing (`GetActive`).
    pub active: bool,
    /// Current pipeline stage.
    pub stage: PipelineStage,
    /// Output PNG path for `RenderFrame`.
    pub rendered_frame: Option<std::path::PathBuf>,
}

impl CompositorResponseVO {
    /// Construct a response for `operation`.
    #[must_use]
    pub fn new(operation: CompositorOperationVO) -> Self {
        Self {
            operation,
            scene: None,
            active: false,
            stage: PipelineStage::Idle,
            rendered_frame: None,
        }
    }

    /// Attach the prepared scene.
    #[must_use]
    pub fn with_scene(mut self, scene: CompositedSceneVO) -> Self {
        self.scene = Some(scene);
        self
    }

    /// Attach the pipeline stage.
    #[must_use]
    pub fn with_stage(mut self, stage: PipelineStage) -> Self {
        self.stage = stage;
        self
    }

    /// Attach the active flag.
    #[must_use]
    pub fn with_active(mut self, active: bool) -> Self {
        self.active = active;
        self
    }

    /// Attach the rendered frame output path (`RenderFrame`).
    #[must_use]
    pub fn with_rendered_frame(mut self, path: std::path::PathBuf) -> Self {
        self.rendered_frame = Some(path);
        self
    }

    /// Extract the prepared scene. Returns `None` when a different verb was
    /// served, so callers keep the `Option` shape the envelope carries.
    #[must_use]
    pub fn into_scene(self) -> Option<CompositedSceneVO> {
        self.scene
    }

    /// Extract the rendered frame path (`RenderFrame`); `None` for other verbs.
    #[must_use]
    pub fn into_rendered_frame(self) -> Option<std::path::PathBuf> {
        self.rendered_frame
    }

    /// Extract the pipeline stage. `GetStage` callers read this directly;
    /// other verbs leave it at the stage last set by the capability.
    #[must_use]
    pub fn into_stage(self) -> PipelineStage {
        self.stage
    }

    /// Extract the active flag. Returns `false` when a different verb was
    /// served.
    #[must_use]
    pub fn into_active(self) -> bool {
        match self.operation {
            CompositorOperationVO::GetActive => self.active,
            _ => false,
        }
    }
}
