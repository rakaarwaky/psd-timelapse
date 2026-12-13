//! L2 Compositor feature member for `psd-timelapse`.
//!
//! Converts a PSD document and its Scripting/Animator manifests into an
//! immutable `SceneFrame` stream through 2.5D scene assembly, camera
//! projection, design-mockup fitting, interaction UI resolution, and frame
//! composition.
//!
//! Owns `IRasterizerProtocol` and the CPU `CapabilitiesSoftwareRasterizer`
//! implementation (§5 step 2), plus `ISurfaceDigestProtocol` and
//! `PROGRESS_REPORT_INTERVAL` / `InteractionSpriteVO` (§5 step 4), so
//! `compositor` carries zero `render` imports and breaks the Python-era cycle.

#![forbid(unsafe_code)]

pub mod agent_compositor_orchestrator;
pub mod capabilities_camera_projection;
pub mod capabilities_canvas_mapping;
pub mod capabilities_compositor_frame_composition;
pub mod capabilities_compositor_run_planning;
pub mod capabilities_compositor_runner;
pub mod capabilities_compositor_scene_assembly;
pub mod capabilities_design_mockup;
pub mod capabilities_interaction_ui;
pub mod capabilities_photoshop_ui;
pub mod capabilities_software_rasterizer;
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
pub mod utility_brush_reveal;
pub mod utility_camera_framing;
pub mod utility_manifest_ui;
pub mod utility_photoshop_chrome;
pub mod utility_photoshop_geometry;
pub mod utility_photoshop_layers;
pub mod utility_psd_loader;
pub mod utility_scene_planes;
pub mod utility_software_rasterizer;
pub mod utility_texture_registry;

pub use agent_compositor_orchestrator::CompositorOrchestrator;
pub use capabilities_camera_projection::CapabilitiesCameraProjection;
pub use capabilities_canvas_mapping::CapabilitiesCanvasMapping;
pub use capabilities_compositor_frame_composition::CapabilitiesCompositorFrameComposition;
pub use capabilities_compositor_run_planning::CapabilitiesCompositorRunPlanning;
pub use capabilities_compositor_runner::CompositorCapability;
pub use capabilities_compositor_scene_assembly::CapabilitiesCompositorSceneAssembly;
pub use capabilities_design_mockup::CapabilitiesDesignMockup;
pub use capabilities_interaction_ui::CapabilitiesInteractionUI;
pub use capabilities_photoshop_ui::CapabilitiesPhotoshopUI;
pub use capabilities_software_rasterizer::CapabilitiesSoftwareRasterizer;
pub use contract_compositor_aggregate::{CompositorAggregate, CompositorDependencies};
pub use contract_compositor_protocol::{
    ICameraProjectionProtocol, ICanvasMappingProtocol, ICompositorFrameCompositionProtocol,
    ICompositorProtocol, ICompositorRunPlanningProtocol, ICompositorSceneAssemblyProtocol,
    IDesignMockupProtocol, IInteractionUIProtocol, IRasterizerProtocol, ISurfaceDigestProtocol,
    ManifestPlannerVO, NoopSurfaceDigestProtocol,
};
pub use root_compositor_container::{CompositorContainer, build_compositor_orchestrator};
pub use taxonomy_compositor_blend_vo::blend_nonnormal;
pub use taxonomy_compositor_cache_vo::ByteBoundedLru;
pub use taxonomy_compositor_constant::PROGRESS_REPORT_INTERVAL;
pub use taxonomy_compositor_error::{
    CameraProjectionError, CompositorDomainError, CompositorError, FrameCompositionError,
    MockupLayerError, PsdExtractionBudgetError, RunReservationError, SceneAssemblyError,
};
pub use taxonomy_compositor_preparation_vo::{
    CompositorManifestsVO, CompositorRunPathsVO, CompositorTimingVO, SceneLayoutVO,
};
pub use taxonomy_compositor_scene_vo::{
    CameraState, Scale3, SceneFrame, SceneLayer, SceneLayerKind, SceneTransform,
    SurfaceImageResolver, Vector3,
};
pub use taxonomy_compositor_vo::{
    CameraMotion, CameraTimeline, CanvasMapping, CanvasRect, CompositedSceneVO,
    CompositorOperationVO, CompositorRequestVO, CompositorResponseVO, InteractionFrameContext,
    InteractionSpriteVO, LayerName, ProgressCallback, RootLayerRecord, ScreenSpaceTransform,
};
pub use taxonomy_compositor_warp_vo::{
    find_perspective_coeffs, layer_bounding_box, layer_model_matrix, look_at, project_layer_corners,
};
pub use taxonomy_design_mockup_vo::{DesignMockupFrameRequest, LayerImageMap};
pub use utility_brush_reveal::{
    apply_brush_reveal, clip_brush_to_silhouette, manifest_brush_progress, manifest_clip_progress,
};
pub use utility_camera_framing::{world_anchor_for_output_point, world_to_output_point};
pub use utility_psd_loader::{load_psd_root_layers, write_fx_clip_sidecar};
pub use utility_software_rasterizer::render_scene_software;
pub use utility_texture_registry::{peek_texture, peek_texture_shared, store_texture};
