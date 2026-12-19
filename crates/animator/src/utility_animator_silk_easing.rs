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
//! The canonical curve is built with `craft_ease::Easing::cubic_bezier` using
//! control points (0.45, 0.05, 0.15, 1.0); a local bisection solver over
//! `cubic_bezier_axis` mirrors the Python implementation exactly and remains
//! the fallback if the external easing crate ever rejects a clamped input.

/// Tuning constants for the shared silk-ease curve. Owned here so the shared
/// utility layer stays dependency-free on any feature crate.
pub const SILK_EASE_BISECTION_ITERATIONS: u32 = 16;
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

/// Evaluate one axis of a cubic bezier at parameter t.
#[must_use]
pub fn cubic_bezier_axis(t: f64, p1: f64, p2: f64) -> f64 {
    let inverse = 1.0 - t;
    3.0 * inverse * inverse * t * p1 + 3.0 * inverse * t * t * p2 + t * t * t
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
    if let Some(ease) = silk_bezier() {
        let value = ease.apply(clamped);
        if value.is_finite() {
            return value;
        }
    }
    silk_ease_bisection(clamped)
}

/// Adapt the shared `f64` silk-ease curve to `f32` math (camera framing).
#[must_use]
pub fn silk_ease_f32(progress: f32) -> f32 {
    silk_ease(f64::from(progress)) as f32
}

fn silk_ease_bisection(progress: f64) -> f64 {
    let clamped = progress.clamp(0.0, 1.0);
    let mut low = 0.0;
    let mut high = 1.0;
    for _ in 0..SILK_EASE_BISECTION_ITERATIONS {
        let midpoint = (low + high) / 2.0;
        let x = cubic_bezier_axis(midpoint, SILK_EASE_LOW_CONTROL, SILK_EASE_HIGH_CONTROL);
        if x < clamped {
            low = midpoint;
        } else {
            high = midpoint;
        }
    }
    cubic_bezier_axis(
        (low + high) / 2.0,
        SILK_EASE_RETURN_LOW_CONTROL,
        SILK_EASE_RETURN_HIGH_CONTROL,
    )
}

/// Compute asymmetric arc deflection amplitude along flight progress.
#[must_use]
pub fn natural_arc(progress: f64) -> f64 {
    let clamped = progress.clamp(0.0, 1.0);
    let sine = (std::f64::consts::PI * clamped).sin();
    sine * (1.0 + 0.3 * sine)
}
