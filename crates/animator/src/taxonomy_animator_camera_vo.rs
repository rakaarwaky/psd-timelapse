//! Camera value objects owned by the Animator crate.
//!
//! Four core structs:
//! - [`CameraTransformKeyframe`] — one keyframe carrying the camera
//!   position (X/Y/Z) plus the framing values used internally to build
//!   the position curve.
//! - [`CameraPhase`] — a named timeline span (start/end frame + keyframes).
//! - [`CameraTimeline`] — the full camera timeline composed of 5 phases.
//! - [`CameraFramingConfig`] — scene geometry used to compute the position
//!   curve (lives in `taxonomy_animator_canvas_vo`).
//!
//! The camera manifest is simplified: each `camera_keyframes` entry carries
//! only `frame`, `camera_timeline`, and `position` (x/y/z). In EffectCraft
//! the camera is parented (linked) to a 3D null object, and only the null's
//! position is animated via `prop.addKey` on `transform/position` — no
//! zoom, point of interest, or orientation.
//!
//! There is no separate "camera state" type: `compute_frame_camera_state`
//! returns a `CameraTransformKeyframe` directly. World-space anchoring
//! helpers that depended on the removed intermediate type
//! (`world_anchor_for_output_point`, `plane_scale_for_full_frame`,
//! `world_to_output_point`) had zero callers in the pipeline and were
//! deleted.

use psd_shared::{Vector3, as_float};
use serde::{Deserialize, Serialize};
use serde_json::Value;

/// Identifies one of the five camera timeline phase slots.
///
/// The slot order matches `CameraTimeline` field declaration order:
/// 0=intro, 1=motion_track_start, 2=motion_track_end, 3=transition, 4=outro.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum CameraPhaseKind {
    /// Scene intro before any layer motion.
    Intro,
    /// Layer motion track start.
    MotionTrackStart,
    /// Layer motion track end.
    MotionTrackEnd,
    /// Cross-layer transition.
    Transition,
    /// Scene outro after all layers finish.
    Outro,
}

impl CameraPhaseKind {
    /// The static name used as the `phase` value in camera keyframe entries.
    #[must_use]
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::Intro => "camera_intro",
            Self::MotionTrackStart => "camera_motion_track_start",
            Self::MotionTrackEnd => "camera_motion_track_end",
            Self::Transition => "camera_transition",
            Self::Outro => "camera_outro",
        }
    }

    /// Zero-width placeholder phase used when a slot has no range.
    #[must_use]
    pub const fn intro_default() -> Self {
        Self::Intro
    }

    /// The raw slot index (0=intro … 4=outro).
    #[must_use]
    pub const fn slot_index(self) -> usize {
        match self {
            Self::Intro => 0,
            Self::MotionTrackStart => 1,
            Self::MotionTrackEnd => 2,
            Self::Transition => 3,
            Self::Outro => 4,
        }
    }
}

// ── CameraTransformKeyframe ─────────────────────────────────────────────────

/// One camera keyframe carrying exactly four EffectCraft camera properties.
///
/// - `camera_position` — where the camera stands (X/Y/Z, scene pixels).
///   The only property that physically moves the camera and therefore
///   changes parallax. Z = dolly (forward/backward).
/// - `camera_pointofinterest` — the point the camera keeps looking at
///   (X/Y/Z). Moving it equals pan/tilt without moving the camera body.
///   Two-node cameras only.
/// - `camera_orientation` — base rotation pose in degrees (X/Y/Z).
///   One-node cameras use this as primary view direction; two-node
///   cameras use it as an offset above the auto look-at.
///   Euler angles in degrees; z = roll.
/// - `camera_zoom` — focal distance in pixels (lens FOV scale).
///   Multiplier over the 50mm baseline zoom (1500.0 on a 1080-px comp
///   width); not a position or angle. Changes magnification and
///   perspective compression, not camera location.
#[derive(Debug, Clone, Copy, Default, PartialEq, PartialOrd, Serialize, Deserialize)]
pub struct CameraTransformKeyframe {
    /// Frame index this pose applies to.
    pub frame_index: usize,
    /// Where the camera stands in world space (X/Y/Z).
    pub camera_position: Vector3,
    /// Point the camera looks at (X/Y/Z).
    pub camera_pointofinterest: Vector3,
    /// Base rotation pose in degrees (X/Y/Z).
    pub camera_orientation: Vector3,
    /// Focal distance / zoom scale.
    pub camera_zoom: f32,
}

