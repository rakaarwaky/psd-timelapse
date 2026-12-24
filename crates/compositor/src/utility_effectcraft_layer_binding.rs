//! EffectCraft layer-binding helpers.
//!
//! Stateless mapping between imported EffectCraft layer names/ids and the
//! manifest's canonical layer ids, including the Fake-transport fallback
//! that binds unmapped ids to the single synthetic imported layer.

/// Match an imported PSD layer (`raw_name` / `layer_name`) to its
/// `manifest_layers` entry by name and record its canonical manifest `id`
/// in `layer_mapping`.
pub fn bind_manifest_layer_by_name(
    layer_mapping: &mut std::collections::HashMap<String, u32>,
    manifest_layers: &[serde_json::Value],
    raw_name: &str,
    layer_name: &str,
    layer_id: u32,
) {
    for manifest_layer in manifest_layers {
        let name_matches = manifest_layer
            .get("name")
            .and_then(|v| v.as_str())
            .is_some_and(|n| n == layer_name || n == raw_name);
        if name_matches
            && let Some(mid) = manifest_layer
                .get("id")
                .and_then(|v| v.as_str())
                .filter(|mid| !mid.is_empty())
        {
            layer_mapping.entry(mid.to_owned()).or_insert(layer_id);
        }
    }
}

/// Bind any unmapped `manifest_layers` IDs to the single synthetic layer
/// created by the `Fake` transport's `file.import` stub.
pub fn bind_fake_manifest_layer_fallback(
    layer_mapping: &mut std::collections::HashMap<String, u32>,
    manifest_layers: &[serde_json::Value],
) {
    let Some(&fallback_layer_id) = layer_mapping.values().next() else {
        return;
    };
    for manifest_layer in manifest_layers {
        if let Some(mid) = manifest_layer
            .get("id")
            .and_then(|v| v.as_str())
            .filter(|mid| !mid.is_empty())
        {
            layer_mapping
                .entry(mid.to_owned())
                .or_insert(fallback_layer_id);
        }
    }
}
