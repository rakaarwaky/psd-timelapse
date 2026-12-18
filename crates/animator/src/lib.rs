//! L2 Animator feature member for `psd-timelapse`.
//!
//! Converts `ScriptingManifest` timelines into deterministic keyframe sequences
//! (brush reveal paths, settled drag arcs, lead-in frames, and optional
//! background-fade envelopes) and serializes `AnimatorManifestVO` JSON files
//! for downstream Compositor consumption.
//!
//! Exposes `silk_ease`, `natural_arc`, and `cubic_bezier_axis` as top-level
//! `pub fn`s so `compositor` and `debug` capabilities can import them directly
//! (AES201 #8 capability→utility cross-crate). Includes `root_animator_container`
//! (AES702) wiring `AnimatorOrchestrator` + `AnimatorCapability` + `BrushPathAnimator`
//! + `DragPathAnimator` + `ManifestWriter`.

#![forbid(unsafe_code)]

pub mod agent_animator_orchestrator;
pub mod capabilities_animator_camera_projection;
pub mod capabilities_animator_runner;
pub mod capabilities_brush_path;
pub mod capabilities_drag_path;
pub mod capabilities_manifest_writer;
pub mod capabilities_manifest_writer_write;
pub mod contract_animator_aggregate;
pub mod contract_animator_protocol;
pub mod root_animator_container;
pub mod taxonomy_animator_camera_vo;
pub mod taxonomy_animator_canvas_vo;
pub mod taxonomy_animator_constant;
pub mod taxonomy_animator_error;
pub mod taxonomy_animator_request;
pub mod taxonomy_animator_response;
pub mod taxonomy_animator_vo;
pub mod utility_animator_bg_fade;
pub mod utility_animator_camera_projection;
pub mod utility_animator_clip_warning;
pub mod utility_animator_lead_in;
pub mod utility_animator_silk_easing;
pub mod utility_animator_timeline;
pub mod utility_manifest_writer_shared;
pub mod utility_motion_quality;

pub use agent_animator_orchestrator::AnimatorOrchestrator;
pub use capabilities_animator_camera_projection::CapabilitiesCameraProjection;
pub use capabilities_animator_runner::AnimatorCapability;
pub use capabilities_brush_path::BrushPathAnimator;
pub use capabilities_drag_path::DragPathAnimator;
pub use capabilities_manifest_writer::ManifestWriter;
pub use capabilities_manifest_writer_write::ManifestWriterWrite;
pub use contract_animator_aggregate::AnimatorAggregate;
pub use contract_animator_protocol::{
    IAnimateBrushProtocol, IAnimatorProtocol, ICameraProjectionProtocol,
    IDragPathGeneratorProtocol, IManifestWriterProtocol, IManifestWriterWriteProtocol,
};
pub use root_animator_container::{AnimatorContainer, build_animator_orchestrator};
pub use taxonomy_animator_camera_vo::{
    CameraKeyframe, CameraMotion, CameraState, CameraTimeline, CameraTransformKeyframe,
    DEFAULT_PLANE_CENTER,
};
pub use taxonomy_animator_canvas_vo::{CameraFramingConfig, ScreenSpaceTransform};
pub use taxonomy_animator_constant::{
    ANIMATION_TYPE_BRUSH, ANIMATION_TYPE_DRAG, ANIMATION_TYPE_NONE, BG_FADE_ENABLED,
    BG_FADE_OPACITY, BG_FADE_SPAN, BRUSH_SIZE_BASE, BRUSH_SIZE_PROGRESS_SCALE,
    BRUSH_SIZE_PULSE_RATIO, BRUSH_WOBBLE_RATIO, CAMERA_FOLLOW_THROUGH_FRAMES, CAMERA_ZOOM_MAX,
    CAMERA_ZOOM_MIN, CANONICAL_ANIMATOR_HEIGHT, CANONICAL_ANIMATOR_WIDTH, CANVAS_CENTER_X,
    CANVAS_CENTER_Y, DEFAULT_CAMERA_DISTANCE, DEFAULT_FOCAL_LENGTH, DOCUMENT_SAFE_INSET_PX,
    DRAG_ARC_DISTANCE_RATIO, DRAG_MIN_SANITIZED_DIMENSION, DRAG_OFFSCREEN_MIN_DISTANCE,
    DRAG_OFFSCREEN_SCALE_FACTOR, DRAG_OVERSHOOT_RATIO, DRAG_SETTLE_PORTION, LEADIN_FRAME_OPACITY,
    MIN_REVEAL_FRAME_SPAN, OPACITY_FULL, OUTPUT_SIZE_ERROR, OUTRO_CAMERA_DRIFT_MAX,
    OUTRO_CAMERA_LEAD_FRAMES, OUTRO_CAMERA_RESIDUAL_ZOOM, OUTRO_CAMERA_SETTLE_FRAMES, PATH_MARGIN,
    SAFE_ZONE_FIT_FACTOR, SENSOR_HEIGHT_MM,
};
pub use taxonomy_animator_error::{
    AnimatorDomainError, AnimatorError, AnimatorManifestError, BrushPathError, DragPathError,
    KeyframeInterpolationError, TrajectoryGenerationError,
};
pub use taxonomy_animator_request::{AnimatorOperationVO, AnimatorRequestVO};
pub use taxonomy_animator_response::AnimatorResponseVO;
pub use taxonomy_animator_vo::{
    AnimatorLayerManifestVO, AnimatorManifestVO, BrushKeyframeVO, DragKeyframeVO, FrameNumber,
    FrameRangeVO, MotionKeyframeVO, SourceDirectionVO,
};
pub use utility_animator_bg_fade::generate_bg_fade_keyframes;
pub use utility_animator_camera_projection::{
    camera_target_for_layer, compute_frame_camera_state, manifest_motion_keyframe,
    plane_scale_for_full_frame, world_anchor_for_output_point, world_to_output_point,
};
pub use utility_animator_clip_warning::{
    clip_clamp_has_warned, reset_clip_clamp_warning, warn_clip_clamped,
};
pub use utility_animator_lead_in::{
    build_lead_in_brush_keyframe, build_lead_in_drag_keyframe, build_lead_in_motion_keyframe,
};
pub use utility_animator_silk_easing::{
    SILK_EASE_BISECTION_ITERATIONS, SILK_EASE_HIGH_CONTROL, SILK_EASE_LOW_CONTROL,
    SILK_EASE_RETURN_HIGH_CONTROL, SILK_EASE_RETURN_LOW_CONTROL, cubic_bezier_axis, natural_arc,
    silk_ease,
};
pub use utility_animator_timeline::compute_reveal_frame_range;
pub use utility_motion_quality::motion_quality_issues;
