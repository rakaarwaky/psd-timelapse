//! Unit tests for the shared utility helpers.

use psd_shared::is_fx_layer;

#[test]
fn fx_layer_detection() {
    assert!(is_fx_layer("[FX]1"));
    assert!(is_fx_layer("  [fx] glow "));
    assert!(is_fx_layer("[FX]"));
    assert!(!is_fx_layer("fx_layer"));
    assert!(!is_fx_layer("background"));
}
