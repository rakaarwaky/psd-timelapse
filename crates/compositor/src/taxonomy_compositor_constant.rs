//! Domain constants for the Compositor feature.
//!
//! Mirrors `modules/compositor/src/taxonomy_compositor_constant.py`. Note that
//! `PROGRESS_REPORT_INTERVAL` lives here (not in `render`) per §5 step 4 — it
//! was re-homed from `modules/renderer/src/taxonomy_renderer_constant.py:10`.

/// Normalization factor applied to every brush-overlay scale keyframe
/// (`transform/scale` percentages of the imported `brush.png` footage item).
///
/// Master asset size of `brush.png` in pixels. The ring's visible content is
/// ≈ 88 % of this (content bbox 1760×1760 inside a 2000×2000 canvas), so a
/// footage width larger than the layer's cross-axis leaves room for the
/// transparent padding and the ring's stroke.
pub const BRUSH_ASSET_SIZE_PX: f64 = 2000.0;
/// Offset the capsule center by 32% of its diameter behind the brush center.
/// Its visible front then fits inside the inner rim of the brush ring.
pub const BRUSH_REVEAL_CAP_LAG_RATIO: f64 = 0.32;
/// Frame-interval between progress reports while streaming.
/// Re-homed from `render` per §5 step 4 (`PROGRESS_REPORT_INTERVAL = 10`).
pub const PROGRESS_REPORT_INTERVAL: usize = 10;
/// Filename of the EffectCraft project written into a render work dir.
///
/// Single source of truth for every writer and reader of the prepared scene
/// (compositor runner, job render, CLI debug render).
pub const ECPROJ_FILE_NAME: &str = "psd-timelapse.ecproj";
/// EffectCraft composition width (px) — canonical 1080 px comp.
pub const COMP_WIDTH_PX: u32 = psd_shared::taxonomy_common_constant::DEFAULT_WIDTH;
/// EffectCraft composition height (px) — canonical 1920 px comp.
pub const COMP_HEIGHT_PX: u32 = psd_shared::taxonomy_common_constant::DEFAULT_HEIGHT;
/// EffectCraft composition center x (px) — `COMP_WIDTH_PX / 2`.
pub const COMP_CENTER_X: f64 = COMP_WIDTH_PX as f64 / 2.0;
/// EffectCraft composition center y (px) — `COMP_HEIGHT_PX / 2`.
pub const COMP_CENTER_Y: f64 = COMP_HEIGHT_PX as f64 / 2.0;
/// EffectCraft composition width in floating point (canvas math works in `f64`).
pub const COMP_WIDTH_F64: f64 = COMP_WIDTH_PX as f64;
/// EffectCraft composition height in floating point (canvas math works in `f64`).
pub const COMP_HEIGHT_F64: f64 = COMP_HEIGHT_PX as f64;
/// EffectCraft composition width in `f32` (canvas-rect math works in `f32`).
pub const COMP_WIDTH_F32: f32 = COMP_WIDTH_PX as f32;
/// EffectCraft composition height in `f32` (canvas-rect math works in `f32`).
pub const COMP_HEIGHT_F32: f32 = COMP_HEIGHT_PX as f32;
/// Frames per second of the EffectCraft composition (canonical 30 fps).
pub const COMP_FPS: f64 = psd_shared::taxonomy_common_constant::DEFAULT_FRAME_RATE;

/// The `effectcraft-cli` executable name (single source of truth).
pub const EFFECTCRAFT_CLI: &str = "effectcraft-cli";

/// User-facing message when `effectcraft-cli` is not on `PATH`.
///
/// Shared by every spawn site so the install hint can't drift.
pub const EFFECTCRAFT_CLI_NOT_FOUND: &str =
    "effectcraft-cli not found on PATH; install EffectCraft CLI or add it to PATH";

/// Supported `effectcraft-cli` version, pinned in `scripts/ci.sh` (ARCH-S4-002).
pub const EFFECTCRAFT_CLI_VERSION: &str = "0.27.0";
