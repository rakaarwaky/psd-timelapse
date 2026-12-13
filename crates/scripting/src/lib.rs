//! L1 Scripting rule member for `psd-timelapse` backed by `craft-psd`.
//!
//! Reads PSD files via `craft-psd`, validates document structure and bounds,
//! classifies top-level layers deterministically into static/brush/drag reveal
//! modes, calculates sequential timeline windows, and writes the JSON
//! `ScriptingManifest` consumed by downstream crates.
//!
//! As an L1 rule member (Group 7 / AES702), this crate intentionally omits a
//! `root_scripting_container.rs`: L2/L3 composition roots wire
//! `ScriptingCapability::new(...)` and `ScriptingOrchestrator::new(...)`.

#![forbid(unsafe_code)]

pub mod agent_scripting_orchestrator;
pub mod capabilities_craft_psd_adapter;
pub mod capabilities_layer_classifier;
pub mod capabilities_scripting_manifest_writer;
pub mod capabilities_scripting_runner;
pub mod capabilities_timeline_calculator;
pub mod contract_scripting_aggregate;
pub mod contract_scripting_protocol;
pub mod taxonomy_manifest_vo;
pub mod taxonomy_scripting_constant;
pub mod taxonomy_scripting_entity;
pub mod taxonomy_scripting_error;
pub mod taxonomy_scripting_vo;
pub mod utility_scripting_classification;
pub mod utility_scripting_geometry;

pub use agent_scripting_orchestrator::ScriptingOrchestrator;
pub use capabilities_craft_psd_adapter::CapabilitiesCraftPsdAdapter;
pub use capabilities_layer_classifier::CapabilitiesLayerClassifier;
pub use capabilities_scripting_manifest_writer::{
    CapabilitiesScriptingManifestWriter, slugify_layer_id,
};
pub use capabilities_scripting_runner::ScriptingCapability;
pub use capabilities_timeline_calculator::CapabilitiesTimelineCalculator;
pub use contract_scripting_aggregate::ScriptingAggregate;
pub use contract_scripting_protocol::{
    ILayerClassifierProtocol, IManifestWriterProtocol, IPsdInputProtocol, IScriptingProtocol,
    ITimelineCalculatorProtocol,
};
pub use taxonomy_manifest_vo::{LayerManifest, ScriptingManifest};
pub use taxonomy_scripting_constant::{
    BRUSH_DURATION, CLIP_MASK_DURATION_SECONDS, DEFAULT_FPS, DIAGONAL_ANGLE_TOLERANCE,
    DRAG_DURATION, HOLD_AFTER_REVEAL_SECONDS, HORIZONTAL_ASPECT_RATIO_THRESHOLD, INTRO_DURATION,
    INTRO_ZOOM_DURATION, MAX_LAYER_RASTER_PIXELS, OUTRO_DURATION, PSD_OBJECT_CACHE_MAX_SIZE,
    VERTICAL_ASPECT_RATIO_THRESHOLD,
};
pub use taxonomy_scripting_entity::TimelineEntity;
pub use taxonomy_scripting_error::ScriptingError;
pub use taxonomy_scripting_vo::{
    ClassificationResult, LayerClassificationVO, LayerId, LayerVO, ManifestContextVO, MotionAxis,
    PsdInfoVO, PsdLayerDataVO, RevealStyleVO, ScriptingOperationVO, ScriptingRequestVO,
    ScriptingResponseVO, StageProgressCallback, TimelineAction, TimelineActionsVO,
    TimelineConfigVO, TimelineIdVO, ZLayer,
};
pub use utility_scripting_classification::{any_animated, count_animated};
pub use utility_scripting_geometry::{
    exceeds_raster_budget, extract_bbox, oriented_extent_from_alpha, sanitize_name,
    tight_content_bbox_from_alpha,
};
