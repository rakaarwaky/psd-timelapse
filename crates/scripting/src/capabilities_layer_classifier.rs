//! Layer classification capability for the active Scripting pipeline.

use std::collections::HashMap;
use std::str::FromStr;

use psd_shared::utility_common_layer_name::is_fx_layer;

use crate::contract_scripting_protocol::ILayerClassifierProtocol;
use crate::taxonomy_scripting_constant::{
    DIAGONAL_ANGLE_TOLERANCE, HORIZONTAL_ASPECT_RATIO_THRESHOLD, VERTICAL_ASPECT_RATIO_THRESHOLD,
};
use crate::taxonomy_scripting_error::ScriptingError;
use crate::taxonomy_scripting_vo::{
    LayerClassificationVO, LayerVO, MotionAxis, RevealStyleVO, SourceDirection, ZLayer,
};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Classify one PSD layer to determine its animation type and direction (FR-SCRIPTING-002).
#[derive(Debug, Clone, Copy, Default)]
pub struct CapabilitiesLayerClassifier;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl ILayerClassifierProtocol for CapabilitiesLayerClassifier {
    fn classify_layer(&self, layer: &LayerVO) -> LayerClassificationVO {
        // FX layers are static regardless of z-order; checked before BOTTOM.
        if is_fx_layer(layer.display_name()) {
            return Self::fx_result();
        }
        if layer.z_layer == ZLayer::Bottom {
            return Self::background_result();
        }

        let name = layer.display_name().to_lowercase();
        let width = layer.bounds.width;
        let height = layer.bounds.height;

        if let Some(directional) = Self::classify_directional_side(&name, width, height) {
            return directional;
        }

        if width <= 0.0 || height <= 0.0 {
            return Self::drag_result(&name);
        }

        let aspect_ratio = width / height;
        let angle = layer.bounds.angle_degrees.rem_euclid(180.0);
        let is_diagonal = Self::is_diagonal(angle);
        Self::classify_by_proportion(&name, aspect_ratio, angle, is_diagonal)
    }

    fn resolve_source_direction(
        &self,
        layer: &LayerVO,
        axis: MotionAxis,
        previous: Option<SourceDirection>,
    ) -> SourceDirection {
        let name = layer.display_name().to_lowercase();
        match axis {
            MotionAxis::Horizontal => Self::resolve_horizontal_direction(&name, previous),
            MotionAxis::Vertical => Self::resolve_vertical_direction(&name, previous),
            MotionAxis::Diagonal => {
                if previous == Some(SourceDirection::BottomLeft) {
                    SourceDirection::BottomRight
                } else {
                    SourceDirection::BottomLeft
                }
            }
        }
    }

