//! L2 Visual-Debug feature member for `psd-timelapse`.
//!
//! Renders diagnostic mockup frames with safe-area overlays, horizontal
//! contact sheets, isolated cursor/brush overlay frames, and 2.5D scene
//! geometry inspection reports. Reaches the CPU `IRasterizerProtocol`
//! implementation through `psd-compositor`'s `CompositorContainer` (§5 step 2)
//! and carries zero `psd-render` dependency.

#![forbid(unsafe_code)]

pub mod agent_debug_orchestrator;
pub mod capabilities_debug_composition;
pub mod capabilities_debug_inspection;
pub mod contract_debug_aggregate;
pub mod contract_debug_protocol;
pub mod root_debug_container;
pub mod taxonomy_debug_error;
pub mod taxonomy_debug_vo;
pub mod utility_debug_visualizer;

pub use agent_debug_orchestrator::DebugOrchestrator;
pub use capabilities_debug_composition::{DebugAggregateImpl, DebugAssetBundle};
pub use capabilities_debug_inspection::CapabilitiesDebugInspection;
pub use contract_debug_aggregate::DebugAggregate;
pub use contract_debug_protocol::IDebugInspectionProtocol;
pub use root_debug_container::{DebugContainer, build_debug_orchestrator};
pub use taxonomy_debug_error::DebugDomainError;
pub use taxonomy_debug_vo::{
    DEBUG_OUTPUT_SIZE, DebugCursorFrameRequestVO, DebugFrameRequestVO, DebugOperationVO,
    DebugOriginVO, DebugRect, DebugRectReportVO, DebugRequestVO, DebugResponseVO,
    DebugSceneReportVO, DebugSizeVO, DebugSubdirVO, SafeAreaRegionsVO,
};
pub use utility_debug_visualizer::{
    checkerboard, draw_safe_area_grid, infer_scene_bounds, render_debug_contact_sheet,
};
