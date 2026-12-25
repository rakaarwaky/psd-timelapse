//! L2 Compositor feature member for `psd-timelapse`.
//!
//! Exposes the EffectCraft capability seam for the System job pipeline: create
//! an `.ecproj` composition, import PSD layers, apply timeline/keyframe/camera
//! edits, and hand the saved project to the renderer. Every capability shells
//! out to `effectcraft-cli` (v0.26.0) and persists the `.ecproj` on each call.

#![forbid(unsafe_code)]

pub mod agent_compositor_orchestrator;
pub mod capabilities_compositor_brush_keyframe;
pub mod capabilities_compositor_camera;
pub mod capabilities_compositor_drag_keyframe;
pub mod capabilities_compositor_effectcraft_session;
pub mod capabilities_compositor_importer;
pub mod capabilities_compositor_mask_reveal;
pub mod capabilities_compositor_runner;
pub mod capabilities_compositor_session_drive;
pub mod capabilities_compositor_setup;
pub mod capabilities_compositor_timeline;
pub mod contract_compositor_aggregate;
pub mod contract_compositor_protocol;
pub mod root_compositor_container;
pub mod taxonomy_compositor_blend_vo;
pub mod taxonomy_compositor_cache_vo;
pub mod taxonomy_compositor_constant;
pub mod taxonomy_compositor_error;
pub mod taxonomy_compositor_preparation_vo;
pub mod taxonomy_compositor_scene_vo;
pub mod taxonomy_compositor_vo;
pub mod taxonomy_compositor_warp_vo;
pub mod taxonomy_design_mockup_vo;
pub mod taxonomy_effectcraft_keyframes_vo;
pub mod utility_effectcraft_runner;
pub mod utility_effectcraft_transport;
pub mod utility_fit_transform;

pub use agent_compositor_orchestrator::CompositorOrchestrator;
pub use capabilities_compositor_effectcraft_session::{EffectcraftSession, EffectcraftTransport};
pub use capabilities_compositor_runner::CompositorCapability;
pub use contract_compositor_aggregate::{CompositorAggregate, CompositorDependencies};
pub use contract_compositor_protocol::{
    ICompositorEffectcraftBrushKeyframeProtocol, ICompositorEffectcraftCameraProtocol,
    ICompositorEffectcraftDragKeyframeProtocol, ICompositorEffectcraftImporterProtocol,
    ICompositorEffectcraftMaskRevealProtocol, ICompositorEffectcraftSessionDriveProtocol,
    ICompositorEffectcraftSessionProtocol, ICompositorEffectcraftSetupProtocol,
    ICompositorEffectcraftTimelineProtocol, ICompositorProtocol,
};
pub use utility_effectcraft_transport::build_mcp_request_line;

pub use root_compositor_container::CompositorContainer;
pub use taxonomy_compositor_blend_vo::blend_nonnormal;
pub use taxonomy_compositor_cache_vo::ByteBoundedLru;
pub use taxonomy_compositor_constant::PROGRESS_REPORT_INTERVAL;
pub use taxonomy_compositor_error::{
    CameraProjectionError, CompositorDomainError, CompositorError, FrameCompositionError,
    MockupLayerError, PsdExtractionBudgetError, RunReservationError, SceneAssemblyError,
};
pub use taxonomy_compositor_preparation_vo::ProgressCallback;
pub use taxonomy_compositor_preparation_vo::{
    CompositorManifestsVO, CompositorOperationVO, CompositorRequestVO, CompositorResponseVO,
    CompositorRunPathsVO, CompositorTimingVO, SceneLayoutVO,
};
pub use taxonomy_compositor_scene_vo::{
    CameraState, Scale3, SceneFrame, SceneLayer, SceneLayerKind, SceneTransform,
    SurfaceImageResolver, Vector3,
};
pub use taxonomy_compositor_vo::{
    CameraMotion, CameraTimeline, CanvasMapping, CanvasRect, CompositedSceneVO,
    InteractionFrameContext, InteractionSpriteVO, LayerName, RootLayerRecord, ScreenSpaceTransform,
};
pub use taxonomy_compositor_warp_vo::{
    find_perspective_coeffs, layer_bounding_box, layer_model_matrix, look_at, project_layer_corners,
};
