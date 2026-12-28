//! EffectCraft entity names shared across crates.
//!
//! Cross-crate contract for the EffectCraft CLI's identity and layer naming
//! rules (main composition id, brush-reveal shape-layer names).

/// ID of the main composition (the first composition created by `comp.new`).
pub const MAIN_COMP_ID: u32 = 1;

/// Shape-layer name for brush reveals on `layer_id`.
///
/// Brush-reveal layers are named `BrushReveal_{layer_id}`.
#[must_use]
pub fn brush_reveal_shape_name(layer_id: &str) -> String {
    format!("BrushReveal_{layer_id}")
}