impl CameraTransformKeyframe {
    /// Construct a keyframe, validating invariants.
    pub fn new(
        frame_index: usize,
        camera_position: Vector3,
        camera_pointofinterest: Vector3,
        camera_orientation: Vector3,
        camera_zoom: f32,
    ) -> Result<Self, String> {
        let all_finite = [
            camera_position.x,
            camera_position.y,
            camera_position.z,
            camera_pointofinterest.x,
            camera_pointofinterest.y,
            camera_pointofinterest.z,
            camera_orientation.x,
            camera_orientation.y,
            camera_orientation.z,
            camera_zoom,
        ]
        .iter()
        .all(|v| v.is_finite());
        if !all_finite {
            return Err("Camera keyframe values must be finite".to_owned());
        }
        if camera_zoom <= 0.0 {
            return Err("Camera keyframe zoom must be positive".to_owned());
        }
        Ok(Self {
            frame_index,
            camera_position,
            camera_pointofinterest,
            camera_orientation,
            camera_zoom,
        })
    }

    /// Linearly interpolate between two keyframes at the given frame index.
    #[must_use]
    pub fn lerp_between(start: &Self, end: &Self, frame_index: usize) -> Self {
        let span = (end.frame_index - start.frame_index) as f32;
        let fraction = if span <= 0.0 {
            0.0
        } else {
            ((frame_index - start.frame_index) as f32 / span).clamp(0.0, 1.0)
        };
        Self {
            frame_index,
            camera_position: start.camera_position.lerp(&end.camera_position, fraction),
            camera_pointofinterest: start
                .camera_pointofinterest
                .lerp(&end.camera_pointofinterest, fraction),
            camera_orientation: start
                .camera_orientation
                .lerp(&end.camera_orientation, fraction),
            camera_zoom: start.camera_zoom + (end.camera_zoom - start.camera_zoom) * fraction,
        }
    }
}

// ── CameraPhase ─────────────────────────────────────────────────────────────

/// A named camera timeline phase: a frame span with keyframes.
///
/// Each phase corresponds to a distinct camera behaviour in the rendered
/// video. The `keyframes` are sparse (one per target point, not per frame)
/// and carry exactly the four camera properties.
#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
pub struct CameraPhase {
    /// First frame of this phase.
    pub start_frame: usize,
    /// Last frame of this phase (inclusive).
    pub end_frame: usize,
    /// Sparse keyframes for this phase (one per target movement point).
    pub keyframes: Vec<CameraTransformKeyframe>,
}

impl CameraPhase {
    /// Construct an empty phase.
    pub fn empty() -> Self {
        Self::default()
    }

    /// Return `true` when the phase carries no keyframes.
    pub fn is_empty(&self) -> bool {
        self.keyframes.is_empty()
    }
}

// ── CameraTimeline ───────────────────────────────────────────────────────────

/// The full camera timeline composed of five named phases.
///
/// Phase order in the video:
/// 1. `camera_intro`       — static full-frame hold, then zoom into target 1.
/// 2. `camera_motion_track_start` — camera starts tracking / following target 1.
/// 3. `camera_motion_track_end`   — camera ends tracking target 1.
/// 4. `camera_transition`  — camera hands off to the next motion track target.
/// 5. `camera_outro`       — camera pulls back / zooms out after all targets.
#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
pub struct CameraTimeline {
    /// Phase where the camera holds the full frame and zooms into the first
    /// target layer.
    pub camera_intro: CameraPhase,
    /// Phase where the camera starts tracking the current target.
    pub camera_motion_track_start: CameraPhase,
    /// Phase where the camera ends tracking the current target.
    pub camera_motion_track_end: CameraPhase,
    /// Phase where the camera changes its motion track target (hand-off between
    /// targets).
    pub camera_transition: CameraPhase,
    /// Phase where the camera has finished motion tracking all targets and starts
    /// zooming out.
    pub camera_outro: CameraPhase,
    /// Internal per-layer animated ranges used by the projection utilities
    /// to blend camera targets across layer transitions.
    #[serde(skip)]
    pub animated: Vec<(usize, usize, usize)>,
    /// End frame of the last animated layer; `None` when no layer animates.
    #[serde(skip)]
    pub final_end_frame: Option<usize>,
    /// Visible range of the last animated layer.
    #[serde(skip)]
    pub final_layer_range: Option<(usize, usize)>,
}

