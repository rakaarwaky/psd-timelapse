//! L3 Compositor feature member for `psd-timelapse`.
//!
//! Exposes the EffectCraft capability seam for the System job pipeline: create
//! an `.ecproj` composition, import PSD layers, apply timeline/keyframe/camera
//! edits, and hand the saved project to the renderer. Capabilities drive
//! `effectcraft-cli` (v0.27.0, pinned in `scripts/ci.sh`) over the configured
//! transport.

#![forbid(unsafe_code)]

pub mod agent_compositor_orchestrator;
pub mod capabilities_compositor_camera;
pub mod capabilities_compositor_effectcraft_brush_apply;
pub mod capabilities_compositor_effectcraft_drag_apply;
pub mod capabilities_compositor_effectcraft_mcp_transport;
pub mod capabilities_compositor_effectcraft_session;
pub mod capabilities_compositor_mask_reveal;
pub mod capabilities_compositor_runner;
pub mod capabilities_compositor_session_drive;
pub mod contract_compositor_aggregate;
pub mod contract_compositor_protocol;
pub mod root_compositor_container;
pub mod taxonomy_compositor_constant;
pub mod taxonomy_compositor_error;
pub mod taxonomy_compositor_request;
pub mod taxonomy_compositor_response;
pub mod taxonomy_compositor_vo;
pub mod utility_effectcraft_assets;
#[cfg(any(test, feature = "fake"))]
mod utility_effectcraft_fake;
pub mod utility_effectcraft_mask_reveal;
pub mod utility_effectcraft_motion_blur;
pub mod utility_effectcraft_params;
pub mod utility_effectcraft_runner;
pub mod utility_effectcraft_spawn;
pub mod utility_effectcraft_three_d_camera;
pub mod utility_effectcraft_transport;

pub use agent_compositor_orchestrator::CompositorOrchestrator;
pub use capabilities_compositor_effectcraft_session::EffectcraftSession;
pub use capabilities_compositor_runner::CompositorCapability;
pub use contract_compositor_aggregate::{CompositorAggregate, CompositorDependencies};
pub use contract_compositor_protocol::{
    ICompositorEffectcraftCameraProtocol, ICompositorEffectcraftMaskRevealProtocol,
    ICompositorEffectcraftSessionDriveProtocol, ICompositorEffectcraftSessionProtocol,
    ICompositorProtocol,
};
pub use utility_effectcraft_transport::build_mcp_request_line;

pub use root_compositor_container::CompositorContainer;
pub use taxonomy_compositor_constant::PROGRESS_REPORT_INTERVAL;
pub use taxonomy_compositor_error::{
    CompositorDomainError, CompositorError, RunReservationError, SceneAssemblyError,
};
pub use taxonomy_compositor_request::{
    CompositorOperationVO, CompositorRequestVO, ProgressCallback,
};
pub use taxonomy_compositor_response::CompositorResponseVO;
pub use taxonomy_compositor_vo::ScreenSpaceTransform;
pub use taxonomy_compositor_vo::{CameraTimeline, CanvasRect, CompositedSceneVO};
pub use taxonomy_compositor_vo::{EffectcraftKeyframes, ManifestPaths};
