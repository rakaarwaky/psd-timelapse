//! `psd-compositor` — Response payloads for the Compositor feature.
//!
//! AES708: response enums carry VO payload fields and expose extractor
//! methods so callers read a specific outcome without matching the enum.

use crate::taxonomy_compositor_request::CompositorOperationVO;
use crate::taxonomy_compositor_scene_vo::SceneFrame;
use crate::taxonomy_compositor_vo::CompositedSceneVO;
use psd_shared::taxonomy_pipeline_state_vo::PipelineStage;

/// Envelope wrapping the concrete value each Compositor verb returns.
#[derive(Debug, Clone)]
pub struct CompositorResponseVO {
    /// Verb that produced this response.
    pub operation: CompositorOperationVO,
    /// Prepared scene for `PrepareScene`.
    pub scene: Option<CompositedSceneVO>,
    /// Generated scene frames for `IterFrames`.
    pub frames: Option<Vec<SceneFrame>>,
    /// Single generated scene frame for `BuildFrame`.
    pub frame: Option<SceneFrame>,
    /// Whether a video is actively processing (`GetActive`).
    pub active: bool,
    /// Current pipeline stage.
    pub stage: PipelineStage,
}

impl CompositorResponseVO {
    /// Construct a response for `operation`.
    #[must_use]
    pub fn new(operation: CompositorOperationVO) -> Self {
        Self {
            operation,
            scene: None,
            frames: None,
            frame: None,
            active: false,
            stage: PipelineStage::Idle,
        }
    }

    /// Attach the prepared scene.
    #[must_use]
    pub fn with_scene(mut self, scene: CompositedSceneVO) -> Self {
        self.scene = Some(scene);
        self
    }

    /// Attach the generated scene frames.
    #[must_use]
    pub fn with_frames(mut self, frames: Vec<SceneFrame>) -> Self {
        self.frames = Some(frames);
        self
    }

    /// Attach the single generated scene frame.
    #[must_use]
    pub fn with_frame(mut self, frame: SceneFrame) -> Self {
        self.frame = Some(frame);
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
}