//! Value objects describing Design Mockup frame rendering requests.
//!
//! Mirrors `modules/compositor/src/taxonomy_design_mockup_vo.py`.

use std::path::{Path, PathBuf};

/// Axis-aligned rectangle `(left, top, right, bottom)`.
pub type FloatRect = (f32, f32, f32, f32);

/// Return the extracted-file path for one layer id inside `texture_dir`.
///
/// The naming rule the scene assembly uses for per-frame plane textures; kept
/// here so `design_mockup` and `scene_assembly` share one source of truth.
#[must_use]
pub fn texture_path_for(texture_dir: &Path, layer_id: &str) -> PathBuf {
    texture_dir.join(format!("{layer_id}.png"))
}
