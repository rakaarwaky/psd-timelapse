//! L1 Scripting rule member for `psd-timelapse` backed by `craft-psd`.
//!
//! Reads PSD files via `craft-psd`, validates document structure and bounds,
//! classifies top-level layers deterministically into static/brush/drag reveal
//! modes, calculates sequential timeline windows, and writes the JSON
//! `ScriptingManifest` consumed by downstream crates.
//!
//! Includes `root_scripting_container` (matching `modules/scripting/src/root_scripting_container.py`)
//! to satisfy the live `lint-arwaky-cli` AES702 check and provide default wiring
//! alongside `ScriptingCapability::new(...)` and `ScriptingOrchestrator::new(...)`.

#![forbid(unsafe_code)]

pub mod agent_scripting_orchestrator;
pub mod capabilities_layer_classifier;
pub mod capabilities_manifest_writer;
pub mod capabilities_psd_adapter;
pub mod capabilities_scripting_runner;
pub mod capabilities_timeline_calculator;
pub mod contract_scripting_aggregate;
pub mod contract_scripting_protocol;
pub mod root_scripting_container;
pub mod taxonomy_scripting_constant;
pub mod taxonomy_scripting_entity;
pub mod taxonomy_scripting_error;
pub mod taxonomy_scripting_request;
pub mod taxonomy_scripting_response;
pub mod taxonomy_scripting_vo;
pub mod utility_scripting_geometry;

pub use agent_scripting_orchestrator::ScriptingOrchestrator;
pub use capabilities_layer_classifier::CapabilitiesLayerClassifier;
pub use capabilities_manifest_writer::{CapabilitiesManifestWriter, slugify_layer_id};
pub use capabilities_psd_adapter::CapabilitiesPsdAdapter;
pub use capabilities_scripting_runner::ScriptingCapability;
pub use capabilities_timeline_calculator::CapabilitiesTimelineCalculator;
pub use contract_scripting_aggregate::ScriptingAggregate;
pub use contract_scripting_protocol::{
    ILayerClassifierProtocol, IManifestWriterProtocol, IPsdInputProtocol, IScriptingProtocol,
    ITimelineCalculatorProtocol,
};
pub use psd_shared::taxonomy_common_vo::sanitize_name;
pub use root_scripting_container::{ScriptingContainer, build_scripting_orchestrator};
pub use taxonomy_scripting_constant::{
    BRUSH_DURATION, CLIP_MASK_DURATION_SECONDS, DEFAULT_FPS, DIAGONAL_ANGLE_TOLERANCE,
    DRAG_DURATION, HOLD_AFTER_REVEAL_SECONDS, HORIZONTAL_ASPECT_RATIO_THRESHOLD, INTRO_DURATION,
    INTRO_ZOOM_DURATION, MAX_LAYER_RASTER_PIXELS, OUTRO_DURATION, PSD_OBJECT_CACHE_MAX_SIZE,
    TIMELINE_SPEED_FACTOR, VERTICAL_ASPECT_RATIO_THRESHOLD,
};
pub use taxonomy_scripting_entity::TimelineEntity;
pub use taxonomy_scripting_error::ScriptingError;
pub use taxonomy_scripting_request::{ScriptingOperationVO, ScriptingRequestVO};
pub use taxonomy_scripting_response::ScriptingResponseVO;
pub use taxonomy_scripting_vo::{
    CanvasVO, LayerClassificationVO, LayerId, LayerManifest, LayerVO, ManifestContextVO,
    MotionAxis, PsdInfoVO, RevealStyleVO, ScriptingManifest, SourceDirection,
    StageProgressCallback, TimelineAction, TimelineConfigVO, ZLayer,
};
pub use utility_scripting_geometry::{
    exceeds_raster_budget, extract_bbox, oriented_extent_from_alpha, tight_content_bbox_from_alpha,
};
