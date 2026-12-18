//! Layer-name inspection helpers (utility layer).

/// Return `true` when a layer name begins with `[FX]` (case-insensitive).
///
/// `[FX]1`..`[FX]6`, lowercase `[fx]1`, and a bare `[FX]` (no digit) all count
/// as FX markers; a plain `fx` or unrelated name does not. The marker applies
/// only to the layer's own name and never propagates to children of a group.
#[must_use]
pub fn is_fx_layer(name: &str) -> bool {
    name.trim().to_ascii_lowercase().starts_with("[fx]")
}