    fn classify_layers(
        &self,
        layers: &[LayerVO],
    ) -> Result<Vec<LayerClassificationVO>, ScriptingError> {
        let mut last_source: HashMap<MotionAxis, SourceDirection> = HashMap::new();
        let mut results = Vec::with_capacity(layers.len());

        for layer in layers {
            let mut classification = self.classify_layer(layer);
            if classification.reveal_style == RevealStyleVO::None {
                classification.motion.clear();
                classification.source_direction = SourceDirection::Center;
                results.push(classification);
                continue;
            }

            if classification.motion.is_empty() {
                classification.motion = "vertical".to_owned();
            }
            let axis = MotionAxis::from_str(&classification.motion)
                .map_err(ScriptingError::layer_classification)?;
            classification.source_direction =
                self.resolve_source_direction(layer, axis, last_source.get(&axis).copied());
            last_source.insert(axis, classification.source_direction);
            results.push(classification);
        }

        Ok(results)
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl CapabilitiesLayerClassifier {
    /// Create a new `CapabilitiesLayerClassifier`.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }

    fn fx_result() -> LayerClassificationVO {
        LayerClassificationVO {
            category: "FX".to_owned(),
            reveal_style: RevealStyleVO::None,
            reason: "FX layer (always-on, no motion)".to_owned(),
            motion: String::new(),
            source_direction: SourceDirection::Center,
        }
    }

    fn background_result() -> LayerClassificationVO {
        LayerClassificationVO {
            category: "BACKGROUND".to_owned(),
            reveal_style: RevealStyleVO::None,
            reason: "Background layer (lowest z-order)".to_owned(),
            motion: String::new(),
            source_direction: SourceDirection::Center,
        }
    }

    fn classify_directional_side(
        name: &str,
        width: f64,
        height: f64,
    ) -> Option<LayerClassificationVO> {
        let is_right_side = name.contains("right");
        let is_left_side = name.contains("left");
        if !(is_right_side || is_left_side) {
            return None;
        }
        if height > width {
            return Some(LayerClassificationVO {
                category: name.to_owned(),
                reveal_style: RevealStyleVO::Brush,
                reason: "Vertical semantic side artwork".to_owned(),
                motion: "vertical".to_owned(),
                source_direction: SourceDirection::Top,
            });
        }
        let direction = if is_right_side {
            SourceDirection::Right
        } else {
            SourceDirection::Left
        };
        Some(LayerClassificationVO {
            category: name.to_owned(),
            reveal_style: RevealStyleVO::Brush,
            reason: "Horizontal semantic side artwork".to_owned(),
            motion: "horizontal".to_owned(),
            source_direction: direction,
        })
    }

    fn is_diagonal(angle: f64) -> bool {
        let distance_from_cardinal = angle
            .abs()
            .min((angle - 90.0).abs())
            .min((angle - 180.0).abs());
        distance_from_cardinal >= (45.0 - DIAGONAL_ANGLE_TOLERANCE)
    }

    fn classify_by_proportion(
        name: &str,
        aspect_ratio: f64,
        angle: f64,
        is_diagonal: bool,
    ) -> LayerClassificationVO {
        if aspect_ratio >= HORIZONTAL_ASPECT_RATIO_THRESHOLD {
            return Self::horizontal_result(name, angle, is_diagonal);
        }
        if aspect_ratio <= VERTICAL_ASPECT_RATIO_THRESHOLD && !is_diagonal {
            return LayerClassificationVO {
                category: name.to_owned(),
                reveal_style: RevealStyleVO::Brush,
                reason: "Vertical elongated artwork".to_owned(),
                motion: "vertical".to_owned(),
                source_direction: SourceDirection::Top,
            };
        }
        Self::drag_result(name)
    }

    fn horizontal_result(name: &str, angle: f64, is_diagonal: bool) -> LayerClassificationVO {
        if !is_diagonal {
            return LayerClassificationVO {
                category: name.to_owned(),
                reveal_style: RevealStyleVO::Brush,
                reason: "Horizontal elongated artwork".to_owned(),
                motion: "horizontal".to_owned(),
                source_direction: SourceDirection::Left,
            };
        }
        let source = if angle <= 90.0 {
            SourceDirection::BottomLeft
        } else {
            SourceDirection::BottomRight
        };
        LayerClassificationVO {
            category: name.to_owned(),
            reveal_style: RevealStyleVO::Brush,
            reason: "Diagonal elongated artwork".to_owned(),
            motion: "diagonal".to_owned(),
            source_direction: source,
        }
    }

    fn drag_result(name: &str) -> LayerClassificationVO {
        LayerClassificationVO {
            category: name.to_owned(),
            reveal_style: RevealStyleVO::Drag,
            reason: "Standard artwork element".to_owned(),
            motion: "vertical".to_owned(),
            source_direction: if name.contains("center") {
                SourceDirection::Bottom
            } else {
                SourceDirection::Top
            },
        }
    }

    fn resolve_horizontal_direction(
        name: &str,
        previous: Option<SourceDirection>,
    ) -> SourceDirection {
        if name.contains("right") {
            return SourceDirection::Right;
        }
        if name.contains("left") {
            return SourceDirection::Left;
        }
        if previous == Some(SourceDirection::Left) {
            SourceDirection::Right
        } else {
            SourceDirection::Left
        }
    }

    fn resolve_vertical_direction(
        name: &str,
        previous: Option<SourceDirection>,
    ) -> SourceDirection {
        if name.contains("center") || name.contains("bottom") {
            return SourceDirection::Bottom;
        }
        if name.contains("top") {
            return SourceDirection::Top;
        }
        if previous == Some(SourceDirection::Bottom) {
            SourceDirection::Top
        } else {
            SourceDirection::Bottom
        }
    }
}