impl CameraTimeline {
    /// Construct an empty timeline.
    pub fn empty() -> Self {
        Self::default()
    }

    /// Return all keyframes across every phase, sorted by frame index.
    ///
    /// This is the flattened list written to `camera-manifest.json`.
    #[must_use]
    pub fn all_keyframes(&self) -> Vec<CameraTransformKeyframe> {
        let mut all: Vec<CameraTransformKeyframe> = Vec::new();
        all.extend_from_slice(&self.camera_intro.keyframes);
        all.extend_from_slice(&self.camera_motion_track_start.keyframes);
        all.extend_from_slice(&self.camera_motion_track_end.keyframes);
        all.extend_from_slice(&self.camera_transition.keyframes);
        all.extend_from_slice(&self.camera_outro.keyframes);
        all.sort_by_key(|k| k.frame_index);
        all
    }

    /// Classify a frame index into one of the five phase slots and return
    /// the corresponding [`CameraPhaseKind`].
    ///
    /// Rules:
    /// 1. Find every phase whose `[start_frame, end_frame]` contains the
    ///    frame.
    /// 2. Among those, the phase with the **widest range**
    ///    (`end_frame - start_frame`) wins — the dominant span owns
    ///    the frame. Ties broken by phase order (earlier slot wins).
    /// 3. When no phase range contains the frame, fall back to the nearest
    ///    phase by distance to its range; ties broken by phase order.
    #[must_use]
    pub fn classify_frame_to_phase(&self, frame_index: usize) -> CameraPhaseKind {
        let phases = [
            &self.camera_intro,
            &self.camera_motion_track_start,
            &self.camera_motion_track_end,
            &self.camera_transition,
            &self.camera_outro,
        ];
        let kind_for = |i: usize| -> CameraPhaseKind {
            match i {
                0 => CameraPhaseKind::Intro,
                1 => CameraPhaseKind::MotionTrackStart,
                2 => CameraPhaseKind::MotionTrackEnd,
                3 => CameraPhaseKind::Transition,
                _ => CameraPhaseKind::Outro,
            }
        };
        // Pass 1: phases whose range contains the frame; pick the
        // widest (largest width), tie → earlier phase order.
        let mut best: Option<(usize, usize)> = None; // (width, phase_idx)
        for (i, phase) in phases.iter().enumerate() {
            if phase.start_frame <= frame_index && frame_index <= phase.end_frame {
                let width = phase.end_frame.saturating_sub(phase.start_frame);
                match best {
                    Some((w, _)) if width > w => best = Some((width, i)),
                    None => best = Some((width, i)),
                    _ => {}
                }
            }
        }
        if let Some((_, idx)) = best {
            return kind_for(idx);
        }
        // Pass 2: no phase contains the frame; pick the nearest by distance.
        let mut nearest: Option<(usize, usize)> = None; // (dist, phase_idx)
        for (i, phase) in phases.iter().enumerate() {
            let dist = usize::abs_diff(phase.start_frame, frame_index)
                .min(usize::abs_diff(phase.end_frame, frame_index));
            match nearest {
                Some((d, _)) if dist < d => nearest = Some((dist, i)),
                None => nearest = Some((dist, i)),
                _ => {}
            }
        }
        nearest
            .map(|(_, i)| kind_for(i))
            .unwrap_or_else(CameraPhaseKind::intro_default)
    }

