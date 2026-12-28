//! EffectCraft entity constants shared across crates.
//!
//! Cross-crate contract for the EffectCraft CLI's identity and layer naming
//! rules (main composition id, brush-reveal shape-layer name prefix).

/// ID of the main composition (the first composition created by `comp.new`).
pub const MAIN_COMP_ID: u32 = 1;

/// Name prefix of brush-reveal shape layers; the full name is
/// `"{BRUSH_REVEAL_NAME_PREFIX}{layer_id}"` (e.g. `BrushReveal_42`).
pub const BRUSH_REVEAL_NAME_PREFIX: &str = "BrushReveal_";
