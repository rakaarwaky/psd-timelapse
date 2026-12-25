//! Shared silk easing curve for animation and camera framing (AES401 migration).
//!
//! These functions compute a value from constants; they own no state and sit in
//! the utility layer so Animator capabilities and Compositor utilities can share
//! the exact same curve without importing taxonomy behavior (X-A1, D3 first cut).
//!
//! `silk_ease` and `natural_arc` are exposed as free `pub fn`s of the animator
//! crate (re-exported from `lib.rs`) so `compositor`/`debug` capabilities can
//! import `psd_animator::silk_ease` directly (AES201 #8 capability→utility,
//! cross-crate included). No aggregate method is invented for easing.
//!
//! The canonical curve is built directly with
//! `craft_ease::Easing::cubic_bezier` using control points (0.45, 0.05,
//! 0.15, 1.0); `silk_ease` clamps its input to 0..=1 first, so the only
//! degenerate cases are a bezier that cannot be constructed or that returns
//! a non-finite value, and those fall back to the clamped identity
//! `progress` (continuous, matching the clamped-identity contract).

/// Tuning constants for the shared silk-ease curve. Owned here so the shared
/// utility layer stays dependency-free on any feature crate.
pub const SILK_EASE_LOW_CONTROL: f64 = 0.45;
pub const SILK_EASE_HIGH_CONTROL: f64 = 0.15;
pub const SILK_EASE_RETURN_LOW_CONTROL: f64 = 0.05;
pub const SILK_EASE_RETURN_HIGH_CONTROL: f64 = 1.0;

fn silk_bezier() -> Option<craft_ease::Easing> {
    craft_ease::Easing::cubic_bezier(
        SILK_EASE_LOW_CONTROL,
        SILK_EASE_RETURN_LOW_CONTROL,
        SILK_EASE_HIGH_CONTROL,
        SILK_EASE_RETURN_HIGH_CONTROL,
    )
    .ok()
}

/// Map linear progress through the shared smooth in-out bezier ease.
#[must_use]
pub fn silk_ease(progress: f64) -> f64 {
    let clamped = progress.clamp(0.0, 1.0);
    if clamped <= 0.0 {
        return 0.0;
    }
    if clamped >= 1.0 {
        return 1.0;
    }
    let Some(ease) = silk_bezier() else {
        return clamped;
    };
    let value = ease.apply(clamped);
    if value.is_finite() { value } else { clamped }
}

/// Adapt the shared `f64` silk-ease curve to `f32` math (camera framing).
#[must_use]
pub fn silk_ease_f32(progress: f32) -> f32 {
    silk_ease(f64::from(progress)) as f32
}

/// Compute asymmetric arc deflection amplitude along flight progress.
#[must_use]
pub fn natural_arc(progress: f64) -> f64 {
    let clamped = progress.clamp(0.0, 1.0);
    let sine = (std::f64::consts::PI * clamped).sin();
    sine * (1.0 + 0.3 * sine)
}