    /// Classify a frame index into one of the five phase slots and return
    /// the corresponding phase slot index (0=intro, 1=motion_track_start,
    /// 2=motion_track_end, 3=transition, 4=outro).
    ///
    /// Retained for callers that need the raw slot index; prefer
    /// [`Self::classify_frame_to_phase`] for the typed result.
    #[must_use]
    pub fn classify_frame_to_phase_index(&self, frame_index: usize) -> usize {
        match self.classify_frame_to_phase(frame_index) {
            CameraPhaseKind::Intro => 0,
            CameraPhaseKind::MotionTrackStart => 1,
            CameraPhaseKind::MotionTrackEnd => 2,
            CameraPhaseKind::Transition => 3,
            CameraPhaseKind::Outro => 4,
        }
    }

    /// Populate the five phase slots' `keyframes` from a flat, sorted keyframe
    /// list. Each keyframe is assigned to exactly one phase via
    /// [`Self::classify_frame_to_phase`]. Phases that no keyframe maps to
    /// stay empty.
    ///
    /// The flat list **must** be sorted by `frame_index` (ascending) for
    /// deterministic per-phase ordering.
    pub fn populate_phases(&mut self, keyframes: &[CameraTransformKeyframe]) {
        self.camera_intro.keyframes.clear();
        self.camera_motion_track_start.keyframes.clear();
        self.camera_motion_track_end.keyframes.clear();
        self.camera_transition.keyframes.clear();
        self.camera_outro.keyframes.clear();
        for kf in keyframes {
            let phase = self.classify_frame_to_phase(kf.frame_index).slot_index();
            match phase {
                0 => self.camera_intro.keyframes.push(*kf),
                1 => self.camera_motion_track_start.keyframes.push(*kf),
                2 => self.camera_motion_track_end.keyframes.push(*kf),
                3 => self.camera_transition.keyframes.push(*kf),
                _ => self.camera_outro.keyframes.push(*kf),
            }
        }
    }

    /// Parse animation types and visible ranges once for a whole scene,
    /// populating the five phase slots and the internal `animated` ranges.
    #[must_use]
    pub fn from_manifest_layers(manifest_layers: &[Value]) -> Self {
        let animated: Vec<(usize, usize, usize)> = manifest_layers
            .iter()
            .enumerate()
            .filter_map(|(idx, layer)| {
                let animation_type = layer
                    .get("animation_type")
                    .and_then(Value::as_str)
                    .unwrap_or("none")
                    .to_lowercase();
                if animation_type == "none" {
                    return None;
                }
                let range = layer
                    .get("visible_range")
                    .cloned()
                    .unwrap_or(serde_json::json!([0, 999999]));
                let mut pair = (0usize, 999999usize);
                if let Some(arr) = range.as_array()
                    && arr.len() == 2
                {
                    pair = (
                        as_float(arr.first(), 0.0) as usize,
                        as_float(arr.get(1), 999999.0) as usize,
                    );
                }
                Some((idx, pair.0, pair.1))
            })
            .collect();

        let first_start = animated.first().map_or(0, |(_, start, _)| *start);
        let last_end = animated.iter().map(|(_, _, end)| *end).max().unwrap_or(0);
        let final_layer_range = animated.last().map(|(_, start, end)| (*start, *end));
        let final_end_frame = final_layer_range.map(|(_, end)| end);

        Self {
            camera_intro: CameraPhase {
                start_frame: 0,
                end_frame: first_start.saturating_add(1),
                keyframes: Vec::new(),
            },
            camera_motion_track_start: CameraPhase {
                start_frame: first_start,
                end_frame: last_end.saturating_sub(1).max(first_start),
                keyframes: Vec::new(),
            },
            camera_motion_track_end: CameraPhase {
                start_frame: last_end.saturating_sub(1).max(last_end),
                end_frame: last_end,
                keyframes: Vec::new(),
            },
            camera_transition: CameraPhase::default(),
            camera_outro: CameraPhase {
                start_frame: last_end,
                end_frame: last_end,
                keyframes: Vec::new(),
            },
            animated,
            final_end_frame,
            final_layer_range,
        }
    }
}
