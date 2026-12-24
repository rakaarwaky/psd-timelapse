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
pub mod capabilities_compositor_keyframe;
pub mod capabilities_compositor_mask_reveal;
pub mod capabilities_compositor_runner;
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
pub mod taxonomy_design_mockup_vo;
pub mod utility_brush_keyframes;
pub mod utility_brush_reveal;
pub mod utility_camera_framing;
pub mod utility_effectcraft_brush;
pub mod utility_effectcraft_camera_manifest;
pub mod utility_effectcraft_canvas;
pub mod utility_effectcraft_drag;
pub mod utility_effectcraft_keyframes;
pub mod utility_effectcraft_layer_binding;
pub mod utility_effectcraft_runner;
pub mod utility_effectcraft_session_drive;
pub mod utility_effectcraft_session_params;
pub mod utility_effectcraft_transport;
pub mod utility_manifest_ui;
pub mod utility_photoshop_chrome;
pub mod utility_photoshop_geometry;
pub mod utility_photoshop_layers;
pub mod utility_psd_loader;
pub mod utility_scene_geometry;
pub mod utility_scene_planes;
pub mod utility_software_rasterizer;
pub mod utility_texture_registry;

pub use agent_compositor_orchestrator::CompositorOrchestrator;
pub use capabilities_compositor_effectcraft_session::{EffectcraftSession, EffectcraftTransport};
pub use capabilities_compositor_runner::CompositorCapability;
pub use contract_compositor_aggregate::{CompositorAggregate, CompositorDependencies};
pub use contract_compositor_protocol::{
    ICompositorEffectcraftBrushKeyframeProtocol, ICompositorEffectcraftCameraProtocol,
    ICompositorEffectcraftDragKeyframeProtocol, ICompositorEffectcraftImporterProtocol,
    ICompositorEffectcraftMaskRevealProtocol, ICompositorEffectcraftSessionProtocol,
    ICompositorEffectcraftSetupProtocol, ICompositorEffectcraftTimelineProtocol,
    ICompositorProtocol,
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
    InteractionFrameContext, InteractionSpriteVO, LayerName, Mat4, RootLayerRecord,
    ScreenSpaceTransform,
};
pub use utility_brush_reveal::{
    apply_brush_reveal, clip_brush_to_silhouette, manifest_brush_progress, manifest_clip_progress,
};
pub use utility_camera_framing::{world_anchor_for_output_point, world_to_output_point};
pub use utility_software_rasterizer::render_scene_software;
pub use utility_psd_loader::{load_psd_root_layers, write_fx_clip_sidecar};
pub use utility_software_rasterizer::{
    find_perspective_coeffs, layer_bounding_box, layer_model_matrix, look_at, project_layer_corners,
};
pub use utility_texture_registry::{
    new_texture_store, peek_texture, store_texture, with_inline_pixels,
};
